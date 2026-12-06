"""Build a markdown results table from a walk-forward run directory.

Usage: python scripts/make_report.py reports/runs/wf_v2 > reports/walkforward_results.md
"""
import json
import sys
from pathlib import Path

import pandas as pd

run = Path(sys.argv[1])
s = pd.read_csv(run / "summary.csv")
cols = ["strategy", "fee", "exec", "trades", "trades_per_day", "win_rate", "be_win_rate", "exp_r",
        "gross_exp_r", "fee_share_gross", "avg_sl_pct", "avg_hold_min", "avg_month_ret_pct", "pos_months",
        "months", "worst_month_dd_pct", "gated_avg_month_ret_pct", "gated_months_traded"]
print(f"# Walk-forward results ({run.name})\n")
print("Out-of-sample only. Train 120 days -> test next 30 days, rolled monthly; each test month starts at $100.")
print("exp_r = net expectancy per trade in R (after fees+slippage); gross_exp_r = before fees (slippage included);")
print("be_win_rate = fee-adjusted break-even win rate; fee_share_gross = fees / gross winning PnL;")
print("gated_* = only trade a month if the selected params were profitable in-sample.\n")
for fee in ["perpx", "perpx_ref", "hl", "zero"]:
    sub = s[s.fee == fee][cols].sort_values("exp_r", ascending=False)
    if sub.empty:
        continue
    print(f"\n## Fee scheme: {fee}\n")
    print(sub.to_markdown(index=False, floatfmt=".4g"))
best = s[s.fee != "zero"].sort_values("exp_r", ascending=False).head(5)
print("\n## Top 5 by OOS expectancy (real fee schemes)\n")
print(best[cols].to_markdown(index=False, floatfmt=".4g"))
