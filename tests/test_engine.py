import math

import pandas as pd
import pytest
from conftest import make_bars, make_signals

from hl_scalper.backtest import FEE_SCHEMES, ExecConfig, RiskConfig, run_backtest
from hl_scalper.backtest.engine import liq_distance, round_px

NOSLIP = ExecConfig(slippage_bps=0.0, sl_extra_slippage_bps=0.0, max_hold_bars=None)
RISK = RiskConfig(max_dd_halt=None, cooldown_bars_after_loss=0)
P = 40_000.0


def bars_with(path):
    """Flat bars, then the given path rows starting at index 2."""
    rows = [(P, P + 1, P - 1, P)] * 2 + path + [(P, P + 1, P - 1, P)] * 5
    return make_bars(rows)


def test_tp_is_exactly_3r_and_entry_next_open():
    df = bars_with([(P, P, P, P), (P, P * 1.016, P, P * 1.015)])
    sig = make_signals(df, {1: 1}, sl=0.005)
    r = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, RISK)
    t = r.trades.iloc[0]
    assert t.entry_time == df.index[2] and t.entry == P
    assert t.tp_px == round_px(P * 1.015) and t.sl_px == round_px(P * 0.995)
    assert t.reason == "tp" and t.r == pytest.approx(3.0, rel=1e-3)


def test_sl_first_when_both_hit_in_same_bar():
    df = bars_with([(P, P, P, P), (P, P * 1.02, P * 0.99, P)])
    sig = make_signals(df, {1: 1}, sl=0.005)
    t = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, RISK).trades.iloc[0]
    assert t.reason == "sl" and t.r == pytest.approx(-1.0, rel=1e-3)


def test_gap_through_stop_fills_at_open():
    df = bars_with([(P, P, P, P), (P * 0.99, P * 0.99, P * 0.985, P * 0.986)])
    sig = make_signals(df, {1: 1}, sl=0.005)
    t = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, RISK).trades.iloc[0]
    assert t.reason == "sl" and t.exit == pytest.approx(P * 0.99) and t.r < -1.9


def test_short_side_and_fees():
    df = bars_with([(P, P, P, P), (P, P, P * 0.984, P * 0.985)])
    sig = make_signals(df, {1: -1}, sl=0.005)
    r = run_backtest(df, sig, FEE_SCHEMES["hl"], NOSLIP, RISK)
    t = r.trades.iloc[0]
    assert t.reason == "tp"
    exp_fee = t.notional * 0.00045 + t["size"] * t.exit * 0.00045
    assert t.fee == pytest.approx(exp_fee) and t.pnl == pytest.approx(t.gross - exp_fee)


def test_sizing_risk_step_and_cap():
    df = bars_with([(P, P, P, P), (P, P, P, P)])
    sig = make_signals(df, {1: 1}, sl=0.0025)
    t = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, RISK).trades.iloc[0]
    # 0.5% of $100 = $0.50 risk at 0.25% -> $200 notional = 0.005 BTC
    assert t["size"] == pytest.approx(0.005)
    assert abs(t["size"] / 1e-5 - round(t["size"] / 1e-5)) < 1e-6
    big = RiskConfig(max_dd_halt=None, risk_per_trade=0.05)  # wants $2000 notional, cap = 5x equity = $500
    t2 = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, big).trades.iloc[0]
    assert t2.notional <= 500 + 1e-6


def test_min_notional_rejects():
    df = bars_with([(P, P, P, P)])
    sig = make_signals(df, {1: 1}, sl=0.01)
    r = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, RISK, initial_equity=1.5)
    assert r.trades.empty and r.rejections["below_min_notional"] == 1


def test_sl_band_and_liq_check():
    df = bars_with([(P, P, P, P)])
    for sl in (0.001, 0.02):
        r = run_backtest(df, make_signals(df, {1: 1}, sl=sl), FEE_SCHEMES["zero"], NOSLIP, RISK)
        assert r.trades.empty and r.rejections["sl_out_of_range"] == 1
    assert liq_distance(20, 0.0125, 1) == pytest.approx(0.0375 / 0.9875)
    tight = RiskConfig(max_dd_halt=None, leverage=40, sl_max=0.02)  # liq ~1.25%: 3x0.5% fails
    r = run_backtest(df, make_signals(df, {1: 1}, sl=0.005), FEE_SCHEMES["zero"], NOSLIP, tight)
    assert r.rejections["liq_too_close"] == 1


