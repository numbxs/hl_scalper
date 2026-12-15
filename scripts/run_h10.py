"""H10 (docs/research-backlog.md): wider stops (1-3 %), lower leverage (5x), slow 4h/1d trend following.

Pre-registration (backlog section "H10 — pre-registration 2026-12-11", committed before any run):
  * research-only RiskConfig: SL 1-3 % (widen below 1 %, skip above 3 %), leverage 5x, 0.5 % risk, 3R TP,
    DD halt off for measurement. The paper/live rules (RiskConfig defaults) are NOT changed.
  * 4 variants, fixed: h10_book_4h_1d, h10_book_4h_1d_atr2, h10_book_4h_1d_weekdays, h10_book_1h_1d.
  * development = H9 sample (Binance USD-M BTCUSDT 1m 2022-01-01 -> 2026-12-05, pooled), 120 d / 30 d walk-forward.
  * fee models perpx_taker, perpx_maker, hl_taker, hl_maker; cost stress x1.5 (runner default).
  * replication (gate item 8): untouched 2019-12-31 -> 2021-12-31, run once, only for variants with a development
    row having net exp > 0 and t >= 1.0; replication = same sign and t >= 1.

usage: OMP_NUM_THREADS=1 python scripts/run_h10.py
"""
from __future__ import annotations

import os
import time

os.environ.setdefault("OMP_NUM_THREADS", "1")
import pandas as pd  # noqa: E402

from hl_scalper.backtest import RiskConfig  # noqa: E402
from hl_scalper.data import store  # noqa: E402
from hl_scalper.research.experiment import ExperimentSpec, Variant, multiple_testing_context, run_experiment  # noqa: E402
from hl_scalper.signals import phase1 as P  # noqa: E402
from hl_scalper.signals.book import BookParams, book_signals  # noqa: E402

SL_LO, SL_HI = 0.01, 0.03
H10_RISK = RiskConfig(max_dd_halt=None, leverage=5, sl_min=SL_LO, sl_max=SL_HI)
B4D = BookParams(htf_min=1440, tf_min=240, sl_min=SL_LO, sl_max=SL_HI)
B1D = BookParams(htf_min=1440, tf_min=60, sl_min=SL_LO, sl_max=SL_HI)
X4D = dict(max_hold_bars=14400, maker_ttl_bars=240)
X1D = dict(max_hold_bars=14400, maker_ttl_bars=60)
HOLDOUT = "data/binance_um_BTCUSDT_1m_holdout_2022_2024.parquet"
UNTOUCHED = "data/binance_um_BTCUSDT_1m_untouched_2019_2021.parquet"
COLS = ["variant", "fee_model", "trades", "trades_per_day", "win_rate", "gross_exp_r", "exp_r", "t_stat", "pos_fold_frac",
        "folds", "regimes_pos", "regime_exp", "max_dd_pct", "stress_exp_r", "missed_fill_pct", "avg_sl_pct", "fee_r",
        "passed", "n_failed"]


def variants() -> list[Variant]:
    return [
        Variant("h10_book_4h_1d", lambda d: book_signals(d, B4D), X4D, note="structure stop 1–3 %"),
        Variant("h10_book_4h_1d_atr2", lambda d: P.book_atr_adx(d, B4D, 2.0, None, SL_LO, SL_HI), X4D,
                note="2×ATR14(4h) stop clamped 1–3 %"),
        Variant("h10_book_4h_1d_weekdays", lambda d: P.session_filter(book_signals(d, B4D), None, True), X4D,
                note="Mon–Fri only, structure stop 1–3 %"),
        Variant("h10_book_1h_1d", lambda d: book_signals(d, B1D), X1D, note="1d trend, 1h entries, structure stop 1–3 %"),
    ]


def spec(name: str = "H10_wide_stops_4h_1d", only: list[str] | None = None, notes: str = "") -> ExperimentSpec:
    vs = [v for v in variants() if only is None or v.name in only]
    return ExperimentSpec(
        name, "g: wider stops / lower leverage",
        "Slow trend following (1d trend, 4h or 1h entries) with 1–3 % stops at 5× and 0.5 % risk makes fees a small "
        "fraction of R, leaving a positive net expectancy (research-only SL cap change).",
        vs, notes=notes)


def qualifies(exp_r: float | None, t: float | None) -> bool:
    """Pre-registered entry rule for the untouched replication run: development net exp > 0 and t >= 1."""
    return exp_r is not None and t is not None and exp_r > 0 and t >= 1.0


def replicates(exp_r: float | None, t: float | None) -> bool:
    """Gate item 8: same (positive) sign and t >= 1 on the untouched period."""
    return qualifies(exp_r, t)


def show(res: pd.DataFrame) -> None:
    with pd.option_context("display.width", 260, "display.max_columns", 30):
        print(res[COLS].round(3).to_string(index=False), flush=True)
    for r in res.itertuples():
        print(r.variant, r.fee_model, "failed:", [k for k, ok in r.checks.items() if not ok], flush=True)


if __name__ == "__main__":
    t0 = time.time()
    print("multiple testing before H10:", multiple_testing_context("reports/experiments/index.csv"), flush=True)
    dev = pd.concat([store.load(HOLDOUT), store.load(store.store_path("binance_um", "BTCUSDT"))])
    dev = dev[~dev.index.duplicated(keep="last")].sort_index()
    print(f"dev bars={len(dev)} {dev.index[0]} -> {dev.index[-1]}", flush=True)
    res = run_experiment(spec(notes="Development = H9 sample 2022-01 → 2026-12 (pooled). Research-only risk: SL 1–3 %, 5×, "
                                     "0.5 % risk; paper/live rules unchanged."), dev, risk=H10_RISK)
    show(res)
    print(f"dev done in {time.time() - t0:.0f}s", flush=True)
    q = sorted({r.variant for r in res.itertuples() if qualifies(r.exp_r, r.t_stat)})
    print("qualify for untouched replication:", q or "none", flush=True)
    if q:
        unt = store.load(UNTOUCHED)
        rep = run_experiment(spec("H10_untouched_2020_2021", q, "Gate item 8 replication on untouched 2019-12-31 → 2021-12-31, "
                                  "run once for the pre-registered qualifying variants."), unt, risk=H10_RISK)
        show(rep)
        for r in rep.itertuples():
            print(r.variant, r.fee_model, "replicates(item 8):", replicates(r.exp_r, r.t_stat), flush=True)
    print("multiple testing after H10:", multiple_testing_context("reports/experiments/index.csv"), flush=True)
    print(f"total {time.time() - t0:.0f}s", flush=True)
