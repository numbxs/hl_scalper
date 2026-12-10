import importlib.util
from pathlib import Path

import pandas as pd


def _mod():
    p = Path(__file__).resolve().parents[1] / "scripts" / "run_h9.py"
    spec = importlib.util.spec_from_file_location("run_h9", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_pooled_frame_sorted_unique_later_wins():
    m = _mod()
    i1 = pd.date_range("2024-12-31 23:57", periods=3, freq="1min", tz="UTC")
    i2 = pd.date_range("2024-12-31 23:59", periods=3, freq="1min", tz="UTC")
    a = pd.DataFrame({"close": [1.0, 2.0, 3.0]}, index=i1)
    b = pd.DataFrame({"close": [30.0, 4.0, 5.0]}, index=i2)
    out = m.pooled_frame(b, a)  # order of inputs must not matter for sorting
    assert out.index.is_monotonic_increasing and out.index.is_unique and len(out) == 5
    assert m.pooled_frame(a, b).loc[i2[0], "close"] == 30.0


def test_h9_spec_is_single_preregistered_variant():
    s = _mod().spec()
    assert [v.name for v in s.variants] == ["book_1h_4h_weekdays"]
    assert s.variants[0].exec_overrides == {"max_hold_bars": 4320, "maker_ttl_bars": 60}
    assert s.fee_models == ("perpx_taker", "perpx_maker", "hl_taker", "hl_maker")
