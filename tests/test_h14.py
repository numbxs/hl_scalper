import importlib.util
from pathlib import Path


def _mod():
    p = Path(__file__).resolve().parents[1] / "scripts" / "run_h14.py"
    spec = importlib.util.spec_from_file_location("run_h14", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_h14_spec_is_h9_unchanged():
    m = _mod()
    s = m.spec()
    assert [v.name for v in s.variants] == ["book_1h_4h_weekdays"]
    assert s.variants[0].exec_overrides == {"max_hold_bars": 4320, "maker_ttl_bars": 60}
    assert s.fee_models == ("perpx_taker", "perpx_maker", "hl_taker", "hl_maker")
    assert (m.START, m.END) == ("2019-09-01", "2021-12-31")


def test_replication_rule():
    m = _mod()
    assert m.replicates(0.2, 1.0) and not m.replicates(0.2, 0.9)
    assert not m.replicates(-0.1, 2.5) and not m.replicates(0.3, None)
