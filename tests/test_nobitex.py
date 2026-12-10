import io
import json
import urllib.error

import numpy as np
import pandas as pd
import pytest

from hl_scalper.venues.nobitex.client import PublicClient
from hl_scalper.venues.nobitex.costs import NobitexCosts, default_costs, fee_rates
from hl_scalper.venues.nobitex.data import udf_to_frame
from hl_scalper.venues.nobitex.liquidity import book_metrics
from hl_scalper.venues.nobitex.signals import htf_trend_on, n1_trend_signals, n3_book_weekdays, wilder_atr
from hl_scalper.venues.nobitex.swing import SwingConfig, run_swing


class _Resp(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_client_backs_off_on_429_then_succeeds():
    calls, sleeps = [], []

    def opener(req, timeout):
        calls.append(req.full_url)
        assert req.get_header("User-agent").startswith("TraderBot/")
        if len(calls) == 1:
            raise urllib.error.HTTPError(req.full_url, 429, "x", {}, io.BytesIO(b'{"backOff": 7}'))
        return _Resp(json.dumps({"status": "ok", "bids": [], "asks": []}).encode())

    c = PublicClient(opener=opener, sleep=sleeps.append, min_interval=0)
    assert c.orderbook("BTCUSDT")["status"] == "ok"
    assert len(calls) == 2 and 8 in sleeps
    assert calls[0].endswith("/v3/orderbook/BTCUSDT")


def test_udf_parse_and_no_data():
    j = {"s": "ok", "t": [1700000000, 1700003600], "o": [1, 2], "h": [2, 3], "l": [0.5, 1], "c": [1.5, 2.5], "v": [10, 0]}
    df = udf_to_frame(j)
    assert list(df.columns) == ["open", "high", "low", "close", "volume"] and len(df) == 2
    assert str(df.index.tz) == "UTC" and df.index[0] == pd.Timestamp(1700000000, unit="s", tz="UTC")
    assert udf_to_frame({"s": "no_data"}).empty


def test_book_metrics_spread_depth_impact():
    b = {"bids": [["99", "1"], ["98", "2"]], "asks": [["101", "1"], ["102", "5"]]}
    m = book_metrics(b, (50, 200))
    assert m["spread_bp"] == pytest.approx(200)
    assert m["impact_buy_50"] == pytest.approx(100)              # fills at 101 vs mid 100
    assert m["impact_buy_200"] == pytest.approx((200 / (1 + 99 / 102) / 100 - 1) * 1e4)


def test_fee_tiers():
    assert fee_rates("BTCIRT") == (0.0025, 0.0025)
    assert fee_rates("BTCUSDT") == (0.001, 0.0013)
    assert fee_rates("BTCUSDT", 1.5e9) == (0.00095, 0.0012)
    c = default_costs("BTCUSDT", 3.0)
    assert c.half_spread == pytest.approx(3e-4) and c.stressed().taker == pytest.approx(0.0013 * 1.5)


def _bars(closes, spread=0.002):
    idx = pd.date_range("2025-01-01", periods=len(closes), freq="h", tz="UTC")
    c = np.asarray(closes, float)
    o = np.r_[c[0], c[:-1]]
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + spread), "low": np.minimum(o, c) * (1 - spread),
                         "close": c, "volume": 1.0}, index=idx)


ZERO = NobitexCosts("BTCUSDT", 0.0, 0.0, 0.0, 0.0, 0.0, margin_daily=0.0, pool_share_per_day=0.0)


def _sig(df, at, side=1, sl=0.01):
    s = pd.DataFrame({"signal": 0, "sl_pct": sl, "atr": np.nan}, index=df.index)
    s.iloc[at, 0] = side
    return s


def test_swing_stop_is_minus_one_r_without_costs_and_more_with_costs():
    df = _bars([100] * 3 + [99.5, 98, 97] + [97] * 5, spread=0.0)
    tr = run_swing(df, _sig(df, 1), ZERO, SwingConfig(exit="fixed"))
    assert len(tr) == 1 and tr.iloc[0]["reason"] == "stop" and tr.iloc[0]["r"] == pytest.approx(-1.0, abs=1e-9)
    tr2 = run_swing(df, _sig(df, 1), default_costs("BTCUSDT", 3.0), SwingConfig(exit="fixed"))
    assert tr2.iloc[0]["r"] < -1.0


def test_swing_fixed_target_and_spot_ignores_shorts():
    df = _bars([100, 100, 100, 101, 102, 103.5, 104], spread=0.0)
    tr = run_swing(df, _sig(df, 1), ZERO, SwingConfig(exit="fixed"))
    assert tr.iloc[0]["reason"] == "target" and tr.iloc[0]["r"] == pytest.approx(3.0)
    assert run_swing(df, _sig(df, 1, side=-1), ZERO, SwingConfig(mode="spot")).empty
    m = run_swing(df, _sig(df, 1, side=-1), ZERO, SwingConfig(mode="margin", exit="fixed"))
    assert m.iloc[0]["side"] == -1 and m.iloc[0]["r"] < 0


