"""Gate metrics + standard report/index rows for Nobitex swing runs (same gate and index.csv schema as
hl_scalper.research.experiment)."""
from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd

from ...research.experiment import GATE, _f, regime_of, t_stat
from .costs import NobitexCosts
from .swing import SwingConfig, run_swing


@dataclass
class NRow:
    variant: str
    market: str
    fee_model: str
    metrics: dict


def folds_30d(start: pd.Timestamp, end: pd.Timestamp, days: int = 30) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    out, s = [], start
    while s + pd.Timedelta(days=days) <= end + pd.Timedelta(hours=1):
        out.append((s, s + pd.Timedelta(days=days)))
        s += pd.Timedelta(days=days)
    return out


def _maxdd(eq: np.ndarray, eq0: float = 100.0) -> float:
    if len(eq) == 0:
        return 0.0
    e = np.concatenate([[eq0], eq])
    return float(((e / np.maximum.accumulate(e)) - 1).min() * 100)


def evaluate(df: pd.DataFrame, sig: pd.DataFrame, costs: NobitexCosts, cfg: SwingConfig,
             start: str | pd.Timestamp, end: str | pd.Timestamp, regime_thr: float = 0.05) -> dict:
    start, end = pd.Timestamp(start, tz="UTC") if pd.Timestamp(start).tzinfo is None else pd.Timestamp(start), \
        pd.Timestamp(end, tz="UTC") if pd.Timestamp(end).tzinfo is None else pd.Timestamp(end)
    d = df.loc[start:end]
    s = sig.loc[start:end].copy()
    # signals must be computed on the full history (warm-up) and only *traded* inside the window
    tr = run_swing(d, s, costs, cfg)
    st = run_swing(d, s, costs.stressed(1.5), cfg)
    filled = tr[~tr["missed"].astype(bool)] if len(tr) else tr
    st_f = st[~st["missed"].astype(bool)] if len(st) else st
    days = max(1.0, (d.index[-1] - d.index[0]).total_seconds() / 86400) if len(d) else 1.0
    r = filled["r"].to_numpy(float) if len(filled) else np.array([])
    folds = folds_30d(d.index[0], d.index[-1]) if len(d) else []
    fold_rows, reg_r = [], {"bull": [], "bear": [], "range": []}
    for fs, fe in folds:
        ft = filled[(filled["entry_ts"] >= fs) & (filled["entry_ts"] < fe)] if len(filled) else filled
        reg = regime_of(d, fs, fe - pd.Timedelta(hours=1), regime_thr)
        tot = float(ft["r"].sum()) if len(ft) else 0.0
        fold_rows.append({"test_start": str(fs.date()), "regime": reg, "trades": int(len(ft)), "total_r": round(tot, 2)})
        if len(ft):
            reg_r[reg] += list(ft["r"])
    pos_folds = [fr["total_r"] > 0 for fr in fold_rows if fr["trades"] > 0]
    regime_exp = {k: (float(np.mean(v)) if v else None) for k, v in reg_r.items()}
    m = {
        "trades": int(len(r)), "trades_per_day": len(r) / days,
        "win_rate": float((r > 0).mean()) if len(r) else None,
        "gross_exp_r": float(filled["gross_r"].mean()) if len(r) else None,
        "exp_r": float(r.mean()) if len(r) else None, "t_stat": t_stat(r),
        "pos_fold_frac": float(np.mean(pos_folds)) if pos_folds else 0.0,
        "regimes_pos": sum(1 for v in regime_exp.values() if v is not None and v > 0),
        "regime_exp": regime_exp,
        "max_dd_pct": _maxdd(filled["equity"].to_numpy(float)) if len(r) else 0.0,
        "stress_exp_r": float(st_f["r"].mean()) if len(st_f) else None,
        "missed_fill_pct": float(tr["missed"].astype(bool).mean() * 100) if len(tr) else 0.0,
        "avg_sl_pct": float(filled["sl_pct"].mean() * 100) if len(r) else None,
        "avg_hold_h": float(filled["hold_h"].mean()) if len(r) else None,
        "fee_r": float((filled["fee_r"] + filled["margin_r"]).mean()) if len(r) else None,
        "margin_r": float(filled["margin_r"].mean()) if len(r) else None,
        "final_equity": float(filled["equity"].iloc[-1]) if len(r) else 100.0,
        "fold_rows": fold_rows, "n_folds": len(folds),
        "longs": int((filled["side"] == 1).sum()) if len(r) else 0, "shorts": int((filled["side"] == -1).sum()) if len(r) else 0,
    }
    m.update(GATE.evaluate(m))
    return m


INDEX_COLS = ["date", "experiment", "family", "variant", "fee_model", "trades", "trades_per_day", "win_rate", "gross_exp_r", "exp_r",
              "t_stat", "pos_fold_frac", "regimes_pos", "regime_exp", "max_dd_pct", "stress_exp_r", "missed_fill_pct", "avg_sl_pct",
              "avg_hold_h", "fee_r", "passed", "n_failed", "failed"]


def append_index(rows: list[NRow], experiment: str, family: str, date: str, out_dir: Path) -> None:
    recs = []
    for nr in rows:
        m = nr.metrics
        recs.append({**{k: m.get(k) for k in INDEX_COLS if k in m}, "date": date, "experiment": experiment, "family": family,
                     "variant": f"{nr.variant}@{nr.market}", "fee_model": nr.fee_model,
                     "regime_exp": ";".join(f"{k}:{_f(v, 3)}" for k, v in m["regime_exp"].items()),
                     "failed": ",".join(k for k, ok in m["checks"].items() if not ok)})
    new = pd.DataFrame(recs)[INDEX_COLS].round(4)
    idx = out_dir / "index.csv"
    if idx.exists():
        old = pd.read_csv(idx)
        old = old[~((old["date"] == date) & (old["experiment"] == experiment))]
        new = pd.concat([old, new], ignore_index=True)
    new.to_csv(idx, index=False)


def table(rows: list[NRow]) -> list[str]:
    lines = ["| variant | market | costs | trades | /day | L/S | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed % | avg SL % | avg hold h | cost R | gate |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for nr in rows:
        m = nr.metrics
        failed = [k for k, ok in m["checks"].items() if not ok]
        lines.append(f"| {nr.variant} | {nr.market} | {nr.fee_model} | {m['trades']} | {_f(m['trades_per_day'], 3)} | {m['longs']}/{m['shorts']} | "
                     f"{_f(m['win_rate'])} | {_f(m['gross_exp_r'], 3)} | **{_f(m['exp_r'], 3)}** | {_f(m['t_stat'])} | {m['pos_fold_frac']:.0%} | "
                     f"{m['regimes_pos']}/3 | {_f(m['max_dd_pct'], 1)} | {_f(m['stress_exp_r'], 3)} | {_f(m['missed_fill_pct'], 0)} | "
                     f"{_f(m['avg_sl_pct'])} | {_f(m['avg_hold_h'], 0)} | {_f(m['fee_r'], 3)} | {'PASS' if m['passed'] else 'fail: ' + ', '.join(failed)} |")
    return lines
