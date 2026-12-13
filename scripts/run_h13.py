"""H13 (docs/research-backlog.md "H13 — pre-registration 2026-12-13"): Deflated Sharpe Ratio of the strongest rows.

Stage 1 (per-trade series, existing specs re-run unchanged with write=False -> no report / index writes):
    OMP_NUM_THREADS=1 python scripts/run_h13.py series h9     # H9 pooled 2022-2026, 4 fee models
    OMP_NUM_THREADS=1 python scripts/run_h13.py series h14    # H14 untouched 2019-09 -> 2021-12
    OMP_NUM_THREADS=1 python scripts/run_h13.py series h11    # H11 h11_thr_3d_8_0 development episodes
Stage 2 (DSR / PSR from the saved series + the index trial set):
    OMP_NUM_THREADS=1 python scripts/run_h13.py dsr
Series are written to data/h13_series/<name>.csv (git-ignored, rebuildable). Research only: no orders, no keys.
"""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hl_scalper.data import store  # noqa: E402
from hl_scalper.research import experiment as E  # noqa: E402

OUT = Path("data/h13_series")
INDEX = "reports/experiments/index.csv"
REF = {"h9": "H9_pooled_weekdays_2022_2026", "h14": "H14_untouched_2019_2021", "h11": "H11_funding_carry"}


def save(name: str, rows: list[dict]) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    recs = [{"fee_model": r["fee_model"], "variant": r["variant"], "i": i, "r": float(x)}
            for r in rows for i, x in enumerate(r["r_series"])]
    pd.DataFrame(recs).to_csv(OUT / f"{name}.csv", index=False)
    meta = [{"variant": r["variant"], "fee_model": r["fee_model"], "trades": int(r["trades"]), "exp_r": r["exp_r"],
             "t_stat": r["t_stat"]} for r in rows]
    (OUT / f"{name}_meta.json").write_text(json.dumps(meta, indent=1))
    for m in meta:
        print(name, m, flush=True)


def series_book(which: str) -> None:
    if which == "h9":
        import run_h9 as R
        df = R.pooled_frame(store.load(R.HOLDOUT), store.load(store.store_path("binance_um", "BTCUSDT")))
    else:
        import run_h14 as R
        df = R.load_untouched()
    print(f"{which}: bars={len(df)} {df.index[0]} -> {df.index[-1]}", flush=True)
    res = E.run_experiment(R.spec(), df, write=False)
    save(which, res.to_dict("records"))


def series_h11() -> None:
    import run_h11 as R
    from hl_scalper.research import carry as C
    rates = pd.read_parquet("data/derivs/binance_funding_full.parquet")["funding"]
    dev = pd.concat([store.load(R.HOLDOUT), store.load(store.store_path("binance_um", "BTCUSDT"))])
    dev = dev[~dev.index.duplicated(keep="last")].sort_index()
    px = dev["close"].resample("1h").last().dropna()
    p = [v for v in R.VARIANTS if v.name == "h11_thr_3d_8_0"]
    rows = R.run(rates, px, R.DEV, p)
    folds, _ = R.grid(R.DEV, px)
    start, end = folds[0].test_start, folds[-1].test_end
    for r in rows:
        _, eps = C.simulate_carry(rates, p[0], start, end, C.leg_cost(r["fee_model"]))
        r["r_series"] = (eps["ret"] / C.R_UNIT).to_numpy(float)
    save("h11", rows)


CANDIDATES = [("h9", "H9 pooled 2022-2026 (book 1h/4h weekdays)"), ("h14", "H14 replication 2019-09 → 2021-12 (context only)"),
              ("h11", "H11 h11_thr_3d_8_0 development (per-episode R)")]
EXCL = ("H11", "N1", "N2", "N3")   # sensitivity (a): trade-R Binance/HL trials only


def check_repro(name: str) -> list[str]:
    idx = pd.read_csv(INDEX)
    bad = []
    for m in json.loads((OUT / f"{name}_meta.json").read_text()):
        row = idx[(idx.experiment == REF[name]) & (idx.variant == m["variant"]) & (idx.fee_model == m["fee_model"])].iloc[-1]
        ok = (int(row.trades) == m["trades"] and abs(row.exp_r - m["exp_r"]) < 1e-3 and abs(row.t_stat - m["t_stat"]) < 1e-3)
        if not ok:
            bad.append(f"{name}/{m['fee_model']}: index {row.trades}/{row.exp_r}/{row.t_stat} vs rerun {m['trades']}/{m['exp_r']:.4f}/{m['t_stat']:.4f}")
    return bad


