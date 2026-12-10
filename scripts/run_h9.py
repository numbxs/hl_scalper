"""H9 (docs/research-backlog.md): one pre-registered pooled test of book 1h/4h weekdays-only on 2022-01 -> 2026-12.

Pre-registration (written before the run, 2026-12-09):
  * variant: exactly H5a `book_1h_4h_weekdays` = book_signals(BookParams(htf_min=240, tf_min=60)) with
    session_filter(weekdays only); exec overrides max_hold_bars=4320, maker_ttl_bars=60. No other variant, no tuning.
  * data: Binance USD-M BTCUSDT 1m, holdout file (2022-01-01 .. 2024-12-31) + main file (2025-01-01 .. 2026-12-05),
    concatenated into one continuous series; standard walk-forward (120 d train -> 30 d test, rolled monthly).
  * fee models: perpx_taker, perpx_maker, hl_taker (HL direct), hl_maker (HL direct, maker entry/TP).
  * judged against experiment.GATE unchanged. Caveat: both sub-periods were already seen (H5/H7), so this run
    cannot satisfy gate item 8 (untouched-period replication); a pass would still need a never-used period.

usage: OMP_NUM_THREADS=1 python scripts/run_h9.py
"""
from __future__ import annotations

import os

os.environ.setdefault("OMP_NUM_THREADS", "1")
import pandas as pd  # noqa: E402

from hl_scalper.data import store  # noqa: E402
from hl_scalper.research.experiment import ExperimentSpec, Variant, run_experiment  # noqa: E402
from hl_scalper.signals import phase1 as P  # noqa: E402
from hl_scalper.signals.book import BookParams, book_signals  # noqa: E402

B60 = BookParams(htf_min=240, tf_min=60)
X60 = dict(max_hold_bars=4320, maker_ttl_bars=60)
HOLDOUT = "data/binance_um_BTCUSDT_1m_holdout_2022_2024.parquet"


def pooled_frame(*frames: pd.DataFrame) -> pd.DataFrame:
    """Concatenate 1m frames into one sorted series; overlapping bars keep the later frame's value."""
    df = pd.concat(frames)
    df = df[~df.index.duplicated(keep="last")].sort_index()
    return df


def spec() -> ExperimentSpec:
    return ExperimentSpec(
        "H9_pooled_weekdays_2022_2026", "e: time-of-day / weekday (pooled confirmation)",
        "Book 1h/4h trend signals taken only Mon-Fri have positive net expectancy over the whole 2022-2026 sample "
        "(one pre-registered run, H5a parameters unchanged).",
        [Variant("book_1h_4h_weekdays", lambda d: P.session_filter(book_signals(d, B60), None, True), X60,
                 note="H5a unchanged")],
        notes="Pooled sample = holdout 2022-24 + main 2025-26 (both seen before in H5/H7); gate item 8 cannot be met by this run.")


if __name__ == "__main__":
    main = store.load(store.store_path("binance_um", "BTCUSDT"))
    hold = store.load(HOLDOUT)
    df = pooled_frame(hold, main)
    print(f"pooled bars={len(df)} {df.index[0]} -> {df.index[-1]}", flush=True)
    res = run_experiment(spec(), df)
    cols = ["variant", "fee_model", "trades", "trades_per_day", "win_rate", "exp_r", "t_stat", "pos_fold_frac",
            "folds", "regimes_pos", "regime_exp", "max_dd_pct", "stress_exp_r", "missed_fill_pct", "fee_r", "passed", "n_failed"]
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(res[cols].round(3).to_string(index=False))
    for r in res.itertuples():
        print(r.fee_model, "failed:", [k for k, ok in r.checks.items() if not ok])
