"""ML meta-labeling strategy (plan.md §6.6), trained strictly inside each walk-forward fold.

Labels: triple barrier from the next bar's open with SL = clip(k*ATR14), TP = 3*SL, 240-bar
timeout; SL wins intrabar ties. Two gradient-boosting classifiers (long / short) predict
P(TP first). Training samples whose label horizon reaches past the training cut are purged.
The probability cut-off is chosen on the last 25% of the train window by backtest R under
the fee scheme being evaluated; the model never sees test data.
"""
from __future__ import annotations

import numba
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier

from ..backtest import ExecConfig, FeeScheme, RiskConfig, run_backtest
from ..signals.indicators import Features, atr_stop

HORIZON = 240


@numba.njit(cache=True)
def _triple_barrier(o, h, l, sl_pct, side, rr, horizon):
    n = len(o)
    out = np.full(n, -1, np.int8)  # -1 unknown, 0 SL/timeout, 1 TP
    for t in range(n - 1):
        s = sl_pct[t]
        if not np.isfinite(s):
            continue
        e = o[t + 1]
        sl = e * (1 - side * s); tp = e * (1 + side * rr * s)
        lab = 0
        done = False
        for k in range(t + 1, min(n, t + 1 + horizon)):
            if side == 1:
                if l[k] <= sl:
                    done = True; break
                if h[k] >= tp:
                    lab = 1; done = True; break
            else:
                if h[k] >= sl:
                    done = True; break
                if l[k] <= tp:
                    lab = 1; done = True; break
        if not done and t + horizon >= n:
            continue
        out[t] = lab
    return out


def features(fx: Features) -> pd.DataFrame:
    c = fx.c
    df = fx.df
    f = {}
    for w in (1, 5, 15, 60, 240):
        f[f"ret_{w}"] = c / c.shift(w) - 1
    f["atr14"] = fx.atr_pct(14)
    f["atr60"] = fx.atr_pct(60)
    f["atr_ratio"] = f["atr14"] / f["atr60"]
    for n in (20, 60):
        f[f"bbw_{n}"] = 4 * fx.std("close", n) / fx.sma("close", n)
    for w in (5, 15, 60):
        f[f"imb_{w}"] = fx.flow_imbalance(w)
    f["imb_z5"] = fx.zscore("imb5", fx.flow_imbalance(5), 1440)
    f["rsi2"] = fx.rsi(2); f["rsi14"] = fx.rsi(14)
    for n in (30, 120):
        f[f"z_{n}"] = (c - fx.ema(n)) / fx.std("close", n)
    f["er60"] = fx.efficiency_ratio(60)
    f["vol_z"] = fx.zscore("vol", df["volume"], 1440)
    f["range"] = (df["high"] - df["low"]) / c
    mins = (df.index.as_unit("ns").asi8 // 60_000_000_000) % 1440
    f["tod_sin"] = np.sin(2 * np.pi * mins / 1440); f["tod_cos"] = np.cos(2 * np.pi * mins / 1440)
    return pd.DataFrame(f, index=df.index).astype("float32")


class MetaLabeler:
    def __init__(self, fx: Features, k: float = 3.0, rr: float = 3.0, sample_every: int = 2,
                 X: pd.DataFrame | None = None, feature_fn=None):
        self.fx, self.k, self.rr, self.every = fx, k, rr, sample_every
        df = fx.df
        self.X = (feature_fn or features)(fx) if X is None else X
        self.sl = atr_stop(fx, k)
        o, h, l = (df[x].to_numpy() for x in ("open", "high", "low"))
        sl = self.sl.to_numpy()
        self.y = {s: _triple_barrier(o, h, l, sl, s, rr, HORIZON) for s in (1, -1)}

    def _fit(self, a: int, b: int, side: int):
        rows = np.arange(a, max(a, b - HORIZON - 1), self.every)  # purge label overlap
        y = self.y[side][rows]
        X = self.X.to_numpy()[rows]
        ok = (y >= 0) & np.isfinite(X).all(axis=1)
        clf = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_leaf_nodes=31,
                                             min_samples_leaf=300, l2_regularization=1.0, random_state=0)
        clf.fit(X[ok], y[ok])
        return clf

    def _proba(self, clf, a: int, b: int) -> np.ndarray:
        X = self.X.to_numpy()[a:b]
        p = np.full(b - a, np.nan, dtype=float)
        ok = np.isfinite(X).all(axis=1)
        if ok.any():
            p[ok] = clf.predict_proba(X[ok])[:, 1]
        return p

    def _signals(self, pl, ps, a, b, thr_l, thr_s) -> pd.DataFrame:
        n = len(self.fx.df)
        sig = np.zeros(n, np.int8)
        seg = np.zeros(b - a, np.int8)
        seg[(pl > thr_l) & (pl >= np.nan_to_num(ps))] = 1
        seg[(ps > thr_s) & (ps > np.nan_to_num(pl))] = -1
        sig[a:b] = seg
        return pd.DataFrame({"signal": sig, "sl_pct": self.sl.to_numpy()}, index=self.fx.df.index)

    def fold_signals(self, train_start, train_end, test_end, fee: FeeScheme, exec_cfg: ExecConfig,
                     risk: RiskConfig, quantiles=(0.995, 0.99, 0.98, 0.95)) -> tuple[pd.DataFrame, dict]:
        idx = self.fx.df.index
        a = int(idx.searchsorted(train_start)); b = int(idx.searchsorted(train_end))
        e = int(idx.searchsorted(test_end))
        v = a + int(0.75 * (b - a))  # validation = last 25% of train
        models = {s: self._fit(a, v, s) for s in (1, -1)}
        pl_v, ps_v = self._proba(models[1], v, b), self._proba(models[-1], v, b)
        best = None
        for q in quantiles:
            tl, ts = np.nanquantile(pl_v, q), np.nanquantile(ps_v, q)
            sig = self._signals(pl_v, ps_v, v, b, tl, ts)
            m = run_backtest(self.fx.df, sig, fee, exec_cfg, risk, idx[v], idx[b - 1]).metrics
            score = m["total_r"] if m["trades"] >= 20 else -1e9
            if best is None or score > best[0]:
                best = (score, q, tl, ts, m)
        _, q, tl, ts, m = best
        pl_t, ps_t = self._proba(models[1], b, e), self._proba(models[-1], b, e)
        info = {"k": self.k, "q": q, "thr_long": round(float(tl), 4), "thr_short": round(float(ts), 4),
                "val_total_r": m["total_r"], "val_trades": m["trades"]}
        return self._signals(pl_t, ps_t, b, e, tl, ts), info


