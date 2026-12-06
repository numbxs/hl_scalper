"""Causality: a signal at bar t must not change when future bars are altered."""
import numpy as np
import pandas as pd
import pytest

from hl_scalper.research.meta import _triple_barrier
from hl_scalper.signals.indicators import Features
from hl_scalper.signals.strategies import STRATEGIES


def synthetic(n=6000, seed=1):
    rng = np.random.default_rng(seed)
    r = rng.standard_t(3, n) * 0.0008
    c = 40_000 * np.exp(np.cumsum(r))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + np.abs(rng.normal(0, 0.0005, n)))
    l = np.minimum(o, c) * (1 - np.abs(rng.normal(0, 0.0005, n)))
    v = rng.lognormal(2, 1, n)
    idx = pd.date_range("2026-01-01", periods=n, freq="1min", tz="UTC", name="time")
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": v,
                         "taker_buy_volume": v * rng.uniform(0.2, 0.8, n), "trades": 1.0}, index=idx)


@pytest.mark.parametrize("name", [n for n in STRATEGIES if n != "random_baseline"])
def test_no_lookahead(name):
    df = synthetic()
    strat = STRATEGIES[name]
    cut = 4500
    for params in strat.param_sets()[:3]:
        full = strat.fn(Features(df), **params)
        trunc = strat.fn(Features(df.iloc[: cut + 1]), **params)
        a = full.iloc[: cut + 1]
        pd.testing.assert_series_equal(a["signal"], trunc["signal"], check_names=False)
        np.testing.assert_allclose(a["sl_pct"].to_numpy(), trunc["sl_pct"].to_numpy(), equal_nan=True)


def test_signals_have_valid_shape():
    df = synthetic()
    for name, strat in STRATEGIES.items():
        out = strat.fn(Features(df), **strat.param_sets()[0])
        assert set(np.unique(out["signal"])) <= {-1, 0, 1}
        s = out.loc[out["signal"] != 0, "sl_pct"].dropna()
        assert ((s >= 0.0025 - 1e-12) & (s <= 0.01 + 1e-12)).all()


def test_triple_barrier_sl_first():
    o = np.array([100.0, 100, 100, 100]); h = np.array([100.0, 102, 100, 100]); l = np.array([100.0, 99, 100, 100])
    sl = np.full(4, 0.005)
    lab = _triple_barrier(o, h, l, sl, 1, 3.0, 2)
    assert lab[0] == 0  # both barriers in bar 1 -> SL
