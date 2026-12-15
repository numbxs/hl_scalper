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


def dev_rows(experiment: str) -> pd.DataFrame:
    """Development rows of an N4 experiment: from the index if written, else from the saved dev run (data/n4_series)."""
    idx = pd.read_csv(INDEX)
    dev = idx[idx["experiment"] == experiment]
    if len(dev):
        return dev
    d = pd.read_pickle(SERIES / "dev.pkl")
    if experiment == EXP_NBX:
        return pd.DataFrame([{"variant": f"{r.variant}@{r.market}", "fee_model": r.fee_model, "exp_r": r.metrics["exp_r"],
                              "t_stat": r.metrics["t_stat"]} for r in d["nbx"]])
    return d["perp"][["variant", "fee_model", "exp_r", "t_stat"]]


def run_nobitex(stage: str) -> list[NRow]:
    rows, qualify = [], None
    if stage == "holdout":
        dev = dev_rows(EXP_NBX)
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
        dev = dev_rows(EXP_PERP)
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


# ---------------------------------------------------------------------------------------------------------- reports
def _extra_nbx(rows: list[NRow]) -> list[str]:
    L = ["", "## Context (non-gate)", "",
         "| variant | market | costs | trades/month | median R | top-1 trade share of total R | fold t | +folds (folds with trades) | final equity (100 start) | exits |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for nr in rows:
        m = nr.metrics
        r = np.asarray(m["r_series"], float)
        top = r.max() / r.sum() if len(r) and r.sum() != 0 else float("nan")
        L.append(f"| {nr.variant} | {nr.market} | {nr.fee_model} | {E._f(m['trades_per_month'])} | {E._f(np.median(r) if len(r) else None)} | "
                 f"{E._f(top)} | {E._f(m['fold_t'])} | {m['pos_fold_frac_active']:.0%} | {E._f(m['final_equity'], 1)} | "
                 + ", ".join(f"{k} {v}" for k, v in m["reasons"].items()) + " |")
    return L


def _extra_perp(res: pd.DataFrame) -> list[str]:
    L = ["", "## Context (non-gate)", "",
         "| variant | fee model | long/short | trades/month | median R | top-1 trade share of total R | fold t | +folds (folds with trades) | final equity (100 start) | exits |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        s = np.asarray(r.r_series, float)
        top = s.max() / s.sum() if len(s) and s.sum() != 0 else float("nan")
        L.append(f"| {r.variant} | {r.fee_model} | {r.longs}/{r.shorts} | {E._f(r.trades_per_month)} | {E._f(np.median(s) if len(s) else None)} | "
                 f"{E._f(top)} | {E._f(r.fold_t)} | {r.pos_fold_frac_active:.0%} | {E._f(r.final_equity, 1)} | "
                 + ", ".join(f"{k} {v}" for k, v in r.reasons.items()) + " |")
    return L


def _regimes(items) -> list[str]:
    L = ["", "## Regime split (net R per trade, trades by entry fold)", "", "| variant | market / fee model | bull | bear | range |", "|---|---|---|---|---|"]
    for name, fm, re in items:
        L.append(f"| {name} | {fm} | {E._f(re['bull'], 3)} | {E._f(re['bear'], 3)} | {E._f(re['range'], 3)} |")
    return L


def write_reports() -> None:
    dev = pd.read_pickle(SERIES / "dev.pkl")
    nb, pr = dev["nbx"], dev["perp"]
    hp = SERIES / "holdout.pkl"
    rp = SERIES / "replication.pkl"
    hold = pd.read_pickle(hp)["nbx"] if hp.exists() else []
    rep = pd.read_pickle(rp)["perp"] if rp.exists() else pd.DataFrame()
    # ---- Nobitex
    L = [f"# Experiment {DATE} · N4_nobitex_daily_trend", "", "**Family:** nobitex: daily-bar Donchian trend, spot long-only  ",
         "**Hypothesis:** on daily bars a standard Donchian trend rule (20/10, 55/20, ± 200-day SMA filter) with a 2×ATR20 stop "
         "makes Nobitex fees a small fraction of R and leaves a positive net expectancy on BTCIRT / BTCUSDT spot.", "",
         "Pre-registered 2026-12-14 in `docs/research-backlog.md` (\"N4 — pre-registration 2026-12-14\", commit 3a45ef1) before any "
         "N4 signal or P&L was computed; parameters unchanged. Simulator `hl_scalper.research.daily_trend`, runner `scripts/run_n4.py`.", "",
         "Rules: long if the daily close > highest high of the prior 20 (55) bars; exit on a close < lowest low of the prior 10 (20) "
         "bars, executed at the next open; initial stop 2 × ATR20 (Wilder) from the entry fill, checked intrabar (gaps at the open); "
         "SMA variants: long only if close > SMA200. Spot, long only, one position, 0.5 % risk per 1R, notional ≤ 1× equity; "
         "1R = initial stop distance × notional.", "",
         "Costs: base tier as N1–N3 (BTCIRT 0.25 % maker/taker; BTCUSDT 0.10 % / 0.13 %), taker fills pay the frozen half-spread "
         "(BTCIRT 2.01 bp, BTCUSDT 2.64 bp) + 2 bp, stop exits +5 bp; maker = post-only at the signal close for one daily bar, "
         "trade-through. Stress = all costs × 1.5.", "",
         f"Development: consecutive 30-day folds from {nb[0].metrics['window'][0]} to {nb[0].metrics['window'][1]} "
         f"({nb[0].metrics['n_folds']} folds; the last partial stretch before 2025-06-30 is not a full fold). Trades are simulated "
         "continuously and assigned to the fold of their entry. **Folds counted strictly: all folds, a fold without a trade entry is "
         "not positive** (pre-registered). Nobitex daily bars are Tehran days (start 20:30 UTC).", ""]
    for mkt in MARKETS:
        d = load_nbx_daily(mkt)["close"]
        a, b = d.loc["2020-01-01":"2025-06-30"], d.loc["2025-07-01":]
        L.append(f"- {mkt}: buy & hold development {a.iloc[-1] / a.iloc[0] - 1:+.0%}, holdout {b.iloc[-1] / b.iloc[0] - 1:+.0%}")
    L += ["", "## Development results", ""] + table(nb)
    L += _regimes([(r.variant, f"{r.market} {r.fee_model}", r.metrics["regime_exp"]) for r in nb]) + _extra_nbx(nb)
    q = sorted({(r.variant, r.market, r.fee_model) for r in nb if qualifies(r.metrics["exp_r"], r.metrics["t_stat"])})
    L += ["", f"Holdout qualifiers (dev net exp > 0 and t ≥ 1): {len(q)} of {len(nb)} rows.", ""]
    if hold:
        L += ["## Holdout 2025-07-01 → last bar (one confirmatory run; this holdout had been untouched since N1–N3)", ""] + table(hold)
        L += _regimes([(r.variant, f"{r.market} {r.fee_model}", r.metrics["regime_exp"]) for r in hold]) + _extra_nbx(hold)
        L += ["", "| variant | market | costs | holdout net R | holdout t | item 8 (same sign, t ≥ 1) |", "|---|---|---|---|---|---|"]
        for r in hold:
            ok = qualifies(r.metrics["exp_r"], r.metrics["t_stat"])
            L.append(f"| {r.variant} | {r.market} | {r.fee_model} | {E._f(r.metrics['exp_r'], 3)} | {E._f(r.metrics['t_stat'])} | {'yes' if ok else 'no'} |")
    L += ["", "Gate: ≥ 150 trades, net expectancy ≥ +0.10 R, t ≥ 2, ≥ 2 of 3 regimes positive, > 50 % folds positive, max DD ≤ 20 %, "
          "stress expectancy ≥ 0, parameters fixed before the run; holdout: same sign, t ≥ 1. Item 2 is structurally unreachable at "
          "< 2 trades/month (pre-registered) and is reported as a fail."]
    (OUT / f"{DATE}_N4_nobitex_daily_trend.md").write_text("\n".join(L) + "\n")
    append_index(nb, EXP_NBX, "nobitex: daily-bar Donchian trend, spot long-only", DATE, OUT)
    if hold:
        append_index(hold, EXP_NBX_HOLD, "nobitex: daily-bar Donchian trend, spot long-only (holdout confirmation)", DATE, OUT)
    # ---- perp
    P = [f"# Experiment {DATE} · N4_perp_daily_trend", "", "**Family:** i: daily-bar trend (perp)  ",
         "**Hypothesis:** the same pre-registered daily Donchian rules (long and short) are net positive as a BTC perp system "
         "after PerpX / Hyperliquid costs.", "",
         "Pre-registered 2026-12-14 in `docs/research-backlog.md` (commit 3a45ef1) before any N4 run; parameters unchanged. "
         "Data: Binance USD-M BTCUSDT 1m (H9/H10 sample: holdout file 2022-01-01 → 2024-12-31 + main file → 2026-12-05) resampled to "
         f"UTC daily bars. Fold grid = H9/H10 (120 d train → 30 d test, monthly): {pr.iloc[0]['n_folds']} folds, "
         f"{pr.iloc[0]['window'][0]} → {pr.iloc[0]['window'][1]}. Continuous simulation, trade → fold of entry; all folds counted "
         "(a fold without a trade entry is not positive). Long and short; notional ≤ 5× equity; slippage 0.5 bp (+1 bp stops); "
         "maker models: maker entry fee, exits taker. Perp funding not modelled. Stress = fees and slippage × 1.5.", "",
         "## Development results (OOS)", "",
         "| variant | fee model | trades | /month | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | fee R | gate |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in pr.itertuples():
        failed = [k for k, ok in r.checks.items() if not ok]
        P.append(f"| {r.variant} | {r.fee_model} | {r.trades} | {E._f(r.trades_per_month)} | {E._f(r.win_rate)} | {E._f(r.gross_exp_r, 3)} | "
                 f"**{E._f(r.exp_r, 3)}** | {E._f(r.t_stat)} | {r.pos_fold_frac:.0%} | {r.regimes_pos}/3 | {E._f(r.max_dd_pct, 1)} | "
                 f"{E._f(r.stress_exp_r, 3)} | {E._f(r.missed_fill_pct, 0)} | {E._f(r.avg_sl_pct)} | {E._f(r.fee_r, 3)} | "
                 f"{'PASS' if r.passed else 'fail: ' + ', '.join(failed)} |")
    P += _regimes([(r.variant, r.fee_model, r.regime_exp) for r in pr.itertuples()]) + _extra_perp(pr)
    qv = sorted(set(pr[(pr.exp_r > 0) & (pr.t_stat >= 1.0)].variant))
    P += ["", f"Replication qualifiers (dev net exp > 0 and t ≥ 1, any fee model): {qv or 'none'}.", ""]
    if len(rep):
        P += ["## Item 8: untouched 2019-12-31 → 2021-12-31 (run once)", "",
              "| variant | fee model | trades | net R | t | +folds | regimes+ | max DD % | stress R | item 8 (same sign, t ≥ 1) |",
              "|---|---|---|---|---|---|---|---|---|---|"]
        for r in rep.itertuples():
            P.append(f"| {r.variant} | {r.fee_model} | {r.trades} | **{E._f(r.exp_r, 3)}** | {E._f(r.t_stat)} | {r.pos_fold_frac:.0%} | "
                     f"{r.regimes_pos}/3 | {E._f(r.max_dd_pct, 1)} | {E._f(r.stress_exp_r, 3)} | {'yes' if qualifies(r.exp_r, r.t_stat) else 'no'} |")
        P += _extra_perp(rep)
    P += ["", "Gate as in docs/research-backlog.md; item 2 (≥ 150 trades) structurally unreachable at this frequency (pre-registered)."]
    (OUT / f"{DATE}_N4_perp_daily_trend.md").write_text("\n".join(P) + "\n")
    append_perp_index(pr, EXP_PERP, "i: daily-bar trend (perp)")
    if len(rep):
        append_perp_index(rep, EXP_PERP_REP, "i: daily-bar trend (perp), untouched 2020-21 replication")


def write_dsr_report() -> None:
    res = dsr_table()
    f = E._f
    N, rows, bt = int(res.N.iloc[0]), int(res.rows.iloc[0]), float(res.bonf_t.iloc[0])
    L = ["", f"## Multiple testing: Deflated Sharpe / Bonferroni (H13 helpers, updated N = {N})", "",
         f"N = {N} distinct (experiment, variant) trials in `reports/experiments/index.csv` after the N4 rows ({rows} rows); "
         "V = variance of trial per-trade Sharpes at the same fee model (Nobitex rows by side), as pre-registered in H13. "
         "Post-hoc V from trials with ≥ 30 trades (H13 disclosed sensitivity). Survives iff DSR ≥ 0.95 (primary). "
         f"Bonferroni one-sided 5 % t for N = {N}: **{bt:.2f}**. Series reproduce the index rows: "
         f"{'yes' if res.repro.all() else 'NO — check'}.", "",
         "| experiment | variant | fee model | T | net R | SR̂ / trade | t | PSR(0) | SR0 | **DSR** | DSR (V ≥ 30 trades) | t ≥ Bonferroni |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        L.append(f"| {r.experiment} | {r.variant} | {r.fee_model} | {r.T} | {f(r.mean_r, 3)} | {f(r.sr, 3)} | {f(r.t)} | {f(r.psr0, 3)} | "
                 f"{f(r.sr0, 3)} | **{f(r.dsr, 3)}** | {f(r.dsr_30, 3)} | {'yes' if r.t is not None and r.t >= bt else 'no'} |")
    for name in (f"{DATE}_N4_nobitex_daily_trend.md", f"{DATE}_N4_perp_daily_trend.md"):
        p = OUT / name
        txt = p.read_text()
        if "## Multiple testing: Deflated" in txt:
            txt = txt[:txt.index("\n## Multiple testing: Deflated")] + "\n"
        p.write_text(txt.rstrip("\n") + "\n" + "\n".join(L) + "\n")
    print("\n".join(L))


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
    elif stage == "write":
        write_reports()
    elif stage == "dsr":
        res = dsr_table()
        SERIES.mkdir(parents=True, exist_ok=True)
        res.round(5).to_csv(SERIES / "dsr.csv", index=False)
        write_dsr_report()
        with pd.option_context("display.width", 250, "display.max_columns", 40):
            print(res.round(4).to_string(index=False))
    print(f"total {time.time() - t0:.0f}s", flush=True)


