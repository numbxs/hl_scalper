"""Rule-based "book system": Murphy-style trend / pullback / breakout logic, Tharp-style
explicit components, Douglas-style mechanical execution. See docs/trading-system.md.

Components (Tharp):
  setup        higher timeframe (HTF, default 1h) trend: close > EMA50, EMA20 > EMA50, EMA50 rising
               (mirror for shorts). Trade only with that trend (Murphy: trend is the main rule).
  entry        on the close of an entry-timeframe bar (default 15m):
                 A) pullback: price pulled back to the entry-TF EMA20 within the last 3 bars, then
                    closes back above EMA20 *and* above the prior bar's high (resumption);
                    momentum confirms (MACD histogram rising); volume >= its 20-bar average.
                 B) breakout: close beyond the 20-bar high (resistance) on volume >= 1.5x average,
                    with no bearish RSI divergence (RSI not more than 5 pts below its prior 20-bar high).
  initial stop structure: below the lowest low of the last 5 entry-TF bars, minus a 0.05 % buffer
               (mirror for shorts). Widened to the 0.25 % minimum if tighter; skipped if wider than 1 %.
  exits        TP fixed at 3R (bracket placed with the entry), SL = 1R, plus a time stop.
  sizing       fixed fractional 0.5 % of equity per 1R (risk/manager.py).

Causality: HTF and entry-TF values are only used once their bar has closed. A 1h bar starting at
10:00 becomes visible at the 1m bar 10:59 (whose close is the 1h close); a 15m signal is emitted on the
1m bar that closes the 15m bar and is acted on at the next 1m open.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np
import pandas as pd

SETUP_NAMES = {0: "", 1: "pullback", 2: "breakout"}


@dataclass(frozen=True)
class BookParams:
    htf_min: int = 60          # trend timeframe (minutes)
    tf_min: int = 15           # entry timeframe (minutes)
    ema_fast: int = 20
    ema_slow: int = 50
    breakout_n: int = 20       # support/resistance lookback (entry-TF bars)
    vol_mult: float = 1.5      # breakout volume confirmation
    swing_n: int = 5           # structure stop lookback (entry-TF bars)
    stop_buffer: float = 0.0005
    sl_min: float = 0.0025
    sl_max: float = 0.010
    setups: str = "pullback,breakout"

    def to_dict(self) -> dict:
        return asdict(self)


def resample(df: pd.DataFrame, minutes: int) -> pd.DataFrame:
    """OHLCV bars of ``minutes`` from 1m bars, labelled by bar start."""
    rule = f"{minutes}min"
    agg = {"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}
    out = df[list(agg)].astype("float64").resample(rule, label="left", closed="left").agg(agg)
    return out.dropna(subset=["close"])


def _to_1m(values: pd.DataFrame | pd.Series, minutes: int, index_1m: pd.DatetimeIndex):
    """Map higher-TF values to 1m bars: visible from the bar's last minute (its close) onwards."""
    v = values.copy()
    v.index = v.index + pd.Timedelta(minutes=minutes - 1)
    return v.reindex(index_1m, method="ffill")


def _ema(s: pd.Series, n: int) -> pd.Series:
    return s.ewm(span=n, adjust=False, min_periods=n).mean()


def _rsi(c: pd.Series, n: int = 14) -> pd.Series:
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
    return 100 - 100 / (1 + up / dn.replace(0, np.nan))


def htf_trend(df1m: pd.DataFrame, p: BookParams = BookParams()) -> pd.Series:
    """+1 uptrend / -1 downtrend / 0 none, per HTF bar (index = HTF bar start)."""
    h = resample(df1m, p.htf_min)
    c = h["close"]
    ef, es = _ema(c, p.ema_fast), _ema(c, p.ema_slow)
    rising, falling = es > es.shift(3), es < es.shift(3)
    up = (c > es) & (ef > es) & rising
    dn = (c < es) & (ef < es) & falling
    return pd.Series(np.where(up, 1, np.where(dn, -1, 0)), index=h.index, dtype="int8")


