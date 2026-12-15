import numpy as np
import pandas as pd

from hl_scalper.research import daily_trend as D


def _bars(closes, spread=1.0, start="2024-01-01"):
    c = np.asarray(closes, float)
    idx = pd.date_range(start, periods=len(c), freq="1D", tz="UTC")
    o = np.concatenate([[c[0]], c[:-1]])
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) + spread, "low": np.minimum(o, c) - spread, "close": c}, index=idx)


ZERO = D.BarCosts(0.0, 0.0)


def test_pre_registered_variants():
    assert [v.name for v in D.VARIANTS] == ["n4_d20_10", "n4_d55_20", "n4_d20_10_sma200", "n4_d55_20_sma200"]
    assert [(v.entry_n, v.exit_n, v.sma_n) for v in D.VARIANTS] == [(20, 10, None), (55, 20, None), (20, 10, 200), (55, 20, 200)]
    assert all(v.atr_n == 20 and v.stop_atr == 2.0 for v in D.VARIANTS)


def test_breakout_uses_prior_channel_only_and_enters_next_open():
    closes = [100.0] * 25 + [110.0] + [110.0] * 5
    df = _bars(closes)
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    assert sig["entry"].iloc[25] == 1 and (sig["entry"].iloc[:25] == 0).all()
    tr = D.simulate(df, sig, ZERO)
    assert len(tr) == 1 and tr["entry_ts"].iloc[0] == df.index[26]
    assert tr["entry_px"].iloc[0] == df["open"].iloc[26]


def test_channel_exit_at_next_open_and_no_lookahead():
    closes = [100.0] * 25 + [110.0] + [111.0] * 12 + [104.0] + [104.0] * 3   # wide bars: 2 ATR stop is far below
    df = _bars(closes, spread=3.0)
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    k = closes.index(104.0)
    assert sig["exit_long"].iloc[k]
    tr = D.simulate(df, sig, ZERO)
    assert tr["reason"].iloc[0] == "channel"
    assert tr["exit_ts"].iloc[0] == df.index[k + 1] and tr["exit_px"].iloc[0] == df["open"].iloc[k + 1]


def test_stop_is_two_atr_and_checked_intrabar():
    closes = [100.0] * 25 + [110.0] + [111.0] * 3 + [80.0] + [80.0] * 3
    df = _bars(closes, spread=0.5)
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    tr = D.simulate(df, sig, ZERO)
    t = tr.iloc[0]
    atr = sig["atr"].iloc[25]
    assert abs((t["entry_px"] - (t["entry_px"] - 2 * atr)) / t["entry_px"] - t["sl_pct"]) < 1e-12
    assert t["reason"] == "stop" and abs(t["gross_r"] + 1.0) < 1e-9   # stopped at exactly -1R (no gap, zero cost)
    # sizing: 0.5 % risk -> loss is 0.5 % of equity
    assert abs(t["pnl"] + 0.005 * 100) < 1e-9


def test_gap_through_stop_fills_at_open():
    closes = [100.0] * 25 + [110.0] + [111.0] * 3 + [70.0] + [70.0] * 3
    df = _bars(closes, spread=0.5)
    df.iloc[29, df.columns.get_loc("open")] = 75.0   # opens below the stop
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    tr = D.simulate(df, sig, ZERO)
    assert tr["reason"].iloc[0] == "stop" and tr["exit_px"].iloc[0] == 75.0 and tr["gross_r"].iloc[0] < -1.0


def test_costs_reduce_r_and_long_only_ignores_shorts():
    closes = [100.0] * 25 + [110.0] + [111.0] * 12 + [104.0] + [104.0] * 3
    df = _bars(closes, spread=3.0)
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    a = D.simulate(df, sig, ZERO).iloc[0]
    b = D.simulate(df, sig, D.BarCosts(0.001, 0.001)).iloc[0]
    assert b["r"] < a["r"] and b["gross_r"] == a["gross_r"]
    down = [100.0] * 25 + [90.0] + [89.0] * 12 + [80.0] + [80.0] * 3
    dd = _bars(down, spread=0.5)
    sd = D.trend_signals(dd, D.TrendParams("t", 20, 10))
    assert (sd["entry"] == -1).any()
    assert len(D.simulate(dd, sd, ZERO, long_only=True)) == 0
    sh = D.simulate(dd, sd, ZERO, long_only=False)
    assert len(sh) >= 1 and sh["side"].iloc[0] == -1 and sh["gross_r"].iloc[0] > 0


def test_maker_entry_needs_trade_through():
    closes = [100.0] * 25 + [110.0] + [112.0] * 5   # next bar stays above the signal close -> no fill
    df = _bars(closes, spread=0.5)
    df.iloc[26, df.columns.get_loc("low")] = 110.5
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    tr = D.simulate(df, sig, ZERO, entry_mode="maker")
    assert bool(tr["missed"].iloc[0])


def test_sma_filter_blocks_long_below_sma():
    closes = list(np.linspace(200, 100, 220)) + [112.0] + [112.0] * 3   # breakout of 20d high but far below SMA200
    df = _bars(closes, spread=0.5)
    s_raw = D.trend_signals(df, D.TrendParams("a", 20, 10))
    s_f = D.trend_signals(df, D.TrendParams("b", 20, 10, 200))
    assert s_raw["entry"].iloc[220] == 1 and s_f["entry"].iloc[220] == 0


def test_resample_daily_and_perp_costs():
    idx = pd.date_range("2024-01-01", periods=2 * 1440, freq="1min", tz="UTC")
    px = np.arange(len(idx), dtype=float) + 100
    m = pd.DataFrame({"open": px, "high": px + 1, "low": px - 1, "close": px + 0.5, "volume": 1.0}, index=idx)
    d = D.resample_daily(m)
    assert len(d) == 2 and d["open"].iloc[0] == 100 and d["close"].iloc[0] == 100 + 1439.5
    assert d["high"].iloc[1] == 100 + 2879 + 1
    c = D.perp_bar_costs("hl_taker")
    assert abs(c.taker - 0.00045) < 1e-12 and abs(c.slippage - 0.5e-4) < 1e-15 and abs(c.stop_slippage - 1e-4) < 1e-15
    assert abs(D.perp_bar_costs("perpx_maker").maker - 0.00115) < 1e-12


def test_evaluate_strict_folds_and_series():
    closes = list(100 + 10 * np.sin(np.arange(400) / 15.0) + np.arange(400) * 0.05)
    df = _bars(closes, spread=0.5)
    sig = D.trend_signals(df, D.TrendParams("t", 20, 10))
    folds = [(df.index[i], df.index[i] + pd.Timedelta(days=30)) for i in range(30, 390, 30)]
    m = D.evaluate_trend(df, sig, ZERO, folds, long_only=False)
    assert m["trades"] == len(m["r_series"]) and m["n_folds"] == len(folds)
    assert m["pos_fold_frac"] <= m["pos_fold_frac_active"] + 1e-12
    assert "trades" in m["checks"]
    assert D.qualifies(0.1, 1.0) and not D.qualifies(0.1, 0.9) and not D.qualifies(-0.1, 2.0) and not D.qualifies(None, 2.0)
