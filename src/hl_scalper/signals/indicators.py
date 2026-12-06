"""Causal indicators with a small memo cache so parameter grids reuse work."""
from __future__ import annotations

import numpy as np
import pandas as pd


class Features:
    def __init__(self, df: pd.DataFrame):
        self.df = df
        self._cache: dict = {}

    def _memo(self, key, fn):
        if key not in self._cache:
            self._cache[key] = fn()
        return self._cache[key]

    @property
    def c(self) -> pd.Series:
        return self.df["close"]

    def sma(self, col: str, n: int) -> pd.Series:
        return self._memo(("sma", col, n), lambda: self.df[col].rolling(n, min_periods=n).mean())

    def std(self, col: str, n: int) -> pd.Series:
        return self._memo(("std", col, n), lambda: self.df[col].rolling(n, min_periods=n).std())

    def ema(self, n: int) -> pd.Series:
        return self._memo(("ema", n), lambda: self.c.ewm(span=n, adjust=False, min_periods=n).mean())

    def atr(self, n: int = 14) -> pd.Series:
        def f():
            h, l, c = self.df["high"], self.df["low"], self.df["close"]
            tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
            return tr.ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
        return self._memo(("atr", n), f)

    def atr_pct(self, n: int = 14) -> pd.Series:
        return self._memo(("atr_pct", n), lambda: self.atr(n) / self.c)

    def rsi(self, n: int) -> pd.Series:
        def f():
            d = self.c.diff()
            up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
            dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False, min_periods=n).mean()
            return 100 - 100 / (1 + up / dn.replace(0, np.nan))
        return self._memo(("rsi", n), f)

    def efficiency_ratio(self, n: int) -> pd.Series:
        def f():
            net = (self.c - self.c.shift(n)).abs()
            path = self.c.diff().abs().rolling(n, min_periods=n).sum()
            return net / path.replace(0, np.nan)
        return self._memo(("er", n), f)

    def rolling_quantile(self, s_key: str, s: pd.Series, window: int, q: float) -> pd.Series:
        """Quantile of the *previous* ``window`` values (shifted so bar t is excluded)."""
        return self._memo(("rq", s_key, window, q),
                          lambda: s.shift(1).rolling(window, min_periods=window // 2).quantile(q))

    def flow_imbalance(self, w: int) -> pd.Series:
        """(taker buy - taker sell) / volume over the last w bars, in [-1, 1]."""
        def f():
            v = self.df["volume"].rolling(w, min_periods=w).sum()
            tb = self.df["taker_buy_volume"].rolling(w, min_periods=w).sum()
            return (2 * tb - v) / v.replace(0, np.nan)
        return self._memo(("imb", w), f)

    def zscore(self, key: str, s: pd.Series, n: int) -> pd.Series:
        return self._memo(("z", key, n), lambda: (s - s.rolling(n, min_periods=n // 2).mean())
                          / s.rolling(n, min_periods=n // 2).std())


def atr_stop(fx: Features, k: float, n: int = 14, lo: float = 0.0025, hi: float = 0.010) -> pd.Series:
    """Stop distance = k * ATR(n) / close, clipped to the risk manager's allowed band."""
    return (k * fx.atr_pct(n)).clip(lo, hi)
