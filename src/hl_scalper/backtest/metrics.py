"""Trade-list metrics."""
from __future__ import annotations

import numpy as np
import pandas as pd


def compute_metrics(trades: pd.DataFrame, start_equity: float, n_days: float) -> dict:
    if trades is None or trades.empty:
        return {"trades": 0, "days": round(n_days, 1), "trades_per_day": 0.0, "win_rate": np.nan,
                "exp_r": np.nan, "gross_exp_r": np.nan, "total_r": 0.0, "pnl": 0.0, "ret_pct": 0.0,
                "max_dd_pct": 0.0, "fees": 0.0, "fee_share_gross": np.nan, "profit_factor": np.nan,
                "tp_pct": np.nan, "sl_pct_hits": np.nan, "timeout_pct": np.nan, "avg_hold_min": np.nan,
                "be_win_rate": np.nan, "end_equity": start_equity}
    eq = np.concatenate([[start_equity], trades["equity"].to_numpy()])
    peak = np.maximum.accumulate(eq)
    dd = ((eq - peak) / peak).min()
    wins = trades["pnl"] > 0
    gross_wins = trades.loc[trades["gross"] > 0, "gross"].sum()
    pos = trades.loc[wins, "pnl"].sum(); neg = -trades.loc[~wins, "pnl"].sum()
    # fee-adjusted break-even win rate for the average trade (in R): p* = (1 + fR) / (rr + 1)
    fee_r = (trades["gross_r"] - trades["r"]).mean()
    rr = 3.0
    return {
        "trades": int(len(trades)),
        "days": round(n_days, 1),
        "trades_per_day": round(len(trades) / n_days, 2),
        "win_rate": round(float(wins.mean()), 4),
        "exp_r": round(float(trades["r"].mean()), 4),
        "gross_exp_r": round(float(trades["gross_r"].mean()), 4),
        "total_r": round(float(trades["r"].sum()), 2),
        "pnl": round(float(trades["pnl"].sum()), 2),
        "ret_pct": round(float((eq[-1] / start_equity - 1) * 100), 2),
        "max_dd_pct": round(float(dd * 100), 2),
        "fees": round(float(trades["fee"].sum()), 2),
        "fee_share_gross": round(float(trades["fee"].sum() / gross_wins), 3) if gross_wins > 0 else np.inf,
        "profit_factor": round(float(pos / neg), 3) if neg > 0 else np.inf,
        "tp_pct": round(float((trades["reason"] == "tp").mean()), 4),
        "sl_pct_hits": round(float((trades["reason"] == "sl").mean()), 4),
        "timeout_pct": round(float((trades["reason"] == "timeout").mean()), 4),
        "avg_hold_min": round(float(trades["hold_min"].mean()), 1),
        "avg_sl_pct": round(float(trades["sl_pct"].mean() * 100), 3),
        "fee_r": round(float(fee_r), 4),
        "be_win_rate": round(float((1 + fee_r) / (rr + 1)), 4),
        "end_equity": round(float(eq[-1]), 2),
    }
