"""N4 (docs/research-backlog.md "N4 — pre-registration 2026-12-14"): daily-bar Donchian trend following.

usage: OMP_NUM_THREADS=1 python scripts/run_n4.py dev            # development: Nobitex spot (a) + BTC perp (b)
       OMP_NUM_THREADS=1 python scripts/run_n4.py holdout        # Nobitex holdout 2025-07 ->, ONE run, qualifying rows only
       OMP_NUM_THREADS=1 python scripts/run_n4.py replication    # perp untouched 2020-21, ONE run, qualifying variants only
       OMP_NUM_THREADS=1 python scripts/run_n4.py dsr            # H13 DSR / Bonferroni on the N4 rows (updated N)
Per-trade net R series are saved to data/n4_series/ (git-ignored) for the DSR step. Research only: no orders, no keys.
"""
from __future__ import annotations

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from run_nobitex import FROZEN_HALF_SPREAD_BP  # noqa: E402  (frozen 2026-12-10 half-spreads, as N1-N3)

from hl_scalper.data import store  # noqa: E402
from hl_scalper.research import experiment as E  # noqa: E402
from hl_scalper.research.daily_trend import (VARIANTS, evaluate_trend, nobitex_bar_costs, perp_bar_costs,  # noqa: E402
                                             qualifies, resample_daily, simulate, trend_signals)
from hl_scalper.research.walkforward import make_folds  # noqa: E402
from hl_scalper.venues.nobitex.costs import default_costs  # noqa: E402
from hl_scalper.venues.nobitex.evaluate import NRow, append_index, folds_30d, table  # noqa: E402

