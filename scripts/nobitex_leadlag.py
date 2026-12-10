"""N2 step 1: measure lead-lag of Nobitex vs Binance (1m) and vs Hyperliquid (1s, from recorded websockets).
Writes JSON to data/nobitex/leadlag.json and prints a summary. Usage: python scripts/nobitex_leadlag.py"""
import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

from hl_scalper.venues.nobitex.leadlag import beta_by_lag, catch_up, xcorr

out = {}
bn = pd.read_parquet("data/nobitex/binance_um_BTCUSDT_1m_recent.parquet")["close"].astype(float)
for sym in ("BTCUSDT", "BTCIRT"):
    p = Path(f"data/nobitex/{sym}_1.parquet")
    if not p.exists():
        continue
    nb = pd.read_parquet(p)["close"].astype(float)
    nb = nb[nb.index.isin(bn.index)]
    b = bn.reindex(nb.index)
    rn, rb = np.log(nb).diff(), np.log(b).diff()
    xc = xcorr(rb, rn)
    be = beta_by_lag(rb, rn)
    ev = {}
    for thr in (0.002, 0.003, 0.005):
        for hz in (1, 5):
            cu = catch_up(rb, nb, thr, hz)
            ev[f"thr{thr}_h{hz}"] = {"n": int(len(cu)), "mean_follow_pct": float(cu["tgt_follow"].mean() * 100) if len(cu) else None,
                                     "median_follow_pct": float(cu["tgt_follow"].median() * 100) if len(cu) else None,
                                     "mean_same_step_pct": float(cu["tgt_same_step"].mean() * 100) if len(cu) else None}
    out[f"1m_{sym}_vs_binance"] = {"bars": int(len(nb)), "start": str(nb.index[0]), "end": str(nb.index[-1]),
                                   "xcorr": {int(k): round(float(v), 4) for k, v in xc.items()},
                                   "beta": {int(k): round(float(v), 4) for k, v in be.items()}, "catch_up": ev,
                                   "nobitex_1m_ret_std_pct": float(rn.std() * 100), "binance_1m_ret_std_pct": float(rb.std() * 100)}

# --- sub-second: Nobitex websocket mids vs Hyperliquid bbo ---
def nb_mids(f):
    rows = []
    for line in open(f):
        d = json.loads(line)["data"]
        try:
            bb, ba = float(d["bids"][0][0]), float(d["asks"][0][0])
        except (KeyError, IndexError, TypeError):
            continue
        rows.append((pd.Timestamp(int(d["lastUpdate"]), unit="ms", tz="UTC"), (bb + ba) / 2, (ba - bb) / ((ba + bb) / 2) * 1e4))
    return pd.DataFrame(rows, columns=["ts", "mid", "spread_bp"]).drop_duplicates("ts").set_index("ts").sort_index()


def hl_mids():
    rows = []
    for f in sorted(Path("data/hl_ws/BTC").glob("*/bbo.jsonl.gz")):
        with gzip.open(f, "rt") as fh:
            for line in fh:
                try:
                    d = json.loads(line)["m"]["data"]
                    rows.append((pd.Timestamp(int(d["time"]), unit="ms", tz="UTC"), (float(d["bbo"][0]["px"]) + float(d["bbo"][1]["px"])) / 2))
                except Exception:
                    continue
    return pd.DataFrame(rows, columns=["ts", "mid"]).drop_duplicates("ts").set_index("ts").sort_index()["mid"]


hl = None
for sym in ("BTCUSDT", "BTCIRT"):
    f = Path(f"data/nobitex/ws/public_orderbook-{sym}-5-100ms.jsonl")
    if not f.exists():
        continue
    nbm = nb_mids(f)
    if len(nbm) < 100:
        continue
    hl = hl if hl is not None else hl_mids()
    lo, hi = nbm.index[0], nbm.index[-1]
    grid = pd.date_range(lo.ceil("s"), hi.floor("s"), freq="1s")
    n1 = nbm["mid"].reindex(nbm.index.union(grid)).ffill().reindex(grid)
    h1 = hl.loc[lo - pd.Timedelta(minutes=1):hi].reindex(hl.loc[lo - pd.Timedelta(minutes=1):hi].index.union(grid)).ffill().reindex(grid)
    rn, rh = np.log(n1).diff(), np.log(h1).diff()
    lags = range(-10, 31)
    xc = xcorr(rh, rn, lags)
    # aggregate to 5 s and 10 s steps too
    agg = {}
    for step in (5, 10, 30):
        n_s, h_s = n1.iloc[::step], h1.iloc[::step]
        agg[step] = {int(k): round(float(v), 4) for k, v in xcorr(np.log(h_s).diff(), np.log(n_s).diff(), range(-2, 7)).items()}
    ev = {}
    for thr in (0.0005, 0.001, 0.002):
        for hz in (5, 30, 60):
            h_10 = np.log(h1).diff(10)
            cu = catch_up(h_10.iloc[::10], n1.iloc[::10], thr, max(1, hz // 10))
            ev[f"hl10s_thr{thr}_h{hz}s"] = {"n": int(len(cu)), "mean_follow_pct": float(cu["tgt_follow"].mean() * 100) if len(cu) else None}
    out[f"1s_{sym}_vs_hl"] = {"seconds": int(len(grid)), "start": str(grid[0]), "end": str(grid[-1]),
                              "peak_lag_s": int(xc.idxmax()), "peak_corr": round(float(xc.max()), 4),
                              "xcorr_1s": {int(k): round(float(v), 4) for k, v in xc.items() if k in (-2, -1, 0, 1, 2, 3, 5, 10, 20, 30)},
                              "xcorr_steps": agg, "catch_up": ev,
                              "ws_spread_bp_median": float(nbm["spread_bp"].median()), "ws_updates": int(len(nbm)),
                              "basis_pct_median": float(((n1 / h1) - 1).median() * 100)}
Path("data/nobitex/leadlag.json").write_text(json.dumps(out, indent=1, default=str))
print(json.dumps(out, indent=1, default=str))
