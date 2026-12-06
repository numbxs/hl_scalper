"""Microstructure scalp signals on 1-minute order-flow bars (Binance USD-M aggTrades,
bookDepth, metrics — see ``data/binance_flow.py``). All features are causal: a value at bar t
uses only information available at t's close.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .indicators import Features, atr_stop
from .strategies import Strategy, _out, mean_reversion, random_baseline

DAY = 1440


def _z(fx: Features, key: str, s: pd.Series, n: int = DAY) -> pd.Series:
    return fx.zscore(key, s, n)


def flow_imb(fx: Features, w: int) -> pd.Series:
    df = fx.df
    b = df["buy_notional"].rolling(w, min_periods=w).sum()
    s = df["sell_notional"].rolling(w, min_periods=w).sum()
    return fx._memo(("fimb", w), lambda: (b - s) / (b + s).replace(0, np.nan))


def cvd(fx: Features) -> pd.Series:
    return fx._memo("cvd", lambda: (fx.df["buy_notional"] - fx.df["sell_notional"]).cumsum())


def obi(fx: Features, level: str = "0.2") -> pd.Series:
    """Order-book imbalance within +-level% of mid: (bid notional - ask notional) / total."""
    df = fx.df
    b, a = df[f"depth_b{level}"], df[f"depth_a{level}"]
    return fx._memo(("obi", level), lambda: ((b - a) / (b + a)).ffill(limit=3))


def oi_change(fx: Features, w: int) -> pd.Series:
    oi = fx.df["sum_open_interest_value"].ffill()
    return fx._memo(("doi", w), lambda: oi / oi.shift(w) - 1)


# --------------------------------------------------------------------------------------------
def burst_follow(fx: Features, z: float = 3.0, w: int = 3, k: float = 3.0):
    """Aggressive 1-second bursts + sweeps (net buy minus sell, z-scored) aligned with the
    w-bar return: follow the aggressor."""
    df = fx.df
    net = (df["max1s_buy"] - df["max1s_sell"]) + (df["sweep_buy"] - df["sweep_sell"])
    nz = _z(fx, "burst", net.rolling(w, min_periods=1).sum())
    ret = fx.c / fx.c.shift(w) - 1
    long_c = (nz > z) & (nz.shift(1) <= z) & (ret > 0)
    short_c = (nz < -z) & (nz.shift(1) >= -z) & (ret < 0)
    return _out(fx, long_c, short_c, atr_stop(fx, k))


def sweep_fade(fx: Features, z: float = 4.0, wick: float = 0.4, oi_drop: float = 0.0, buf: float = 0.0005):
    """Liquidation-like sweep: a one-sided sweep spike (z) with open interest falling and a
    rejection wick -> fade it; stop beyond the extreme."""
    df = fx.df
    o, h, l, c = df["open"], df["high"], df["low"], df["close"]
    rng = (h - l).replace(0, np.nan)
    zs = _z(fx, "sw_sell", df["sweep_sell"]); zb = _z(fx, "sw_buy", df["sweep_buy"])
    doi = oi_change(fx, 10)
    lw = (np.minimum(o, c) - l) / rng; uw = (h - np.maximum(o, c)) / rng
    long_c = (zs > z) & (lw > wick) & (doi <= -oi_drop)
    short_c = (zb > z) & (uw > wick) & (doi <= -oi_drop)
    sl = pd.Series(np.where(long_c, (c - l) / c + buf, (h - c) / c + buf), index=df.index).clip(lower=0.0025)
    return _out(fx, long_c, short_c, sl.where(sl <= 0.010))


def obi_flow(fx: Features, level: str = "0.2", obi_thr: float = 0.3, z: float = 2.0, w: int = 5, k: float = 3.0):
    """Book imbalance and trade-flow imbalance agree -> follow."""
    ob = obi(fx, level)
    fz = _z(fx, f"fimb{w}", flow_imb(fx, w))
    long_c = (ob > obi_thr) & (fz > z) & (fz.shift(1) <= z)
    short_c = (ob < -obi_thr) & (fz < -z) & (fz.shift(1) >= -z)
    return _out(fx, long_c, short_c, atr_stop(fx, k))


def cvd_divergence(fx: Features, n: int = 30, k: float = 3.0, min_rng: float = 0.002):
    """Absorption: price breaks its n-bar high but CVD does not (CVD below its n-bar high) ->
    short; mirror for lows. Requires the n-bar range to exceed min_rng."""
    c = fx.c; cv = cvd(fx)
    hh = fx.df["high"].rolling(n, min_periods=n).max().shift(1)
    ll = fx.df["low"].rolling(n, min_periods=n).min().shift(1)
    cvh = cv.rolling(n, min_periods=n).max().shift(1)
    cvl = cv.rolling(n, min_periods=n).min().shift(1)
    wide = (hh - ll) / c > min_rng
    short_c = wide & (c > hh) & (cv < cvh)
    long_c = wide & (c < ll) & (cv > cvl)
    return _out(fx, long_c, short_c, atr_stop(fx, k))


def oi_momentum(fx: Features, w: int = 5, ret_thr: float = 0.002, oi_thr: float = 0.002, k: float = 3.0):
    """New positioning: price and open interest rise together with buy flow (new longs) ->
    follow; mirror (price down, OI up, sell flow = new shorts)."""
    ret = fx.c / fx.c.shift(w) - 1
    doi = oi_change(fx, w)
    fi = flow_imb(fx, w)
    long_c = (ret > ret_thr) & (doi > oi_thr) & (fi > 0)
    short_c = (ret < -ret_thr) & (doi > oi_thr) & (fi < 0)
    first = lambda s: s & ~s.shift(1, fill_value=False)
    return _out(fx, first(long_c), first(short_c), atr_stop(fx, k))


def micro_features(fx: Features) -> pd.DataFrame:
    """Feature set for the meta-labeler (adds order-flow features to the candle set)."""
    from ..research.meta import features as base_features
    df = fx.df
    f = base_features(fx)
    for w in (1, 3, 5, 15, 60):
        f[f"fimb_{w}"] = flow_imb(fx, w)
    f["fimb_z5"] = _z(fx, "fimb5", flow_imb(fx, 5))
    f["cvd_slope_15"] = (cvd(fx) - cvd(fx).shift(15)) / df["volume"].rolling(15).sum().replace(0, np.nan) / fx.c
    for lvl in ("0.2", "1"):
        f[f"obi_{lvl}"] = obi(fx, lvl)
        f[f"obi_{lvl}_d5"] = obi(fx, lvl) - obi(fx, lvl).shift(5)
    tot = (df["buy_notional"] + df["sell_notional"]).replace(0, np.nan)
    f["lg_net"] = (df["lg100k_buy"] - df["lg100k_sell"]) / tot
    f["sweep_net"] = (df["sweep_buy"] - df["sweep_sell"]) / tot
    f["burst_z"] = _z(fx, "burst1", df["max1s_buy"] - df["max1s_sell"])
    f["sweep_z"] = _z(fx, "sweep_tot", df["sweep_buy"] + df["sweep_sell"])
    f["max_trade_rel"] = df["max_trade_notional"] / tot
    f["doi_5"] = oi_change(fx, 5); f["doi_30"] = oi_change(fx, 30)
    f["taker_ls"] = df["sum_taker_long_short_vol_ratio"]
    f["top_ls"] = df["sum_toptrader_long_short_ratio"]
    f["vwap_dev"] = (fx.c - df["vwap"]) / fx.c
    f["vol_regime"] = fx.atr_pct(60).rolling(DAY, min_periods=60).rank(pct=True)
    return f.astype("float32")


MICRO_STRATEGIES: dict[str, Strategy] = {s.name: s for s in [
    Strategy("burst_follow", burst_follow, {"z": [3.0, 4.0], "w": [1, 3], "k": [3.0, 6.0]}),
    Strategy("sweep_fade", sweep_fade, {"z": [3.0, 5.0], "wick": [0.3, 0.5], "oi_drop": [0.0, 0.001], "buf": [0.0005]}),
    Strategy("obi_flow", obi_flow, {"level": ["0.2", "1"], "obi_thr": [0.2, 0.4], "z": [2.0, 3.0], "w": [5], "k": [3.0, 6.0]}),
    Strategy("cvd_divergence", cvd_divergence, {"n": [15, 60], "k": [3.0, 6.0], "min_rng": [0.002, 0.004]}),
    Strategy("oi_momentum", oi_momentum, {"w": [5, 15], "ret_thr": [0.002, 0.004], "oi_thr": [0.001, 0.003], "k": [3.0, 6.0]}),
    Strategy("mean_reversion", mean_reversion, {"n": [30, 120], "z": [2.5, 3.5], "k": [3.0, 6.0], "er_max": [0.3]}),
    Strategy("random_baseline", random_baseline, {"p": [0.02], "k": [3.0, 6.0]}),
]}