def compute() -> pd.DataFrame:
    mt = E.multiple_testing_context(INDEX)
    n_tests, n_rows = mt["tests"], mt["rows"]
    out = []
    for name, label in CANDIDATES:
        ser = pd.read_csv(OUT / f"{name}.csv")
        for fm, g in ser.groupby("fee_model", sort=False):
            r = g.sort_values("i")["r"].to_numpy()
            tri = E.trial_sharpes(INDEX, fm)
            tri_a = E.trial_sharpes(INDEX, fm, exclude_prefixes=EXCL)
            v, va = float(tri.var(ddof=1)), float(tri_a.var(ddof=1))
            p = E.deflated_sharpe(r, n_tests, v)
            out.append({"cand": name, "label": label, "fee_model": fm, "T": p["T"], "mean_r": float(r.mean()), "sr": p["sr"],
                        "t": p["sr"] * np.sqrt(p["T"]), "skew": p["skew"], "kurt": p["kurt"], "k_v": len(tri), "V": v, "N": n_tests,
                        "sr0": p["sr0"], "psr0": p["psr0"], "dsr": p["dsr"], "survives": p["dsr"] is not None and p["dsr"] >= 0.95,
                        "k_va": len(tri_a), "V_a": va, "sr0_a": E.expected_max_sharpe(n_tests, va),
                        "dsr_a": E.deflated_sharpe(r, n_tests, va)["dsr"],
                        "sr0_b": E.expected_max_sharpe(n_rows, v), "dsr_b": E.deflated_sharpe(r, n_rows, v)["dsr"],
                        "bonf_t": mt["bonferroni_t"], "rows": n_rows})
            for key, kw in (("d", dict(min_trades=30)), ("e", dict(min_trades=30, exclude_prefixes=EXCL))):   # post-hoc
                tv = E.trial_sharpes(INDEX, fm, **kw)
                vv = float(tv.var(ddof=1))
                out[-1].update({f"k_v{key}": len(tv), f"V_{key}": vv, f"sr0_{key}": E.expected_max_sharpe(n_tests, vv),
                                f"dsr_{key}": E.deflated_sharpe(r, n_tests, vv)["dsr"]})
    return pd.DataFrame(out)


