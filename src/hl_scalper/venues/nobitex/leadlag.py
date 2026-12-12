"""N2 lead-lag measurement between a reference market (Binance / Hyperliquid) and Nobitex."""
from __future__ import annotations

import numpy as np
import pandas as pd


def xcorr(ref_ret: pd.Series, tgt_ret: pd.Series, lags=range(-5, 6)) -> pd.Series:
    """corr(target(t), reference(t - k)) for each lag k; k > 0 means the reference leads by k steps."""
    df = pd.concat({"r": ref_ret, "t": tgt_ret}, axis=1).dropna()
    return pd.Series({k: df["t"].corr(df["r"].shift(k)) for k in lags})


def catch_up(ref_ret: pd.Series, tgt_px: pd.Series, thr: float, horizon: int) -> pd.DataFrame:
    """For every reference move |r| >= thr in step t, the target's signed log return from the end of step t
    to the end of step t + horizon (entering after the reference move is known), in the move's direction."""
    tgt = np.log(tgt_px)
    fut = tgt.shift(-horizon) - tgt
    df = pd.concat({"r": ref_ret, "fut": fut, "same": np.log(tgt_px).diff()}, axis=1).dropna()
    ev = df[df["r"].abs() >= thr]
    return pd.DataFrame({"ref_move": ev["r"], "tgt_same_step": np.sign(ev["r"]) * ev["same"],
                         "tgt_follow": np.sign(ev["r"]) * ev["fut"]})


def beta_by_lag(ref_ret: pd.Series, tgt_ret: pd.Series, lags=range(0, 6)) -> pd.Series:
    """OLS slope of target(t) on reference(t - k): the share of a reference move that shows up k steps later."""
    df = pd.concat({"r": ref_ret, "t": tgt_ret}, axis=1).dropna()
    out = {}
    for k in lags:
        x = df["r"].shift(k)
        m = x.notna()
        out[k] = float(np.cov(x[m], df["t"][m])[0, 1] / np.var(x[m], ddof=1))
    return pd.Series(out)