def walk_forward_meta(df, fx, folds, fee, exec_cfg, risk, ks=(3.0, 6.0), exec_mode="taker", labelers=None,
                      name="meta_ml"):
    """Walk-forward for the meta-labeler: per fold, choose k (and probability cut) on the
    validation tail of the train window, then trade the test window."""
    from .walkforward import WFResult, summarize
    if labelers is None:
        X = features(fx)
        labelers = {k: MetaLabeler(fx, k, X=X) for k in ks}
    all_trades, rows, gated = [], [], []
    test_days = 0.0
    for f in folds:
        cands = []
        for k, ml in labelers.items():
            sig, info = ml.fold_signals(f.train_start, f.train_end, f.test_end, fee, exec_cfg, risk)
            cands.append((info["val_total_r"], sig, info))
        score, sig, info = max(cands, key=lambda x: x[0])
        rt = run_backtest(df, sig, fee, exec_cfg, risk, f.test_start, f.test_end)
        test_days += (f.test_end - f.test_start).total_seconds() / 86400
        row = {"test_start": str(f.test_start.date()), "params": info, "train_total_r": score,
               **{k: rt.metrics[k] for k in ["trades", "trades_per_day", "win_rate", "exp_r", "total_r", "pnl", "ret_pct", "max_dd_pct"]}}
        rows.append(row)
        gated.append({"traded": score > 0, "ret_pct": row["ret_pct"] if score > 0 else 0.0})
        if len(rt.trades):
            all_trades.append(rt.trades.assign(fold=row["test_start"]))
    trades = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()
    res = WFResult(name, fee.name, exec_mode, trades, rows)
    res.summary = summarize(trades, rows, test_days, gated)
    return res
