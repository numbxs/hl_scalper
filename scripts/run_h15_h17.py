"""H15-H17 (docs/research-backlog.md, pre-registration 2026-12-15 committed in 738251c).

usage:
  python scripts/run_h15_h17.py dev     # development 2022-01 -> 2026-12, writes reports + index rows
  python scripts/run_h15_h17.py repl    # untouched 2019-12-31 -> 2021-12-31, once, only for qualifying variants
  python scripts/run_h15_h17.py dsr     # DSR / Bonferroni with updated N
Research only: no orders, no keys.
"""
from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from hl_scalper.data import store  # noqa: E402
from hl_scalper.research import experiment as E  # noqa: E402
from hl_scalper.research import hl_direct as H  # noqa: E402
from hl_scalper.research.experiment import FEE_MODELS, ExperimentSpec, Variant, run_experiment  # noqa: E402
from hl_scalper.research.walkforward import make_folds  # noqa: E402

BTC_DATA = Path("/workspace/trader-bot/data")
ALT = Path("/workspace/h8_data")
SERIES = ALT / "series"
REP = Path("reports/experiments")
DATE = "2026-12-15"


def btc(period: str) -> pd.DataFrame:
    if period == "dev":
        a = store.load(BTC_DATA / "binance_um_BTCUSDT_1m_holdout_2022_2024.parquet")
        b = store.load(BTC_DATA / "binance_um_BTCUSDT_1m.parquet")
        df = pd.concat([a, b])
        return df[~df.index.duplicated(keep="last")].sort_index()
    return store.load(BTC_DATA / "binance_um_BTCUSDT_1m_untouched_2019_2021.parquet")


def alt(sym: str, period: str) -> pd.DataFrame:
    return store.load(ALT / f"{sym}USDT_{"untouched" if period == "repl" else period}.parquet")


def funding() -> pd.Series:
    return pd.read_parquet(BTC_DATA / "derivs/binance_funding_full.parquet")["funding"]


def save_series(name: str, model: str, m: dict, period: str) -> None:
    SERIES.mkdir(parents=True, exist_ok=True)
    pd.DataFrame({"r": m["r_series"]}).to_csv(SERIES / f"{period}_{name}_{model}.csv", index=False)


def strip(m: dict) -> dict:
    return {k: v for k, v in m.items() if k not in ("trades_df", "r_series")}


def index_rows(experiment: str, family: str, rows: list[dict], period_tag: str = "") -> None:
    """Append rows in the index.csv format (same columns as experiment._write)."""
    idx = REP / "index.csv"
    out = []
    for r in rows:
        out.append({
            "date": DATE, "experiment": experiment, "family": family, "variant": r["variant"], "fee_model": r["fee_model"],
            "trades": r["trades"], "trades_per_day": None, "win_rate": r["win_rate"], "gross_exp_r": r["gross_exp_r"],
            "exp_r": r["exp_r"], "t_stat": r["t_stat"], "pos_fold_frac": r["pos_fold_frac"], "regimes_pos": r["regimes_pos"],
            "regime_exp": ";".join(f"{k}:{E._f(v, 3)}" for k, v in r["regime_exp"].items()),
            "max_dd_pct": r["max_dd_pct"], "stress_exp_r": r["stress_exp_r"], "missed_fill_pct": r.get("missed_fill_pct"),
            "avg_sl_pct": r["avg_sl_pct"], "avg_hold_h": None, "fee_r": r["fee_r"], "passed": r["passed"],
            "n_failed": r["n_failed"], "failed": ",".join(k for k, ok in r["checks"].items() if not ok)})
    new = pd.DataFrame(out).round(4)
    old = pd.read_csv(idx)
    names = {experiment}
    old = old[~((old["date"] == DATE) & old["experiment"].isin(names))]
    pd.concat([old, new], ignore_index=True).to_csv(idx, index=False)


def fmt(x, nd=3):
    return E._f(x, nd)


