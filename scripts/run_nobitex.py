"""Run the pre-registered Nobitex hypotheses N1 and N3 (docs/research-backlog.md, 2026-12-10).

usage: OMP_NUM_THREADS=1 python scripts/run_nobitex.py dev        # development period only
       OMP_NUM_THREADS=1 python scripts/run_nobitex.py holdout    # ONE confirmatory run, qualifying rows only
Parameters are fixed in the backlog; nothing here is tuned.
"""
from __future__ import annotations

import json
import os
import sys
from datetime import datetime
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from hl_scalper.research.experiment import TEHRAN, _f  # noqa: E402
from hl_scalper.venues.nobitex.costs import default_costs  # noqa: E402
from hl_scalper.venues.nobitex.evaluate import NRow, append_index, evaluate, table  # noqa: E402
from hl_scalper.venues.nobitex.signals import n1_trend_signals, n3_book_weekdays  # noqa: E402
from hl_scalper.venues.nobitex.swing import SwingConfig  # noqa: E402

DEV_START, DEV_END = pd.Timestamp("2020-01-01", tz="UTC"), pd.Timestamp("2025-06-30 23:59", tz="UTC")
HOLD_START = pd.Timestamp("2025-07-01", tz="UTC")
MARKETS = ("BTCIRT", "BTCUSDT")
OUT = Path("reports/experiments")
DATE = datetime.now(TEHRAN).strftime("%Y-%m-%d")


# Frozen at the first dev run (2026-12-10 14:2x Tehran): median of the books.jsonl snapshots available then / 2.
# Frozen so that re-runs are reproducible while the sampler keeps adding snapshots.
FROZEN_HALF_SPREAD_BP = {"BTCIRT": (2.01, 54), "BTCUSDT": (2.64, 55)}


def sampled_half_spread_bp(market: str) -> tuple[float, int]:
    if market in FROZEN_HALF_SPREAD_BP:
        return FROZEN_HALF_SPREAD_BP[market]
    rows = [json.loads(x) for x in open("data/nobitex/books.jsonl")]
    sp = [r["spread_bp"] for r in rows if r.get("symbol") == market and "spread_bp" in r]
    return float(np.median(sp) / 2), len(sp)


def load(market: str) -> pd.DataFrame:
    df = pd.read_parquet(f"data/nobitex/{market}_60.parquet").astype(float).sort_index()
    return df[(df["high"] >= df["low"]) & (df["close"] > 0)]


def variants():
    for exit_ in ("trail", "partial"):
        for mode in ("spot", "margin"):
            yield "N1", f"N1_{exit_}_{mode}", n1_trend_signals, dict(mode=mode, exit=exit_, max_hold_bars=336)
    for mode in ("spot", "margin"):
        yield "N3", f"N3_book_wd_{mode}", n3_book_weekdays, dict(mode=mode, exit="fixed", fixed_tp_r=3.0, max_hold_bars=72)


def main(stage: str):
    data = {m: load(m) for m in MARKETS}
    costs = {}
    for m in MARKETS:
        hs, n = sampled_half_spread_bp(m)
        costs[m] = (hs, n)
    sigs = {(fam, m): None for fam in ("N1", "N3") for m in MARKETS}
    for m in MARKETS:
        sigs[("N1", m)] = n1_trend_signals(data[m])
        sigs[("N3", m)] = n3_book_weekdays(data[m])
    rows = {"N1": [], "N3": []}
    qualify = None
    if stage == "holdout":
        idx = pd.read_csv(OUT / "index.csv")
        dev = idx[idx["experiment"].isin(["N1_nobitex_swing_trend", "N3_nobitex_book_weekdays"])]
        qualify = set(dev[(dev["exp_r"] > 0) & (dev["t_stat"] >= 1.0)].apply(lambda r: (r["variant"], r["fee_model"]), axis=1))
        print("qualifying rows for the holdout:", sorted(qualify) or "none", flush=True)
    for m in MARKETS:
        df = data[m]
        start = max(DEV_START, df.index[0] + pd.Timedelta(days=60)) if stage == "dev" else HOLD_START
        end = DEV_END if stage == "dev" else df.index[-1]
        for fam, name, fn, kw in variants():
            for entry in ("taker", "maker"):
                if qualify is not None and (f"{name}@{m}", f"nobitex_{entry}") not in qualify:
                    continue
                c = default_costs(m, costs[m][0])
                cfg = SwingConfig(entry=entry, **kw)
                met = evaluate(df, sigs[(fam, m)], c, cfg, start, end)
                met["window"] = (str(start.date()), str(end.date()))
                rows[fam].append(NRow(name, m, f"nobitex_{entry}", met))
                print(f"{stage} {name:22s} {m} {entry:5s} n={met['trades']:4d} exp={_f(met['exp_r'], 3)} t={_f(met['t_stat'])} "
                      f"folds+={met['pos_fold_frac']:.0%} reg={met['regimes_pos']} dd={_f(met['max_dd_pct'], 1)} stress={_f(met['stress_exp_r'], 3)}", flush=True)
    write(stage, rows, data, costs)


