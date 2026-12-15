import numpy as np
import pandas as pd

from hl_scalper.research import carry as C
from hl_scalper.research.walkforward import Fold


def _rates(vals, start="2024-01-01"):
    idx = pd.date_range(start, periods=len(vals), freq="8h", tz="UTC")
    return pd.Series(vals, index=idx)


def test_leg_cost_models():
    assert abs(C.leg_cost("hl_taker") - (0.00045 + 0.00005)) < 1e-12
    assert abs(C.leg_cost("hl_maker") - (0.00015 + 0.00005)) < 1e-12
    assert abs(C.leg_cost("perpx_taker", mult=1.5) - 1.5 * (0.00145 + 0.00005)) < 1e-12


def test_always_on_single_episode_earns_funding_minus_four_legs():
    r = _rates([0.0001] * 30)
    led, eps = C.simulate_carry(r, C.CarryParams("always"), r.index[0], r.index[-1] + pd.Timedelta(hours=1), 0.0005)
    assert len(eps) == 1
    # entry after settlement 0, earns settlements 1..29 (29), forced flat at the last one
    assert abs(eps["funding"].iloc[0] - 29 * 0.0001) < 1e-12
    assert abs(eps["cost"].iloc[0] - 4 * 0.0005) < 1e-12
    assert abs(led["funding"].sum() - eps["funding"].iloc[0]) < 1e-12


def test_threshold_has_no_lookahead_and_hysteresis():
    # funding jumps from 0 to high at index 10: the entry cannot come before the jump is observed
    vals = [0.0] * 10 + [0.0005] * 10 + [0.0] * 10
    r = _rates(vals)
    p = C.CarryParams("thr", lookback=1, enter_apr=0.15, exit_apr=0.05)
    led, eps = C.simulate_carry(r, p, r.index[0], r.index[-1] + pd.Timedelta(hours=1), 0.0)
    assert len(eps) == 1
    assert eps["entry"].iloc[0] == r.index[10]          # decided at settlement 10, earns from 11
    assert eps["exit"].iloc[0] == r.index[20]           # rate 0 observed at 20 -> exit
    assert abs(eps["funding"].iloc[0] - 9 * 0.0005) < 1e-12   # settlements 11..19 (20 pays 0)


def test_lookback_averaging_and_flat_when_low():
    r = _rates([0.0001] * 40)  # 10.95 % apr
    p = C.CarryParams("thr", lookback=9, enter_apr=0.15, exit_apr=0.05)
    led, eps = C.simulate_carry(r, p, r.index[0], r.index[-1] + pd.Timedelta(hours=1), 0.0005)
    assert eps.empty and led["funding"].sum() == 0 and not led["pos"].any()


def test_evaluate_carry_gate_fields():
    r = _rates([0.0003] * 90, "2024-01-01")
    start, end = r.index[0], r.index[-1] + pd.Timedelta(hours=1)
    folds = [Fold(start, start, start, start + pd.Timedelta(days=15)), Fold(start, start, start + pd.Timedelta(days=15), end)]
    regimes = {str(f.test_start.date()): "range" for f in folds}
    led, eps = C.simulate_carry(r, C.CarryParams("always"), start, end, 0.0005)
    m = C.evaluate_carry(led, eps, folds, regimes, stress_exp=1.0)
    assert m["trades"] == 1 and m["folds"] == 2
    assert abs(m["exp_r"] - (89 * 0.0003 - 0.002) / 0.01) < 1e-9
    assert m["checks"]["trades"] is False          # < 150 episodes -> strict item 2 fails
    assert m["max_dd_pct"] <= 0 and np.isfinite(m["in_market_pct"])


def test_basis_pnl_sign():
    r = _rates([0.0001] * 10)
    led, _ = C.simulate_carry(r, C.CarryParams("always"), r.index[0], r.index[-1] + pd.Timedelta(hours=1), 0.0)
    prem = pd.Series(np.linspace(0.001, 0.0, 100), index=pd.date_range(r.index[0], periods=100, freq="1h", tz="UTC"))
    assert C.basis_pnl(prem, led) > 0   # premium falling helps short-perp / long-spot
