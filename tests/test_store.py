import pandas as pd

from hl_scalper.data import store
from hl_scalper.data.binance import _parse_klines


def test_merge_dedup_and_gaps(tmp_path):
    p = tmp_path / "x.parquet"
    idx = pd.date_range("2026-01-01", periods=5, freq="1min", tz="UTC")
    a = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 1.0}, index=idx)
    store.merge_into(p, a)
    b = a.iloc[3:].assign(close=9.0)
    b2 = pd.concat([b, pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 1.0},
                                    index=[idx[-1] + pd.Timedelta(minutes=2)])])
    m = store.merge_into(p, b2)
    assert len(m) == 6 and m["close"].iloc[3] == 9.0
    assert store.gap_report(m)["missing"] == 1


def test_parse_klines_ms_and_us():
    row_ms = [1735689600000, "1", "2", "0.5", "1.5", "10", 0, 0, 5, "4", 0, 0]
    row_us = [1735689600000000, "1", "2", "0.5", "1.5", "10", 0, 0, 5, "4", 0, 0]
    for row in (row_ms, row_us):
        df = _parse_klines(pd.DataFrame([row]))
        assert str(df.index[0]) == "2025-01-01 00:00:00+00:00" and df["taker_buy_volume"].iloc[0] == 4
