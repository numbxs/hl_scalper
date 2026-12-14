"""N4: daily-bar Donchian trend following (pre-registered 2026-12-14 in docs/research-backlog.md).

Rules (fixed in the pre-registration): Turtle-style channel breakouts, System 1 = 20/10, System 2 = 55/20, initial stop
2 x ATR20 (Wilder) from the entry fill, optional 200-day SMA filter. Signals are known at the daily close t and acted on
at bar t+1. Channel exits are decided at a close and executed at the next open. One position at a time, no pyramiding,
no time stop; a new entry needs a fresh breakout on a later bar. Positions are simulated continuously (no forced close
at fold ends) and closed at the last close of the evaluation window.

Costs are passed as ``BarCosts`` (fee rates, half spread, slippage, stop slippage), so the same simulator serves the
Nobitex spot cost model and the perp fee models. 1R = initial stop distance x position notional; R is net of all costs.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from ..venues.nobitex.costs import NobitexCosts
from .experiment import FEE_MODELS


@dataclass(frozen=True)
class TrendParams:
    name: str
    entry_n: int
    exit_n: int
    sma_n: int | None = None
    atr_n: int = 20
    stop_atr: float = 2.0


VARIANTS: tuple[TrendParams, ...] = (
    TrendParams("n4_d20_10", 20, 10),
    TrendParams("n4_d55_20", 55, 20),
    TrendParams("n4_d20_10_sma200", 20, 10, 200),
    TrendParams("n4_d55_20_sma200", 55, 20, 200),
)


@dataclass(frozen=True)
class BarCosts:
    maker: float
    taker: float
    half_spread: float = 0.0
    slippage: float = 0.0
    stop_slippage: float = 0.0

    def stressed(self, k: float = 1.5) -> "BarCosts":
        return replace(self, maker=self.maker * k, taker=self.taker * k, half_spread=self.half_spread * k,
                       slippage=self.slippage * k, stop_slippage=self.stop_slippage * k)


def nobitex_bar_costs(c: NobitexCosts) -> BarCosts:
    return BarCosts(c.maker, c.taker, c.half_spread, c.slippage, c.stop_slippage)


def perp_bar_costs(model: str, slippage_bps: float = 0.5, stop_extra_bps: float = 1.0) -> BarCosts:
    fm = FEE_MODELS[model]
    return BarCosts(fm.fees.maker, fm.fees.taker, 0.0, slippage_bps / 1e4, stop_extra_bps / 1e4)


def resample_daily(df_1m: pd.DataFrame) -> pd.DataFrame:
    """UTC daily bars from 1m bars (open first, high max, low min, close last)."""
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    if "volume" in df_1m:
        agg["volume"] = "sum"
    d = df_1m.resample("1D", label="left", closed="left").agg(agg)
    return d.dropna(subset=["open", "high", "low", "close"])


def wilder_atr(df: pd.DataFrame, n: int) -> pd.Series:
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1.0 / n, adjust=False, min_periods=n).mean()


def trend_signals(df: pd.DataFrame, p: TrendParams) -> pd.DataFrame:
    """Columns: entry (+1/-1/0), exit_long / exit_short (channel exit flags), atr. All use data up to the bar close."""
    c, h, l = df["close"], df["high"], df["low"]
    hh_e = h.rolling(p.entry_n).max().shift(1)
    ll_e = l.rolling(p.entry_n).min().shift(1)
    ll_x = l.rolling(p.exit_n).min().shift(1)
    hh_x = h.rolling(p.exit_n).max().shift(1)
    el, es = c > hh_e, c < ll_e
    if p.sma_n:
        sma = c.rolling(p.sma_n).mean()
        el, es = el & (c > sma), es & (c < sma)
    atr = wilder_atr(df, p.atr_n)
    entry = np.where(el.fillna(False), 1, np.where(es.fillna(False), -1, 0))
    entry = np.where(np.isfinite(atr), entry, 0)
    return pd.DataFrame({"entry": entry.astype(int), "exit_long": (c < ll_x).fillna(False).to_numpy(),
                         "exit_short": (c > hh_x).fillna(False).to_numpy(), "atr": atr.to_numpy()}, index=df.index)


TRADE_COLS = ["signal_ts", "entry_ts", "exit_ts", "side", "missed", "entry_px", "exit_px", "sl_pct", "notional", "reason",
              "gross_r", "r", "fee_r", "hold_d", "pnl", "equity"]


def simulate(df: pd.DataFrame, sig: pd.DataFrame, costs: BarCosts, entry_mode: str = "taker", long_only: bool = True,
             risk_frac: float = 0.005, notional_cap: float = 1.0, stop_atr: float = 2.0, eq0: float = 100.0) -> pd.DataFrame:
    o, h, l, c = (df[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    e = sig["entry"].reindex(df.index).fillna(0).to_numpy(int)
    xl = sig["exit_long"].reindex(df.index).fillna(False).to_numpy(bool)
    xs = sig["exit_short"].reindex(df.index).fillna(False).to_numpy(bool)
    atr = sig["atr"].reindex(df.index).to_numpy(float)
    idx = df.index
    n = len(df)
    eq = eq0
    out = []
    i = 0
    hs, slip, slx = costs.half_spread, costs.slippage, costs.stop_slippage
    while i < n - 1:
        side = e[i]
        if side == 0 or (long_only and side < 0):
            i += 1
            continue
        j = i + 1
        if entry_mode == "maker":
            lim = c[i]
            if not ((l[j] < lim) if side == 1 else (h[j] > lim)):
                out.append({"signal_ts": idx[i], "side": side, "missed": True})
                i += 1
                continue
            px, fee_in, in_cost = lim, costs.maker, 0.0
        else:
            px, fee_in = o[j], costs.taker
            px = px * (1 + side * in_cost)
        dist = stop_atr * atr[i]
        sl_pct = dist / px
        stop = px - side * dist
        notional = min(risk_frac * eq / sl_pct, notional_cap * eq)
        r_unit = notional * sl_pct
        fees = notional * fee_in
        pnl, reason, exit_px, k = 0.0, None, None, j
        pending_exit = False
        for k in range(j, n):
            if pending_exit:   # channel exit decided at the previous close -> exit at this open
                if (o[k] <= stop) if side == 1 else (o[k] >= stop):
                    fill = o[k] * (1 - side * (hs + slip + slx))
                    reason = "stop"
                else:
                    fill = o[k] * (1 - side * (hs + slip))
                    reason = "channel"
                exit_px = fill
                pnl = notional * side * (fill / px - 1)
                fees += notional * (fill / px) * costs.taker
                break
            if (l[k] <= stop) if side == 1 else (h[k] >= stop):
                level = stop
                if k > j or entry_mode == "taker":
                    level = min(stop, o[k]) if side == 1 else max(stop, o[k])
                fill = level * (1 - side * (hs + slip + slx))
                exit_px, reason = fill, "stop"
                pnl = notional * side * (fill / px - 1)
                fees += notional * (fill / px) * costs.taker
                break
            if k == n - 1:   # end of window: close at the last close
                fill = c[k] * (1 - side * (hs + slip))
                exit_px, reason = fill, "end"
                pnl = notional * side * (fill / px - 1)
                fees += notional * (fill / px) * costs.taker
                break
            if (xl[k] if side == 1 else xs[k]):
                pending_exit = True
        net = pnl - fees
        eq += net
        out.append({"signal_ts": idx[i], "entry_ts": idx[j], "exit_ts": idx[k], "side": side, "missed": False,
                    "entry_px": px, "exit_px": exit_px, "sl_pct": sl_pct, "notional": notional, "reason": reason,
                    "gross_r": pnl / r_unit, "r": net / r_unit, "fee_r": fees / r_unit, "hold_d": k - j + 1,
                    "pnl": net, "equity": eq})
        i = max(k, i + 1)   # next entry needs a signal on the exit bar or later (acted on the following bar)
    if not out:
        return pd.DataFrame(columns=TRADE_COLS)
    t = pd.DataFrame(out)
    for col in TRADE_COLS:
        if col not in t:
            t[col] = np.nan
    return t[TRADE_COLS]


# ---------------------------------------------------------------------------------------------------------
# Gate metrics on pre-defined folds (continuous simulation, trade -> fold of its entry)
# ---------------------------------------------------------------------------------------------------------
def _maxdd(eq: np.ndarray, eq0: float = 100.0) -> float:
    if len(eq) == 0:
        return 0.0
    e = np.concatenate([[eq0], eq])
    return float(((e / np.maximum.accumulate(e)) - 1).min() * 100)


def evaluate_trend(df: pd.DataFrame, sig: pd.DataFrame, costs: BarCosts, folds: list[tuple[pd.Timestamp, pd.Timestamp]],
                   entry_mode: str = "taker", long_only: bool = True, notional_cap: float = 1.0,
                   risk_frac: float = 0.005, regime_thr: float = 0.05) -> dict:
    """``folds``: consecutive [start, end) test windows. Signals must be computed on the full history."""
    from .experiment import GATE, regime_of, t_stat
    start, end = folds[0][0], folds[-1][1]
    d = df[(df.index >= start) & (df.index < end)]
    s = sig.reindex(d.index)
    kw = dict(entry_mode=entry_mode, long_only=long_only, notional_cap=notional_cap, risk_frac=risk_frac)
    tr = simulate(d, s, costs, **kw)
    st = simulate(d, s, costs.stressed(1.5), **kw)
    filled = tr[~tr["missed"].fillna(False).astype(bool)] if len(tr) else tr
    st_f = st[~st["missed"].fillna(False).astype(bool)] if len(st) else st
    r = filled["r"].to_numpy(float) if len(filled) else np.array([])
    days = max(1.0, (end - start).total_seconds() / 86400)
    fold_rows, reg_r = [], {"bull": [], "bear": [], "range": []}
    for fs, fe in folds:
        ft = filled[(filled["entry_ts"] >= fs) & (filled["entry_ts"] < fe)] if len(filled) else filled
        seg = d[d.index < fe]
        reg = regime_of(seg, fs, fe - pd.Timedelta(minutes=1), regime_thr)
        tot = float(ft["r"].sum()) if len(ft) else 0.0
        fold_rows.append({"test_start": str(fs.date()), "regime": reg, "trades": int(len(ft)), "total_r": round(tot, 2)})
        if len(ft):
            reg_r[reg] += list(ft["r"])
    fold_tot = np.array([fr["total_r"] for fr in fold_rows], float)
    active = [fr["total_r"] > 0 for fr in fold_rows if fr["trades"] > 0]
    regime_exp = {k: (float(np.mean(v)) if v else None) for k, v in reg_r.items()}
    months = days / 30.4375
    m = {
        "trades": int(len(r)), "trades_per_day": len(r) / days, "trades_per_month": len(r) / months,
        "win_rate": float((r > 0).mean()) if len(r) else None,
        "gross_exp_r": float(filled["gross_r"].mean()) if len(r) else None,
        "exp_r": float(r.mean()) if len(r) else None, "t_stat": t_stat(r) if len(r) else None,
        "pos_fold_frac": float(np.mean(fold_tot > 0)) if len(fold_tot) else 0.0,          # strict: all folds
        "pos_fold_frac_active": float(np.mean(active)) if active else 0.0,                 # context
        "fold_t": t_stat(fold_tot) if len(fold_tot) else None,                             # context
        "regimes_pos": sum(1 for v in regime_exp.values() if v is not None and v > 0),
        "regime_exp": regime_exp,
        "max_dd_pct": _maxdd(filled["equity"].to_numpy(float)) if len(r) else 0.0,
        "stress_exp_r": float(st_f["r"].mean()) if len(st_f) else None,
        "missed_fill_pct": float(tr["missed"].fillna(False).astype(bool).mean() * 100) if len(tr) else 0.0,
        "avg_sl_pct": float(filled["sl_pct"].mean() * 100) if len(r) else None,
        "avg_hold_h": float(filled["hold_d"].mean() * 24) if len(r) else None,
        "fee_r": float(filled["fee_r"].mean()) if len(r) else None,
        "final_equity": float(filled["equity"].iloc[-1]) if len(r) else 100.0,
        "total_r": float(r.sum()) if len(r) else 0.0,
        "reasons": filled["reason"].value_counts().to_dict() if len(r) else {},
        "fold_rows": fold_rows, "n_folds": len(folds),
        "longs": int((filled["side"] == 1).sum()) if len(r) else 0,
        "shorts": int((filled["side"] == -1).sum()) if len(r) else 0,
        "r_series": r,
        "window": (str(start.date()), str((end - pd.Timedelta(days=1)).date())),
    }
    m.update(GATE.evaluate(m))
    return m


def qualifies(exp_r, t) -> bool:
    """Pre-registered rule for the holdout / untouched replication: net exp > 0 and t >= 1."""
    return exp_r is not None and t is not None and bool(np.isfinite(exp_r)) and bool(np.isfinite(t)) and exp_r > 0 and t >= 1.0