OUT = Path("reports/experiments")
SERIES = Path("data/n4_series")
INDEX = OUT / "index.csv"
DATE = datetime.now(E.TEHRAN).strftime("%Y-%m-%d")
NBX_DEV = (pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2025-07-01", tz="UTC"))      # [start, end)
NBX_HOLD = pd.Timestamp("2025-07-01", tz="UTC")
MARKETS = ("BTCIRT", "BTCUSDT")
HOLDOUT = "data/binance_um_BTCUSDT_1m_holdout_2022_2024.parquet"
UNTOUCHED = "data/binance_um_BTCUSDT_1m_untouched_2019_2021.parquet"
EXP_NBX, EXP_PERP = "N4_nobitex_daily_trend", "N4_perp_daily_trend"
EXP_NBX_HOLD, EXP_PERP_REP = "N4_nobitex_daily_trend_holdout", "N4_perp_untouched_2020_2021"


def save_series(tag: str, key: str, r) -> None:
    SERIES.mkdir(parents=True, exist_ok=True)
    p = SERIES / f"{tag}.json"
    d = json.loads(p.read_text()) if p.exists() else {}
    d[key] = [float(x) for x in r]
    p.write_text(json.dumps(d))


# ---------------------------------------------------------------------------------------------------------- Nobitex
def load_nbx_daily(market: str) -> pd.DataFrame:
    df = pd.read_parquet(f"data/nobitex/{market}_D.parquet").astype(float).sort_index()
    return df[(df["high"] >= df["low"]) & (df["close"] > 0)]


def nbx_folds(df, start, end):
    d = df[(df.index >= start) & (df.index < end)]
    return [(a, b) for a, b in folds_30d(d.index[0], d.index[-1] + pd.Timedelta(hours=3, minutes=30))]


def run_nobitex(stage: str) -> list[NRow]:
    rows, qualify = [], None
    if stage == "holdout":
        idx = pd.read_csv(INDEX)
        dev = idx[idx["experiment"] == EXP_NBX]
        qualify = set(dev[(dev["exp_r"] > 0) & (dev["t_stat"] >= 1.0)].apply(lambda r: (r["variant"], r["fee_model"]), axis=1))
        print("Nobitex holdout qualifying rows:", sorted(qualify) or "none", flush=True)
        if not qualify:
            return []
    for mkt in MARKETS:
        df = load_nbx_daily(mkt)
        start, end = NBX_DEV if stage == "dev" else (NBX_HOLD, df.index[-1] + pd.Timedelta(days=1))
        folds = nbx_folds(df, start, end)
        hs = FROZEN_HALF_SPREAD_BP[mkt][0]
        costs = nobitex_bar_costs(default_costs(mkt, hs))
        for p in VARIANTS:
            sig = trend_signals(df, p)
            for mode in ("taker", "maker"):
                if qualify is not None and (f"{p.name}@{mkt}", f"nobitex_{mode}") not in qualify:
                    continue
                m = evaluate_trend(df, sig, costs, folds, entry_mode=mode, long_only=True, notional_cap=1.0)
                rows.append(NRow(p.name, mkt, f"nobitex_{mode}", m))
                save_series("nobitex_" + stage, f"{p.name}@{mkt}|nobitex_{mode}", m["r_series"])
                print(f"nbx {stage} {p.name:18s} {mkt:7s} {mode:5s} n={m['trades']:3d} exp={E._f(m['exp_r'], 3)} "
                      f"t={E._f(m['t_stat'])} folds+={m['pos_fold_frac']:.0%} reg={m['regimes_pos']} dd={E._f(m['max_dd_pct'], 1)} "
                      f"stress={E._f(m['stress_exp_r'], 3)}", flush=True)
    return rows


# ---------------------------------------------------------------------------------------------------------- perp
def perp_daily(which: str) -> pd.DataFrame:
    if which == "dev":
        df = pd.concat([store.load(HOLDOUT), store.load(store.store_path("binance_um", "BTCUSDT"))])
        df = df[~df.index.duplicated(keep="last")].sort_index()
    else:
        df = store.load(UNTOUCHED)
    return resample_daily(df)


def perp_folds(daily: pd.DataFrame):
    return [(f.test_start, f.test_end) for f in make_folds(daily.index)]


def run_perp(stage: str) -> pd.DataFrame:
    daily = perp_daily(stage)
    folds = perp_folds(daily)
    only = None
    if stage == "replication":
        idx = pd.read_csv(INDEX)
        dev = idx[idx["experiment"] == EXP_PERP]
        only = sorted(set(dev[(dev["exp_r"] > 0) & (dev["t_stat"] >= 1.0)]["variant"]))
        print("perp replication qualifying variants:", only or "none", flush=True)
        if not only:
            return pd.DataFrame()
    print(f"perp {stage}: daily bars={len(daily)} {daily.index[0].date()} -> {daily.index[-1].date()}, folds={len(folds)} "
          f"{folds[0][0].date()} -> {folds[-1][1].date()}", flush=True)
    rows = []
    for p in VARIANTS:
        if only is not None and p.name not in only:
            continue
        sig = trend_signals(daily, p)
        for fm in E.DEFAULT_MODELS:
            mode = E.FEE_MODELS[fm].entry_mode
            m = evaluate_trend(daily, sig, perp_bar_costs(fm), folds, entry_mode=mode, long_only=False, notional_cap=5.0)
            rows.append({"variant": p.name, "fee_model": fm, **m})
            save_series("perp_" + stage, f"{p.name}|{fm}", m["r_series"])
            print(f"perp {stage} {p.name:18s} {fm:11s} n={m['trades']:3d} exp={E._f(m['exp_r'], 3)} t={E._f(m['t_stat'])} "
                  f"folds+={m['pos_fold_frac']:.0%} reg={m['regimes_pos']} dd={E._f(m['max_dd_pct'], 1)} "
                  f"stress={E._f(m['stress_exp_r'], 3)}", flush=True)
    return pd.DataFrame(rows)


def append_perp_index(res: pd.DataFrame, experiment: str, family: str) -> None:
    rows = res.drop(columns=["fold_rows", "checks", "regime_exp", "r_series", "reasons", "window"], errors="ignore").assign(
        date=DATE, experiment=experiment, family=family,
        failed=[",".join(k for k, ok in c.items() if not ok) for c in res["checks"]],
        regime_exp=[";".join(f"{k}:{E._f(v, 3)}" for k, v in d.items()) for d in res["regime_exp"]])
    from hl_scalper.venues.nobitex.evaluate import INDEX_COLS
    rows = rows[INDEX_COLS].round(4)
    old = pd.read_csv(INDEX)
    old = old[~((old["date"] == DATE) & (old["experiment"] == experiment))]
    pd.concat([old, rows], ignore_index=True).to_csv(INDEX, index=False)


# ---------------------------------------------------------------------------------------------------------- DSR
def dsr_table() -> pd.DataFrame:
    mt = E.multiple_testing_context(INDEX)
    N = mt["tests"]
    out = []
    idx = pd.read_csv(INDEX)
    for tag, exp in (("nobitex_dev", EXP_NBX), ("perp_dev", EXP_PERP), ("nobitex_holdout", EXP_NBX_HOLD),
                     ("perp_replication", EXP_PERP_REP)):
        p = SERIES / f"{tag}.json"
        if not p.exists():
            continue
        for key, r in json.loads(p.read_text()).items():
            var, fm = key.split("|")
            r = np.asarray(r, float)
            row = idx[(idx.experiment == exp) & (idx.variant == var) & (idx.fee_model == fm)]
            repro = bool(len(row)) and int(row.trades.iloc[-1]) == len(r) and (
                len(r) == 0 or abs(row.exp_r.iloc[-1] - r.mean()) < 1e-3)
            tri = E.trial_sharpes(INDEX, fm)
            v = float(tri.var(ddof=1)) if len(tri) > 1 else 0.0
            tv = E.trial_sharpes(INDEX, fm, min_trades=30)
            vv = float(tv.var(ddof=1)) if len(tv) > 1 else 0.0
            d = E.deflated_sharpe(r, N, v)
            out.append({"experiment": exp, "variant": var, "fee_model": fm, "T": len(r), "repro": repro,
                        "mean_r": float(r.mean()) if len(r) else None, "sr": d["sr"],
                        "t": d["sr"] * np.sqrt(len(r)) if d["sr"] is not None else None, "skew": d["skew"], "kurt": d["kurt"],
                        "psr0": d["psr0"], "k_v": len(tri), "V": v, "N": N, "sr0": d["sr0"], "dsr": d["dsr"],
                        "sr0_30": E.expected_max_sharpe(N, vv),
                        "dsr_30": E.deflated_sharpe(r, N, vv)["dsr"] if d["sr"] is not None else None,
                        "bonf_t": mt["bonferroni_t"], "rows": mt["rows"]})
    return pd.DataFrame(out)


if __name__ == "__main__":
    t0 = time.time()
    stage = sys.argv[1] if len(sys.argv) > 1 else "dev"
    if stage == "dev":
        nb = run_nobitex("dev")
        for r in nb:
            print("  ", r.variant, r.market, r.fee_model, "failed:", [k for k, ok in r.metrics["checks"].items() if not ok])
        SERIES.mkdir(parents=True, exist_ok=True)
        pr = run_perp("dev")
        pd.to_pickle({"nbx": nb, "perp": pr}, SERIES / "dev.pkl")
    elif stage == "holdout":
        nb = run_nobitex("holdout")
        pd.to_pickle({"nbx": nb}, SERIES / "holdout.pkl")
    elif stage == "replication":
        pr = run_perp("replication")
        pd.to_pickle({"perp": pr}, SERIES / "replication.pkl")
    elif stage == "dsr":
        res = dsr_table()
        SERIES.mkdir(parents=True, exist_ok=True)
        res.round(5).to_csv(SERIES / "dsr.csv", index=False)
        with pd.option_context("display.width", 250, "display.max_columns", 40):
            print(res.round(4).to_string(index=False))
    print(f"total {time.time() - t0:.0f}s", flush=True)
