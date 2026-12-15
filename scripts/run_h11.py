"""H11 (docs/research-backlog.md "H11 — pre-registration 2026-12-12"): delta-neutral funding carry.

usage: OMP_NUM_THREADS=1 python scripts/run_h11.py
Funding: Binance USD-M BTCUSDT 8h funding (data/derivs/binance_funding_full.parquet, fetched with
hl_scalper.data.derivs.binance_funding("2019-12-01", "2026-12-01")). Research only: no orders, no keys.
"""
from __future__ import annotations

import os
import time
from datetime import datetime

os.environ.setdefault("OMP_NUM_THREADS", "1")
import pandas as pd  # noqa: E402

from hl_scalper.data import store  # noqa: E402
from hl_scalper.research import carry as C  # noqa: E402
from hl_scalper.research.experiment import DEFAULT_MODELS, GATE, TEHRAN, _f, multiple_testing_context, regime_of  # noqa: E402
from hl_scalper.research.walkforward import make_folds  # noqa: E402

VARIANTS = [
    C.CarryParams("h11_always"),
    C.CarryParams("h11_thr_3d_15_5", 9, 0.15, 0.05),
    C.CarryParams("h11_thr_3d_8_0", 9, 0.08, 0.0),
    C.CarryParams("h11_thr_7d_12_3", 21, 0.12, 0.03),
]
DEV = ("2022-01-01", "2026-11-30 23:59")
UNT = ("2020-01-01", "2021-12-31 23:59")
HOLDOUT = "data/binance_um_BTCUSDT_1m_holdout_2022_2024.parquet"
UNTOUCHED = "data/binance_um_BTCUSDT_1m_untouched_2019_2021.parquet"
FAMILY = "h: funding carry"


def qualifies(exp_r, t) -> bool:
    return exp_r is not None and t is not None and exp_r > 0 and t >= 1.0


def tval(m) -> float | None:
    return m["t_stat"] if m["trades"] >= 30 else m["fold_t"]


def grid(period, price: pd.Series):
    idx = pd.date_range(period[0], period[1], freq="1h", tz="UTC")
    folds = make_folds(idx, 120, 30)
    df = pd.DataFrame({"close": price})
    regimes = {str(f.test_start.date()): regime_of(df, f.test_start, f.test_end, 0.05) for f in folds}
    return folds, regimes


def run(rates: pd.Series, price: pd.Series, period, variants=VARIANTS) -> list[dict]:
    folds, regimes = grid(period, price)
    start, end = folds[0].test_start, folds[-1].test_end
    out = []
    for p in variants:
        for fm in DEFAULT_MODELS:
            led, eps = C.simulate_carry(rates, p, start, end, C.leg_cost(fm))
            _, eps_s = C.simulate_carry(rates, p, start, end, C.leg_cost(fm, mult=1.5))
            stress = float(eps_s["ret"].mean() / C.R_UNIT) if len(eps_s) else None
            m = C.evaluate_carry(led, eps, folds, regimes, stress)
            out.append({"variant": p.name, "fee_model": fm, "led": led, **m})
    return out


def show(rows):
    for r in rows:
        print(f"{r['variant']:18s} {r['fee_model']:12s} n={r['trades']:4d} gross={_f(r['gross_exp_r'],2)} net={_f(r['exp_r'],3)} t={_f(r['t_stat'])} "
              f"foldT={_f(r['fold_t'])} +fold={r['pos_fold_frac']:.0%} reg={r['regimes_pos']}/3 dd={_f(r['max_dd_pct'],1)} stress={_f(r['stress_exp_r'],2)} "
              f"inmkt={r['in_market_pct']:.0f}% ann={r['acct_ret_ann_pct']:.1f}% sh={_f(r['daily_sharpe'])} "
              f"{'PASS' if r['passed'] else 'fail:' + ','.join(k for k, v in r['checks'].items() if not v)}", flush=True)


