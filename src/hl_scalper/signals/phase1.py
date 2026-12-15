"""Phase-1 research signals built on the book system (signals/book.py). All causal: every
higher-timeframe value is only visible from the 1m bar that closes its bar (``book._to_1m``).

Families (docs/research-backlog.md):
  a  book system on higher timeframes             -> ``book_signals(df, BookParams(...))`` directly
  b  maker pullback: resting limit at the entry-TF EMA in the HTF trend direction
  c  ATR-scaled stops and ADX regime filter on top of the book system
  d  funding / basis / open-interest signals (Binance archive as proxy for HL)
  e  session and weekday filters
  f  confluence: book signal + >=k of {daily trend, funding not crowded, ADX trend strength}
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from .book import BookParams, _ema, _to_1m, book_signals, entry_frame, htf_trend, resample


# ------------------------------------------------------------------ helpers
def tf_atr(df: pd.DataFrame, minutes: int, n: int = 14) -> pd.Series:
    """ATR of ``minutes`` bars as a fraction of close, visible on 1m from each bar's close."""
    b = resample(df, minutes)
    pc = b["close"].shift(1)
    tr = pd.concat([b["high"] - b["low"], (b["high"] - pc).abs(), (b["low"] - pc).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean() / b["close"]
    return _to_1m(atr, minutes, df.index)


def tf_adx(df: pd.DataFrame, minutes: int, n: int = 14) -> pd.Series:
    """Wilder ADX on ``minutes`` bars, visible on 1m from each bar's close."""
    b = resample(df, minutes)
    h, l, c = b["high"], b["low"], b["close"]
    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0); ndm = np.where((dn > up) & (dn > 0), dn, 0.0)
    pc = c.shift(1)
    tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1)
    a = 1 / n
    atr = tr.ewm(alpha=a, adjust=False, min_periods=n).mean()
    pdi = 100 * pd.Series(pdm, index=b.index).ewm(alpha=a, adjust=False, min_periods=n).mean() / atr
    ndi = 100 * pd.Series(ndm, index=b.index).ewm(alpha=a, adjust=False, min_periods=n).mean() / atr
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi).replace(0, np.nan)
    adx = dx.ewm(alpha=a, adjust=False, min_periods=n).mean()
    return _to_1m(adx, minutes, df.index)


def daily_trend(df: pd.DataFrame, n: int = 50) -> pd.Series:
    """+1 if the last closed daily close > its SMA(n), -1 if below (visible from the daily close)."""
    d = resample(df, 1440)
    t = np.sign(d["close"] - d["close"].rolling(n, min_periods=n).mean())
    return _to_1m(t, 1440, df.index).fillna(0)


