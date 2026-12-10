"""Pre-registered swing signals on hourly bars (docs/research-backlog.md, N1 / N3).

All functions take an hourly OHLCV frame indexed by bar start (UTC) and return a frame with
`signal` (+1/-1/0 at the bar close), `sl_pct` and `atr`, using only data up to and including that close.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ...signals.book import BookParams, _ema, entry_frame


def wilder_atr(df: pd.DataFrame, n: int = 14) -> pd.Series:
    pc = df["close"].shift(1)
    tr = pd.concat([df["high"] - df["low"], (df["high"] - pc).abs(), (df["low"] - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()


def htf_trend_on(df: pd.DataFrame, htf_hours: int = 4, fast: int = 20, slow: int = 50, bar_hours: int = 1) -> pd.Series:
    """Murphy trend filter on the higher timeframe (close > EMA50, EMA20 > EMA50, EMA50 rising over 3 bars;
    mirror for downtrends), mapped to each base bar once the HTF bar containing it has closed."""
    agg = {"open": "first", "high": "max", "low": "min", "close": "last"}
    origin = df.index[0].floor("D") + (df.index[0] - df.index[0].floor("h"))  # keep the venue's bar phase (e.g. :30)
    hb = df[list(agg)].resample(f"{htf_hours}h", origin=origin, label="left", closed="left").agg(agg).dropna(subset=["close"])
    c = hb["close"]
    ef, es = _ema(c, fast), _ema(c, slow)
    up = (c > es) & (ef > es) & (es > es.shift(3))
    dn = (c < es) & (ef < es) & (es < es.shift(3))
    tr = pd.Series(np.where(up, 1, np.where(dn, -1, 0)), index=hb.index + pd.Timedelta(hours=htf_hours))  # at HTF close
    base_close = df.index + pd.Timedelta(hours=bar_hours)
    return pd.Series(tr.reindex(base_close, method="ffill").fillna(0).to_numpy(int), index=df.index)


def n1_trend_signals(df: pd.DataFrame, atr_n: int = 14, stop_atr: float = 2.0, sl_min: float = 0.005,
                     sl_max: float = 0.06, ema_n: int = 20, breakout_n: int = 20) -> pd.DataFrame:
    """N1 entries: with the 4h trend, (A) pullback-resumption: close back above EMA20(1h) after a close below it
    within the last 3 bars, and above the prior bar's high; or (B) breakout: close above the prior 20-bar high.
    Mirror for shorts. Initial stop = 2 x ATR14(1h), clamped to [0.5 %, 6 %]."""
    c, h, l = df["close"], df["high"], df["low"]
    trend = htf_trend_on(df)
    ema = _ema(c, ema_n)
    atr = wilder_atr(df, atr_n)
    below = (c < ema).astype(int).shift(1).rolling(3, min_periods=1).max() > 0
    above = (c > ema).astype(int).shift(1).rolling(3, min_periods=1).max() > 0
    pb_l = (trend == 1) & below & (c > ema) & (c > h.shift(1))
    pb_s = (trend == -1) & above & (c < ema) & (c < l.shift(1))
    bo_l = (trend == 1) & (c > h.rolling(breakout_n).max().shift(1))
    bo_s = (trend == -1) & (c < l.rolling(breakout_n).min().shift(1))
    sig = np.where((pb_l | bo_l).fillna(False), 1, np.where((pb_s | bo_s).fillna(False), -1, 0))
    sl = (stop_atr * atr / c).clip(lower=sl_min, upper=sl_max)
    sig = np.where(np.isfinite(sl), sig, 0)
    return pd.DataFrame({"signal": sig.astype(int), "sl_pct": sl, "atr": atr, "trend": trend}, index=df.index)


N3_PARAMS = BookParams(htf_min=240, tf_min=60)


def n3_book_weekdays(df: pd.DataFrame) -> pd.DataFrame:
    """N3 = H9 unchanged: book 1h/4h signals (structure stop, 0.25-1 % SL) taken Monday-Friday (UTC) only.
    entry_frame resamples with a midnight origin, so bars are re-labelled to whole hours for the computation."""
    phase = df.index[0] - df.index[0].floor("h")
    d = df.copy(); d.index = d.index - phase
    e = entry_frame(d, N3_PARAMS)
    e.index = e.index + phase
    e = e.reindex(df.index)
    sig = e["signal"].fillna(0).astype(int).to_numpy()
    sig = np.where(df.index.day_of_week < 5, sig, 0)
    return pd.DataFrame({"signal": sig, "sl_pct": e["sl_pct"].to_numpy(), "atr": wilder_atr(df).to_numpy()}, index=df.index)