def bh(df, start, end):
    d = df.loc[start:end, "close"]
    return (d.iloc[-1] / d.iloc[0] - 1) * 100 if len(d) > 1 else float("nan")


def write(stage, rows, data, costs):
    specs = {"N1": ("N1_nobitex_swing_trend", "nobitex: swing trend 1h/4h",
                    "Murphy 4h trend filter + 1h pullback/breakout entries with ATR stops and trailing / partial exits are net positive on Nobitex costs."),
             "N3": ("N3_nobitex_book_weekdays", "nobitex: H9 candidate on Nobitex costs",
                    "The H9 candidate (book 1h/4h, weekdays) keeps a positive net expectancy on Nobitex spot / margin costs.")}
    for fam, rs in rows.items():
        if not rs:
            continue
        name, family, hyp = specs[fam]
        if stage == "holdout":
            name, family = name + "_holdout", family + " (holdout confirmation)"
        w = rs[0].metrics["window"]
        lines = [f"# Experiment {DATE} · {name}", "", f"**Family:** {family}  ", f"**Hypothesis:** {hyp}", "",
                 "Pre-registered 2026-12-10 in docs/research-backlog.md (commit 9303e9b) before any run; parameters unchanged.",
                 f"Window: {'development' if stage == 'dev' else 'HOLDOUT (one confirmatory run)'}; per market start/end below; consecutive 30-day folds; "
                 "regime of a fold = market return > +5 % bull, < −5 % bear, else range (in the market's own quote currency).", "",
                 "Costs: base fee tier (BTCIRT 0.25 % maker / 0.25 % taker; BTCUSDT 0.10 % / 0.13 %), taker fills pay the sampled half-spread "
                 "+ 2 bp (stops +5 bp); maker = post-only at the signal close for one bar, fills only on trade-through; margin adds the extension "
                 "fee (0.05 %/day of the delegated value, per started 8 h, assumed always charged) and the 0.5 %/extension-day pool share of profits; "
                 "leverage cap 2×, risk 0.5 % of equity per 1 R, spot notional ≤ 1× equity. Stress = all costs × 1.5.", ""]
        for m in MARKETS:
            hs, n = costs[m]
            mr = [r for r in rs if r.market == m]
            if mr:
                ws, we = mr[0].metrics["window"]
                lines.append(f"- {m}: window {ws} → {we}; sampled half-spread {hs:.2f} bp (median of n={n} order-book snapshots / 2, 2026-12-10, frozen); buy & hold over the window {bh(data[m], ws, we):+.0f} %")
        lines += ["", "## Results", ""] + table(rs)
        lines += ["", "## Regime split (net R per trade)", "", "| variant | market | costs | bull | bear | range |", "|---|---|---|---|---|---|"]
        for r in rs:
            re = r.metrics["regime_exp"]
            lines.append(f"| {r.variant} | {r.market} | {r.fee_model} | {_f(re['bull'], 3)} | {_f(re['bear'], 3)} | {_f(re['range'], 3)} |")
        lines += ["", "Gate: ≥150 trades, net expectancy ≥ +0.10 R, t ≥ 2, ≥ 2 of 3 regimes positive, > 50 % folds positive, max DD ≤ 20 %, "
                  "stress expectancy ≥ 0, parameters fixed before the run; holdout: same sign, t ≥ 1.",
                  f"Multiple testing: {sum(len(v) for v in rows.values())} rows in this batch."]
        (OUT / f"{DATE}_{name}.md").write_text("\n".join(lines) + "\n")
        append_index(rs, name, family, DATE, OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "dev")