def test_swing_maker_missed_without_trade_through():
    df = _bars([100, 100, 101, 102, 103], spread=0.0)
    df.loc[df.index[2], "low"] = 100.0  # touches but does not trade through the 100 limit
    tr = run_swing(df, _sig(df, 1), ZERO, SwingConfig(entry="maker"))
    assert bool(tr.iloc[0]["missed"])


def test_margin_costs_charged_per_8h_and_pool_share():
    df = _bars([100] * 60, spread=0.0)
    c = NobitexCosts("BTCUSDT", 0.0, 0.0, 0.0, 0.0, 0.0, margin_daily=0.0005, pool_share_per_day=0.005)
    tr = run_swing(df, _sig(df, 1), c, SwingConfig(mode="margin", exit="fixed", max_hold_bars=48))
    t = tr.iloc[0]
    assert t["reason"] == "time" and t["hold_h"] == 48
    assert t["margin_r"] == pytest.approx(0.0005 / 3 * 6 / 0.01)  # 6 periods of 8 h, R = 1 % of notional


def test_trailing_stop_locks_profit():
    up = list(np.linspace(100, 120, 30)) + list(np.linspace(120, 100, 30))
    df = _bars(up, spread=0.001)
    s = _sig(df, 1, sl=0.02)
    s["atr"] = 0.5
    tr = run_swing(df, s, ZERO, SwingConfig(exit="trail", trail_atr=3.0))
    assert tr.iloc[0]["reason"] == "trail" and tr.iloc[0]["r"] > 3


def _rand_hourly(n=3000, seed=1):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 0.006, n)))
    idx = pd.date_range("2024-01-01 00:30", periods=n, freq="h", tz="UTC")
    o = np.r_[c[0], c[:-1]]
    w = np.abs(rng.normal(0, 0.003, n))
    return pd.DataFrame({"open": o, "high": np.maximum(o, c) * (1 + w), "low": np.minimum(o, c) * (1 - w), "close": c,
                         "volume": rng.uniform(1, 5, n)}, index=idx)


@pytest.mark.parametrize("fn", [n1_trend_signals, n3_book_weekdays])
def test_nobitex_signals_are_causal(fn):
    df = _rand_hourly()
    full = fn(df)
    for cut in (1500, 2222):
        part = fn(df.iloc[:cut])
        np.testing.assert_array_equal(full["signal"].iloc[:cut].to_numpy(), part["signal"].to_numpy())
        m = full["signal"].iloc[:cut].to_numpy() != 0
        np.testing.assert_allclose(full["sl_pct"].iloc[:cut].to_numpy()[m], part["sl_pct"].to_numpy()[m])
    assert (full["signal"] != 0).sum() >= 5


def test_htf_trend_visible_only_after_htf_close():
    df = _rand_hourly(800)
    tr = htf_trend_on(df)
    # changing the last hour of a 4h bucket must not change the trend seen by earlier hours of that bucket
    df2 = df.copy(); df2.iloc[-1, df2.columns.get_loc("close")] *= 1.5
    np.testing.assert_array_equal(tr.iloc[:-4].to_numpy(), htf_trend_on(df2).iloc[:-4].to_numpy())
    assert wilder_atr(df).notna().sum() > 700


def test_leadlag_detects_a_one_step_lag():
    from hl_scalper.venues.nobitex.leadlag import beta_by_lag, catch_up, xcorr
    rng = np.random.default_rng(3)
    idx = pd.date_range("2026-01-01", periods=5000, freq="min", tz="UTC")
    ref = pd.Series(rng.normal(0, 0.002, len(idx)), index=idx)
    tgt = 0.5 * ref + 0.4 * ref.shift(1).fillna(0) + pd.Series(rng.normal(0, 0.0005, len(idx)), index=idx)
    xc = xcorr(ref, tgt)
    assert xc.idxmax() == 0 and xc[1] > 0.4 and abs(xc[-1]) < 0.05
    b = beta_by_lag(ref, tgt)
    assert b[0] == pytest.approx(0.5, abs=0.03) and b[1] == pytest.approx(0.4, abs=0.03)
    cu = catch_up(ref, np.exp(tgt.cumsum()), 0.004, 1)
    assert len(cu) > 0 and cu["tgt_follow"].mean() > 0


def test_folds_and_gate_metrics_on_synthetic_trend():
    from hl_scalper.venues.nobitex.evaluate import evaluate, folds_30d
    f = folds_30d(pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2025-04-01", tz="UTC"))
    assert len(f) == 3 and f[0][1] == f[1][0]
    df = _rand_hourly(4000)
    m = evaluate(df, n1_trend_signals(df), default_costs("BTCUSDT", 2.5), SwingConfig(), "2024-02-01", "2024-06-01")
    assert {"trades", "exp_r", "t_stat", "pos_fold_frac", "regimes_pos", "max_dd_pct", "stress_exp_r", "passed"} <= set(m)
    assert m["trades"] > 0 and m["stress_exp_r"] < m["exp_r"]  # stressed costs can only hurt