def report(res: pd.DataFrame, bad: list[str], date: str = "2026-12-13") -> str:
    f = E._f
    N, rows, bt = int(res.N.iloc[0]), int(res.rows.iloc[0]), float(res.bonf_t.iloc[0])
    L = [f"# Experiment {date} · H13_deflated_sharpe", "", "**Family:** multiple-testing control (reporting only)  ",
         "**Hypothesis / question:** do the strongest rows survive deflation for the number of trials run so far? "
         "Pre-registered in `docs/research-backlog.md` (\"H13 — pre-registration 2026-12-13\", commit d3d02d0) before any number was computed.", "",
         "Method: Deflated Sharpe Ratio (Bailey & López de Prado 2014). SR̂ = per-trade net R mean / std (ddof 1), T = trades, "
         "γ̂3/γ̂4 = sample skew / Pearson kurtosis. PSR(SR*) = Φ((SR̂−SR*)√(T−1)/√(1−γ̂3SR̂+(γ̂4−1)/4·SR̂²)); "
         "SR0 = √V((1−γ)Φ⁻¹(1−1/N)+γΦ⁻¹(1−1/(Ne))); DSR = PSR(SR0).", "",
         f"**N = {N}** distinct (experiment, variant) trials in `reports/experiments/index.csv` ({rows} rows). "
         "**V** = variance of trial per-trade Sharpes (t/√trades) at the candidate's fee model (Nobitex rows by side; undefined t left out of V). "
         "Decision rule: **survives multiple testing iff DSR ≥ 0.95** (primary N, V). Helpers: `experiment.deflated_sharpe`, "
         "`probabilistic_sharpe`, `expected_max_sharpe`, `trial_sharpes`. Per-trade series regenerated by re-running the existing "
         "H9/H14/H11 specs unchanged (`scripts/run_h13.py series …`, `write=False`).", "",
         "Reproduction check (trades, net exp R, t vs index, 3 dp): " + ("**all 12 rows reproduce exactly.**" if not bad else "MISMATCH: " + "; ".join(bad)), "",
         "## Results (primary: N = %d, V at the same fee model, all trials)" % N, "",
         "| candidate | fee model | T | net R | SR̂ / trade | t | skew | kurt | trials in V | V | SR0 | PSR(0) | **DSR** | survives (≥ 0.95) |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        L.append(f"| {r.label} | {r.fee_model} | {r.T} | {f(r.mean_r, 3)} | {f(r.sr, 3)} | {f(r.t)} | {f(r.skew)} | {f(r.kurt)} | {r.k_v} | "
                 f"{f(r.V, 4)} | {f(r.sr0, 3)} | {f(r.psr0, 3)} | **{f(r.dsr, 3)}** | {'yes' if r.survives else 'no'} |")
    L += ["", "## Sensitivity (reported, not decisive)", "",
          f"(a) V from trade-R Binance/HL trials only (H11 per-episode and Nobitex rows excluded), N = {N}; "
          f"(b) N = {rows} index rows instead of {N}, primary V; (c) Bonferroni one-sided 5 % t for N = {N}: **{bt:.2f}**.", "",
          "| candidate | fee model | trials (a) | V (a) | SR0 (a) | DSR (a) | SR0 (b) | DSR (b) | t vs Bonferroni |", "|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        L.append(f"| {r.label} | {r.fee_model} | {r.k_va} | {f(r.V_a, 4)} | {f(r.sr0_a, 3)} | {f(r.dsr_a, 3)} | {f(r.sr0_b, 3)} | {f(r.dsr_b, 3)} | "
                 f"{f(r.t)} {'≥' if r.t >= bt else '<'} {bt:.2f} |")
    deg = E.trial_sharpes(INDEX, "hl_taker").sort_values().head(1)
    L += ["", "## Post-hoc sensitivity (deviation from the pre-registration, disclosed; not decisive)", "",
          f"The pre-registered V is dominated by one numerically degenerate trial: {deg.index[0][0]} / {deg.index[0][1]} has 4 trades, "
          "all near-identical losses, so its t is −50…−161 and its per-trade SR −25…−81, which alone blows V up to 12–128 "
          "(SR0 8–26 per trade; nothing could survive). The pre-registration only excluded *undefined* t, so the primary table keeps it. "
          "To show the verdict does not hinge on that artefact, V is recomputed (d) from trials with ≥ 30 trades only and "
          "(e) additionally without Nobitex rows (H11 rows already have < 30 episodes). N stays " + str(N) + ".", "",
          "| candidate | fee model | trials (d) | V (d) | SR0 (d) | DSR (d) | trials (e) | V (e) | SR0 (e) | DSR (e) |", "|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        L.append(f"| {r.label} | {r.fee_model} | {r.k_vd} | {f(r.V_d, 4)} | {f(r.sr0_d, 3)} | {f(r.dsr_d, 3)} | {r.k_ve} | {f(r.V_e, 4)} | "
                 f"{f(r.sr0_e, 3)} | {f(r.dsr_e, 3)} |")
    return "\n".join(L) + "\n"


if __name__ == "__main__":
    t0 = time.time()
    if sys.argv[1] == "series":
        series_h11() if sys.argv[2] == "h11" else series_book(sys.argv[2])
    elif sys.argv[1] == "dsr":
        bad = sum((check_repro(n) for n, _ in CANDIDATES), [])
        res = compute()
        res.round(5).to_csv(OUT / "dsr_results.csv", index=False)
        with pd.option_context("display.width", 250, "display.max_columns", 40):
            print(res.drop(columns=["label"]).round(4).to_string(index=False))
        print("repro mismatches:", bad or "none", flush=True)
        Path(OUT / "report_draft.md").write_text(report(res, bad))
    print(f"total {time.time() - t0:.0f}s", flush=True)
