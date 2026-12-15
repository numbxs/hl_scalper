"""N5 (docs/research-backlog.md "N5 — pre-registration 2026-12-15"): Nobitex N1 / N3 / N4 reruns at VIP2 fees.

usage: OMP_NUM_THREADS=1 python scripts/run_n5.py repro   # base-tier rerun, compared with the original index rows
       OMP_NUM_THREADS=1 python scripts/run_n5.py vip2    # VIP2 development reruns, writes reports + index rows
       OMP_NUM_THREADS=1 python scripts/run_n5.py dsr     # H13 DSR / Bonferroni on the N5 rows (updated N)
       OMP_NUM_THREADS=1 python scripts/run_n5.py n2      # N2 step-1 trigger re-check at VIP2 costs (saved leadlag.json)
Development period only: the Nobitex holdout 2025-07 -> 2026-12 was spent by N4 and is not touched here.
Research only: no orders, no keys, no private endpoints.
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
from run_nobitex import DEV_END, DEV_START, FROZEN_HALF_SPREAD_BP, MARKETS, load, variants  # noqa: E402
from run_n4 import NBX_DEV, load_nbx_daily, nbx_folds  # noqa: E402

from hl_scalper.research import experiment as E  # noqa: E402
from hl_scalper.research.daily_trend import VARIANTS, evaluate_trend, nobitex_bar_costs, trend_signals  # noqa: E402
from hl_scalper.venues.nobitex.costs import tier_costs  # noqa: E402
from hl_scalper.venues.nobitex.evaluate import NRow, append_index, evaluate  # noqa: E402
from hl_scalper.venues.nobitex.signals import n1_trend_signals, n3_book_weekdays  # noqa: E402
from hl_scalper.venues.nobitex.swing import SwingConfig, run_swing  # noqa: E402

OUT = Path("reports/experiments")
INDEX = OUT / "index.csv"
SERIES = Path("data/n5_series")
DATE = datetime.now(E.TEHRAN).strftime("%Y-%m-%d")
EXP = {"N1": "N5_N1_vip2", "N3": "N5_N3_vip2", "N4": "N5_N4_vip2"}
ORIG = {"N1": "N1_nobitex_swing_trend", "N3": "N3_nobitex_book_weekdays", "N4": "N4_nobitex_daily_trend"}
FAMILY = {"N1": "nobitex: swing trend 1h/4h at VIP2 fees", "N3": "nobitex: H9 candidate on Nobitex VIP2 costs",
          "N4": "nobitex: daily-bar Donchian trend, spot long-only, VIP2 fees"}


def label(tier: str, entry: str) -> str:
    return f"nobitex_{entry}" if tier == "base" else f"nobitex_{tier.lower()}_{entry}"


def strict_folds(m: dict) -> float:
    fr = m.get("fold_rows") or []
    return float(np.mean([f["total_r"] > 0 for f in fr])) if fr else 0.0


def run_swing_family(tier: str) -> dict[str, list[NRow]]:
    rows: dict[str, list[NRow]] = {"N1": [], "N3": []}
    for mkt in MARKETS:
        df = load(mkt)
        sigs = {"N1": n1_trend_signals(df), "N3": n3_book_weekdays(df)}
        start = max(DEV_START, df.index[0] + pd.Timedelta(days=60))
        c = tier_costs(mkt, FROZEN_HALF_SPREAD_BP[mkt][0], tier)
        for fam, name, fn, kw in variants():
            for entry in ("taker", "maker"):
                met = evaluate(df, sigs[fam], c, SwingConfig(entry=entry, **kw), start, DEV_END)
                rows[fam].append(NRow(name, mkt, label(tier, entry), met))
                print(f"{tier} {name:22s} {mkt} {entry:5s} n={met['trades']:4d} exp={E._f(met['exp_r'], 3)} "
                      f"t={E._f(met['t_stat'])} folds+={met['pos_fold_frac']:.0%}", flush=True)
    return rows


def run_n4_family(tier: str) -> list[NRow]:
    rows = []
    for mkt in MARKETS:
        df = load_nbx_daily(mkt)
        folds = nbx_folds(df, *NBX_DEV)
        costs = nobitex_bar_costs(tier_costs(mkt, FROZEN_HALF_SPREAD_BP[mkt][0], tier))
        for p in VARIANTS:
            sig = trend_signals(df, p)
            for mode in ("taker", "maker"):
                m = evaluate_trend(df, sig, costs, folds, entry_mode=mode, long_only=True, notional_cap=1.0)
                rows.append(NRow(p.name, mkt, label(tier, mode), m))
                print(f"{tier} {p.name:18s} {mkt:7s} {mode:5s} n={m['trades']:3d} exp={E._f(m['exp_r'], 3)} "
                      f"t={E._f(m['t_stat'])} folds+={m['pos_fold_frac']:.0%}", flush=True)
    return rows


def swing_series(tier: str) -> dict[str, dict[str, list[float]]]:
    """Per-trade net R of the N1/N3 rows (evaluate() does not return the series)."""
    out: dict[str, dict[str, list[float]]] = {"N1": {}, "N3": {}}
    for mkt in MARKETS:
        df = load(mkt)
        sigs = {"N1": n1_trend_signals(df), "N3": n3_book_weekdays(df)}
        start = max(DEV_START, df.index[0] + pd.Timedelta(days=60))
        c = tier_costs(mkt, FROZEN_HALF_SPREAD_BP[mkt][0], tier)
        for fam, name, fn, kw in variants():
            for entry in ("taker", "maker"):
                tr = run_swing(df.loc[start:DEV_END], sigs[fam].loc[start:DEV_END], c, SwingConfig(entry=entry, **kw))
                f = tr[~tr["missed"].astype(bool)] if len(tr) else tr
                out[fam][f"{name}@{mkt}|{label(tier, entry)}"] = [float(x) for x in f["r"]]
    return out


def all_rows(tier: str):
    sw = run_swing_family(tier)
    return {"N1": sw["N1"], "N3": sw["N3"], "N4": run_n4_family(tier)}


def repro() -> None:
    idx = pd.read_csv(INDEX)
    rows = all_rows("base")
    bad = tot = 0
    for fam, rs in rows.items():
        for r in rs:
            tot += 1
            o = idx[(idx.experiment == ORIG[fam]) & (idx.variant == f"{r.variant}@{r.market}") & (idx.fee_model == r.fee_model)]
            m = r.metrics
            ok = len(o) == 1 and int(o.trades.iloc[0]) == m["trades"] and abs(o.exp_r.iloc[0] - m["exp_r"]) < 1e-3 \
                and abs(o.t_stat.iloc[0] - m["t_stat"]) < 1e-2
            if not ok:
                bad += 1
                print("MISMATCH", fam, r.variant, r.market, r.fee_model, m["trades"], m["exp_r"], m["t_stat"],
                      o[["trades", "exp_r", "t_stat"]].to_dict("records"))
    print(f"reproduction: {tot - bad} of {tot} rows match")


def vip2() -> None:
    SERIES.mkdir(parents=True, exist_ok=True)
    rows = all_rows("VIP2")
    base = all_rows("base")
    ser = swing_series("VIP2")
    for fam in ("N1", "N3"):
        (SERIES / f"{fam}.json").write_text(json.dumps(ser[fam]))
    (SERIES / "N4.json").write_text(json.dumps({f"{r.variant}@{r.market}|{r.fee_model}": [float(x) for x in r.metrics["r_series"]]
                                               for r in rows["N4"]}))
    pd.to_pickle({"vip2": rows, "base": base}, SERIES / "rows.pkl")
    for fam in ("N1", "N3", "N4"):
        append_index(rows[fam], EXP[fam], FAMILY[fam], DATE, OUT)
    write_report(rows, base)


def _cmp_table(vip, base):
    b = {(r.variant, r.market, r.fee_model.rsplit("_", 1)[-1]): r.metrics for r in base}
    L = ["| variant | market | costs | trades | gross R | base net R | **VIP2 net R** | t | +folds | strict +folds | regimes+ | max DD % | stress R | cost R | gate |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in vip:
        m = r.metrics
        bm = b[(r.variant, r.market, r.fee_model.rsplit("_", 1)[-1])]
        failed = [k for k, ok in m["checks"].items() if not ok]
        L.append(f"| {r.variant} | {r.market} | {r.fee_model} | {m['trades']} | {E._f(m['gross_exp_r'], 3)} | {E._f(bm['exp_r'], 3)} | "
                 f"**{E._f(m['exp_r'], 3)}** | {E._f(m['t_stat'])} | {m['pos_fold_frac']:.0%} | {strict_folds(m):.0%} | "
                 f"{m['regimes_pos']}/3 | {E._f(m['max_dd_pct'], 1)} | {E._f(m['stress_exp_r'], 3)} | {E._f(m['fee_r'], 3)} | "
                 f"{'PASS' if m['passed'] else 'fail: ' + ', '.join(failed)} |")
    return L


def write_report(rows, base) -> None:
    L = [f"# Experiment {DATE} · N5 Nobitex reruns at VIP2 fees", "",
         "Pre-registered 2026-12-15 in docs/research-backlog.md (N5 — pre-registration 2026-12-15) before any N5 P&L "
         "computation. Runner scripts/run_n5.py. **Development period only (2020-01 → 2025-06); the Nobitex holdout "
         "2025-07 → 2026-12 was spent by N4 and is not re-run, so every result here is in-sample / exploratory and gate "
         "item 8 cannot be met.**", "",
         "Costs: VIP2 (BTCIRT maker 0.15 % / taker 0.19 %; BTCUSDT maker 0.09 % / taker 0.11 %; https://nobitex.ir/pricing/, "
         "GET https://apiv2.nobitex.ir/v2/options, 2026-12-15). All other costs as N1–N4 (frozen half-spread + 2 bp, stop +5 bp, "
         "margin extension / pool share, 2× cap). Stress = all costs × 1.5.", "",
         "+folds: N1/N3 as in the original runs (folds with ≥ 1 trade); N4 strict (all folds). 'strict +folds' counts all folds.", ""]
    for fam in ("N1", "N3", "N4"):
        L += [f"## {fam} at VIP2 ({EXP[fam]})", ""] + _cmp_table(rows[fam], base[fam]) + [""]
    (OUT / f"{DATE}_N5_nobitex_vip2.md").write_text("\n".join(L) + "\n")


def side_trials(fm: str, min_trades: int = 2) -> pd.Series:
    side = fm.rsplit("_", 1)[-1]
    d = pd.read_csv(INDEX)
    # H13 mapping: trials at the same fee model, plus Nobitex rows of the same side (base tier and VIP2)
    same = (d["fee_model"] == fm) | d["fee_model"].isin([f"nobitex_{side}", f"nobitex_vip2_{side}"])
    d = d[same & d["t_stat"].notna() & (d["trades"] >= max(min_trades, 2))]
    d = d.drop_duplicates(["experiment", "variant"], keep="last")
    return (d["t_stat"] / np.sqrt(d["trades"])).astype(float)


def dsr() -> None:
    mt = E.multiple_testing_context(INDEX)
    N = mt["tests"]
    idx = pd.read_csv(INDEX)
    out = []
    for fam in ("N1", "N3", "N4"):
        for key, r in json.loads((SERIES / f"{fam}.json").read_text()).items():
            var, fm = key.split("|")
            r = np.asarray(r, float)
            row = idx[(idx.experiment == EXP[fam]) & (idx.variant == var) & (idx.fee_model == fm)]
            ok = bool(len(row)) and int(row.trades.iloc[-1]) == len(r) and (len(r) == 0 or abs(row.exp_r.iloc[-1] - r.mean()) < 1e-3)
            tri, tv = side_trials(fm), side_trials(fm, 30)
            v = float(tri.var(ddof=1)) if len(tri) > 1 else 0.0
            vv = float(tv.var(ddof=1)) if len(tv) > 1 else 0.0
            d = E.deflated_sharpe(r, N, v)
            out.append({"experiment": EXP[fam], "variant": var, "fee_model": fm, "T": len(r), "repro": ok,
                        "mean_r": float(r.mean()) if len(r) else None, "sr": d["sr"],
                        "t": d["sr"] * np.sqrt(len(r)) if d["sr"] is not None else None, "psr0": d["psr0"], "V": v, "N": N,
                        "sr0": d["sr0"], "dsr": d["dsr"], "sr0_30": E.expected_max_sharpe(N, vv),
                        "dsr_30": E.deflated_sharpe(r, N, vv)["dsr"] if d["sr"] is not None else None,
                        "bonf_t": mt["bonferroni_t"], "rows": mt["rows"], "k_v": len(tri), "k_v30": len(tv)})
    res = pd.DataFrame(out)
    res.round(5).to_csv(SERIES / "dsr.csv", index=False)
    f = E._f
    L = ["", "## Multiple testing: Deflated Sharpe and Bonferroni (H13 helpers, reporting only)", "",
         f"Index after N5: **{N} (experiment, variant) trials / {mt['rows']} rows**; Bonferroni one-sided t threshold "
         f"**{mt['bonferroni_t']:.2f}**. DSR rule (H13): ≥ 0.95. V = variance of trial per-trade Sharpes of the same side "
         "(primary, min 2 trades; trials at the same fee model plus Nobitex rows of the same side, base and VIP2); DSR (V ≥30) = post-hoc V from trials with ≥ 30 trades (as disclosed in H13).", "",
         "| experiment | variant | costs | T | mean R | SR/trade | t | PSR(0) | SR0 | **DSR** | DSR (V ≥30) | t ≥ Bonferroni |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        L.append(f"| {r.experiment} | {r.variant} | {r.fee_model} | {r.T} | {f(r.mean_r, 3)} | {f(r.sr, 3)} | {f(r.t)} | {f(r.psr0, 3)} | "
                 f"{f(r.sr0, 3)} | **{f(r.dsr, 3)}** | {f(r.dsr_30, 3)} | {'yes' if r.t is not None and r.t >= r.bonf_t else 'no'} |")
    p = OUT / f"{DATE}_N5_nobitex_vip2.md"
    txt = p.read_text()
    if "## Multiple testing: Deflated" in txt:
        txt = txt[:txt.index("\n## Multiple testing: Deflated")] + "\n"
    p.write_text(txt.rstrip("\n") + "\n" + "\n".join(L) + "\n")
    with pd.option_context("display.width", 250, "display.max_columns", 40, "display.max_rows", 100):
        print(res.round(4).to_string(index=False))


def n2() -> None:
    d = json.loads(Path("data/nobitex/leadlag.json").read_text())
    L = ["| market | catch-up 5 min after ≥0.3 % move | ≥0.5 % move | VIP2 taker RT (fees + spread + slippage) | VIP2 maker RT (fees only) | trigger |",
         "|---|---|---|---|---|---|"]
    for mkt in MARKETS:
        c = d[f"1m_{mkt}_vs_binance"]["catch_up"]
        cu3, cu5 = c["thr0.003_h5"]["mean_follow_pct"], c["thr0.005_h5"]["mean_follow_pct"]
        co = tier_costs(mkt, FROZEN_HALF_SPREAD_BP[mkt][0], "VIP2")
        taker_rt = 2 * (co.taker + co.half_spread + co.slippage) * 100
        maker_rt = 2 * co.maker * 100
        L.append(f"| {mkt} | {cu3:.3f} % | {cu5:.3f} % | {taker_rt:.3f} % | {maker_rt:.3f} % | {'met' if cu3 > taker_rt else 'not met'} |")
    print("\n".join(L))
    SERIES.mkdir(parents=True, exist_ok=True)
    (SERIES / "n2.md").write_text("\n".join(L) + "\n")


if __name__ == "__main__":
    t0 = time.time()
    {"repro": repro, "vip2": vip2, "dsr": dsr, "n2": n2}[sys.argv[1] if len(sys.argv) > 1 else "repro"]()
    print(f"total {time.time() - t0:.0f}s")