def table(title, rows, folds_n):
    L = [f"### {title}", "",
         "| variant | fee model | episodes | gross R | net R | t (episode) | t (fold) | +folds | regimes+ | max DD % | stress R | in mkt % | acct ann % | daily Sharpe (t) | gate |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        failed = [k for k, ok in r["checks"].items() if not ok]
        L.append(f"| {r['variant']} | {r['fee_model']} | {r['trades']} | {_f(r['gross_exp_r'])} | **{_f(r['exp_r'], 3)}** | {_f(r['t_stat'])} | {_f(r['fold_t'])} | "
                 f"{r['pos_fold_frac']:.0%} | {r['regimes_pos']}/3 | {_f(r['max_dd_pct'], 1)} | {_f(r['stress_exp_r'], 2)} | {r['in_market_pct']:.0f} | "
                 f"{_f(r['acct_ret_ann_pct'], 1)} | {_f(r['daily_sharpe'])} ({_f(r['daily_t'])}) | {'PASS' if r['passed'] else 'fail: ' + ', '.join(failed)} |")
    return L


def append_index(rows, date, exp_name):
    idx = "reports/experiments/index.csv"
    recs = []
    for r in rows:
        recs.append({"date": date, "experiment": exp_name, "family": FAMILY, "variant": r["variant"], "fee_model": r["fee_model"],
                     "trades": r["trades"], "trades_per_day": r["trades_per_day"], "win_rate": r["win_rate"], "gross_exp_r": r["gross_exp_r"],
                     "exp_r": r["exp_r"], "t_stat": r["t_stat"], "pos_fold_frac": r["pos_fold_frac"], "regimes_pos": r["regimes_pos"],
                     "regime_exp": ";".join(f"{k}:{_f(v, 3)}" for k, v in r["regime_exp"].items()), "max_dd_pct": r["max_dd_pct"],
                     "stress_exp_r": r["stress_exp_r"], "missed_fill_pct": 0.0, "avg_sl_pct": None, "avg_hold_h": r["avg_hold_h"],
                     "fee_r": r["fee_r"], "passed": r["passed"], "n_failed": r["n_failed"],
                     "failed": ",".join(k for k, ok in r["checks"].items() if not ok)})
    new = pd.DataFrame(recs).round(4)
    old = pd.read_csv(idx)
    old = old[~((old["date"] == date) & (old["experiment"] == exp_name))]
    pd.concat([old, new], ignore_index=True).to_csv(idx, index=False)


def hl_robustness(hl: pd.Series, price: pd.Series) -> list[str]:
    """Non-gate: same variants on HL's own hourly funding summed to 00/08/16 UTC blocks (paid at block end)."""
    r8 = hl.resample("8h", label="right", closed="right").sum()
    r8 = r8[r8.index > hl.index[0]]
    start, end = pd.Timestamp("2023-09-01", tz="UTC"), r8.index[-1]
    L = ["### Robustness (non-gate): Hyperliquid's own funding, 2023-09-01 → " + str(end.date()), "",
         "| variant | fee model | episodes | gross R | net R | in mkt % | acct ann % |", "|---|---|---|---|---|---|---|"]
    days = (end - start).days
    for p in VARIANTS:
        for fm in ("perpx_taker", "hl_taker", "hl_maker"):
            led, eps = C.simulate_carry(r8, p, start, end, C.leg_cost(fm))
            net = (led["funding"] - led["cost"]).sum() * C.ACCOUNT_FRAC / days * 365 * 100
            L.append(f"| {p.name} | {fm} | {len(eps)} | {_f(eps['funding'].mean() / C.R_UNIT if len(eps) else None)} | {_f(eps['ret'].mean() / C.R_UNIT if len(eps) else None, 3)} | "
                     f"{led['pos'].mean() * 100:.0f} | {net:.1f} |")
    return L


def basis_sens(rates: pd.Series, prem: pd.Series) -> list[str]:
    start, end = pd.Timestamp("2025-01-01", tz="UTC"), pd.Timestamp("2026-11-30 16:00", tz="UTC")
    days = (end - start).days
    L = ["### Basis sensitivity (non-gate): Binance premium index, 2025-01-01 → 2026-11-30, hl_taker costs", "",
         "| variant | funding − costs (% of leg notional) | basis P&L (%) | total (%) | account ann % incl. basis |", "|---|---|---|---|---|"]
    for p in VARIANTS:
        led, eps = C.simulate_carry(rates, p, start, end, C.leg_cost("hl_taker"))
        base = (led["funding"] - led["cost"]).sum()
        b = C.basis_pnl(prem, led)
        L.append(f"| {p.name} | {base * 100:.2f} | {b * 100:.2f} | {(base + b) * 100:.2f} | {(base + b) * C.ACCOUNT_FRAC / days * 365 * 100:.1f} |")
    return L


if __name__ == "__main__":
    t0 = time.time()
    date = datetime.now(TEHRAN).strftime("%Y-%m-%d")
    rates = pd.read_parquet("data/derivs/binance_funding_full.parquet")["funding"]
    prem = pd.read_parquet("data/derivs/binance_premium_1h_full.parquet")["premium"]
    print("multiple testing before H11:", multiple_testing_context("reports/experiments/index.csv"), flush=True)
    dev = pd.concat([store.load(HOLDOUT), store.load(store.store_path("binance_um", "BTCUSDT"))])
    dev = dev[~dev.index.duplicated(keep="last")].sort_index()
    px_dev = dev["close"].resample("1h").last().dropna()
    res = run(rates, px_dev, DEV)
    show(res)
    q = sorted({r["variant"] for r in res if qualifies(r["exp_r"], tval(r))})
    print("qualify for untouched replication:", q or "none", flush=True)
    rep = []
    if q:
        px_unt = store.load(UNTOUCHED)["close"].resample("1h").last().dropna()
        rep = run(rates, px_unt, UNT, [p for p in VARIANTS if p.name in q])
        show(rep)
        for r in rep:
            print(r["variant"], r["fee_model"], "replicates(item 8):", qualifies(r["exp_r"], tval(r)), flush=True)
    folds, regimes = grid(DEV, px_dev)
    hl = pd.read_parquet("data/derivs/hl_funding_full.parquet")["funding"]
    lines = [f"# Experiment {date} · H11_funding_carry", "", f"**Family:** {FAMILY}  ",
             "**Hypothesis:** delta-neutral funding carry (short perp + long spot, 1:1) earns more funding than its round-trip costs (pre-registered 2026-12-12, "
             "`docs/research-backlog.md`).", "",
             f"Funding: Binance USD-M BTCUSDT 8h (proxy for HL). Development OOS: {folds[0].test_start.date()} → {folds[-1].test_end.date()}, {len(folds)} folds "
             f"({pd.Series(list(regimes.values())).value_counts().to_dict()}). **R adaptation:** 1R = 1 % of leg notional; trade = carry episode; fold net = funding − event "
             "costs; account = 50 % spot / 50 % perp margin (account return = 0.5 × leg return); hedge assumed perfect; spot-leg fee = same schedule as the perp leg; "
             "maker models assume all legs fill (optimistic). Gate items 1–7 applied as mapped in the pre-registration (items 2 and 4 strictly on episodes).", ""]
    lines += table("Development results (OOS)", res, len(folds)) + [""]
    lines += [f"Replication qualifiers (net exp > 0 and t ≥ 1): {q or 'none'}.", ""]
    if rep:
        lines += table("Item 8 replication, untouched 2020-01 → 2021-12 (run once)", rep, 0) + [""]
        lines += ["Replicates (same sign, t ≥ 1): " + ", ".join(f"{r['variant']}/{r['fee_model']}={qualifies(r['exp_r'], tval(r))}" for r in rep), ""]
    lines += hl_robustness(hl, px_dev) + [""] + basis_sens(rates, prem) + [""]
    best = max(res, key=lambda r: r["exp_r"] if r["exp_r"] is not None else -9)
    lines += [f"## Folds for best row ({best['variant']} / {best['fee_model']})", "", "| test start | regime | net R |", "|---|---|---|"]
    lines += [f"| {k} | {regimes[k]} | {v:.1f} |" for k, v in best["fold_net_r"].items()]
    lines += ["", "Multiple testing: " + str(multiple_testing_context("reports/experiments/index.csv"))]
    open(f"reports/experiments/{date}_H11_funding_carry.md", "w").write("\n".join(lines) + "\n")
    append_index(res, date, "H11_funding_carry")
    if rep:
        append_index(rep, date, "H11_untouched_2020_2021")
    print("multiple testing after H11:", multiple_testing_context("reports/experiments/index.csv"), flush=True)
    print(f"total {time.time() - t0:.0f}s", flush=True)
