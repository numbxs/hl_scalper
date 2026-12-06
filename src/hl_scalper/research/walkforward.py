"""Walk-forward (rolling) evaluation: choose parameters on a train window, trade the next
test window with them, roll forward. Only test-window (out-of-sample) trades are reported.

Each test window starts from a fresh $100 so trade frequency and monthly returns stay
comparable across strategies (compounding a losing strategy to zero would otherwise hide
its trade count behind the $10 minimum order).
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..backtest import ExecConfig, FeeScheme, RiskConfig, run_backtest
from ..backtest.metrics import compute_metrics


@dataclass
class Fold:
    train_start: pd.Timestamp
    train_end: pd.Timestamp
    test_start: pd.Timestamp
    test_end: pd.Timestamp


def make_folds(index: pd.DatetimeIndex, train_days: int = 120, test_days: int = 30,
               first_test: str | None = None) -> list[Fold]:
    start = index[0].normalize()
    last = index[-1]
    t0 = pd.Timestamp(first_test, tz="UTC") if first_test else start + pd.Timedelta(days=train_days + 2)
    folds = []
    while t0 + pd.Timedelta(days=test_days) <= last + pd.Timedelta(minutes=1):
        folds.append(Fold(t0 - pd.Timedelta(days=train_days), t0, t0, t0 + pd.Timedelta(days=test_days)))
        t0 += pd.Timedelta(days=test_days)
    return folds


@dataclass
class WFResult:
    strategy: str
    fee: str
    exec_mode: str
    oos_trades: pd.DataFrame
    fold_rows: list = field(default_factory=list)
    summary: dict = field(default_factory=dict)


def summarize(trades: pd.DataFrame, fold_rows: list[dict], test_days: float, gated_rows: list[dict]) -> dict:
    m = compute_metrics(trades.assign(equity=100 + trades["pnl"].cumsum()) if len(trades) else trades, 100.0, test_days)
    rets = np.array([r["ret_pct"] for r in fold_rows]) if fold_rows else np.array([0.0])
    g_rets = np.array([r["ret_pct"] for r in gated_rows]) if gated_rows else np.array([0.0])
    return {
        "oos_days": round(test_days, 1),
        "trades": m["trades"], "trades_per_day": m["trades_per_day"],
        "win_rate": m["win_rate"], "be_win_rate": m["be_win_rate"],
        "exp_r": m["exp_r"], "gross_exp_r": m["gross_exp_r"], "total_r": m["total_r"],
        "fee_share_gross": m["fee_share_gross"], "profit_factor": m["profit_factor"],
        "avg_sl_pct": m.get("avg_sl_pct"), "avg_hold_min": m["avg_hold_min"],
        "months": len(rets), "avg_month_ret_pct": round(float(rets.mean()), 2),
        "pos_months": int((rets > 0).sum()),
        "worst_month_dd_pct": round(float(min(r["max_dd_pct"] for r in fold_rows)), 2) if fold_rows else 0.0,
        "sum_month_pnl_usd": round(float(sum(r["pnl"] for r in fold_rows)), 2),
        "gated_avg_month_ret_pct": round(float(g_rets.mean()), 2),
        "gated_months_traded": int(sum(1 for r in gated_rows if r["traded"])),
    }


def walk_forward(df: pd.DataFrame, signal_sets: list[tuple[dict, pd.DataFrame]], folds: list[Fold],
                 fee: FeeScheme, exec_cfg: ExecConfig, risk: RiskConfig, strategy: str,
                 exec_mode: str = "taker", objective: str = "total_r", min_train_trades: int = 30) -> WFResult:
    """``signal_sets``: list of (params, signals DataFrame aligned with df)."""
    all_trades, fold_rows, gated_rows = [], [], []
    test_days = 0.0
    for f in folds:
        best, best_score, best_m = None, -np.inf, None
        for params, sig in signal_sets:
            r = run_backtest(df, sig, fee, exec_cfg, risk, f.train_start, f.train_end)
            m = r.metrics
            score = m.get(objective, 0.0) if m["trades"] >= min_train_trades else -1e9
            score = -1e9 if score is None or (isinstance(score, float) and np.isnan(score)) else score
            if score > best_score:
                best, best_score, best_m = (params, sig), score, m
        params, sig = best
        rt = run_backtest(df, sig, fee, exec_cfg, risk, f.test_start, f.test_end)
        test_days += (f.test_end - f.test_start).total_seconds() / 86400
        row = {"test_start": str(f.test_start.date()), "params": params,
               "train_total_r": best_m["total_r"], "train_exp_r": best_m["exp_r"], "train_trades": best_m["trades"],
               **{k: rt.metrics[k] for k in ["trades", "trades_per_day", "win_rate", "exp_r", "total_r", "pnl", "ret_pct", "max_dd_pct"]}}
        fold_rows.append(row)
        traded = best_m["total_r"] > 0
        gated_rows.append({"traded": traded, "ret_pct": row["ret_pct"] if traded else 0.0})
        if len(rt.trades):
            all_trades.append(rt.trades.assign(fold=row["test_start"]))
    trades = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()
    res = WFResult(strategy, fee.name, exec_mode, trades, fold_rows)
    res.summary = summarize(trades, fold_rows, test_days, gated_rows)
    return res
