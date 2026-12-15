"""H11: funding carry (delta-neutral: short perp + long spot) evaluated with the experiment gate.

A carry position does not have a 3:1 TP/SL, so the R framework is adapted (documented in the H11 pre-registration):
  * return unit = fraction of ONE leg's notional (perp short notional == spot long notional, delta-neutral);
  * 1R := 1 % of leg notional (the live SL cap), so "net exp R" = mean episode net return / 1 %;
  * one "trade" = one carry episode (entry -> exit); an episode belongs to the fold of its exit;
  * a fold's net result = funding received in the fold minus the costs of entry/exit events in the fold;
  * account: capital split 50/50 (spot leg / perp margin at 1x), so account return = 0.5 x return on leg notional.
Funding is the only P&L: the hedge is assumed perfect (basis change ignored; see ``basis_pnl`` for a sensitivity).
No look-ahead: the decision at settlement k uses funding rates up to and including k and takes effect for k+1.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .experiment import FEE_MODELS, GATE, t_stat

R_UNIT = 0.01            # 1R = 1 % of leg notional
ACCOUNT_FRAC = 0.5       # account return = 0.5 x return on leg notional
SETTLEMENTS_PER_YEAR = 3 * 365


@dataclass(frozen=True)
class CarryParams:
    name: str
    lookback: int | None = None   # trailing settlements averaged (None = always-on benchmark)
    enter_apr: float | None = None
    exit_apr: float | None = None


def leg_cost(model: str, slippage_bps: float = 0.5, mult: float = 1.0) -> float:
    """Cost of one leg (fee + slippage) as a fraction of notional. Maker model: all four legs maker (optimistic)."""
    fm = FEE_MODELS[model]
    rate = fm.fees.maker if fm.entry_mode == "maker" else fm.fees.taker
    return (rate + slippage_bps / 1e4) * mult


def simulate_carry(rates: pd.Series, p: CarryParams, start, end, cost_leg: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returns (ledger per settlement in [start, end], episodes). ``rates`` = funding per 8h settlement (fraction)."""
    start, end = pd.Timestamp(start), pd.Timestamp(end)
    idx = rates.index
    vals = rates.to_numpy(float)
    L = p.lookback or 1
    sel = np.where((idx >= start) & (idx < end))[0]
    if len(sel) == 0:
        return pd.DataFrame(columns=["funding", "cost", "pos"]), pd.DataFrame(columns=["entry", "exit", "funding", "cost", "ret", "n"])
    csum = np.concatenate([[0.0], np.cumsum(vals)])
    pos = False
    rows, eps = [], []
    cur = None
    for j, k in enumerate(sel):
        fund = vals[k] if pos else 0.0
        cost = 0.0
        if pos:
            cur["funding"] += fund
            cur["n"] += 1
        last = j == len(sel) - 1
        if k + 1 >= L:
            apr = (csum[k + 1] - csum[k + 1 - L]) / L * SETTLEMENTS_PER_YEAR
        else:
            apr = np.nan
        if p.lookback is None:
            want = True
        elif not pos:
            want = bool(apr > p.enter_apr)
        else:
            want = not (apr < p.exit_apr)
        if last:
            want = False   # forced flat at the end of the OOS span
        if want and not pos:
            pos, cost = True, 2 * cost_leg
            cur = {"entry": idx[k], "funding": 0.0, "cost": cost, "n": 0}
        elif pos and not want:
            pos, cost = False, 2 * cost_leg
            cur["cost"] += cost
            cur["exit"] = idx[k]
            cur["ret"] = cur["funding"] - cur["cost"]
            eps.append(cur)
            cur = None
        rows.append((idx[k], fund, cost, pos))
    led = pd.DataFrame(rows, columns=["t", "funding", "cost", "pos"]).set_index("t")
    return led, pd.DataFrame(eps, columns=["entry", "exit", "funding", "cost", "ret", "n"])


