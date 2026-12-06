import gzip
import json

import numpy as np
import pandas as pd

from hl_scalper.data.binance_flow import agg_trades_to_1m
from hl_scalper.live.ws_recorder import DailyGzipSink
from hl_scalper.signals.indicators import Features
from hl_scalper.signals.micro import MICRO_STRATEGIES


def test_agg_trades_to_1m():
    t0 = 1_760_000_040_000  # minute-aligned ms
    raw = pd.DataFrame({
        "agg_trade_id": [1, 2, 3, 4],
        "price": [100.0, 101.0, 99.0, 100.5],
        "quantity": [1.0, 2.0, 1.0, 3.0],
        "first_trade_id": [1, 2, 4, 30],
        "last_trade_id": [1, 3, 20, 30],
        "transact_time": [t0, t0 + 500, t0 + 30_000, t0 + 60_000],
        "is_buyer_maker": [False, False, True, True],
    })
    b = agg_trades_to_1m(raw)
    assert len(b) == 2
    r = b.iloc[0]
    assert (r.open, r.high, r.low, r.close) == (100.0, 101.0, 99.0, 99.0)
    assert r.volume == 4.0 and r.taker_buy_volume == 3.0
    assert r.buy_notional == 100 + 202 and r.sell_notional == 99
    assert r.sweep_sell == 99 and r.sweep_buy == 0  # 17 fills >= sweep threshold
    assert r.max1s_buy == 302 and r.n_buy_agg == 2
    assert b.index[1] - b.index[0] == pd.Timedelta("1min")


def test_daily_gzip_sink_roundtrip(tmp_path):
    s = DailyGzipSink(tmp_path)
    day1, day2 = 1_760_000_000.0, 1_760_000_000.0 + 86400
    s.add("trades", json.dumps({"a": 1}), day1); s.flush()
    s.add("trades", json.dumps({"a": 2}), day1); s.add("trades", json.dumps({"a": 3}), day2); s.flush()
    files = sorted(tmp_path.glob("*/trades.jsonl.gz"))
    assert len(files) == 2
    lines = gzip.open(files[0], "rt").read().splitlines()  # multi-member gzip reads as one stream
    assert [json.loads(x)["a"] for x in lines] == [1, 2]


def _flow_df(n=4000, seed=0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-01-01", periods=n, freq="1min", tz="UTC")
    c = 100_000 * np.exp(np.cumsum(rng.normal(0, 8e-4, n)))
    o = np.r_[c[0], c[:-1]]
    hi = np.maximum(o, c) * (1 + rng.uniform(0, 5e-4, n)); lo = np.minimum(o, c) * (1 - rng.uniform(0, 5e-4, n))
    vol = rng.uniform(10, 100, n); bf = rng.uniform(0.2, 0.8, n)
    df = pd.DataFrame({"open": o, "high": hi, "low": lo, "close": c, "volume": vol, "taker_buy_volume": vol * bf,
                       "buy_notional": vol * bf * c, "sell_notional": vol * (1 - bf) * c,
                       "n_agg": rng.integers(50, 500, n), "max_trade_notional": rng.uniform(1e4, 1e6, n)}, index=idx)
    df["n_buy_agg"] = (df.n_agg * bf).astype(int)
    df["vwap"] = c
    for k in ("lg100k", "lg500k", "sweep"):
        df[f"{k}_buy"] = rng.exponential(1e5, n); df[f"{k}_sell"] = rng.exponential(1e5, n)
    df["max1s_buy"] = rng.exponential(1e5, n); df["max1s_sell"] = rng.exponential(1e5, n)
    for p in ("0.2", "1", "2", "5"):
        df[f"depth_b{p}"] = rng.uniform(1e6, 1e8, n); df[f"depth_a{p}"] = rng.uniform(1e6, 1e8, n)
    df["sum_open_interest_value"] = 8e9 * np.exp(np.cumsum(rng.normal(0, 1e-4, n)))
    for col in ("count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio", "count_long_short_ratio",
                "sum_taker_long_short_vol_ratio"):
        df[col] = rng.uniform(0.8, 1.2, n)
    return df


def test_micro_signals_no_lookahead():
    df = _flow_df()
    cut = 3000
    for name, strat in MICRO_STRATEGIES.items():
        if name == "random_baseline":  # RNG draws depend on series length by design
            continue
        p = strat.param_sets()[0]
        full = strat.fn(Features(df), **p)
        part = strat.fn(Features(df.iloc[:cut]), **p)
        a, b = full.iloc[:cut], part
        pd.testing.assert_series_equal(a.signal, b.signal, check_names=False, obj=name)
