"""H14 (docs/research-backlog.md): untouched-period replication of H9 (book 1h/4h weekdays-only).

Pre-registration (written before the data was fetched or run, 2026-12-10):
  * variant: exactly H9 / H5a 'book_1h_4h_weekdays' = book_signals(BookParams(htf_min=240, tf_min=60)) with
    session_filter(weekdays only); exec overrides max_hold_bars=4320, maker_ttl_bars=60. No other variant, no tuning.
  * data: Binance USD-M BTCUSDT 1m, 2019-09-01 .. 2021-12-31 (never used by any earlier experiment), fetched once
    from data.binance.vision; standard walk-forward (120 d train -> 30 d test, rolled monthly) as in every run.
  * fee models: perpx_taker, perpx_maker, hl_taker, hl_maker; full experiment.GATE evaluated unchanged.
  * replication criterion (gate item 8): hl_taker (and hl_maker reported) OOS expectancy with the same sign as H9
    (positive) and t >= 1. Run exactly once; the result stands whatever it is.

usage: OMP_NUM_THREADS=1 python scripts/run_h14.py
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import pandas as pd  # noqa: E402

from hl_scalper.data import store  # noqa: E402
from hl_scalper.data.binance import fetch_archive  # noqa: E402
from hl_scalper.research.experiment import ExperimentSpec, Variant, run_experiment  # noqa: E402
from hl_scalper.signals import phase1 as P  # noqa: E402
from hl_scalper.signals.book import BookParams, book_signals  # noqa: E402

B60 = BookParams(htf_min=240, tf_min=60)
X60 = dict(max_hold_bars=4320, maker_ttl_bars=60)
UNTOUCHED = Path("data/binance_um_BTCUSDT_1m_untouched_2019_2021.parquet")
START, END = "2019-09-01", "2021-12-31"


def replicates(exp_r: float, t: float | None) -> bool:
    """Gate item 8: same (positive) sign as H9 and t >= 1."""
    return exp_r > 0 and t is not None and t >= 1.0


def spec() -> ExperimentSpec:
    return ExperimentSpec(
        "H14_untouched_2019_2021", "e: time-of-day / weekday (untouched replication)",
        "H9 (book 1h/4h, Mon-Fri only, params unchanged) keeps positive net expectancy with t >= 1 under HL fees "
        "on never-used data 2019-09 -> 2021-12.",
        [Variant("book_1h_4h_weekdays", lambda d: P.session_filter(book_signals(d, B60), None, True), X60,
                 note="H9/H5a unchanged")],
        notes="Untouched period (gate item 8). Single pre-registered run.")


def load_untouched() -> pd.DataFrame:
    if UNTOUCHED.exists():
        return store.load(UNTOUCHED)
    df = fetch_archive("BTCUSDT", START, END, market="um")
    store.save(df, UNTOUCHED)
    return store.load(UNTOUCHED)


if __name__ == "__main__":
    df = load_untouched()
    print(f"bars={len(df)} {df.index[0]} -> {df.index[-1]} gaps={store.gap_report(df)}", flush=True)
    res = run_experiment(spec(), df)
    cols = ["variant", "fee_model", "trades", "trades_per_day", "win_rate", "exp_r", "t_stat", "pos_fold_frac",
            "folds", "regimes_pos", "regime_exp", "max_dd_pct", "stress_exp_r", "missed_fill_pct", "fee_r", "passed", "n_failed"]
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(res[cols].round(3).to_string(index=False))
    for r in res.itertuples():
        print(r.fee_model, "failed:", [k for k, ok in r.checks.items() if not ok],
              "replicates(item 8):", replicates(r.exp_r, r.t_stat))
