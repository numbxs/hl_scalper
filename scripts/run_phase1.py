"""Phase-1 experiments (docs/research-backlog.md H1-H6). All variants are declared here *before* running;
parameters are textbook defaults, nothing is tuned on the OOS period.

usage: OMP_NUM_THREADS=1 python scripts/run_phase1.py [family ...]     (families: a b c d e f; default all)
"""
from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor

os.environ.setdefault("OMP_NUM_THREADS", "1")
import pandas as pd  # noqa: E402

from hl_scalper.data import store  # noqa: E402
from hl_scalper.data.derivs import load as load_derivs  # noqa: E402
from hl_scalper.research.experiment import ExperimentSpec, Variant, run_experiment  # noqa: E402
from hl_scalper.signals import phase1 as P  # noqa: E402
from hl_scalper.signals.book import BookParams, book_signals  # noqa: E402

B15 = BookParams()                          # 15m entries / 1h trend
B60 = BookParams(htf_min=240, tf_min=60)    # 1h entries / 4h trend
B240 = BookParams(htf_min=1440, tf_min=240)  # 4h entries / daily trend
X15 = dict(max_hold_bars=1440, maker_ttl_bars=15)
X60 = dict(max_hold_bars=4320, maker_ttl_bars=60)
X240 = dict(max_hold_bars=14400, maker_ttl_bars=240)
MAKER = ("perpx_maker", "hl_maker")


def funding():
    return load_derivs("binance_funding")["funding"]


def specs() -> dict[str, ExperimentSpec]:
    return {
        "a": ExperimentSpec(
            "H1_book_higher_tf", "a: higher timeframes",
            "Same book rules on 1h/4h and 4h/1d: wider structural stops shrink fee cost in R (fee_R ≈ 2·fee/SL).",
            [Variant("book_15m_1h_ref", lambda d: book_signals(d, B15), X15, note="phase-4 reference"),
             Variant("book_1h_4h", lambda d: book_signals(d, B60), X60),
             Variant("book_4h_1d", lambda d: book_signals(d, B240), X240)]),
        "b": ExperimentSpec(
            "H2_maker_pullback", "b: maker entries",
            "A resting limit at the entry-TF EMA20 in the HTF trend direction buys the pullback as maker (lower fee, better price); "
            "fills only on trade-through, missed fills are counted.",
            [Variant("maker_pb_15m_1h", lambda d: P.maker_pullback(d, B15), X15, MAKER),
             Variant("maker_pb_1h_4h", lambda d: P.maker_pullback(d, B60), X60, MAKER)]),
        "c": ExperimentSpec(
            "H3_atr_stops_adx_regime", "c: volatility stops / regime",
            "2×ATR(14) stops adapt to volatility; ADX(14) ≥ 20 on the trend timeframe keeps only trending regimes (Wilder/Murphy).",
            [Variant("atr2_15m_1h", lambda d: P.book_atr_adx(d, B15, 2.0, None), X15),
             Variant("adx20_15m_1h", lambda d: P.book_atr_adx(d, B15, None, 20.0), X15),
             Variant("atr2_adx20_15m_1h", lambda d: P.book_atr_adx(d, B15, 2.0, 20.0), X15),
             Variant("atr2_1h_4h", lambda d: P.book_atr_adx(d, B60, 2.0, None), X60),
             Variant("adx20_1h_4h", lambda d: P.book_atr_adx(d, B60, None, 20.0), X60),
             Variant("atr2_adx20_1h_4h", lambda d: P.book_atr_adx(d, B60, 2.0, 20.0), X60)]),
        "d": ExperimentSpec(
            "H4_funding_basis_oi", "d: positioning (funding/basis/OI)",
            "Crowded positioning mean-reverts (extreme funding / premium); new OI confirms trend moves. Binance archive used as proxy: "
            "Hyperliquid fundingHistory was rate-limited (HTTP 429) from this box.",
            [Variant("funding_mr_z2", lambda d: P.funding_mr(d, funding(), 2.0), X60),
             Variant("basis_mr_z2.5", lambda d: P.basis_mr(d, load_derivs("binance_premium_1h")["premium"], 2.5), dict(max_hold_bars=1440, maker_ttl_bars=60)),
             Variant("book_1h_4h_funding_filter", lambda d: P.book_funding_filter(d, funding(), B60), X60),
             Variant("oi_trend_4h", lambda d: P.oi_trend(d, load_derivs("binance_metrics")), X240)]),
        "e": ExperimentSpec(
            "H5_sessions_weekdays", "e: time-of-day / weekday",
            "Trend signals are more reliable when EU/US liquidity is present (07–17 UTC) and on weekdays.",
            [Variant("book_15m_1h_weekdays", lambda d: P.session_filter(book_signals(d, B15), None, True), X15),
             Variant("book_15m_1h_eu_us", lambda d: P.session_filter(book_signals(d, B15), (7, 17)), X15),
             Variant("book_1h_4h_weekdays", lambda d: P.session_filter(book_signals(d, B60), None, True), X60),
             Variant("book_1h_4h_eu_us", lambda d: P.session_filter(book_signals(d, B60), (7, 17)), X60)]),
        "f": ExperimentSpec(
            "H6_confluence", "f: confluence",
            "Book 1h/4h signal plus ≥k of 3 independent confirmations (daily trend, funding not crowded, ADX ≥ 20).",
            [Variant("confluence_2of3_1h_4h", lambda d: P.confluence(d, funding(), B60, 2), X60),
             Variant("confluence_3of3_1h_4h", lambda d: P.confluence(d, funding(), B60, 3), X60)]),
    }


