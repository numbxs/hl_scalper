"""Candidate BTC 1m–5m scalping signals from research/plan.md §6.

Each function returns a DataFrame aligned to ``fx.df`` with ``signal`` in {-1,0,1} and
``sl_pct`` (TP is always rr * sl in the engine). Parameter grids are intentionally small
to limit overfitting in walk-forward selection.
"""
from __future__ import annotations

import itertools
from dataclasses import dataclass
from typing import Callable

import numpy as np
import pandas as pd

from .indicators import Features, atr_stop

DAY = 1440


def _out(fx: Features, long_c: pd.Series, short_c: pd.Series, sl: pd.Series) -> pd.DataFrame:
    sig = np.where(long_c.fillna(False).to_numpy(), 1, 0) - np.where(short_c.fillna(False).to_numpy(), 1, 0)
    return pd.DataFrame({"signal": sig.astype(np.int8), "sl_pct": sl.to_numpy()}, index=fx.df.index)


def squeeze_breakout(fx: Features, n: int = 20, q: float = 0.2, vol_mult: float = 2.0, k: float = 3.0):
    """Bollinger squeeze (band width in the bottom q of the last 2 days) then a close outside
    the previous bar's band on above-average volume."""
    c = fx.c
    mid, sd = fx.sma("close", n), fx.std("close", n)
    width = 4 * sd / mid
    wq = fx.rolling_quantile(f"bbw{n}", width, 2 * DAY, q)
    squeeze = (width <= wq).astype(float).rolling(5, min_periods=1).max().shift(1) > 0
    vol_ok = fx.df["volume"] > vol_mult * fx.sma("volume", n).shift(1)
    up, lo = (mid + 2 * sd).shift(1), (mid - 2 * sd).shift(1)
    return _out(fx, squeeze & vol_ok & (c > up), squeeze & vol_ok & (c < lo), atr_stop(fx, k))


def flow_momentum(fx: Features, w: int = 5, z: float = 2.5, k: float = 3.0):
    """Taker-flow imbalance spike (z-score vs the last day) aligned with the w-bar return;
    fires on the crossing bar only."""
    imb = fx.flow_imbalance(w)
    iz = fx.zscore(f"imb{w}", imb, DAY)
    ret = fx.c / fx.c.shift(w) - 1
    long_c = (iz > z) & (iz.shift(1) <= z) & (ret > 0)
    short_c = (iz < -z) & (iz.shift(1) >= -z) & (ret < 0)
    return _out(fx, long_c, short_c, atr_stop(fx, k))


def mean_reversion(fx: Features, n: int = 60, z: float = 3.0, k: float = 3.0, er_max: float = 0.3):
    """Fade stretched moves (price z-score vs EMA, RSI(2) extreme) in non-trending regimes
    (60-bar efficiency ratio below er_max)."""
    dev = fx.c - fx.ema(n)
    zz = dev / fx.std("close", n)
    rsi2 = fx.rsi(2)
    calm = fx.efficiency_ratio(60) < er_max
    long_c = (zz < -z) & (zz.shift(1) >= -z) & (rsi2 < 10) & calm
    short_c = (zz > z) & (zz.shift(1) <= z) & (rsi2 > 90) & calm
    return _out(fx, long_c, short_c, atr_stop(fx, k))


def stoprun_fade(fx: Features, q: float = 0.99, wick: float = 0.6, vol_mult: float = 3.0, buf: float = 0.0005):
    """Fade a range/volume climax bar with a long rejection wick; stop just beyond the wick."""
    df = fx.df
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    rng = (h - l)
    rq = fx.rolling_quantile("rng", rng / c, DAY, q)
    big = (rng / c) > rq
    vol_ok = df["volume"] > vol_mult * fx.sma("volume", 60).shift(1)
    lw = (np.minimum(o, c) - l) / rng.replace(0, np.nan)
    uw = (h - np.maximum(o, c)) / rng.replace(0, np.nan)
    long_c = big & vol_ok & (lw > wick)
    short_c = big & vol_ok & (uw > wick)
    sl_long = (c - l) / c + buf
    sl_short = (h - c) / c + buf
    sl = pd.Series(np.where(long_c, sl_long, sl_short), index=df.index).clip(lower=0.0025)
    sl = sl.where(sl <= 0.010)  # wick too large for the allowed stop -> NaN -> rejected
    return _out(fx, long_c, short_c, sl)


