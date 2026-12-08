import numpy as np
import pandas as pd
import pytest

from hl_scalper.research.experiment import GATE, ExperimentSpec, Variant, run_experiment, t_stat
from hl_scalper.signals import phase1 as P
from hl_scalper.signals.book import BookParams, book_signals
from test_book_system import synth

B60 = BookParams(htf_min=240, tf_min=60)


@pytest.fixture(scope="module")
def df():
    return synth(n=60_000, seed=3)


@pytest.fixture(scope="module")
def funding(df):
    idx = pd.date_range(df.index[0], df.index[-1], freq="8h")
    rng = np.random.default_rng(0)
    return pd.Series(rng.normal(1e-4, 1e-4, len(idx)), index=idx)


def _causal(fn, df, cuts=(30_000, 47_123)):
    full = fn(df)
    for c in cuts:
        part = fn(df.iloc[:c])
        pd.testing.assert_series_equal(full["signal"].iloc[:c], part["signal"], check_dtype=False, check_names=False)
        a, b = full["sl_pct"].iloc[:c], part["sl_pct"]
        m = full["signal"].iloc[:c] != 0
        np.testing.assert_allclose(a[m], b[m])


def test_phase1_signals_are_causal(df, funding):
    _causal(lambda d: P.maker_pullback(d, BookParams()), df)
    _causal(lambda d: P.book_atr_adx(d, B60, 2.0, 20.0), df)
    _causal(lambda d: P.funding_mr(d, funding, 1.5), df)
    _causal(lambda d: P.confluence(d, funding, B60, 2), df)
    _causal(lambda d: P.session_filter(book_signals(d), (7, 17), True), df)


def test_maker_pullback_limits_and_stops(df):
    s = P.maker_pullback(df, BookParams())
    f = s[s.signal != 0]
    assert len(f) > 0
    longs, shorts = f[f.signal == 1], f[f.signal == -1]
    assert (longs.limit_px < df.close.reindex(longs.index)).all()   # resting below the market (maker)
    assert (shorts.limit_px > df.close.reindex(shorts.index)).all()
    assert f.sl_pct.between(0.0025, 0.01 + 1e-12).all()


def test_filters_only_remove_signals(df, funding):
    base = book_signals(df, B60)
    for filt in (P.book_atr_adx(df, B60, None, 20.0), P.confluence(df, funding, B60, 3),
                 P.session_filter(base, None, True)):
        fired = filt.signal != 0
        assert (base.signal[fired] == filt.signal[fired]).all()
        assert fired.sum() <= (base.signal != 0).sum()


def test_gate_logic():
    m = {"trades": 200, "exp_r": 0.15, "t_stat": 2.3, "regimes_pos": 2, "pos_fold_frac": 0.6, "max_dd_pct": -12.0, "stress_exp_r": 0.02}
    assert GATE.evaluate(m)["passed"]
    for k, bad in [("trades", 149), ("exp_r", 0.09), ("t_stat", 1.9), ("regimes_pos", 1), ("pos_fold_frac", 0.5),
                   ("max_dd_pct", -21.0), ("stress_exp_r", -0.01)]:
        assert not GATE.evaluate({**m, k: bad})["passed"], k
    assert t_stat([1, -1, 1, -1]) == pytest.approx(0.0)


def test_experiment_runner_writes_report_and_index(tmp_path, df):
    spec = ExperimentSpec("unit", "test", "synthetic", [Variant("book15", lambda d: book_signals(d), dict(max_hold_bars=600))],
                          fee_models=("hl_taker", "perpx_maker"), train_days=10, test_days=7)
    res = run_experiment(spec, df, out_dir=tmp_path, date="2026-01-01")
    assert set(res.fee_model) == {"hl_taker", "perpx_maker"}
    assert (tmp_path / "2026-01-01_unit.md").exists()
    idx = pd.read_csv(tmp_path / "index.csv")
    assert len(idx) == 2 and {"exp_r", "t_stat", "passed", "failed"} <= set(idx.columns)
    run_experiment(spec, df, out_dir=tmp_path, date="2026-01-01")      # re-run replaces the same day's rows
    assert len(pd.read_csv(tmp_path / "index.csv")) == 2
