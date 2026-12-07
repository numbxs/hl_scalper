import numpy as np
import pandas as pd
import pytest

from hl_scalper.backtest import FEE_SCHEMES, ExecConfig, RiskConfig, run_backtest
from hl_scalper.journal import Journal, r_stats
from hl_scalper.live import paper as paper_mod
from hl_scalper.live.execution import LiveTradingDisabled, MatriixExecutor, PaperExecutor, Position
from hl_scalper.live.feeds import BarBuilder, GzipMemberTail, normalise
from hl_scalper.live.paper import Trader
from hl_scalper.risk import RiskManager
from hl_scalper.signals.book import BookParams, book_signals, entry_frame, latest_decision


def synth(n=20_000, seed=1, drift=0.0):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2026-03-02", periods=n, freq="1min", tz="UTC", name="time")
    # regime-switching drift so both trends and pullbacks occur
    regime = np.repeat(rng.choice([-1, 1], n // 2000 + 1), 2000)[:n]
    r = rng.normal(drift + regime * 4e-5, 6e-4, n)
    c = 50_000 * np.exp(np.cumsum(r))
    o = np.r_[c[0], c[:-1]]
    h = np.maximum(o, c) * (1 + rng.uniform(0, 4e-4, n)); l = np.minimum(o, c) * (1 - rng.uniform(0, 4e-4, n))
    v = rng.lognormal(3, 0.6, n)
    return pd.DataFrame({"open": o, "high": h, "low": l, "close": c, "volume": v, "taker_buy_volume": v / 2}, index=idx)


@pytest.fixture(scope="module")
def df():
    return synth()


def test_book_signals_causal(df):
    full = book_signals(df)
    for cut in (9_000, 13_337, 17_001):
        part = book_signals(df.iloc[:cut])
        pd.testing.assert_frame_equal(full.iloc[:cut], part, check_dtype=False)


def test_signals_only_on_entry_tf_close_and_valid_stops(df):
    s = book_signals(df)
    fired = s[s.signal != 0]
    assert len(fired) > 10
    assert ((fired.index.minute + 1) % 15 == 0).all()
    assert (fired.sl_pct >= 0.0025 - 1e-12).all() and (fired.sl_pct <= 0.01 + 1e-12).all()
    assert set(fired.setup.unique()) <= {1, 2}


def test_signals_follow_htf_trend(df):
    e = entry_frame(df)
    f = e[e.signal != 0]
    assert (np.sign(f.signal) == f.trend).all()  # never against the higher-timeframe trend


def test_live_decision_matches_backtest_signal(df):
    s = book_signals(df)
    fired = s[s.signal != 0].index[:5]
    for ts in fired:
        d = latest_decision(df.loc[:ts])
        assert d is not None and d["signal"] == s.loc[ts, "signal"]
        assert d["sl_pct"] == pytest.approx(s.loc[ts, "sl_pct"])
    assert latest_decision(df.iloc[:10_003]) is None or (df.index[10_002].minute + 1) % 15 == 0


def test_backtest_tp_is_3r_and_risk_is_half_percent(df):
    s = book_signals(df)
    r = run_backtest(df, s, FEE_SCHEMES["zero"], ExecConfig(max_hold_bars=1440), RiskConfig(max_dd_halt=None))
    t = r.trades
    assert len(t)
    dist_sl = (t.entry - t.sl_px).abs(); dist_tp = (t.tp_px - t.entry).abs()
    assert np.allclose(dist_tp / dist_sl, 3.0, rtol=2e-3)
    risk_usd = dist_sl * t["size"]
    eq_before = t.equity - t.pnl
    assert (risk_usd <= eq_before * 0.005 * 1.002).all()
    tp = t[t.reason == "tp"]
    assert np.allclose(tp.r, 3.0, atol=0.05)


def test_r_stats_sqn():
    st = r_stats([3, -1, -1, 3, -1, -1, -1, 3])
    assert st["n"] == 8 and st["expectancy_r"] == pytest.approx(0.5)
    assert st["sqn"] == pytest.approx(0.5 / np.std([3, -1, -1, 3, -1, -1, -1, 3], ddof=1) * np.sqrt(8))


# ---------------------------------------------------------------- paper trader
def make_trader(tmp_path, eq=100.0):
    j = Journal(tmp_path / "j.sqlite")
    return Trader(j, PaperExecutor(FEE_SCHEMES["perpx"]), RiskManager(RiskConfig(initial_equity=eq)))


def test_paper_open_tp_close_and_journal(tmp_path, df, monkeypatch):
    tr = make_trader(tmp_path)
    bars = df.iloc[:4000]
    last = bars.index[-1]
    dec = {"bar_start": last, "bar_close_minute": last, "signal": 1, "setup": "pullback", "sl_pct": 0.005,
           "trend": 1, "close": float(bars.close.iloc[-1])}
    monkeypatch.setattr(paper_mod, "latest_decision", lambda b, p: dict(dec))
    now = last.value / 1e9 + 65
    tr.on_bbo(dec["close"] - 1, dec["close"] + 1)
    tr.bbo_wall = now
    tr.on_bars(bars, now=now)
    assert tr.pos is not None and tr.pos.side == 1
    p = tr.pos
    assert p.risk_usd == pytest.approx(0.5, rel=0.01)
    assert (p.tp_px - p.entry) / (p.entry - p.sl_px) == pytest.approx(3.0, rel=2e-3)
    assert p.entry > dec["close"]  # bought the ask + slippage
    monkeypatch.setattr(paper_mod, "latest_decision", lambda b, p: None)
    t_ms = int((now + 30) * 1000)
    tr.on_trade(t_ms, p.tp_px + 1, 0.01)
    assert tr.pos is None
    row = tr.j.closed_trades()[0]
    assert row["reason"] == "tp" and row["setup"] == "pullback"
    # 3R minus PerpX taker fees on both legs (~0.145% x 2 of notional / 0.5% stop ≈ 0.58R)
    assert 2.3 < row["r"] < 2.5
    assert tr.rm.equity == pytest.approx(100 + row["pnl"])
    assert tr.j.get_state("position") is None


def test_paper_sl_on_candle_when_ticks_missing(tmp_path):
    tr = make_trader(tmp_path)
    pos = Position(side=-1, size=0.001, entry=50_000, sl_px=50_250, tp_px=49_250, entry_time="x", entry_fee=0.07,
                   risk_usd=0.25, trade_id=tr.j.open_trade(mode="paper", system="t", setup="breakout", side=-1, signal_time=None,
                                                            entry_time="x", entry=50_000, sl_px=50_250, tp_px=49_250, size=0.001,
                                                            notional=50, risk_usd=0.25), entry_minute=100)
    tr.pos = pos
    idx = pd.DatetimeIndex([pd.Timestamp(101 * 60, unit="s", tz="UTC")], name="time")
    bar = pd.DataFrame({"open": [50_100], "high": [50_300], "low": [49_200], "close": [50_000], "volume": [1.0]}, index=idx)
    tr.on_bars(bar, now=102 * 60)
    row = tr.j.closed_trades()[0]
    assert row["reason"].startswith("sl") and row["r"] < -1  # SL first on an ambiguous candle, slippage + fees


def test_live_executor_off_by_default(monkeypatch):
    monkeypatch.delenv("HL_SCALPER_LIVE_TRADING", raising=False)
    with pytest.raises(LiveTradingDisabled):
        MatriixExecutor(enabled_flag=True)
    monkeypatch.setenv("HL_SCALPER_LIVE_TRADING", "1")
    with pytest.raises(LiveTradingDisabled):  # key missing
        MatriixExecutor(enabled_flag=True)
    with pytest.raises(LiveTradingDisabled):
        MatriixExecutor(enabled_flag=False)
    intent = MatriixExecutor.build_intent(1, 0.00123, 50_000.4, 49_750, 50_750)
    assert intent["tpSl"] == {"tpPrice": "50750", "slPrice": "49750"} and intent["size"] == "0.00123"


def test_bar_builder_and_gzip_tail(tmp_path):
    bb = BarBuilder()
    m0 = 1_800_000_000_000 // 60_000 * 60_000
    assert bb.on_trade(m0 + 1000, 100, 1, "B", 1) == []
    assert bb.on_trade(m0 + 1000, 100, 1, "B", 1) == []  # duplicate tid ignored
    bb.on_trade(m0 + 2000, 102, 2, "A", 2)
    out = bb.on_trade(m0 + 3 * 60_000, 101, 1, "B", 3)
    assert len(out) == 3 and out[0]["high"] == 102 and out[0]["volume"] == 3 and out[0]["taker_buy_volume"] == 1
    assert out[1]["volume"] == 0 and out[1]["close"] == 102  # flat fill for a quiet minute
    import gzip
    import json
    f = tmp_path / "t.jsonl.gz"
    tail = GzipMemberTail(f)
    msg = {"channel": "trades", "data": [{"coin": "BTC", "side": "B", "px": "1", "sz": "2", "time": 5, "tid": 9}]}
    with open(f, "ab") as fh:
        fh.write(gzip.compress((json.dumps({"rx": 1, "m": msg}) + "\n").encode()))
    assert len(tail.read_new()) == 1
    with open(f, "ab") as fh:
        whole = gzip.compress((json.dumps({"rx": 2, "m": msg}) + "\n").encode())
        fh.write(whole[:10])  # partially written member
    assert tail.read_new() == []
    with open(f, "ab") as fh:
        fh.write(whole[10:])
    lines = tail.read_new()
    assert len(lines) == 1 and normalise(json.loads(lines[0])["m"])[0]["px"] == 1.0


def test_trader_accepts_integer_bars_and_tick_fallback(tmp_path, df):
    tr = make_trader(tmp_path)
    bars = df.iloc[:4000].round(0).astype("int64")  # e.g. integer prices from an exchange feed
    tr.on_bars(bars, now=bars.index[-1].value / 1e9 + 65)
    assert tr.bars["close"].dtype == "float64"
    last = tr.bars.index[-1]
    t0 = int((last + pd.Timedelta(minutes=1)).value // 1_000_000)
    tr.on_trade(t0 + 1000, 50_000, 0.1)
    tr.on_trade(t0 + 61_000, 50_010, 0.1)  # next minute closes the first one
    assert len(tr.pending_tick_bars) == 1 and tr.pending_tick_bars[0]["close"] == 50_000
    tr.on_bars(pd.DataFrame(tr.pending_tick_bars).set_index("time"), now=t0 / 1000 + 125)
    assert tr.bars.index[-1] == last + pd.Timedelta(minutes=1)


def test_merge_history_fills_holes(tmp_path, df):
    tr = make_trader(tmp_path)
    bars = df.iloc[:4000]
    holey = bars.drop(bars.index[3900:3950])
    tr.on_bars(holey, now=bars.index[-1].value / 1e9 + 65)
    tr.merge_history(bars)
    assert len(tr.bars) == 4000 and tr.data_health(bars.index[-1].value / 1e9 + 65)[0]
