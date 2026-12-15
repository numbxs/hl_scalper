import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from hl_scalper.research import hl_direct as H  # noqa: E402


def _trades():
    return pd.DataFrame({
        "entry_time": pd.to_datetime(["2024-01-01 01:00", "2024-01-01 07:00", "2024-01-01 08:00"], utc=True),
        "exit_time": pd.to_datetime(["2024-01-01 09:00", "2024-01-01 08:00", "2024-01-01 12:00"], utc=True),
        "side": [1, -1, 1], "notional": [1000.0, 1000.0, 1000.0], "size": [1.0, 1.0, 1.0],
        "entry": [100.0, 100.0, 100.0], "sl_px": [99.0, 101.0, 99.0],
    })


def _funding():
    idx = pd.to_datetime(["2024-01-01 00:00", "2024-01-01 08:00", "2024-01-01 16:00"], utc=True)
    return pd.Series([0.0001, 0.0002, 0.0003], index=idx)


def test_funding_window_entry_exclusive_exit_inclusive():
    fr = H.funding_r(_trades(), _funding())
    # trade 0 long: settlements 08:00 -> pays 0.0002*1000 = 0.2 USD, risk 1 USD -> -0.2 R
    # trade 1 short: exit exactly at 08:00 -> receives 0.0002*1000 -> +0.2 R
    # trade 2 long: entered exactly at 08:00 (excluded), no settlement before 12:00 -> 0
    np.testing.assert_allclose(fr, [-0.2, 0.2, 0.0])


def test_funding_empty():
    assert len(H.funding_r(_trades().iloc[:0], _funding())) == 0


def test_cluster_t_equals_plain_t_for_singleton_clusters():
    r = np.array([0.5, -1.0, 2.0, 0.3, -0.7, 1.1])
    ct = H.cluster_t(r, np.arange(len(r)))
    plain = r.mean() / r.std(ddof=1) * np.sqrt(len(r))  # G=n with G/(G-1) factor
    assert abs(ct - plain) < 1e-9


def test_cluster_t_smaller_when_clusters_move_together():
    r = np.array([1.0, 1.1, 0.9, -0.2, -0.1, -0.3, 0.8, 0.9, 0.7, 0.2, 0.1, 0.3])
    clustered = H.cluster_t(r, np.repeat(np.arange(4), 3))
    single = H.cluster_t(r, np.arange(len(r)))
    assert clustered < single


def test_account_dd():
    t = pd.DataFrame({"r": [1.0, -1.0, -1.0, 2.0]})
    # equity 100 -> 100.5 -> 99.9975 -> 99.4975...; dd ~ -0.9975 %
    assert abs(H.account_dd(t) - ((99.4975125 / 100.5) - 1) * 100) < 1e-6


def test_pool_requires_cluster_t():
    class F:
        def __init__(self, d):
            self.test_start = pd.Timestamp(d, tz="UTC")
    folds = [F("2024-01-01"), F("2024-01-31")]
    rng = np.random.default_rng(0)
    # strongly positive trades but perfectly correlated within each week -> cluster t small
    rows = []
    for w in range(8):
        val = 3.0 if w % 2 == 0 else -2.6
        for a in range(10):
            ts = pd.Timestamp("2024-01-01", tz="UTC") + pd.Timedelta(days=7 * w, hours=a)
            rows.append({"entry_time": ts, "exit_time": ts + pd.Timedelta(hours=1), "r": val, "gross_r": val,
                         "sl_pct": 0.005, "fold": "2024-01-01" if w < 4 else "2024-01-31"})
    t = pd.DataFrame(rows)
    m = H.pool_metrics({"A": t}, {"A": t}, folds, {"2024-01-01": "bull", "2024-01-31": "bear"})
    assert m["trades"] == 80
    if m["cluster_t"] is None or m["cluster_t"] < 2:
        assert not m["checks"]["t_stat"]


def test_qualification_rule():
    assert H.qualifies({"exp_r": 0.1, "t_stat": 1.0})
    assert not H.qualifies({"exp_r": -0.1, "t_stat": 2.0})
    assert not H.qualifies({"exp_r": 0.1, "t_stat": 0.9})
    assert not H.qualifies({"exp_r": None, "t_stat": None})


def test_preregistered_universe_and_models():
    assert H.ASSETS9 == ("ETH", "SOL", "XRP", "DOGE", "BNB", "LINK", "ADA", "AVAX", "LTC")
    assert H.HL_MODELS == ("hl_taker", "hl_maker")
    assert H.X60 == {"max_hold_bars": 4320, "maker_ttl_bars": 60}
