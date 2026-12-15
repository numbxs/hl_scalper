"""H15-H17 (docs/research-backlog.md, pre-registration 2026-12-15): HL-direct follow-ups of the H9 candidate.

H15  H9 on BTC with perp funding charged/received.
H16  the unchanged H9 rule on 9 other liquid perps (via experiment.run_experiment).
H17  pooled multi-asset version of the same rule on the BTC H9 fold grid.

Research only: no orders, no keys, no signing.
"""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np
import pandas as pd

from ..backtest import ExecConfig, FeeScheme, RiskConfig, run_backtest
from ..signals import phase1 as P
from ..signals.book import BookParams, book_signals
from .experiment import FEE_MODELS, GATE, FeeModel, regime_of, t_stat
from .walkforward import walk_forward

B60 = BookParams(htf_min=240, tf_min=60)
X60 = dict(max_hold_bars=4320, maker_ttl_bars=60)
HL_MODELS = ("hl_taker", "hl_maker")
ASSETS9 = ("ETH", "SOL", "XRP", "DOGE", "BNB", "LINK", "ADA", "AVAX", "LTC")


def h9_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Exactly H9/H5a: book 1h/4h signals, Monday-Friday (UTC) only."""
    return P.session_filter(book_signals(df, B60), None, True)


def h9_exec() -> ExecConfig:
    return replace(ExecConfig(max_hold_bars=1440), **X60)


def risk_cfg() -> RiskConfig:
    return RiskConfig(max_dd_halt=None)


# ------------------------------------------------------------------ funding (H15)
def funding_r(trades: pd.DataFrame, funding: pd.Series) -> np.ndarray:
    """Funding PnL of each trade in R units.

    A position pays/receives -side * rate * notional_at_entry at every settlement with
    entry_time < settlement_time <= exit_time; R = funding PnL / (size * |entry - sl_px|).
    """
    if trades.empty:
        return np.array([], float)
    f = funding.dropna().sort_index()
    ft = f.index.as_unit("ns").asi8
    cum = np.concatenate([[0.0], np.cumsum(f.to_numpy(float))])
    et = pd.DatetimeIndex(trades["entry_time"]).as_unit("ns").asi8
    xt = pd.DatetimeIndex(trades["exit_time"]).as_unit("ns").asi8
    lo = np.searchsorted(ft, et, side="right")   # first settlement strictly after entry
    hi = np.searchsorted(ft, xt, side="right")   # settlements up to and including exit
    rate_sum = cum[hi] - cum[lo]
    side = trades["side"].to_numpy(float)
    notional = trades["notional"].to_numpy(float)
    risk_amt = trades["size"].to_numpy(float) * np.abs(trades["entry"].to_numpy(float) - trades["sl_px"].to_numpy(float))
    pnl = -side * rate_sum * notional
    return np.where(risk_amt > 0, pnl / np.where(risk_amt > 0, risk_amt, 1.0), 0.0)


# ------------------------------------------------------------------ statistics
def cluster_t(r, clusters) -> float | None:
    """Cluster-robust t-stat of the mean (CR0 with G/(G-1) small-sample factor)."""
    r = np.asarray(r, float)
    n = len(r)
    if n < 3:
        return None
    e = r - r.mean()
    s = pd.Series(e).groupby(pd.Series(np.asarray(clusters)).to_numpy()).sum().to_numpy()
    G = len(s)
    if G < 2:
        return None
    var_mean = (G / (G - 1)) * float(np.sum(s ** 2)) / n ** 2
    if var_mean <= 0:
        return None
    return float(r.mean() / math.sqrt(var_mean))


def weekly_sum_t(trades: pd.DataFrame) -> float | None:
    """t-stat of the weekly sums of trade R (weeks = ISO week of entry)."""
    if trades.empty:
        return None
    wk = pd.DatetimeIndex(trades["entry_time"]).tz_convert(None).to_period("W")
    sums = trades["r"].groupby(wk).sum()
    return t_stat(sums.to_numpy())


def account_dd(trades_sorted_by_exit: pd.DataFrame, risk_frac: float = 0.005, eq0: float = 100.0) -> float:
    eq = eq0
    peak = eq0
    dd = 0.0
    for x in trades_sorted_by_exit["r"].to_numpy(float):
        eq *= 1 + risk_frac * x
        peak = max(peak, eq)
        dd = min(dd, eq / peak - 1)
    return dd * 100


# ------------------------------------------------------------------ per-asset OOS trades
def oos_trades(df: pd.DataFrame, sig: pd.DataFrame, folds, fm: FeeModel, stress: bool = False) -> pd.DataFrame:
    """Walk-forward OOS trades (fold column = test start) exactly as experiment.evaluate_signals does."""
    ec = replace(h9_exec(), entry_mode=fm.entry_mode, tp_mode=fm.tp_mode)
    fees = fm.fees
    if stress:
        fees = FeeScheme(fees.name + "x1.5", fees.taker * 1.5, fees.maker * 1.5)
        ec = replace(ec, slippage_bps=ec.slippage_bps * 1.5, sl_extra_slippage_bps=ec.sl_extra_slippage_bps * 1.5)
    wf = walk_forward(df, [({}, sig)], folds, fees, ec, risk_cfg(), strategy="h9", min_train_trades=0)
    return wf.oos_trades


def continuous(df: pd.DataFrame, sig: pd.DataFrame, folds, fm: FeeModel):
    ec = replace(h9_exec(), entry_mode=fm.entry_mode, tp_mode=fm.tp_mode)
    return run_backtest(df, sig, fm.fees, ec, risk_cfg(), folds[0].test_start, folds[-1].test_end)


def _maxdd_cont(trades: pd.DataFrame, eq0: float = 100.0) -> float:
    if trades.empty:
        return 0.0
    eq = np.concatenate([[eq0], trades["equity"].to_numpy()])
    return float(((eq / np.maximum.accumulate(eq)) - 1).min() * 100)


def single_metrics(df: pd.DataFrame, sig: pd.DataFrame, folds, fm: FeeModel, regimes: dict,
                   funding: pd.Series | None = None) -> dict:
    """Gate metrics of one asset (same definitions as experiment.evaluate_signals); optional funding (H15)."""
    t = oos_trades(df, sig, folds, fm).copy()
    st = oos_trades(df, sig, folds, fm, stress=True).copy()
    cont = continuous(df, sig, folds, fm)
    fund_mean = None
    if funding is not None:
        if len(t):
            fr = funding_r(t, funding)
            fund_mean = float(fr.mean())
            t["r"] = t["r"].to_numpy() + fr
        if len(st):
            st["r"] = st["r"].to_numpy() + funding_r(st, funding)
        c = cont.trades.copy()
        if len(c):
            c["equity"] = c["equity"].to_numpy() + 0.0  # DD recomputed below on R path incl. funding
    fold_ids = [str(f.test_start.date()) for f in folds]
    fold_tot = {k: 0.0 for k in fold_ids}
    if len(t):
        for k, g in t.groupby("fold"):
            fold_tot[k] = float(g["r"].sum())
    pos_fold_frac = float(np.mean([v > 0 for v in fold_tot.values()]))
    reg_r: dict[str, list] = {"bull": [], "bear": [], "range": []}
    if len(t):
        for fold, g in t.groupby("fold"):
            reg_r[regimes[fold]].extend(g["r"].tolist())
    reg_exp = {k: (float(np.mean(v)) if v else None) for k, v in reg_r.items()}
    regimes_pos = sum(1 for v in reg_exp.values() if v is not None and v > 0)
    if funding is None:
        maxdd = _maxdd_cont(cont.trades)
    else:
        c = cont.trades.copy()
        if len(c):
            c["r"] = c["r"].to_numpy() + funding_r(c, funding)
        maxdd = account_dd(c)
    missed = cont.rejections.get("maker_not_filled", 0)
    n = len(t)
    m = {"trades": n, "win_rate": float((t["r"] > 0).mean()) if n else None,
         "exp_r": float(t["r"].mean()) if n else None,
         "gross_exp_r": float(t["gross_r"].mean()) if n else None,
         "t_stat": t_stat(t["r"]) if n else None,
         "pos_fold_frac": pos_fold_frac, "folds": len(fold_ids), "regimes_pos": regimes_pos, "regime_exp": reg_exp,
         "max_dd_pct": maxdd, "stress_exp_r": float(st["r"].mean()) if len(st) else None,
         "missed_fill_pct": missed / (missed + len(cont.trades)) * 100 if (missed + len(cont.trades)) else 0.0,
         "funding_r": fund_mean,
         "avg_sl_pct": float(t["sl_pct"].mean() * 100) if n else None,
         "fee_r": float((t["gross_r"] - t["r"]).mean()) if n else None,
         "trades_df": t, "r_series": t["r"].to_numpy(float) if n else np.array([], float)}
    m.update(GATE.evaluate(m))
    return m


def pool_metrics(per_asset: dict[str, pd.DataFrame], per_asset_stress: dict[str, pd.DataFrame], folds,
                 btc_regimes: dict) -> dict:
    """H17 pooled metrics (pre-registered definitions)."""
    parts = [t.assign(asset=a) for a, t in per_asset.items() if len(t)]
    t = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    sparts = [x for x in per_asset_stress.values() if len(x)]
    st = pd.concat(sparts, ignore_index=True) if sparts else pd.DataFrame()
    fold_ids = [str(f.test_start.date()) for f in folds]
    fold_tot = {k: 0.0 for k in fold_ids}
    reg_r: dict[str, list] = {"bull": [], "bear": [], "range": []}
    if len(t):
        for k, g in t.groupby("fold"):
            if k in fold_tot:
                fold_tot[k] = float(g["r"].sum())
            reg_r[btc_regimes[k]].extend(g["r"].tolist())
    reg_exp = {k: (float(np.mean(v)) if v else None) for k, v in reg_r.items()}
    n = len(t)
    clusters = None
    ct = wt = None
    if n:
        wk = pd.DatetimeIndex(t["entry_time"]).tz_convert(None).to_period("W").astype(str)
        clusters = t["fold"].astype(str) + "|" + wk
        ct = cluster_t(t["r"].to_numpy(), clusters.to_numpy())
        wt = weekly_sum_t(t)
    ts = t.sort_values("exit_time") if n else t
    m = {"trades": n, "win_rate": float((t["r"] > 0).mean()) if n else None,
         "exp_r": float(t["r"].mean()) if n else None,
         "gross_exp_r": float(t["gross_r"].mean()) if n else None,
         "t_stat": t_stat(t["r"]) if n else None, "cluster_t": ct, "weekly_t": wt,
         "n_clusters": int(clusters.nunique()) if n else 0,
         "pos_fold_frac": float(np.mean([v > 0 for v in fold_tot.values()])), "folds": len(fold_ids),
         "regimes_pos": sum(1 for v in reg_exp.values() if v is not None and v > 0), "regime_exp": reg_exp,
         "max_dd_pct": account_dd(ts) if n else 0.0,
         "stress_exp_r": float(st["r"].mean()) if len(st) else None,
         "avg_sl_pct": float(t["sl_pct"].mean() * 100) if n else None,
         "fee_r": float((t["gross_r"] - t["r"]).mean()) if n else None,
         "per_asset_trades": {a: int(len(x)) for a, x in per_asset.items()},
         "trades_df": t, "r_series": t["r"].to_numpy(float) if n else np.array([], float)}
    m.update(GATE.evaluate(m))
    if ct is None or ct < 2.0:
        if m["checks"]["t_stat"]:
            m["checks"]["t_stat"] = False
            m["passed"] = False
            m["n_failed"] = sum(not v for v in m["checks"].values())
        m["cluster_t_fail"] = True
    return m


def regimes_of(df: pd.DataFrame, folds, thr: float = 0.05) -> dict:
    return {str(f.test_start.date()): regime_of(df, f.test_start, f.test_end, thr) for f in folds}


def qualifies(m: dict) -> bool:
    """Item-8 qualification: development net exp > 0 and t >= 1."""
    return m["exp_r"] is not None and m["exp_r"] > 0 and m["t_stat"] is not None and m["t_stat"] >= 1.0


def replicates(m: dict) -> bool:
    return m["exp_r"] is not None and m["exp_r"] > 0 and m["t_stat"] is not None and m["t_stat"] >= 1.0


__all__ = ["FEE_MODELS"]