HOLDOUT = "data/binance_um_BTCUSDT_1m_holdout_2022_2024.parquet"


def holdout_spec() -> ExperimentSpec:
    """H7: pre-registered replication on data never used before (Binance 1m 2022-01 .. 2024-12) of every
    price-only phase-1 variant with HL net expectancy >= +0.10R and cost-stress >= 0 in the 2025-26 OOS.
    Parameters unchanged. (Funding-based variants need funding history for 2022-24 and are left for later.)"""
    return ExperimentSpec(
        "H7_holdout_2022_2024", "replication",
        "Phase-1 near-gate candidates keep a positive net expectancy on an untouched 3-year period (2022 bear, 2023 recovery, 2024 bull).",
        [Variant("book_1h_4h", lambda d: book_signals(d, B60), X60),
         Variant("atr2_1h_4h", lambda d: P.book_atr_adx(d, B60, 2.0, None), X60),
         Variant("adx20_1h_4h", lambda d: P.book_atr_adx(d, B60, None, 20.0), X60),
         Variant("atr2_adx20_1h_4h", lambda d: P.book_atr_adx(d, B60, 2.0, 20.0), X60),
         Variant("book_1h_4h_weekdays", lambda d: P.session_filter(book_signals(d, B60), None, True), X60),
         Variant("book_1h_4h_eu_us", lambda d: P.session_filter(book_signals(d, B60), (7, 17)), X60)])


def run_one(key: str):
    if key == "h":
        df = pd.read_parquet(HOLDOUT)
        res = run_experiment(holdout_spec(), df)
        cols = ["variant", "fee_model", "trades", "trades_per_day", "exp_r", "t_stat", "pos_fold_frac", "regimes_pos", "max_dd_pct", "stress_exp_r", "passed"]
        return key, res[cols].round(3).to_string(index=False)
    df = store.load(store.store_path("binance_um", "BTCUSDT"))
    sp = specs()[key]
    res = run_experiment(sp, df)
    cols = ["variant", "fee_model", "trades", "trades_per_day", "exp_r", "t_stat", "pos_fold_frac", "regimes_pos", "max_dd_pct", "stress_exp_r", "passed"]
    return key, res[cols].round(3).to_string(index=False)


if __name__ == "__main__":
    keys = sys.argv[1:] or list(specs())  # "h" = holdout replication (run explicitly)
    with ProcessPoolExecutor(max_workers=min(6, len(keys))) as ex:
        for k, txt in ex.map(run_one, keys):
            print(f"== {k}\n{txt}", flush=True)
