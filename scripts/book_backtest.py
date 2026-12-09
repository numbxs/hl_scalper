"""Backtest + walk-forward of the book system (signals/book.py) on Binance 1m candles.

1. Fixed a-priori parameters (no fitting): monthly OOS (fresh $100 each month) + one continuous
   compounding account over the same period (equity curve, max drawdown, SQN).
2. Walk-forward selection among a handful of pre-declared variants (120d train -> 30d test).
Fee schemes: perpx, perpx_ref, hl (+ zero as a diagnostic). Output: reports/book_system_results.md,
reports/runs/book/*.csv, data/journal_backtest.sqlite.

usage: OMP_NUM_THREADS=1 python scripts/book_backtest.py
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from hl_scalper.backtest import FEE_SCHEMES, ExecConfig, RiskConfig, run_backtest  # noqa: E402
from hl_scalper.data import store  # noqa: E402
from hl_scalper.journal import Journal, r_stats  # noqa: E402
from hl_scalper.research.walkforward import make_folds, walk_forward  # noqa: E402
from hl_scalper.signals.book import SETUP_NAMES, BookParams, book_signals  # noqa: E402

OUT = Path("reports/runs/book"); OUT.mkdir(parents=True, exist_ok=True)
EXEC = ExecConfig(max_hold_bars=1440)          # 24h time stop (documented in trading-system.md)
RISK = RiskConfig(max_dd_halt=None)            # research: never halt, so every month is measured
FEES = ["perpx", "perpx_ref", "hl", "zero"]
VARIANTS = {
    "default_15m_1h": BookParams(),
    "pullback_only": BookParams(setups="pullback"),
    "breakout_only": BookParams(setups="breakout"),
    "entry_5m_1h": BookParams(tf_min=5),
    "entry_15m_4h": BookParams(htf_min=240),
}


def maxdd(eq: pd.Series) -> float:
    return float((eq / eq.cummax() - 1).min() * 100) if len(eq) else 0.0


def main():
    df = store.load(store.store_path("binance_um", "BTCUSDT"))
    folds = make_folds(df.index, 120, 30)
    start, end = folds[0].test_start, folds[-1].test_end
    days = (end - start).total_seconds() / 86400
    sigs = {k: book_signals(df, p) for k, p in VARIANTS.items()}
    rows, setup_rows, cont = [], [], {}
    for fee in FEES:
        fs = FEE_SCHEMES[fee]
        for name, sig in sigs.items():
            # fixed params: monthly OOS with fresh $100 = walk_forward with a single candidate
            wf = walk_forward(df, [(VARIANTS[name].to_dict(), sig)], folds, fs, EXEC, RISK, strategy=name, min_train_trades=0)
            # continuous compounding account
            bt = run_backtest(df, sig, fs, EXEC, RISK, start, end)
            t = bt.trades
            st = r_stats(t["r"]) if len(t) else r_stats([])
            eq = pd.concat([pd.Series([100.0]), t["equity"]]) if len(t) else pd.Series([100.0])
            rows.append({"variant": name, "fee": fee, "trades": len(t), "trades_per_day": round(len(t) / days, 2),
                         "win_rate": round(st["win_rate"] or 0, 3), "expectancy_r": round(st["expectancy_r"] or 0, 3),
                         "gross_exp_r": round(float(t["gross_r"].mean()), 3) if len(t) else 0,
                         "sqn": round(st["sqn"], 2) if st["n"] > 1 else None, "sqn100": round(st["sqn100"], 2) if st["n"] > 1 else None,
                         "avg_sl_pct": round(float(t["sl_pct"].mean() * 100), 3) if len(t) else None,
                         "avg_hold_min": round(float(t["hold_min"].mean()), 0) if len(t) else None,
                         "tp_pct": round((t["reason"] == "tp").mean() * 100, 1) if len(t) else 0,
                         "timeout_pct": round((t["reason"] == "timeout").mean() * 100, 1) if len(t) else 0,
                         "cont_end_equity": round(bt.equity_end, 2), "cont_max_dd_pct": round(maxdd(eq), 1),
                         "months": wf.summary["months"], "pos_months": wf.summary["pos_months"],
                         "avg_month_ret_pct": wf.summary["avg_month_ret_pct"],
                         "worst_month_dd_pct": wf.summary["worst_month_dd_pct"]})
            cont[(name, fee)] = bt
            if name == "default_15m_1h" and len(t):
                setup_at = sig["setup"].reindex(t["signal_time"]).to_numpy()
                t = t.assign(setup=[SETUP_NAMES[int(x)] for x in setup_at])
                for s, g in t.groupby("setup"):
                    ss = r_stats(g["r"])
                    setup_rows.append({"fee": fee, "setup": s, "trades": len(g), "expectancy_r": round(ss["expectancy_r"], 3),
                                       "win_rate": round(ss["win_rate"], 3), "sqn": round(ss["sqn"], 2) if ss["n"] > 1 else None})
                if fee in ("perpx", "hl"):
                    pd.DataFrame(wf.fold_rows).to_csv(OUT / f"months_default_{fee}.csv", index=False)
                if fee == "perpx":
                    j = Journal("data/journal_backtest.sqlite")
                    j.db.execute("DELETE FROM trades WHERE mode='backtest'")
                    j.write_backtest(t, system="book_v1_default_15m_1h_perpx")
            print(name, fee, rows[-1]["trades"], rows[-1]["expectancy_r"], flush=True)

    # walk-forward selection among variants (objective: total R on the 120d train window)
    wf_rows = []
    for fee in FEES:
        wf = walk_forward(df, [(dict(variant=k), s) for k, s in sigs.items()], folds, FEE_SCHEMES[fee], EXEC, RISK,
                          strategy="book_wf_select", min_train_trades=20)
        st = r_stats(wf.oos_trades["r"]) if len(wf.oos_trades) else r_stats([])
        wf_rows.append({"fee": fee, **{k: wf.summary[k] for k in ["trades", "trades_per_day", "win_rate", "exp_r", "months",
                                                                  "pos_months", "avg_month_ret_pct", "worst_month_dd_pct",
                                                                  "gated_avg_month_ret_pct"]},
                        "sqn": round(st["sqn"], 2) if st["n"] > 1 else None,
                        "chosen": ",".join(r["params"]["variant"] for r in wf.fold_rows)})
    res = pd.DataFrame(rows); res.to_csv(OUT / "fixed.csv", index=False)
    sr = pd.DataFrame(setup_rows); sr.to_csv(OUT / "setups.csv", index=False)
    wr = pd.DataFrame(wf_rows); wr.to_csv(OUT / "wf_select.csv", index=False)
    meta = {"oos_start": str(start), "oos_end": str(end), "days": round(days, 1), "exec": str(EXEC), "risk": str(RISK)}
    (OUT / "meta.json").write_text(json.dumps(meta, indent=1))
    print(res.to_string()); print(sr.to_string()); print(wr.to_string()); print(meta)


if __name__ == "__main__":
    sys.exit(main())