def _fold_of(ts: pd.Timestamp, folds) -> int | None:
    for i, f in enumerate(folds):
        if f.test_start <= ts < f.test_end:
            return i
    return None


def evaluate_carry(led: pd.DataFrame, eps: pd.DataFrame, folds, regimes: dict, stress_exp: float | None) -> dict:
    n = len(eps)
    ep_r = (eps["ret"] / R_UNIT).to_numpy() if n else np.array([])
    fold_net = {}
    for i, f in enumerate(folds):
        seg = led.loc[(led.index >= f.test_start) & (led.index < f.test_end)]
        fold_net[str(f.test_start.date())] = float((seg["funding"] - seg["cost"]).sum() / R_UNIT)
    fv = np.array(list(fold_net.values()))
    pos_fold_frac = float((fv > 0).mean()) if len(fv) else 0.0
    reg_r: dict[str, list] = {"bull": [], "bear": [], "range": []}
    for k, v in fold_net.items():
        reg_r[regimes[k]].append(v)
    reg_exp = {k: (float(np.mean(v)) if v else None) for k, v in reg_r.items()}  # mean fold net R per regime
    regimes_pos = sum(1 for v in reg_exp.values() if v is not None and v > 0)
    net = (led["funding"] - led["cost"]) * ACCOUNT_FRAC
    eq = 100.0 * np.cumprod(1.0 + net.to_numpy()) if len(net) else np.array([100.0])
    eq = np.concatenate([[100.0], eq])
    maxdd = float(((eq / np.maximum.accumulate(eq)) - 1).min() * 100)
    daily = net.resample("1D").sum() if len(net) else net
    sharpe = float(daily.mean() / daily.std(ddof=1) * np.sqrt(365)) if len(daily) > 2 and daily.std(ddof=1) > 0 else None
    t_daily = float(daily.mean() / daily.std(ddof=1) * np.sqrt(len(daily))) if sharpe is not None else None
    days = len(daily)
    m = {
        "trades": n, "trades_per_day": round(n / max(days, 1), 4),
        "win_rate": float((ep_r > 0).mean()) if n else None,
        "exp_r": float(ep_r.mean()) if n else None,
        "gross_exp_r": float(eps["funding"].mean() / R_UNIT) if n else None,
        "t_stat": t_stat(ep_r) if n else None,
        "pos_fold_frac": pos_fold_frac, "folds": len(fv), "regimes_pos": regimes_pos, "regime_exp": reg_exp,
        "max_dd_pct": maxdd, "stress_exp_r": stress_exp, "missed_fill_pct": 0.0, "avg_sl_pct": None,
        "avg_hold_h": float(eps["n"].mean() * 8) if n else None,
        "fee_r": float(eps["cost"].mean() / R_UNIT) if n else None,
        "fold_t": t_stat(fv), "fold_net_r": fold_net,
        "in_market_pct": float(led["pos"].mean() * 100) if len(led) else 0.0,
        "acct_ret_ann_pct": float(net.sum() / max(days, 1) * 365 * 100),
        "daily_sharpe": sharpe, "daily_t": t_daily,
    }
    m.update(GATE.evaluate(m))
    return m


def basis_pnl(premium_1h: pd.Series, led: pd.DataFrame) -> float:
    """Sensitivity: P&L (fraction of leg notional) of the basis (perp premium) change of a short-perp/long-spot hedge,
    summed over the hours the position was held (position state taken at each settlement, held until the next)."""
    if led.empty:
        return 0.0
    pos = led["pos"].shift(1, fill_value=False)   # held over the interval ending at this settlement
    prev_t = led.index.to_series().shift(1)
    total = 0.0
    for t, p0 in zip(led.index[pos.to_numpy()], prev_t[pos.to_numpy()]):
        a = premium_1h.asof(p0)
        b = premium_1h.asof(t)
        if pd.notna(a) and pd.notna(b):
            total += -(b - a)    # short perp gains when the premium falls
    return float(total)
