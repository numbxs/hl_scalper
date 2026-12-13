"""H13: Deflated / Probabilistic Sharpe helpers (known-value checks)."""
import math

import numpy as np
import pandas as pd
import pytest

from hl_scalper.research import experiment as E


def test_sharpe_moments_hand_computed():
    m = E.sharpe_moments([1, 2, 3, 4, 10])
    # mean 4, deviations -3,-2,-1,0,6: m2 = 10, m3 = 36, m4 = 278.8, sample std = sqrt(12.5)
    assert m["T"] == 5
    assert m["sr"] == pytest.approx(4 / math.sqrt(12.5))
    assert m["skew"] == pytest.approx(36 / 10 ** 1.5)
    assert m["kurt"] == pytest.approx(2.788)
    assert E.sharpe_moments([1, 1, 1, 1])["sr"] is None


def test_psr_known_values():
    assert E.probabilistic_sharpe(0.2, 50, 0.0, 3.0, sr_star=0.2) == pytest.approx(0.5)
    # normal returns: z = 0.1 * sqrt(100) / sqrt(1 + 0.5 * 0.01) = 0.997509...; Phi(z) = 0.840741
    assert E.probabilistic_sharpe(0.1, 101) == pytest.approx(0.840741, abs=1e-6)
    # negative skew / fat tails lower the PSR of a positive Sharpe
    assert E.probabilistic_sharpe(0.1, 101, -1.0, 6.0) < E.probabilistic_sharpe(0.1, 101)


def test_expected_max_sharpe_vs_monte_carlo():
    assert E.expected_max_sharpe(1, 1.0) == 0.0
    assert E.expected_max_sharpe(100, 1.0) == pytest.approx(2.5306, abs=1e-4)
    mc = np.random.default_rng(0).standard_normal((20000, 100)).max(axis=1).mean()   # ≈ 2.51
    assert abs(E.expected_max_sharpe(100, 1.0) - mc) < 0.05
    assert E.expected_max_sharpe(100, 0.25) == pytest.approx(0.5 * E.expected_max_sharpe(100, 1.0))


def test_dsr_bailey_lopez_de_prado_example():
    # Bailey & López de Prado (2014) numerical example: annual SR 2.5, 1250 daily obs, skew -3, kurtosis 10,
    # N = 100 trials, V[SR] = 1/2 (annualised) -> DSR ≈ 0.9004
    sr0 = E.expected_max_sharpe(100, 0.5 / 250)
    assert E.probabilistic_sharpe(2.5 / math.sqrt(250), 1250, -3.0, 10.0, sr0) == pytest.approx(0.9004, abs=1e-3)


def test_deflated_sharpe_series():
    r = np.random.default_rng(3).normal(0.3, 1.0, 400)
    d = E.deflated_sharpe(r, 50, 0.01)
    assert d["T"] == 400 and d["n_trials"] == 50
    assert d["sr0"] == pytest.approx(E.expected_max_sharpe(50, 0.01))
    assert 0 < d["dsr"] < d["psr0"] <= 1
    assert E.deflated_sharpe(r, 1, 0.01)["dsr"] == pytest.approx(d["psr0"])
    assert E.deflated_sharpe([0.5, 0.5], 10, 0.01)["dsr"] is None


def test_trial_sharpes(tmp_path):
    f = tmp_path / "index.csv"
    pd.DataFrame({
        "experiment": ["A", "A", "B", "B", "N1_x", "C"],
        "variant": ["v", "v", "w", "w", "n", "c"],
        "fee_model": ["hl_taker", "perpx_taker", "hl_taker", "hl_maker", "nobitex_taker", "hl_taker"],
        "trades": [100, 100, 25, 25, 16, 1],
        "t_stat": [2.0, -1.0, 1.0, 1.5, -0.4, float("nan")],
    }).to_csv(f, index=False)
    s = E.trial_sharpes(f, "hl_taker")
    assert len(s) == 3   # C dropped (undefined t), B/hl_maker and A/perpx not this model
    assert s[("A", "v")] == pytest.approx(0.2) and s[("B", "w")] == pytest.approx(0.2) and s[("N1_x", "n")] == pytest.approx(-0.1)
    assert len(E.trial_sharpes(f, "hl_taker", exclude_prefixes=("N",))) == 2
    assert len(E.trial_sharpes(f, "hl_maker")) == 1
    assert list(E.trial_sharpes(f, "hl_taker", min_trades=20).index) == [("A", "v"), ("B", "w")]