SESSIONS_MIN = (0, 7 * 60, 13 * 60 + 30)  # Asia (00:00), Europe (07:00), US cash open (13:30 UTC)


def session_breakout(fx: Features, or_min: int = 30, window: int = 120, k: float = 3.0, trend_n: int | None = 240):
    """Opening-range breakout after session opens; first close beyond the range only,
    optional EMA trend filter."""
    df = fx.df
    mins = (df.index.as_unit("ns").asi8 // 60_000_000_000)
    day = mins // DAY
    mod = mins % DAY
    starts = np.array(SESSIONS_MIN)
    sidx = np.searchsorted(starts, mod, side="right") - 1
    since = mod - starts[sidx]
    key = pd.Series(day * 10 + sidx, index=df.index)
    in_or = pd.Series(since < or_min, index=df.index)
    orh = df["high"].where(in_or).groupby(key).transform("max")
    orl = df["low"].where(in_or).groupby(key).transform("min")
    active = pd.Series((since >= or_min) & (since < or_min + window), index=df.index)
    c = fx.c
    up_c = active & (c > orh)
    dn_c = active & (c < orl)
    first_up = up_c & (up_c.astype(int).groupby(key).cumsum() == 1)
    first_dn = dn_c & (dn_c.astype(int).groupby(key).cumsum() == 1)
    if trend_n:
        e = fx.ema(trend_n)
        first_up &= c > e
        first_dn &= c < e
    return _out(fx, first_up, first_dn, atr_stop(fx, k))


def random_baseline(fx: Features, p: float = 0.02, k: float = 3.0, seed: int = 7):
    """No-edge control: random entries with probability p per bar, random side."""
    rng = np.random.default_rng(seed)
    n = len(fx.df)
    fire = rng.random(n) < p
    side = rng.random(n) < 0.5
    long_c = pd.Series(fire & side, index=fx.df.index)
    short_c = pd.Series(fire & ~side, index=fx.df.index)
    return _out(fx, long_c, short_c, atr_stop(fx, k))


@dataclass(frozen=True)
class Strategy:
    name: str
    fn: Callable
    grid: dict

    def param_sets(self) -> list[dict]:
        keys = list(self.grid)
        return [dict(zip(keys, v)) for v in itertools.product(*(self.grid[k] for k in keys))]


STRATEGIES: dict[str, Strategy] = {s.name: s for s in [
    Strategy("squeeze_breakout", squeeze_breakout,
             {"n": [20, 60], "q": [0.1, 0.25], "vol_mult": [1.5, 3.0], "k": [3.0, 6.0]}),
    Strategy("flow_momentum", flow_momentum,
             {"w": [5, 15, 60], "z": [2.0, 3.0], "k": [3.0, 6.0]}),
    Strategy("mean_reversion", mean_reversion,
             {"n": [30, 120], "z": [2.5, 3.5], "k": [3.0, 6.0], "er_max": [0.3]}),
    Strategy("stoprun_fade", stoprun_fade,
             {"q": [0.97, 0.995], "wick": [0.5, 0.65], "vol_mult": [2.0, 4.0], "buf": [0.0005]}),
    Strategy("session_breakout", session_breakout,
             {"or_min": [15, 30], "window": [60, 180], "k": [3.0, 6.0], "trend_n": [None, 240]}),
    Strategy("random_baseline", random_baseline, {"p": [0.02], "k": [3.0, 6.0]}),
]}