def row_md(r: dict) -> str:
    failed = [k for k, ok in r["checks"].items() if not ok]
    extra = ""
    if "cluster_t" in r:
        extra = f" cluster t {fmt(r['cluster_t'], 2)}, weekly-sum t {fmt(r['weekly_t'], 2)};"
    if r.get("funding_r") is not None:
        extra = f" funding {fmt(r['funding_r'])} R/trade;"
    return (f"| {r['variant']} | {r['fee_model']} | {r['trades']} | {fmt(r['win_rate'], 2)} | {fmt(r['gross_exp_r'])} | "
            f"**{fmt(r['exp_r'])}** | {fmt(r['t_stat'], 2)} | {r['pos_fold_frac']:.0%} | {r['regimes_pos']}/3 | "
            f"{fmt(r['max_dd_pct'], 1)} | {fmt(r['stress_exp_r'])} |{extra} "
            f"{'PASS' if r['passed'] else 'fail: ' + ', '.join(failed)} |")


HDR = ("| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |\n"
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|")


def compute(period: str, only: set[str] | None = None) -> dict:
    b = btc(period)
    folds = make_folds(b.index, 120, 30)
    print(f"{period}: BTC bars {len(b)} {b.index[0]} -> {b.index[-1]}; folds {len(folds)} "
          f"{folds[0].test_start.date()} -> {folds[-1].test_end.date()}", flush=True)
    btc_reg = H.regimes_of(b, folds)
    fund = funding()
    res: dict = {"period": period, "folds": len(folds), "h15": [], "h16": [], "h17": [], "h16_trades": {}}
    # H15: H9 BTC + funding
    sb = H.h9_signals(b)
    h15_plain = {}
    for fm in H.HL_MODELS:
        m = H.single_metrics(b, sb, folds, FEE_MODELS[fm], btc_reg, funding=fund)
        plain = H.single_metrics(b, sb, folds, FEE_MODELS[fm], btc_reg)
        h15_plain[fm] = strip(plain)
        save_series("h15_h9_btc_funding", fm, m, period)
        res["h15"].append({"variant": "h15_h9_btc_funding", "fee_model": fm, **strip(m)})
        print("H15", fm, m["trades"], fmt(m["exp_r"]), fmt(m["t_stat"], 2), "funding", fmt(m["funding_r"]), flush=True)
    res["h15_plain_check"] = h15_plain
    # per-asset trades for BTC on the BTC grid (for H17 pool_all), and H16 assets
    per = {fm: {} for fm in H.HL_MODELS}
    per_s = {fm: {} for fm in H.HL_MODELS}
    for fm in H.HL_MODELS:
        per[fm]["BTC"] = H.oos_trades(b, sb, folds, FEE_MODELS[fm])
        per_s[fm]["BTC"] = H.oos_trades(b, sb, folds, FEE_MODELS[fm], stress=True)
    for a in H.ASSETS9:
        if only is not None and f"h16_{a}" not in only and not ({ "h17_pool_ex_btc", "h17_pool_all"} & only):
            continue
        d = alt(a, period)
        if d.empty:
            print("missing", a)
            continue
        spec = ExperimentSpec(f"H16_{period}_{a}", "h16", "h16", [Variant("x", H.h9_signals, H.X60)],
                              fee_models=H.HL_MODELS)
        rr = run_experiment(spec, d, write=False)
        sig = H.h9_signals(d)
        reg = H.regimes_of(d, make_folds(d.index, 120, 30))
        afolds = make_folds(d.index, 120, 30)
        for fm in H.HL_MODELS:
            ref = rr[rr.fee_model == fm].iloc[0]
            m = H.single_metrics(d, sig, afolds, FEE_MODELS[fm], reg)
            # consistency check against the unchanged runner
            ok = (int(ref.trades) == m["trades"] and abs((ref.exp_r or 0) - (m["exp_r"] or 0)) < 1e-9)
            save_series(f"h16_{a}", fm, m, period)
            res["h16"].append({"variant": f"h16_{a}", "fee_model": fm, "runner_match": bool(ok),
                               "bars": len(d), "start": str(d.index[0]), "folds_asset": len(afolds), **strip(m)})
            print("H16", a, fm, m["trades"], fmt(m["exp_r"]), fmt(m["t_stat"], 2), "match" if ok else "MISMATCH", flush=True)
            per[fm][a] = H.oos_trades(d, sig, folds, FEE_MODELS[fm])
            per_s[fm][a] = H.oos_trades(d, sig, folds, FEE_MODELS[fm], stress=True)
    for fm in H.HL_MODELS:
        ex = {a: per[fm][a] for a in H.ASSETS9 if a in per[fm]}
        exs = {a: per_s[fm][a] for a in H.ASSETS9 if a in per_s[fm]}
        for name, pa, ps in (("h17_pool_ex_btc", ex, exs), ("h17_pool_all", per[fm], per_s[fm])):
            m = H.pool_metrics(pa, ps, folds, btc_reg)
            save_series(name, fm, m, period)
            res["h17"].append({"variant": name, "fee_model": fm, **strip(m)})
            print("H17", name, fm, m["trades"], fmt(m["exp_r"]), fmt(m["t_stat"], 2), "cluster", fmt(m["cluster_t"], 2), flush=True)
    return res


def dev() -> None:
    res = compute("dev")
    (ALT / "dev_results.json").write_text(json.dumps(res, indent=1, default=str))
    write_report("dev", res)
    index_rows("H15_h9_btc_funding", "HL-direct: H9 + funding", res["h15"])
    index_rows("H16_h9_other_perps", "HL-direct: H9 cross-asset", res["h16"])
    index_rows("H17_h9_multi_asset_pool", "HL-direct: H9 pooled multi-asset", res["h17"])
    print(E.multiple_testing_context(REP / "index.csv"))


def write_report(period: str, res: dict, extra: str = "") -> None:
    L = [f"# Experiment {DATE} · H15–H17 HL-direct follow-ups of H9 ({period})", "",
         "Pre-registration: docs/research-backlog.md, section 'H15–H17 — pre-registration 2026-12-15' (commit 738251c). "
         "Fee models: HL-direct only (hl_taker 0.045 %, hl_maker 0.015 % / SL 0.045 %).", ""]
    if period == "dev":
        L += ["## H15 — H9 BTC with funding", "", HDR] + [row_md(r) for r in res["h15"]] + [""]
        pc = res["h15_plain_check"]
        L += ["Reproduction check, H9 without funding (index: hl_taker 241 trades +0.254 t 2.12; hl_maker 236 +0.284 t 2.33): "
              + "; ".join(f"{k}: {v['trades']} trades {fmt(v['exp_r'])} t {fmt(v['t_stat'], 2)}" for k, v in pc.items()), ""]
    else:
        L += ["## H15 — H9 BTC with funding (replication)", "", HDR] + [row_md(r) for r in res["h15"]] + [""]
    L += ["## H16 — unchanged H9 rule on other perps", "", HDR] + [row_md(r) for r in res["h16"]] + [""]
    L += ["runner consistency (matches experiment.run_experiment): "
          + ("all rows" if all(r.get("runner_match", True) for r in res["h16"]) else "MISMATCH"), ""]
    L += ["## H17 — pooled multi-asset", "", HDR] + [row_md(r) for r in res["h17"]] + [""]
    for r in res["h17"]:
        L.append(f"- {r['variant']} / {r['fee_model']} trades per asset: {r['per_asset_trades']}")
    if extra:
        L += ["", extra]
    (REP / f"{DATE}_H15_H17_hl_direct_{period}.md").write_text("\n".join(L) + "\n")


def compute_subset(qual: set[str]) -> dict:
    """Replication restricted to qualifying variants (no pooled variant qualified -> only H15 / H16 assets needed)."""
    res: dict = {"period": "repl", "h15": [], "h16": [], "h17": []}
    if "h15_h9_btc_funding" in qual:
        b = btc("repl")
        folds = make_folds(b.index, 120, 30)
        reg = H.regimes_of(b, folds)
        sb = H.h9_signals(b)
        print(f"repl H15: bars {len(b)} folds {len(folds)} {folds[0].test_start.date()} -> {folds[-1].test_end.date()}", flush=True)
        for fm in H.HL_MODELS:
            m = H.single_metrics(b, sb, folds, FEE_MODELS[fm], reg, funding=funding())
            save_series("h15_h9_btc_funding", fm, m, "repl")
            res["h15"].append({"variant": "h15_h9_btc_funding", "fee_model": fm, **strip(m)})
            print("H15", fm, m["trades"], fmt(m["exp_r"]), fmt(m["t_stat"], 2), "funding", fmt(m["funding_r"]), flush=True)
    for a in H.ASSETS9:
        if f"h16_{a}" not in qual:
            continue
        d = alt(a, "repl")
        afolds = make_folds(d.index, 120, 30)
        reg = H.regimes_of(d, afolds)
        sig = H.h9_signals(d)
        print(f"repl H16 {a}: bars {len(d)} {d.index[0]} folds {len(afolds)}", flush=True)
        for fm in H.HL_MODELS:
            m = H.single_metrics(d, sig, afolds, FEE_MODELS[fm], reg)
            save_series(f"h16_{a}", fm, m, "repl")
            res["h16"].append({"variant": f"h16_{a}", "fee_model": fm, "runner_match": True, **strip(m)})
            print("H16", a, fm, m["trades"], fmt(m["exp_r"]), fmt(m["t_stat"], 2), flush=True)
    return res


def repl() -> None:
    dev_res = json.loads((ALT / "dev_results.json").read_text())
    qual = sorted({r["variant"] for k in ("h15", "h16", "h17") for r in dev_res[k] if H.qualifies(r)})
    print("qualifying variants:", qual, flush=True)
    if not qual:
        print("nothing qualifies; 2019-21 left unused")
        return
    pools = {"h17_pool_ex_btc", "h17_pool_all"} & set(qual)
    res = compute("repl") if pools else compute_subset(set(qual))
    for k in ("h15", "h16", "h17"):
        res[k] = [r for r in res[k] if r["variant"] in qual]
    res["qualifying"] = qual
    (ALT / "repl_results.json").write_text(json.dumps(res, indent=1, default=str))
    write_report("repl", res, "Qualifying development variants (net exp > 0 and t >= 1 on hl_taker or hl_maker): " + ", ".join(qual))
    if res["h15"]:
        index_rows("H15_h9_btc_funding_repl_2019_2021", "HL-direct: H9 + funding (replication)", res["h15"])
    if res["h16"]:
        index_rows("H16_h9_other_perps_repl_2019_2021", "HL-direct: H9 cross-asset (replication)", res["h16"])
    if res["h17"]:
        index_rows("H17_h9_multi_asset_pool_repl_2019_2021", "HL-direct: H9 pooled (replication)", res["h17"])


def dsr() -> None:
    idx = REP / "index.csv"
    ctx = E.multiple_testing_context(idx)
    N = ctx["tests"]
    dev_res = json.loads((ALT / "dev_results.json").read_text())
    out = []
    for k in ("h15", "h16", "h17"):
        for r in dev_res[k]:
            s = pd.read_csv(SERIES / f"dev_{r['variant']}_{r['fee_model']}.csv")["r"].to_numpy()
            fm = r["fee_model"]
            v_all = E.trial_sharpes(idx, fm)
            v30 = E.trial_sharpes(idx, fm, min_trades=30)
            row = {"variant": r["variant"], "fee_model": fm, "T": len(s)}
            for lab, v in (("primary", v_all), ("ge30", v30)):
                d = E.deflated_sharpe(s, N, float(v.var(ddof=1)))
                row[f"sr0_{lab}"] = d["sr0"]
                row[f"dsr_{lab}"] = d["dsr"]
                row["sr"] = d["sr"]
                row["psr0"] = d["psr0"]
            out.append(row)
    df = pd.DataFrame(out)
    df.to_csv(ALT / "dsr.csv", index=False)
    print(ctx)
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        print(df.round(4).to_string(index=False))


if __name__ == "__main__":
    {"dev": dev, "repl": repl, "dsr": dsr}[sys.argv[1]]()
