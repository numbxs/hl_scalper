"""Summarise data/nobitex/books.jsonl (public order-book snapshots) into a markdown table."""
import json

import numpy as np
import pandas as pd

rows = [json.loads(x) for x in open("data/nobitex/books.jsonl")]
df = pd.DataFrame([r for r in rows if "spread_bp" in r])
err = sum(1 for r in rows if "error" in r)
t0, t1 = pd.to_datetime(df["ts"].min(), unit="s", utc=True), pd.to_datetime(df["ts"].max(), unit="s", utc=True)
teh = lambda t: t.tz_convert("Asia/Tehran").strftime("%Y-%m-%d %H:%M")
print(f"{len(df)} snapshots ({err} failed requests), {teh(t0)} → {teh(t1)} Asia/Tehran\n")
print("| market | n | spread bp median | p10–p90 | depth ±10 bp (bid/ask) | depth ±50 bp (bid/ask) | impact bp, small / mid / large order (buy, sell) |")
print("|---|---|---|---|---|---|---|")
for s, g in df.groupby("symbol"):
    q = "IRT (toman)" if s.endswith("IRT") else "USDT"
    div = 10 if s.endswith("IRT") else 1  # rial -> toman
    imp = [c for c in g.columns if c.startswith("impact_buy_") and g[c].notna().any()]
    sizes = sorted({float(c.split("_")[-1]) for c in imp})
    cells = []
    for z in sizes:
        b, se = g[f"impact_buy_{z:g}"].median(), g[f"impact_sell_{z:g}"].median()
        cells.append(f"{z / div:,.0f} {q}: {b:.1f}/{se:.1f}")
    print(f"| {s} | {len(g)} | {g.spread_bp.median():.2f} | {g.spread_bp.quantile(.1):.2f}–{g.spread_bp.quantile(.9):.2f} | "
          f"{g.depth_bid_10bp.median() / div:,.0f} / {g.depth_ask_10bp.median() / div:,.0f} {q} | "
          f"{g.depth_bid_50bp.median() / div:,.0f} / {g.depth_ask_50bp.median() / div:,.0f} {q} | {'; '.join(cells)} |")