def funding_z(df: pd.DataFrame, funding: pd.Series, window: int = 90) -> pd.Series:
    """z-score of the latest *published* funding rate vs the previous ``window`` prints, on 1m."""
    f = funding.sort_index()
    z = (f - f.rolling(window, min_periods=window // 2).mean().shift(1)) / f.rolling(window, min_periods=window // 2).std().shift(1)
    return z.reindex(df.index, method="ffill")


def _clamp_sl(sl: pd.Series | np.ndarray, lo=0.0025, hi=0.010):
    sl = np.asarray(sl, dtype=float)
    sl = np.where(np.isfinite(sl), np.maximum(sl, lo), np.nan)
    return sl, np.isfinite(sl) & (sl <= hi + 1e-12)


def _filtered(sig: pd.DataFrame, keep: np.ndarray) -> pd.DataFrame:
    out = sig.copy()
    m = (out["signal"].to_numpy() != 0) & ~keep
    out.loc[m, "signal"] = 0
    out.loc[m, "setup"] = 0
    return out


# ------------------------------------------------------------------ b: maker pullback
def maker_pullback(df: pd.DataFrame, p: BookParams = BookParams()) -> pd.DataFrame:
    """In the HTF trend, while price sits above (below) the entry-TF EMA20, rest a buy (sell) limit at the EMA
    for one entry-TF bar; stop beyond the recent swing low (high), measured from the limit price."""
    e = entry_frame(df, p)
    c, ema, tr = e["close"], e["ema"], e["trend"]
    b = resample(df, p.tf_min)
    lo = b["low"].rolling(p.swing_n, min_periods=p.swing_n).min()
    hi = b["high"].rolling(p.swing_n, min_periods=p.swing_n).max()
    long_c = (tr == 1) & (c > ema * 1.001)
    short_c = (tr == -1) & (c < ema * 0.999)
    stop_l = np.minimum(lo, ema) * (1 - p.stop_buffer)
    stop_s = np.maximum(hi, ema) * (1 + p.stop_buffer)
    sl_l, ok_l = _clamp_sl((ema - stop_l) / ema)
    sl_s, ok_s = _clamp_sl((stop_s - ema) / ema)
    sig = np.where(long_c & ok_l, 1, np.where(short_c & ok_s, -1, 0))
    sl = np.where(sig == 1, sl_l, np.where(sig == -1, sl_s, np.nan))
    out = pd.DataFrame({"signal": 0, "sl_pct": 0.005, "setup": 0, "limit_px": np.nan}, index=df.index)
    ts = e.index + pd.Timedelta(minutes=p.tf_min - 1)
    m = (sig != 0) & ts.isin(df.index)
    out.loc[ts[m], "signal"] = sig[m]; out.loc[ts[m], "sl_pct"] = sl[m]
    out.loc[ts[m], "setup"] = 3; out.loc[ts[m], "limit_px"] = ema.to_numpy()[m]
    return out


# ------------------------------------------------------------------ c: ATR stops / ADX regime
def book_atr_adx(df: pd.DataFrame, p: BookParams = BookParams(), atr_k: float | None = 2.0, adx_min: float | None = 20.0,
                 sl_lo: float = 0.0025, sl_hi: float = 0.010):
    """Book signals with the stop replaced by ``atr_k`` x ATR14(entry TF), clamped to [sl_lo, sl_hi] (widened below
    ``sl_lo``, skipped above ``sl_hi``), and/or an HTF ADX >= ``adx_min`` filter."""
    sig = book_signals(df, p)
    if atr_k is not None:
        atr = tf_atr(df, p.tf_min).to_numpy()
        sl, ok = _clamp_sl(atr_k * atr, sl_lo, sl_hi)
        fired = sig["signal"].to_numpy() != 0
        sig.loc[fired, "sl_pct"] = sl[fired]
        sig = _filtered(sig, ok)
    if adx_min is not None:
        adx = tf_adx(df, p.htf_min).to_numpy()
        sig = _filtered(sig, np.nan_to_num(adx) >= adx_min)
    return sig


# ------------------------------------------------------------------ d: funding / basis / OI
def funding_mr(df: pd.DataFrame, funding: pd.Series, z_thr: float = 2.0, atr_k: float = 2.0, atr_tf: int = 60):
    """Fade crowded positioning: at each new funding print with z > thr go short, z < -thr go long."""
    f = funding.sort_index()
    z = (f - f.rolling(90, min_periods=45).mean().shift(1)) / f.rolling(90, min_periods=45).std().shift(1)
    out = pd.DataFrame({"signal": 0, "sl_pct": 0.005, "setup": 0}, index=df.index)
    ts = z.index[z.index.isin(df.index)]
    zz = z.loc[ts]
    side = np.where(zz > z_thr, -1, np.where(zz < -z_thr, 1, 0))
    atr = tf_atr(df, atr_tf).reindex(ts).to_numpy()
    sl, ok = _clamp_sl(atr_k * atr)
    m = (side != 0) & ok
    out.loc[ts[m], "signal"] = side[m]; out.loc[ts[m], "sl_pct"] = sl[m]; out.loc[ts[m], "setup"] = 4
    return out


def basis_mr(df: pd.DataFrame, premium: pd.Series, z_thr: float = 2.5, window: int = 168, atr_k: float = 2.0):
    """Fade extreme perp premium vs index (1h premium index; z over the previous 7 days)."""
    pr = premium.sort_index()
    z = (pr - pr.rolling(window, min_periods=window // 2).mean().shift(1)) / pr.rolling(window, min_periods=window // 2).std().shift(1)
    z.index = z.index + pd.Timedelta(minutes=59)  # 1h premium kline is known at its close
    ts = z.index[z.index.isin(df.index)]
    zz = z.loc[ts]
    side = np.where(zz > z_thr, -1, np.where(zz < -z_thr, 1, 0))
    atr = tf_atr(df, 60).reindex(ts).to_numpy()
    sl, ok = _clamp_sl(atr_k * atr)
    out = pd.DataFrame({"signal": 0, "sl_pct": 0.005, "setup": 0}, index=df.index)
    m = (side != 0) & ok
    out.loc[ts[m], "signal"] = side[m]; out.loc[ts[m], "sl_pct"] = sl[m]; out.loc[ts[m], "setup"] = 5
    return out


def book_funding_filter(df: pd.DataFrame, funding: pd.Series, p: BookParams = BookParams(), z_max: float = 1.0):
    """Book signals, but no long when funding is crowded long (z > z_max) and no short when crowded short."""
    sig = book_signals(df, p)
    z = funding_z(df, funding).to_numpy()
    s = sig["signal"].to_numpy()
    keep = ~(((s == 1) & (z > z_max)) | ((s == -1) & (z < -z_max)))
    return _filtered(sig, keep)


def oi_trend(df: pd.DataFrame, metrics: pd.DataFrame, tf: int = 240, ret_thr: float = 0.01, oi_thr: float = 0.02, atr_k: float = 2.0,
             atr_tf: int = 60):
    """New money confirms the move: 4h return > thr with OI up > thr -> continuation (mirror for shorts).
    Stop = 2 x ATR(1h): a 4h-ATR stop is almost always wider than the 1 % maximum stop rule."""
    oi = metrics["sum_open_interest"].replace(0, np.nan).sort_index()
    b = resample(df, tf)
    oi_b = oi.resample(f"{tf}min", label="left", closed="left").last().reindex(b.index)
    r = b["close"].pct_change(); doi = oi_b.pct_change()
    side = np.where((r > ret_thr) & (doi > oi_thr), 1, np.where((r < -ret_thr) & (doi > oi_thr), -1, 0))
    ts = b.index + pd.Timedelta(minutes=tf - 1)
    atr = tf_atr(df, atr_tf).reindex(ts).to_numpy()
    sl, ok = _clamp_sl(atr_k * atr)
    out = pd.DataFrame({"signal": 0, "sl_pct": 0.005, "setup": 0}, index=df.index)
    m = (side != 0) & ok & ts.isin(df.index)
    out.loc[ts[m], "signal"] = side[m]; out.loc[ts[m], "sl_pct"] = sl[m]; out.loc[ts[m], "setup"] = 6
    return out


# ------------------------------------------------------------------ e: sessions
def session_filter(sig: pd.DataFrame, hours_utc: tuple[int, int] | None = None, weekdays_only: bool = False) -> pd.DataFrame:
    idx = sig.index
    keep = np.ones(len(idx), bool)
    if weekdays_only:
        keep &= idx.day_of_week < 5
    if hours_utc is not None:
        h0, h1 = hours_utc
        keep &= (idx.hour >= h0) & (idx.hour < h1)
    return _filtered(sig, keep)


# ------------------------------------------------------------------ f: confluence
def confluence(df: pd.DataFrame, funding: pd.Series, p: BookParams = BookParams(htf_min=240, tf_min=60), k: int = 2):
    """Book signal plus at least k of 3 independent confirmations: daily trend agrees, funding not crowded
    against the trade (z < 1 for longs / > -1 for shorts), HTF ADX >= 20."""
    sig = book_signals(df, p)
    s = sig["signal"].to_numpy()
    dt = daily_trend(df).to_numpy()
    z = np.nan_to_num(funding_z(df, funding).to_numpy())
    adx = np.nan_to_num(tf_adx(df, p.htf_min).to_numpy())
    c1 = dt == s
    c2 = np.where(s == 1, z < 1.0, z > -1.0)
    c3 = adx >= 20
    keep = (c1.astype(int) + c2.astype(int) + c3.astype(int)) >= k
    return _filtered(sig, keep)


__all__ = ["BookParams", "book_signals", "maker_pullback", "book_atr_adx", "funding_mr", "basis_mr", "book_funding_filter",
           "oi_trend", "session_filter", "confluence", "tf_atr", "tf_adx", "daily_trend", "funding_z", "htf_trend", "_ema"]
