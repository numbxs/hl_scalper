import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

from hl_scalper.backtest import ExecConfig, RiskConfig
from hl_scalper.research import experiment as E
from hl_scalper.signals import phase1 as P
from hl_scalper.signals.book import BookParams


def _mod():
    p = Path(__file__).resolve().parents[1] / "scripts" / "run_h10.py"
    spec = importlib.util.spec_from_file_location("run_h10", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_h10_spec_matches_preregistration():
    m = _mod()
    s = m.spec()
    assert [v.name for v in s.variants] == ["h10_book_4h_1d", "h10_book_4h_1d_atr2", "h10_book_4h_1d_weekdays", "h10_book_1h_1d"]
    assert s.fee_models == ("perpx_taker", "perpx_maker", "hl_taker", "hl_maker")
    assert s.train_days == 120 and s.test_days == 30
    assert m.B4D.htf_min == 1440 and m.B4D.tf_min == 240 and m.B1D.tf_min == 60
    assert (m.B4D.sl_min, m.B4D.sl_max) == (0.01, 0.03)
    r = m.H10_RISK
    assert (r.sl_min, r.sl_max, r.leverage, r.risk_per_trade, r.max_dd_halt) == (0.01, 0.03, 5, 0.005, None)
    assert m.spec(only=["h10_book_1h_1d"]).variants[0].exec_overrides == {"max_hold_bars": 14400, "maker_ttl_bars": 60}


def test_live_rules_unchanged():
    r = RiskConfig()
    assert (r.sl_min, r.sl_max, r.leverage, r.risk_per_trade) == (0.0025, 0.010, 20, 0.005)
    b = BookParams()
    assert (b.sl_min, b.sl_max) == (0.0025, 0.010)


def test_qualifies_and_replicates():
    m = _mod()
    assert m.qualifies(0.01, 1.0) and not m.qualifies(0.0, 3.0) and not m.qualifies(0.2, 0.99)
    assert not m.qualifies(None, None) and not m.replicates(-0.1, 2.0)


def test_book_atr_adx_clamp_bounds(monkeypatch):
    idx = pd.date_range("2024-01-01", periods=6, freq="1min", tz="UTC")
    sig = pd.DataFrame({"signal": [1, -1, 1, 0, 1, -1], "sl_pct": 0.005, "setup": 1}, index=idx)
    atr = pd.Series([0.002, 0.008, 0.016, 0.01, 0.0, np.nan], index=idx)  # 2x -> 0.4%, 1.6%, 3.2%, -, 0%, nan
    monkeypatch.setattr(P, "book_signals", lambda d, p: sig.copy())
    monkeypatch.setattr(P, "tf_atr", lambda d, m: atr)
    out = P.book_atr_adx(pd.DataFrame(index=idx), BookParams(), 2.0, None, 0.01, 0.03)
    assert out["signal"].tolist() == [1, -1, 0, 0, 1, 0]
    assert np.allclose(out["sl_pct"].iloc[[0, 1, 4]], [0.01, 0.016, 0.01])
    # default bounds keep the old 0.25-1 % behaviour
    out2 = P.book_atr_adx(pd.DataFrame(index=idx), BookParams(), 2.0, None)
    assert out2["signal"].tolist() == [1, 0, 0, 0, 1, 0]


def test_risk_desc_flags_research_variant():
    assert E.risk_desc(ExecConfig(), RiskConfig(max_dd_halt=None)).startswith("Risk rules unchanged")
    d = E.risk_desc(ExecConfig(), RiskConfig(leverage=5, sl_min=0.01, sl_max=0.03))
    assert "RESEARCH VARIANT" in d and "1.00%–3.00%" in d and "5x" in d


def test_multiple_testing_context(tmp_path):
    f = tmp_path / "i.csv"
    pd.DataFrame({"experiment": ["a", "a", "a", "b"], "variant": ["x", "x", "y", "x"]}).to_csv(f, index=False)
    c = E.multiple_testing_context(f)
    assert c["tests"] == 3 and c["rows"] == 4 and abs(c["bonferroni_t"] - 2.128) < 0.01