def entry_frame(df1m: pd.DataFrame, p: BookParams = BookParams()) -> pd.DataFrame:
    """Entry-TF bars with indicators, trend, signals, setup and stop. Index = entry-TF bar start."""
    e = resample(df1m, p.tf_min)
    c, h, l, v = e["close"], e["high"], e["low"], e["volume"]
    ema = _ema(c, p.ema_fast)
    macd = _ema(c, 12) - _ema(c, 26)
    hist = macd - _ema(macd, 9)
    vol_avg = v.rolling(20, min_periods=20).mean().shift(1)
    rsi = _rsi(c, 14)
    res, sup = h.rolling(p.breakout_n).max().shift(1), l.rolling(p.breakout_n).min().shift(1)
    rsi_hi, rsi_lo = rsi.rolling(p.breakout_n).max().shift(1), rsi.rolling(p.breakout_n).min().shift(1)

    # HTF trend visible at the close of each entry-TF bar (no partial HTF bars).
    tr = htf_trend(df1m, p)
    tr_close_ts = tr.copy(); tr_close_ts.index = tr.index + pd.Timedelta(minutes=p.htf_min - 1)
    e_close_ts = e.index + pd.Timedelta(minutes=p.tf_min - 1)
    trend = tr_close_ts.reindex(e_close_ts, method="ffill").fillna(0).astype("int8").to_numpy()
    trend = pd.Series(trend, index=e.index)

    touched_lo = (l <= ema * (1 + 0.001)).astype(int).rolling(3, min_periods=1).max() > 0
    touched_hi = (h >= ema * (1 - 0.001)).astype(int).rolling(3, min_periods=1).max() > 0
    mom_up, mom_dn = hist > hist.shift(1), hist < hist.shift(1)
    vol_ok = v >= vol_avg
    pb_long = (trend == 1) & touched_lo & (c > ema) & (c > h.shift(1)) & mom_up & vol_ok
    pb_short = (trend == -1) & touched_hi & (c < ema) & (c < l.shift(1)) & mom_dn & vol_ok
    vol_bo = v >= p.vol_mult * vol_avg
    bo_long = (trend == 1) & (c > res) & vol_bo & ~(rsi < rsi_hi - 5)
    bo_short = (trend == -1) & (c < sup) & vol_bo & ~(rsi > rsi_lo + 5)

    use = set(p.setups.split(","))
    long_pb = pb_long if "pullback" in use else pb_long & False
    short_pb = pb_short if "pullback" in use else pb_short & False
    long_bo = bo_long if "breakout" in use else bo_long & False
    short_bo = bo_short if "breakout" in use else bo_short & False

    sig = np.zeros(len(e), np.int8); setup = np.zeros(len(e), np.int8)
    for cond, s, code in ((long_bo, 1, 2), (short_bo, -1, 2), (long_pb, 1, 1), (short_pb, -1, 1)):
        m = cond.fillna(False).to_numpy()
        sig[m] = s; setup[m] = code  # later assignment (pullback) wins over breakout
    both = (long_pb | long_bo).fillna(False).to_numpy() & (short_pb | short_bo).fillna(False).to_numpy()
    sig[both] = 0; setup[both] = 0

    swing_lo = l.rolling(p.swing_n, min_periods=p.swing_n).min() * (1 - p.stop_buffer)
    swing_hi = h.rolling(p.swing_n, min_periods=p.swing_n).max() * (1 + p.stop_buffer)
    sl_long = (c - swing_lo) / c
    sl_short = (swing_hi - c) / c
    sl = np.where(sig == 1, sl_long, np.where(sig == -1, sl_short, np.nan))
    sl = np.where(np.isfinite(sl), np.maximum(sl, p.sl_min), np.nan)  # widen to the minimum, never tighten
    too_wide = np.isfinite(sl) & (sl > p.sl_max)
    sig[too_wide] = 0; setup[too_wide] = 0

    return pd.DataFrame({
        "close": c, "ema": ema, "macd_hist": hist, "rsi": rsi, "vol": v, "vol_avg": vol_avg,
        "resistance": res, "support": sup, "trend": trend, "signal": sig, "setup": setup,
        "sl_pct": sl, "stop_px": np.where(sig == 1, swing_lo, np.where(sig == -1, swing_hi, np.nan)),
        "skipped_wide_stop": too_wide,
    }, index=e.index)


def book_signals(df1m: pd.DataFrame, p: BookParams = BookParams()) -> pd.DataFrame:
    """1m-aligned ``signal`` / ``sl_pct`` / ``setup`` for the backtester (signal on the closing 1m bar)."""
    e = entry_frame(df1m, p)
    out = pd.DataFrame({"signal": np.int8(0), "sl_pct": np.nan, "setup": np.int8(0)}, index=df1m.index)
    fired = e[e["signal"] != 0]
    ts = fired.index + pd.Timedelta(minutes=p.tf_min - 1)
    ok = ts.isin(df1m.index)
    out.loc[ts[ok], "signal"] = fired["signal"].to_numpy()[ok]
    out.loc[ts[ok], "sl_pct"] = fired["sl_pct"].to_numpy()[ok]
    out.loc[ts[ok], "setup"] = fired["setup"].to_numpy()[ok]
    out["sl_pct"] = out["sl_pct"].fillna(0.005)
    return out


def latest_decision(df1m: pd.DataFrame, p: BookParams = BookParams()) -> dict | None:
    """Live use: evaluate the entry-TF bar that closed with the last 1m bar of ``df1m``.
    Returns the decision dict (signal may be 0) or None if the last 1m bar does not close an entry-TF bar."""
    last = df1m.index[-1]
    if (last + pd.Timedelta(minutes=1)).value // 60_000_000_000 % p.tf_min != 0:
        return None
    e = entry_frame(df1m, p)
    start = last - pd.Timedelta(minutes=p.tf_min - 1)
    if start not in e.index:
        return None
    row = e.loc[start]
    return {"bar_start": start, "bar_close_minute": last, "signal": int(row.signal), "setup": SETUP_NAMES[int(row.setup)],
            "sl_pct": float(row.sl_pct) if np.isfinite(row.sl_pct) else None, "trend": int(row.trend),
            "close": float(row.close), "ema": float(row.ema), "rsi": float(row.rsi), "macd_hist": float(row.macd_hist),
            "vol": float(row.vol), "vol_avg": float(row.vol_avg) if np.isfinite(row.vol_avg) else None,
            "resistance": float(row.resistance), "support": float(row.support),
            "stop_px": float(row.stop_px) if np.isfinite(row.stop_px) else None,
            "skipped_wide_stop": bool(row.skipped_wide_stop)}
