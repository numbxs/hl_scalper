"""Event-driven single-position backtester on 1m OHLC bars.

Timeline per signal (no look-ahead): a signal computed from bar ``t`` (using data up to its
close) is acted on from bar ``t+1``. Entry + TP + SL are placed together (HL ``normalTpsl``).

Conservative intrabar rules:
- If SL and TP are both inside one bar's range, SL is assumed to fill first.
- A bar that opens beyond SL fills the stop at that open (gap), plus slippage.
- Maker fills require trade-through (price strictly beyond the limit).
- On the bar a maker entry fills, only the SL can trigger (order of events unknown).
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .config import ExecConfig, RiskConfig
from .fees import FeeScheme
from .metrics import compute_metrics


@dataclass
class BacktestResult:
    trades: pd.DataFrame
    metrics: dict
    rejections: Counter = field(default_factory=Counter)
    equity_end: float = 0.0


def round_px(px: float, sig: int = 5) -> float:
    """Round to <= ``sig`` significant figures; integers are always valid on HL."""
    if px >= 10 ** (sig - 1):
        return float(round(px))
    digits = sig - int(math.floor(math.log10(abs(px)))) - 1
    return round(px, digits)


def liq_distance(leverage: int, mmr: float, side: int) -> float:
    """Isolated-margin liquidation distance as a fraction of entry (HL formula, fees ignored)."""
    margin_avail = 1.0 / leverage - mmr
    return margin_avail / (1 - mmr * side)


def run_backtest(df: pd.DataFrame, signals: pd.DataFrame, fees: FeeScheme,
                 exec_cfg: ExecConfig = ExecConfig(), risk: RiskConfig = RiskConfig(),
                 start: pd.Timestamp | None = None, end: pd.Timestamp | None = None,
                 initial_equity: float | None = None) -> BacktestResult:
    """Run over bars in [start, end). ``signals`` must be aligned with ``df`` and contain
    ``signal`` (+1 long, -1 short, 0 none) and ``sl_pct`` (fraction)."""
    idx = df.index
    i0 = 0 if start is None else int(idx.searchsorted(start))
    i1 = len(df) if end is None else int(idx.searchsorted(end))
    o = df["open"].to_numpy(); h = df["high"].to_numpy()
    l = df["low"].to_numpy(); c = df["close"].to_numpy()
    sig = signals["signal"].to_numpy()
    slp = signals["sl_pct"].to_numpy()
    days = (idx.as_unit("ns").asi8 // 86_400_000_000_000).astype(np.int64)         # UTC day number
    weeks = ((days + 3) // 7).astype(np.int64)                       # ISO week (Mon start)
    minutes = idx.as_unit("ns").asi8 // 60_000_000_000

    equity = initial_equity if initial_equity is not None else risk.initial_equity
    peak = equity
    halted = False
    rej: Counter = Counter()
    trades: list[dict] = []
    slip = exec_cfg.slippage_bps / 1e4
    sl_slip = slip + exec_cfg.sl_extra_slippage_bps / 1e4

    day_r: dict[int, float] = {}
    day_stopped: set[int] = set()
    week_start_eq: dict[int, float] = {}
    week_stopped: set[int] = set()
    consec = 0
    consec_day = None
    pause_until_min = -1
    next_free = i0  # first bar index at which a new signal may be evaluated

    cand = np.flatnonzero(sig[i0:i1] != 0) + i0
    for t in cand:
        if halted:
            break
        if t < next_free or t + 1 >= i1:
            continue
        j = t + 1
        d = days[j]; w = weeks[j]
        week_start_eq.setdefault(w, equity)
        if consec_day is not None and d != consec_day:
            consec = 0  # consecutive-loss counter restarts each UTC day
        if d in day_stopped:
            rej["daily_stop"] += 1; continue
        if w in week_stopped:
            rej["weekly_stop"] += 1; continue
        if minutes[j] < pause_until_min:
            rej["pause"] += 1; continue

        side = int(np.sign(sig[t]))
        sl = float(slp[t])
        if not (risk.sl_min - 1e-12 <= sl <= risk.sl_max + 1e-12) or not np.isfinite(sl):
            rej["sl_out_of_range"] += 1; continue
        if liq_distance(risk.leverage, risk.maint_margin_rate, side) < risk.liq_mult * sl:
            rej["liq_too_close"] += 1; continue

        # --- sizing at signal time (uses close[t]) ---
        ref = c[t]
        risk_amt = equity * risk.risk_per_trade
        size = math.floor(risk_amt / (ref * sl) / exec_cfg.size_step + 1e-9) * exec_cfg.size_step
        cap = min(risk.max_notional_mult, risk.leverage) * equity
        if size * ref > cap:
            size = math.floor(cap / ref / exec_cfg.size_step + 1e-9) * exec_cfg.size_step
            rej["capped_notional"] += 1  # informational, trade still taken
        if size * ref < exec_cfg.min_notional:
            rej["below_min_notional"] += 1; continue

        # --- entry ---
        if exec_cfg.entry_mode == "taker":
            k0 = j
            entry = o[j] * (1 + side * slip)
            entry_liq = "taker"
            fill_bar_maker = False
        else:
            limit = round_px(ref, exec_cfg.price_sig_figs)
            k0 = -1
            for k in range(j, min(j + exec_cfg.maker_ttl_bars, i1)):
                if (side == 1 and l[k] < limit) or (side == -1 and h[k] > limit):
                    k0 = k; break
            if k0 < 0:
                rej["maker_not_filled"] += 1
                next_free = min(j + exec_cfg.maker_ttl_bars, i1) - 1
                continue
            entry = limit
            entry_liq = "maker"
            fill_bar_maker = True

        sl_px = round_px(entry * (1 - side * sl), exec_cfg.price_sig_figs)
        tp_px = round_px(entry * (1 + side * exec_cfg.rr * sl), exec_cfg.price_sig_figs)
        liq_px = entry * (1 - side * liq_distance(risk.leverage, risk.maint_margin_rate, side))
        notional = size * entry
        margin = notional / risk.leverage

        # --- walk forward to exit ---
        last = i1 - 1 if exec_cfg.max_hold_bars is None else min(i1 - 1, k0 + exec_cfg.max_hold_bars - 1)
        exit_k, exit_px, reason, exit_liq = last, None, "timeout", "taker"
        k = k0
        while k <= last:
            kend = min(last + 1, k + 512)
            hs, ls = h[k:kend], l[k:kend]
            if side == 1:
                sl_hit = ls <= sl_px; tp_hit = hs > tp_px if exec_cfg.tp_mode == "maker" else hs >= tp_px
            else:
                sl_hit = hs >= sl_px; tp_hit = ls < tp_px if exec_cfg.tp_mode == "maker" else ls <= tp_px
            if fill_bar_maker and k == k0:
                tp_hit = tp_hit.copy(); tp_hit[0] = False
            any_hit = sl_hit | tp_hit
            if any_hit.any():
                r = int(np.argmax(any_hit)); exit_k = k + r
                if sl_hit[r]:  # SL first on ambiguity
                    if exit_k == k0:
                        base = sl_px  # entered during this bar: stop fills at its price
                    else:  # bar opened through the stop -> fill at the (worse) open
                        base = min(sl_px, o[exit_k]) if side == 1 else max(sl_px, o[exit_k])
                    exit_px = base * (1 - side * sl_slip); reason = "sl"; exit_liq = "taker"
                else:
                    if exec_cfg.tp_mode == "maker":
                        exit_px = tp_px; exit_liq = "maker"
                    else:
                        exit_px = tp_px * (1 - side * slip); exit_liq = "taker"
                    reason = "tp"
                break
            k = kend
        if exit_px is None:
            exit_px = c[exit_k] * (1 - side * slip)

        gross = side * size * (exit_px - entry)
        fee = notional * fees.rate(entry_liq) + size * exit_px * fees.rate(exit_liq)
        liquidated = (side == 1 and exit_px <= liq_px) or (side == -1 and exit_px >= liq_px)
        if liquidated:  # isolated: lose the margin, nothing more
            gross = -margin; reason = "liquidation"
        pnl = gross - fee
        risk_actual = size * abs(entry - sl_px)
        r_mult = pnl / risk_actual if risk_actual > 0 else 0.0
        equity += pnl
        peak = max(peak, equity)

        xd = days[exit_k]
        day_r[xd] = day_r.get(xd, 0.0) + r_mult
        if day_r[xd] <= risk.daily_stop_r:
            day_stopped.add(xd)
        if pnl < 0:
            consec = consec + 1 if consec_day == xd else 1
            consec_day = xd
            if consec >= risk.stop_day_after_consec_losses:
                day_stopped.add(xd)
            elif risk.pause_after_consec_losses and consec % risk.pause_after_consec_losses == 0:
                pause_until_min = minutes[exit_k] + risk.pause_minutes
            next_free = exit_k + risk.cooldown_bars_after_loss
        else:
            consec = 0
            next_free = exit_k
        wk = weeks[exit_k]
        if risk.weekly_stop_pct is not None:
            ws = week_start_eq.setdefault(wk, equity - pnl)
            if (equity - ws) / ws <= risk.weekly_stop_pct:
                week_stopped.add(wk)
        if risk.max_dd_halt is not None and equity <= peak * (1 - risk.max_dd_halt):
            halted = True
        if equity <= 0:
            halted = True

        trades.append({
            "signal_time": idx[t], "entry_time": idx[k0], "exit_time": idx[exit_k],
            "side": side, "entry": entry, "exit": exit_px, "sl_px": sl_px, "tp_px": tp_px,
            "sl_pct": sl, "size": size, "notional": notional, "reason": reason,
            "entry_liq": entry_liq, "exit_liq": exit_liq, "gross": gross, "fee": fee,
            "pnl": pnl, "r": r_mult, "gross_r": gross / risk_actual if risk_actual else 0.0,
            "equity": equity, "hold_min": int(minutes[exit_k] - minutes[k0]) + 1,
        })

    tdf = pd.DataFrame(trades)
    start_eq = initial_equity if initial_equity is not None else risk.initial_equity
    n_days = max((idx[i1 - 1] - idx[i0]).total_seconds() / 86400, 1e-9) if i1 > i0 else 1e-9
    m = compute_metrics(tdf, start_eq, n_days)
    m["halted"] = halted
    return BacktestResult(tdf, m, rej, equity)
