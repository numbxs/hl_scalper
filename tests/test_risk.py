import json
import math

import pytest

from hl_scalper.backtest.config import RiskConfig
from hl_scalper.risk import RiskManager, liq_distance, position_size

D = 1440
MON = 20_458 * D  # 2026-01-05 (a Monday) 00:00 UTC in epoch minutes


def test_fixed_fractional_size_is_half_percent_at_stop():
    size, capped = position_size(100.0, 100_000.0, 0.005, RiskConfig())
    assert not capped
    assert size == pytest.approx(0.001)                 # $0.50 / ($100k * 0.5%)
    assert size * 100_000 * 0.005 <= 0.5 + 1e-9         # never risks more than 0.5 %


def test_size_rounds_down_to_step():
    size, _ = position_size(100.0, 97_000.0, 0.0043, RiskConfig())
    assert math.isclose(size / 1e-5, round(size / 1e-5), abs_tol=1e-6)
    assert size * 97_000 * 0.0043 <= 0.5


def test_notional_cap_5x_equity():
    rm = RiskManager(RiskConfig(sl_min=0.0005))
    d = rm.check_entry(MON, MON + 1, 1, 100_000.0, 0.0005)  # 0.05 % stop would want 10x notional
    assert d.ok and d.capped
    assert d.notional <= 5 * 100.0 + 1e-6
    assert rm.rejections["capped_notional"] == 1


def test_sl_band_and_min_notional():
    rm = RiskManager()
    assert rm.check_entry(MON, MON + 1, 1, 100_000, 0.002).reason == "sl_out_of_range"
    assert rm.check_entry(MON, MON + 1, 1, 100_000, 0.011).reason == "sl_out_of_range"
    assert rm.check_entry(MON, MON + 1, 1, 100_000, float("nan")).reason == "sl_out_of_range"
    small = RiskManager(RiskConfig(initial_equity=10.0))
    assert small.check_entry(MON, MON + 1, 1, 100_000, 0.01).reason == "below_min_notional"


def test_liquidation_distance_rule():
    # 20x isolated, mmr 1.25 %: ~3.8 % long / 3.7 % short -> SL <= ~1.23 % passes 3x rule
    assert liq_distance(20, 0.0125, 1) == pytest.approx(0.0375 / 0.9875)
    assert liq_distance(20, 0.0125, -1) == pytest.approx(0.0375 / 1.0125)
    rm = RiskManager(RiskConfig(sl_max=0.02))
    assert rm.check_entry(MON, MON + 1, -1, 100_000, 0.0125).reason == "liq_too_close"
    assert rm.check_entry(MON, MON + 1, -1, 100_000, 0.012).ok
    rm40 = RiskManager(RiskConfig(leverage=40))
    assert rm40.check_entry(MON, MON + 1, 1, 100_000, 0.005).reason == "liq_too_close"


def test_daily_stop_at_minus_8r_and_resets_next_day():
    rm = RiskManager(RiskConfig(stop_day_after_consec_losses=99, pause_after_consec_losses=0))
    t = MON + 60
    for i in range(8):
        assert rm.check_entry(t, t + 1, 1, 100_000, 0.005).ok
        ev = rm.on_close(t + 5, -0.5, -1.0)
        t += 10
    assert any(e.startswith("daily_stop") for e in ev)
    assert rm.check_entry(t, t + 1, 1, 100_000, 0.005).reason == "daily_stop"
    assert rm.status(t)["day_risk_used_pct"] == 100.0
    nxt = MON + D + 10
    assert rm.check_entry(nxt, nxt + 1, 1, 100_000, 0.005).ok


def test_cooldown_pause_and_consecutive_loss_day_stop():
    rm = RiskManager(RiskConfig(daily_stop_r=-99))
    t = MON + 100
    rm.on_close(t, -0.5, -1.0)
    assert rm.check_entry(t + 1, t + 2, 1, 100_000, 0.005).reason == "cooldown"
    assert rm.check_entry(t + 2, t + 3, 1, 100_000, 0.005).ok
    for k in range(5):  # losses 2..6 -> pause 30 min after the 6th
        t += 3
        rm.on_close(t, -0.5, -1.0)
    assert rm.check_entry(t + 5, t + 6, 1, 100_000, 0.005).reason == "pause"
    assert rm.check_entry(t + 30, t + 31, 1, 100_000, 0.005).ok
    for k in range(4):  # losses 7..10 -> day stop
        t += 40
        ev = rm.on_close(t, -0.5, -1.0)
    assert "day_stop_after_10_losses" in ev
    assert rm.check_entry(t + 60, t + 61, 1, 100_000, 0.005).reason == "daily_stop"


def test_weekly_stop_and_drawdown_halt():
    rm = RiskManager(RiskConfig(daily_stop_r=-999, stop_day_after_consec_losses=999, pause_after_consec_losses=0))
    rm.check_entry(MON, MON + 1, 1, 100_000, 0.005)
    ev = rm.on_close(MON + 10, -10.5, -21.0)
    assert "weekly_stop" in ev
    assert rm.check_entry(MON + D * 2, MON + D * 2 + 1, 1, 100_000, 0.005).reason == "weekly_stop"
    nxt = MON + 7 * D + 5
    assert rm.check_entry(nxt, nxt + 1, 1, 100_000, 0.005).ok
    ev = rm.on_close(nxt + 10, -10.0, -20.0)
    assert "drawdown_halt" in ev and rm.s.halted
    assert rm.check_entry(nxt + 9 * D, nxt + 9 * D + 1, 1, 100_000, 0.005).reason == "halted"


def test_state_roundtrip_json():
    rm = RiskManager()
    rm.check_entry(MON, MON + 1, 1, 100_000, 0.005)
    rm.on_close(MON + 5, -0.5, -1.0)
    st = json.loads(json.dumps(rm.to_state()))
    rm2 = RiskManager.from_state(st)
    assert rm2.status(MON + 6) == rm.status(MON + 6)
    assert rm2.check_entry(MON + 6, MON + 7, 1, 100_000, 0.005).reason == "cooldown"
