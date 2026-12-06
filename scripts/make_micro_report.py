"""Render walk-forward summary.csv files (flow dataset) into markdown tables.

usage: python scripts/make_micro_report.py reports/runs/micro_rr3 [reports/runs/micro_rr2 ...]
"""
import sys
from pathlib import Path

import pandas as pd

COLS = {"strategy": "strategy", "fee": "fee", "exec": "entry", "rr": "RR", "trades_per_day": "trades/day",
        "avg_sl_pct": "avg SL %", "tp_pct": "avg TP %", "win_rate": "win", "be_win_rate": "BE win",
        "gross_exp_r": "gross R/trade", "exp_r": "net R/trade", "fee_share_gross": "fee/gross",
        "avg_month_ret_pct": "avg week ret %", "pos_months": "pos weeks", "months": "weeks",
        "gated_avg_month_ret_pct": "gated avg week %"}

for run in sys.argv[1:]:
    s = pd.read_csv(Path(run) / "summary.csv")
    s["tp_pct"] = (s["avg_sl_pct"] * s["rr"]).round(3)
    s = s.sort_values(["fee", "exp_r"], ascending=[True, False])
    print(f"\n### `{Path(run).name}`\n")
    print(s[list(COLS)].rename(columns=COLS).to_markdown(index=False, floatfmt="g"))