def test_one_position_at_a_time():
    rows = [(P, P + 1, P - 1, P)] * 30
    df = make_bars(rows)
    sig = make_signals(df, {1: 1, 3: 1, 5: -1}, sl=0.005)
    r = run_backtest(df, sig, FEE_SCHEMES["zero"], NOSLIP, RISK)
    assert len(r.trades) == 1 and r.trades.iloc[0].reason == "timeout"


def test_daily_stop_after_minus_8r():
    # alternating: entry then immediate stop-out bar, many times in one day
    rows = []
    for _ in range(12):
        rows += [(P, P + 1, P - 1, P), (P, P, P * 0.99, P)]
    rows += [(P, P + 1, P - 1, P)] * 3
    df = make_bars(rows)
    at = {2 * i: 1 for i in range(12)}
    risk = RiskConfig(max_dd_halt=None, cooldown_bars_after_loss=0, pause_after_consec_losses=0,
                      stop_day_after_consec_losses=99, weekly_stop_pct=None)
    r = run_backtest(df, make_signals(df, at, sl=0.005), FEE_SCHEMES["zero"], NOSLIP, risk)
    assert len(r.trades) == 8 and r.rejections["daily_stop"] >= 1


def test_pause_after_consecutive_losses():
    rows = []
    for _ in range(8):
        rows += [(P, P + 1, P - 1, P), (P, P, P * 0.99, P)]
    rows += [(P, P + 1, P - 1, P)] * 3
    df = make_bars(rows)
    at = {2 * i: 1 for i in range(8)}
    risk = RiskConfig(max_dd_halt=None, cooldown_bars_after_loss=0, pause_after_consec_losses=6,
                      pause_minutes=30, weekly_stop_pct=None)
    r = run_backtest(df, make_signals(df, at, sl=0.005), FEE_SCHEMES["zero"], NOSLIP, risk)
    assert len(r.trades) == 6 and r.rejections["pause"] >= 1


def test_maker_entry_needs_trade_through_and_no_tp_on_fill_bar():
    # limit at P; next bar low == P (touch only) -> not filled
    df = bars_with([(P + 5, P + 10, P, P + 5), (P + 5, P + 10, P, P + 5), (P + 5, P + 10, P, P + 5)])
    mk = ExecConfig(entry_mode="maker", tp_mode="maker", slippage_bps=0, sl_extra_slippage_bps=0)
    r = run_backtest(df, make_signals(df, {1: 1}), FEE_SCHEMES["hl"], mk, RISK)
    assert r.trades.empty and r.rejections["maker_not_filled"] == 1
    # trade-through and a huge up-move in the same bar: TP must not be credited on fill bar
    df2 = bars_with([(P + 5, P * 1.03, P - 5, P * 1.02), (P * 1.02, P * 1.021, P * 1.019, P * 1.02)])
    t = run_backtest(df2, make_signals(df2, {1: 1}), FEE_SCHEMES["hl"], mk, RISK).trades.iloc[0]
    assert t.entry_liq == "maker" and t.entry_time == df2.index[2] and t.exit_time > df2.index[2]


def test_round_px():
    assert round_px(43061.47) == 43061.0
    assert round_px(123.456) == 123.46
    assert round_px(0.0123456) == 0.012346


def test_maker_limit_px_column_requires_trade_through():
    from conftest import make_bars
    from hl_scalper.backtest import FEE_SCHEMES, ExecConfig, RiskConfig, run_backtest
    import numpy as np
    rows = [(100_000, 100_050, 99_950, 100_000)] * 3 + [(100_000, 100_020, 99_800, 99_900)] + [(99_900, 101_600, 99_850, 101_550)] * 3
    df = make_bars(rows)
    sig = pd.DataFrame({"signal": 0, "sl_pct": 0.005, "limit_px": np.nan}, index=df.index)
    sig.iloc[2, 0] = 1; sig.iloc[2, 2] = 99_850.0
    ec = ExecConfig(entry_mode="maker", tp_mode="maker", maker_ttl_bars=3)
    r = run_backtest(df, sig, FEE_SCHEMES["zero"], ec, RiskConfig(max_dd_halt=None))
    t = r.trades.iloc[0]
    assert t.entry == 99_850.0 and t.entry_liq == "maker"           # filled at the limit, bar 3 traded through it
    sig.iloc[2, 2] = 99_700.0                                       # never traded through -> missed
    r2 = run_backtest(df, sig, FEE_SCHEMES["zero"], ec, RiskConfig(max_dd_halt=None))
    assert r2.trades.empty and r2.rejections["maker_not_filled"] == 1
