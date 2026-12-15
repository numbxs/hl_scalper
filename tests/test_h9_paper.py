"""H9 forward paper trader: online engine == research backtest, catch-up across VM pauses, ops/watchdog wiring."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from hl_scalper.backtest.config import RiskConfig
from hl_scalper.backtest.engine import run_backtest
from hl_scalper.live import h9_paper
from hl_scalper.live.h9_engine import Sim, expand_hours, h9_exec, h9_signals_from_1m, replay
from hl_scalper.research.experiment import FEE_MODELS
from hl_scalper.signals.book import resample

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def synthetic_market(days=60, seed=7, start="2026-03-02"):
    """Real Binance USD-M BTCUSDT 1m bars from the H9 sample so the book 1h/4h rule actually fires; falls back
    to a random walk (few or no signals) when the data is not on this machine."""
    p = DATA / "binance_um_BTCUSDT_1m.parquet"
    if p.exists():
        d = pd.read_parquet(p)
        off = (seed * 37) % 400
        return d.iloc[off * 1440: (off + days) * 1440][["open", "high", "low", "close", "volume"]].astype("float64")
    rng = np.random.default_rng(seed)
    n = days * 1440
    idx = pd.date_range(start, periods=n, freq="1min", tz="UTC", name="time")
    # regime-switching drift so trend signals of both sides occur
    drift = np.repeat(rng.normal(0, 0.00004, n // 720 + 1), 720)[:n]
    r = drift + rng.normal(0, 0.0009, n)
    close = 60000 * np.exp(np.cumsum(r))
    open_ = np.r_[close[0], close[:-1]]
    wig = np.abs(rng.normal(0, 0.0006, n)) * close
    high = np.maximum(open_, close) + wig
    low = np.minimum(open_, close) - wig
    vol = rng.lognormal(2.0, 0.6, n)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": vol}, index=idx)


def compare(df, mode, fm):
    sig = h9_signals_from_1m(df)
    bt = run_backtest(df, sig, FEE_MODELS[fm].fees, h9_exec(mode), RiskConfig(max_dd_halt=None)).trades
    rp = pd.DataFrame(replay(df, sig, mode).trades)
    return sig, bt, rp


def assert_same(bt, rp):
    assert len(bt) == len(rp) and len(bt) > 0
    assert [pd.Timestamp(x).value // 60_000_000_000 for x in bt.signal_time] == list(rp.signal_minute)
    assert [pd.Timestamp(x).value // 60_000_000_000 for x in bt.exit_time] == list(rp.exit_minute)
    for a, b in (("entry", "entry"), ("exit", "exit"), ("r", "r"), ("pnl", "pnl"), ("fee", "fee"), ("size", "size")):
        assert np.allclose(bt[a].to_numpy(), rp[b].to_numpy(), rtol=0, atol=1e-9)
    assert (bt.reason.to_numpy() == rp.reason.to_numpy()).all()


@pytest.mark.parametrize("mode,fm", [("maker", "hl_maker"), ("taker", "hl_taker")])
def test_online_engine_matches_backtest_on_synthetic_market(mode, fm):
    df = synthetic_market()
    sig, bt, rp = compare(df, mode, fm)
    if len(bt) == 0:
        pytest.skip("no trades in synthetic sample")
    assert_same(bt, rp)


@pytest.mark.parametrize("mode,fm", [("maker", "hl_maker"), ("taker", "hl_taker")])
def test_online_engine_matches_h9_backtest_on_research_sample(mode, fm):
    main_p = DATA / "binance_um_BTCUSDT_1m.parquet"
    hold_p = DATA / "binance_um_BTCUSDT_1m_holdout_2022_2024.parquet"
    if not (main_p.exists() and hold_p.exists()):
        pytest.skip("research data not on this machine")
    sys.path.insert(0, str(ROOT / "scripts"))
    from run_h9 import pooled_frame
    df = pooled_frame(pd.read_parquet(hold_p), pd.read_parquet(main_p))
    sig, bt, rp = compare(df, mode, fm)
    assert_same(bt, rp)
    if mode == "maker":
        assert len(bt) == 242  # H9 continuous-sample hl_maker trades (walk-forward rows: 236)


def test_expand_hours_reproduces_signals_from_native_1h_bars():
    df = synthetic_market(days=40)
    h1 = resample(df, 60)
    a = h9_signals_from_1m(df)
    b = h9_signals_from_1m(expand_hours(h1))
    assert a.index.equals(b.index)
    assert (a.signal.to_numpy() == b.signal.to_numpy()).all()
    assert np.allclose(a.sl_pct.to_numpy(), b.sl_pct.to_numpy())


def test_weekend_signals_are_filtered():
    df = synthetic_market(days=60)
    s = h9_signals_from_1m(df)
    fired = s[s.signal != 0]
    assert (fired.index.day_of_week < 5).all()


def test_sim_state_roundtrip_json():
    s = Sim("maker")
    s.on_signal(1000, 1, 0.005, 60000.0, "pullback")
    st = json.loads(json.dumps(s.to_state()))
    s2 = Sim.from_state(st)
    assert s2.state == "pending" and s2.order["limit"] == 60000.0
    for k in range(1001, 1005):
        s.on_bar(k, 60000, 60010, 59990, 60000)
        s2.on_bar(k, 60000, 60010, 59990, 60000)
    assert s.state == s2.state


# ---------------------------------------------------------------- forward runner
def _frames(df):
    return resample(df, 60), df


def _run_forward(tmp_path, df, start_i, chunks):
    """Start at bar index start_i, then deliver data in chunks of end indices (simulating pauses between)."""
    h1, m1 = _frames(df)
    t = lambda i: df.index[i].value / 1e9 + 60 + 5  # noqa: E731  (5 s after bar i closed)
    fw = h9_paper.H9Forward(tmp_path)
    upto = lambda i: (h1[h1.index + pd.Timedelta(minutes=60) <= df.index[i] + pd.Timedelta(minutes=1)], m1.iloc[: i + 1])  # noqa: E731
    a, b = upto(start_i)
    fw.bootstrap(a, b, now=t(start_i))
    for i in chunks:
        # "restart": new object loads persisted state
        fw = h9_paper.H9Forward(tmp_path)
        a, b = upto(i)
        fw.merge_h1(a)
        fw.merge_1m(b)
        fw.recompute_signals()
        fw.process(now=t(i))
    return fw


def test_forward_runner_matches_replay_and_survives_pauses_and_restarts(tmp_path):
    df = synthetic_market(days=60)
    start_i = 20 * 1440
    ends = list(range(start_i + 700, len(df), 1500)) + [len(df) - 1]  # irregular gaps incl. multi-hour ones
    fw = _run_forward(tmp_path, df, start_i, ends)
    from hl_scalper.live.h9_engine import minute_of
    assert fw.cursor == minute_of(df.index[-1])
    # reference: replay the same H9 signals, only signals at/after the forward start
    sig = h9_signals_from_1m(df)
    start_minute = fw.start_minute
    mins = sig.index.as_unit("ns").asi8 // 60_000_000_000
    sig = sig.copy()
    sig.loc[mins < start_minute, "signal"] = 0
    sig = sig.iloc[start_i:]
    sub = df.iloc[start_i:]
    for mode in ("maker", "taker"):
        ref = replay(sub, sig, mode)
        got = fw.sims[mode]
        assert got.state == ref.state
        ref_tr = [x for x in ref.trades]
        db = fw.j[mode].closed_trades()
        assert len(db) == len(ref_tr)
        for a, b in zip(db, ref_tr):
            assert a["r"] == pytest.approx(b["r"], abs=1e-9)
            assert a["reason"] == b["reason"]
    cov = fw.coverage(now=df.index[-1].value / 1e9 + 65)
    assert cov["eval_coverage_pct"] == 100.0


def test_forward_runner_does_not_trade_before_start(tmp_path):
    df = synthetic_market(days=30)
    fw = _run_forward(tmp_path, df, 10 * 1440, [len(df) - 1])
    for mode in ("maker", "taker"):
        for tr in fw.j[mode].closed_trades():
            assert pd.Timestamp(tr["signal_time"]) >= pd.Timestamp(fw.start_minute * 60, unit="s", tz="UTC")


def test_rule_hash_is_stable_and_covers_rule_files():
    h, per = h9_paper.rule_hash()
    assert len(h) == 64 and set(per) == set(h9_paper.RULE_FILES)
    assert h9_paper.rule_hash()[0] == h


def test_ops_checks_h9_instance_separately(tmp_path, monkeypatch):
    from hl_scalper import ops
    monkeypatch.setattr(ops, "pids", lambda pattern: [4242] if "h9_paper" in pattern else [])
    (tmp_path / "h9_status.json").write_text(json.dumps({"pid": 4242, "last_bar": "2026-12-15T08:00:00+00:00"}))
    ok, line = ops.check_h9(tmp_path, restart=False)
    assert ok and line.startswith("h9 paper  OK")
    monkeypatch.setattr(ops, "pids", lambda pattern: [])
    ok, line = ops.check_h9(tmp_path, restart=False)
    assert not ok and "not running" in line
