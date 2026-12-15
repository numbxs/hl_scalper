"""Bar-by-bar swing backtester for Nobitex spot / margin on hourly (or coarser) bars.

Conventions (conservative, no look-ahead):
  * a signal (+1 long / -1 short) is known at the *close* of bar t and acted on at bar t+1:
      taker entry  = open[t+1] +/- (half spread + slippage), taker fee;
      maker entry  = post-only limit at close[t], valid for bar t+1 only; fills only if bar t+1 trades
                     *through* it (low < limit for a buy), at the limit, maker fee; otherwise missed.
  * stop checked first inside every bar (also the entry bar); gaps fill at the open. Stop exits pay
    half spread + slippage + stop slippage and the taker fee.
  * profit targets (fixed 3R or the partial target) are resting limits: maker fee in maker mode,
    taker fee and spread in taker mode. If the stop and a target are both inside one bar, the stop wins.
  * trailing (chandelier) stop is recomputed from the closed bar and only applies from the next bar.
  * spot mode trades longs only (short signals ignored). margin mode trades both sides; costs on the
    delegated value: extension fee per started 8 h period (worst case: always charged) and the pool
    share of realised profit (0.5 % per extension day). Liquidation is checked against the
    commitment-ratio threshold.
R = initial stop distance x position value; per-trade R includes every cost.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .costs import NobitexCosts


@dataclass(frozen=True)
class SwingConfig:
    mode: str = "spot"            # "spot" (long only) | "margin" (long + short)
    exit: str = "trail"           # "trail" | "partial" | "fixed"
    entry: str = "taker"          # "taker" | "maker"
    trail_atr: float = 3.0        # chandelier distance in ATRs
    partial_r: float = 1.5        # partial target (R) for exit="partial"
    partial_frac: float = 0.5
    fixed_tp_r: float = 3.0       # target (R) for exit="fixed"
    max_hold_bars: int = 336      # time stop (bars)
    risk_frac: float = 0.005      # equity risked per 1R
    leverage: float = 2.0         # margin leverage (cap on notional / equity); spot cap is 1x
    bar_hours: float = 1.0


def _liq_move(lev: float, side: int, ratio: float) -> float:
    """Adverse fractional move that brings the commitment ratio to the liquidation threshold."""
    if side == 1:   # long: (collateral + position) / debt, debt = position value at entry
        return max(1e-9, 1 + 1 / lev - ratio)
    return max(1e-9, (1 + 1 / lev) / ratio - 1)  # short: (collateral + proceeds) / (qty * price)


def run_swing(df: pd.DataFrame, sig: pd.DataFrame, costs: NobitexCosts, cfg: SwingConfig, eq0: float = 100.0) -> pd.DataFrame:
    """df: open/high/low/close (bar start index); sig: same index, columns signal, sl_pct, atr (ATR at the bar close).
    Returns one row per trade."""
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    s = sig["signal"].reindex(df.index).fillna(0).to_numpy(int)
    slp = sig["sl_pct"].reindex(df.index).to_numpy(float)
    atr = sig["atr"].reindex(df.index).to_numpy(float) if "atr" in sig else np.full(len(df), np.nan)
    idx = df.index
    n = len(df)
    eq = eq0
    trades = []
    i = 0
    hs, sl_extra, slip = costs.half_spread, costs.stop_slippage, costs.slippage
    while i < n - 1:
        side = s[i]
        if side == 0 or (cfg.mode == "spot" and side < 0) or not np.isfinite(slp[i]) or slp[i] <= 0:
            i += 1
            continue
        j = i + 1
        if cfg.entry == "maker":
            lim = c[i]
            filled = (l[j] < lim) if side == 1 else (h[j] > lim)
            if not filled:
                trades.append({"signal_ts": idx[i], "side": side, "missed": True})
                i += 1
                continue
            px, fee_in = lim, costs.maker
        else:
            px, fee_in = o[j] * (1 + side * (hs + slip)), costs.taker
        sl_pct = slp[i]
        stop = px * (1 - side * sl_pct)
        cap = cfg.leverage if cfg.mode == "margin" else 1.0
        notional = min(cfg.risk_frac * eq / sl_pct, cap * eq)
        r_unit = notional * sl_pct
        liq_px = px * (1 - side * _liq_move(cfg.leverage, side, costs.liq_ratio)) if cfg.mode == "margin" else None
        tgt = None
        if cfg.exit == "fixed":
            tgt = px * (1 + side * cfg.fixed_tp_r * sl_pct)
        elif cfg.exit == "partial":
            tgt = px * (1 + side * cfg.partial_r * sl_pct)
        remaining, pnl, fees = 1.0, 0.0, notional * fee_in
        best = px
        reason, k = "time", j
        exit_px_last = None
        for k in range(j, min(n, j + cfg.max_hold_bars)):
            # 1) liquidation / stop first
            hit_liq = liq_px is not None and ((l[k] <= liq_px) if side == 1 else (h[k] >= liq_px))
            hit_stop = (l[k] <= stop) if side == 1 else (h[k] >= stop)
            if hit_stop or hit_liq:
                use_stop = hit_stop and (not hit_liq or (side == 1 and stop >= liq_px) or (side == -1 and stop <= liq_px))
                level = stop if use_stop else liq_px
                fill = (min(level, o[k]) if side == 1 else max(level, o[k])) if k > j or cfg.entry == "taker" else level
                fill *= (1 - side * (hs + slip + sl_extra))
                pnl += remaining * notional * side * (fill / px - 1)
                fees += remaining * notional * (fill / px) * costs.taker
                reason = "liquidation" if not use_stop else ("stop" if fill * side < px * side else "trail")
                remaining = 0.0
                exit_px_last = fill
                break
            # 2) targets (resting limits)
            if tgt is not None and ((h[k] >= tgt) if side == 1 else (l[k] <= tgt)):
                frac = remaining if cfg.exit == "fixed" else cfg.partial_frac * remaining
                maker = cfg.entry == "maker"
                fill = tgt if maker else tgt * (1 - side * hs)
                pnl += frac * notional * side * (fill / px - 1)
                fees += frac * notional * (fill / px) * (costs.maker if maker else costs.taker)
                remaining -= frac
                tgt = None
                if remaining <= 1e-12:
                    reason, exit_px_last = "target", fill
                    break
                stop = max(stop, px) if side == 1 else min(stop, px)  # partial done: stop to break-even
            # 3) end of bar: update trailing stop (applies from the next bar)
            best = max(best, h[k]) if side == 1 else min(best, l[k])
            if cfg.exit in ("trail", "partial") and np.isfinite(atr[k]):
                ch = best - side * cfg.trail_atr * atr[k]
                stop = max(stop, ch) if side == 1 else min(stop, ch)
        else:
            k = min(n - 1, j + cfg.max_hold_bars - 1)
        if remaining > 1e-12:  # time stop / end of data at the close of bar k
            fill = c[k] * (1 - side * (hs + slip))
            pnl += remaining * notional * side * (fill / px - 1)
            fees += remaining * notional * (fill / px) * costs.taker
            exit_px_last = fill
        hold_h = (k - j + 1) * cfg.bar_hours
        margin_fee = pool = 0.0
        if cfg.mode == "margin":
            periods = max(1, math.ceil(hold_h / 8))
            margin_fee = notional * costs.margin_daily / 3 * periods
            ext_days = int(hold_h // 24)
            if pnl > 0:
                pool = pnl * costs.pool_share_per_day * ext_days
        net = pnl - fees - margin_fee - pool
        eq += net
        trades.append({"signal_ts": idx[i], "entry_ts": idx[j], "exit_ts": idx[k], "side": side, "missed": False,
                       "entry_px": px, "exit_px": exit_px_last, "sl_pct": sl_pct, "notional": notional, "reason": reason,
                       "gross_r": pnl / r_unit, "r": net / r_unit, "fee_r": fees / r_unit, "margin_r": (margin_fee + pool) / r_unit,
                       "hold_h": hold_h, "pnl": net, "equity": eq})
        i = k + 1  # one position at a time; next signal after the exit bar
    out = pd.DataFrame(trades)
    if out.empty:
        out = pd.DataFrame(columns=["signal_ts", "entry_ts", "exit_ts", "side", "missed", "r", "gross_r", "fee_r", "margin_r",
                                    "hold_h", "pnl", "equity", "sl_pct", "reason"])
    return out
