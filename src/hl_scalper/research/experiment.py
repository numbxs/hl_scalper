"""Reusable experiment runner with an explicit promotion gate (docs/research-backlog.md).

    spec = ExperimentSpec(name="book_1h_4h", hypothesis="...", variants=[Variant("v", fn, exec_overrides)])
    results = run_experiment(spec, df)

For every variant x fee model it runs:
  * walk-forward OOS: monthly folds (default 120 d train -> 30 d test). Fixed-parameter variants are
    traded unchanged in every fold (parameters fixed before OOS); with ``select=True`` an extra row picks,
    per fold, the variant with the best *training* total R (selection uses train data only);
  * a continuous compounding OOS account (equity curve, max drawdown; research mode, no DD halt);
  * a cost-stress run with fees and slippage x1.5;
then evaluates the gate and writes reports/experiments/<date>_<name>.md + appends reports/experiments/index.csv.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd

from ..backtest import FEE_SCHEMES, ExecConfig, FeeScheme, RiskConfig, run_backtest
from .walkforward import make_folds, walk_forward

TEHRAN = timezone(timedelta(hours=3, minutes=30))


@dataclass(frozen=True)
class FeeModel:
    name: str
    fees: FeeScheme
    entry_mode: str   # "taker" | "maker"
    tp_mode: str      # "taker" | "maker"
    desc: str


FEE_MODELS: dict[str, FeeModel] = {
    "perpx_taker": FeeModel("perpx_taker", FEE_SCHEMES["perpx"], "taker", "taker", "PerpX 0.145% taker all legs"),
    "perpx_maker": FeeModel("perpx_maker", FEE_SCHEMES["perpx"], "maker", "maker",
                            "PerpX: post-only limit entry (fills only on trade-through, missed otherwise) 0.115%, limit TP 0.115%, SL taker 0.145%"),
    "hl_taker": FeeModel("hl_taker", FEE_SCHEMES["hl"], "taker", "taker", "Hyperliquid direct tier 0: 0.045% taker all legs"),
    "hl_maker": FeeModel("hl_maker", FEE_SCHEMES["hl"], "maker", "maker", "Hyperliquid direct: maker entry/TP 0.015%, SL taker 0.045%"),
}
DEFAULT_MODELS = ("perpx_taker", "perpx_maker", "hl_taker", "hl_maker")


@dataclass(frozen=True)
class Gate:
    min_trades: int = 150
    min_exp_r: float = 0.10
    min_t: float = 2.0
    min_regimes_pos: int = 2          # of bull / bear / range
    min_pos_fold_frac: float = 0.5    # strictly more than half of OOS folds positive
    max_dd_pct: float = 20.0          # live drawdown halt
    stress_min_exp_r: float = 0.0     # with fees and slippage x1.5

    def evaluate(self, m: dict) -> dict:
        checks = {
            "trades": m["trades"] >= self.min_trades,
            "expectancy": (m["exp_r"] or -9) >= self.min_exp_r,
            "t_stat": (m["t_stat"] or -9) >= self.min_t,
            "regimes": m["regimes_pos"] >= self.min_regimes_pos,
            "folds": m["pos_fold_frac"] > self.min_pos_fold_frac,
            "max_dd": abs(m["max_dd_pct"]) <= self.max_dd_pct,
            "cost_stress": (m["stress_exp_r"] if m["stress_exp_r"] is not None else -9) >= self.stress_min_exp_r,
        }
        return {"checks": checks, "passed": all(checks.values()), "n_failed": sum(not v for v in checks.values())}


GATE = Gate()


@dataclass
class Variant:
    name: str
    fn: Callable[[pd.DataFrame], pd.DataFrame]
    exec_overrides: dict = field(default_factory=dict)
    fee_models: tuple[str, ...] | None = None   # None = all models of the spec
    note: str = ""


@dataclass
class ExperimentSpec:
    name: str
    family: str
    hypothesis: str
    variants: list[Variant]
    fee_models: tuple[str, ...] = DEFAULT_MODELS
    select: bool = False
    train_days: int = 120
    test_days: int = 30
    regime_thr: float = 0.05
    notes: str = ""


def t_stat(r) -> float | None:
    r = np.asarray(r, float)
    if len(r) < 3 or r.std(ddof=1) == 0:
        return None
    return float(r.mean() / r.std(ddof=1) * math.sqrt(len(r)))


def regime_of(df: pd.DataFrame, start, end, thr: float) -> str:
    seg = df["close"].loc[start:end]
    if len(seg) < 2:
        return "range"
    ret = seg.iloc[-1] / seg.iloc[0] - 1
    return "bull" if ret > thr else "bear" if ret < -thr else "range"


def _maxdd(trades: pd.DataFrame, eq0: float = 100.0) -> float:
    if trades.empty:
        return 0.0
    eq = np.concatenate([[eq0], trades["equity"].to_numpy()])
    return float(((eq / np.maximum.accumulate(eq)) - 1).min() * 100)


def evaluate_signals(df: pd.DataFrame, sig_sets: list[tuple[dict, pd.DataFrame]], folds, fm: FeeModel,
                     ec: ExecConfig, risk: RiskConfig, regimes: dict, label: str) -> dict:
    ec = replace(ec, entry_mode=fm.entry_mode, tp_mode=fm.tp_mode)
    wf = walk_forward(df, sig_sets, folds, fm.fees, ec, risk, strategy=label, min_train_trades=0 if len(sig_sets) == 1 else 20)
    t = wf.oos_trades
    start, end = folds[0].test_start, folds[-1].test_end
    days = (end - start).total_seconds() / 86400
    fold_r = {r["test_start"]: r["total_r"] for r in wf.fold_rows}
    pos_fold_frac = float(np.mean([v > 0 for v in fold_r.values()])) if fold_r else 0.0
    reg_r: dict[str, list] = {"bull": [], "bear": [], "range": []}
    if len(t):
        for fold, g in t.groupby("fold"):
            reg_r[regimes[fold]].extend(g["r"].tolist())
    reg_exp = {k: (float(np.mean(v)) if v else None) for k, v in reg_r.items()}
    regimes_pos = sum(1 for v in reg_exp.values() if v is not None and v > 0)
    # continuous account + cost stress use the first (or only) candidate; selection rows reuse fold choices
    params_sig = sig_sets[0][1] if len(sig_sets) == 1 else None
    if params_sig is not None:
        cont = run_backtest(df, params_sig, fm.fees, ec, risk, start, end)
        stress_fees = FeeScheme(fm.fees.name + "x1.5", fm.fees.taker * 1.5, fm.fees.maker * 1.5)
        ec_s = replace(ec, slippage_bps=ec.slippage_bps * 1.5, sl_extra_slippage_bps=ec.sl_extra_slippage_bps * 1.5)
        stress_wf = walk_forward(df, sig_sets, folds, stress_fees, ec_s, risk, strategy=label, min_train_trades=0)
        stress_exp = float(stress_wf.oos_trades["r"].mean()) if len(stress_wf.oos_trades) else None
        maxdd = _maxdd(cont.trades)
        missed = cont.rejections.get("maker_not_filled", 0)
        n_cont = len(cont.trades)
    else:
        stress_exp, maxdd, missed, n_cont = None, min((r["max_dd_pct"] for r in wf.fold_rows), default=0.0), 0, len(t)
    n = len(t)
    exp = float(t["r"].mean()) if n else None
    m = {"trades": n, "trades_per_day": round(n / days, 3), "win_rate": float((t["r"] > 0).mean()) if n else None,
         "exp_r": exp, "gross_exp_r": float(t["gross_r"].mean()) if n else None, "t_stat": t_stat(t["r"]) if n else None,
         "pos_fold_frac": pos_fold_frac, "folds": len(fold_r), "regimes_pos": regimes_pos, "regime_exp": reg_exp,
         "max_dd_pct": maxdd, "stress_exp_r": stress_exp,
         "missed_fill_pct": (missed / (missed + n_cont) * 100) if (missed + n_cont) else 0.0,
         "avg_sl_pct": float(t["sl_pct"].mean() * 100) if n else None,
         "avg_hold_h": float(t["hold_min"].mean() / 60) if n else None,
         "fee_r": float((t["gross_r"] - t["r"]).mean()) if n else None,
         "fold_rows": wf.fold_rows,
         "r_series": t["r"].to_numpy(dtype=float) if n else np.array([], float)}   # per-trade net R (H13 DSR)
    m.update(GATE.evaluate(m))
    return m


def run_experiment(spec: ExperimentSpec, df: pd.DataFrame, out_dir: str | Path = "reports/experiments",
                   exec_cfg: ExecConfig = ExecConfig(max_hold_bars=1440), risk: RiskConfig = RiskConfig(max_dd_halt=None),
                   date: str | None = None, write: bool = True) -> pd.DataFrame:
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    date = date or datetime.now(TEHRAN).strftime("%Y-%m-%d")
    folds = make_folds(df.index, spec.train_days, spec.test_days)
    regimes = {str(f.test_start.date()): regime_of(df, f.test_start, f.test_end, spec.regime_thr) for f in folds}
    sigs = {v.name: v.fn(df) for v in spec.variants}
    rows = []
    for v in spec.variants:
        ec = replace(exec_cfg, **v.exec_overrides)
        for fmn in (v.fee_models or spec.fee_models):
            m = evaluate_signals(df, [({"variant": v.name}, sigs[v.name])], folds, FEE_MODELS[fmn], ec, risk, regimes, v.name)
            rows.append({"variant": v.name, "fee_model": fmn, **m})
    if spec.select and len(spec.variants) > 1:
        ec = replace(exec_cfg, **spec.variants[0].exec_overrides)
        for fmn in spec.fee_models:
            m = evaluate_signals(df, [({"variant": k}, s) for k, s in sigs.items()], folds, FEE_MODELS[fmn], ec, risk, regimes, "wf_select")
            rows.append({"variant": "wf_select(train-only)", "fee_model": fmn, **m})
    res = pd.DataFrame(rows)
    if write:
        _write(spec, res, folds, regimes, out_dir, date, exec_cfg, risk)
    return res


def _f(x, nd=2):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "–"
    return f"{x:.{nd}f}"


def risk_desc(exec_cfg: ExecConfig, risk: RiskConfig) -> str:
    """One-line description of the risk rules actually used by a run (research variants may differ from live)."""
    std = RiskConfig()
    same = (risk.sl_min, risk.sl_max, risk.leverage, risk.risk_per_trade) == (std.sl_min, std.sl_max, std.leverage, std.risk_per_trade)
    return (f"Risk rules {'unchanged' if same and exec_cfg.rr == 3.0 else 'RESEARCH VARIANT'} "
            f"({risk.risk_per_trade:.1%} risk, {exec_cfg.rr:g}:1, SL {risk.sl_min:.2%}–{risk.sl_max:.2%}, "
            f"{risk.leverage}x, notional ≤ {risk.max_notional_mult:g}× equity, ...)")


def multiple_testing_context(index_csv: str | Path, alpha: float = 0.05) -> dict:
    """H13: how many (experiment, variant) tests the index holds and the Bonferroni one-sided t threshold for them."""
    from statistics import NormalDist
    d = pd.read_csv(index_csv)
    n = int(d[["experiment", "variant"]].drop_duplicates().shape[0])
    return {"tests": n, "rows": int(len(d)), "bonferroni_t": float(NormalDist().inv_cdf(1 - alpha / max(n, 1)))}


EULER_GAMMA = 0.5772156649015329


def sharpe_moments(r) -> dict:
    """Per-observation (not annualised) Sharpe of a return series plus the moments PSR needs.

    ``sr`` = mean / std (ddof=1); ``skew`` / ``kurt`` = population-moment skewness and Pearson kurtosis (normal = 3)."""
    r = np.asarray(r, float)
    T = len(r)
    if T < 3 or r.std(ddof=1) == 0:
        return {"T": T, "sr": None, "skew": None, "kurt": None}
    c = r - r.mean()
    m2 = float(np.mean(c ** 2))
    return {"T": T, "sr": float(r.mean() / r.std(ddof=1)), "skew": float(np.mean(c ** 3) / m2 ** 1.5),
            "kurt": float(np.mean(c ** 4) / m2 ** 2)}


def probabilistic_sharpe(sr: float, T: int, skew: float = 0.0, kurt: float = 3.0, sr_star: float = 0.0) -> float:
    """H13: Probabilistic Sharpe Ratio (Bailey & López de Prado 2012/2014), P(true SR > sr_star).

    PSR = Phi((sr - sr_star) * sqrt(T - 1) / sqrt(1 - skew*sr + (kurt - 1)/4 * sr^2)); all in per-observation units."""
    from statistics import NormalDist
    den = 1.0 - skew * sr + (kurt - 1.0) / 4.0 * sr * sr
    if T < 2 or den <= 0:
        return float("nan")
    return float(NormalDist().cdf((sr - sr_star) * math.sqrt(T - 1) / math.sqrt(den)))


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    """H13: SR0 = E[max of N trial Sharpes | all true SR = 0] (Bailey & López de Prado 2014, eq. for DSR):
    sqrt(V) * ((1 - g) * Phi^-1(1 - 1/N) + g * Phi^-1(1 - 1/(N e))), g = Euler-Mascheroni. N <= 1 -> 0."""
    from statistics import NormalDist
    if n_trials <= 1 or var_sr <= 0:
        return 0.0
    z = NormalDist().inv_cdf
    return float(math.sqrt(var_sr) * ((1 - EULER_GAMMA) * z(1 - 1 / n_trials) + EULER_GAMMA * z(1 - 1 / (n_trials * math.e))))


def deflated_sharpe(r, n_trials: int, var_sr: float) -> dict:
    """H13: Deflated Sharpe Ratio of a per-trade R series = PSR(SR0) with SR0 = expected_max_sharpe(N, V).
    Returns the moments, SR0, PSR(0) and DSR (``None`` if the series is too short / constant)."""
    m = sharpe_moments(r)
    sr0 = expected_max_sharpe(n_trials, var_sr)
    out = {**m, "n_trials": int(n_trials), "var_sr": float(var_sr), "sr0": sr0, "psr0": None, "dsr": None}
    if m["sr"] is not None:
        out["psr0"] = probabilistic_sharpe(m["sr"], m["T"], m["skew"], m["kurt"], 0.0)
        out["dsr"] = probabilistic_sharpe(m["sr"], m["T"], m["skew"], m["kurt"], sr0)
    return out


def trial_sharpes(index_csv: str | Path, fee_model: str, exclude_prefixes: tuple[str, ...] = (), min_trades: int = 2) -> pd.Series:
    """H13: per-trade Sharpe (t_stat / sqrt(trades)) of every (experiment, variant) trial in the index at one fee model.

    Nobitex rows map by side (``nobitex_taker`` for *_taker, ``nobitex_maker`` for *_maker). Trials without a matching
    row or with an undefined t are dropped; experiments whose name starts with one of ``exclude_prefixes`` are skipped.
    ``min_trades`` drops tiny-sample rows whose t is numerically degenerate (e.g. 4 near-identical losses -> t = -119)."""
    d = pd.read_csv(index_csv)
    side = fee_model.rsplit("_", 1)[-1]
    d = d[(d["fee_model"] == fee_model) | (d["fee_model"] == f"nobitex_{side}")]
    if exclude_prefixes:
        d = d[~d["experiment"].str.startswith(tuple(exclude_prefixes))]
    d = d[d["t_stat"].notna() & (d["trades"] >= max(min_trades, 2))].drop_duplicates(["experiment", "variant"], keep="last")
    sr = d["t_stat"] / np.sqrt(d["trades"])
    sr.index = pd.MultiIndex.from_frame(d[["experiment", "variant"]])
    return sr.astype(float)


def _write(spec, res, folds, regimes, out_dir: Path, date: str, exec_cfg, risk: RiskConfig = RiskConfig()):
    reg_counts = pd.Series(list(regimes.values())).value_counts().to_dict()
    lines = [f"# Experiment {date} · {spec.name}", "", f"**Family:** {spec.family}  ", f"**Hypothesis:** {spec.hypothesis}", "",
             f"OOS: {folds[0].test_start.date()} → {folds[-1].test_end.date()}, {len(folds)} folds ({spec.train_days} d train → {spec.test_days} d test); "
             f"fold regimes by BTC return ±{spec.regime_thr:.0%}: {reg_counts}. Base exec: {exec_cfg.max_hold_bars} bar time stop, slippage "
             f"{exec_cfg.slippage_bps} bp (+{exec_cfg.sl_extra_slippage_bps} bp on stops). {risk_desc(exec_cfg, risk)}; "
             "DD halt off for measurement, DD checked by the gate.", ""]
    if spec.notes:
        lines += [spec.notes, ""]
    lines += ["## Variants", ""] + [f"- `{v.name}`: {v.note or ''} exec overrides {v.exec_overrides or '{}'}" for v in spec.variants] + [""]
    lines += ["## Results (OOS)", "",
              "| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |",
              "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in res.itertuples():
        failed = [k for k, ok in r.checks.items() if not ok]
        lines.append(f"| {r.variant} | {r.fee_model} | {r.trades} | {_f(r.trades_per_day)} | {_f(r.win_rate)} | {_f(r.gross_exp_r, 3)} | "
                     f"**{_f(r.exp_r, 3)}** | {_f(r.t_stat)} | {r.pos_fold_frac:.0%} | {r.regimes_pos}/3 | {_f(r.max_dd_pct, 1)} | "
                     f"{_f(r.stress_exp_r, 3)} | {_f(r.missed_fill_pct, 0)} | {_f(r.avg_sl_pct)} | "
                     f"{'PASS' if r.passed else 'fail: ' + ', '.join(failed)} |")
    best = res.sort_values("exp_r", ascending=False).iloc[0] if len(res) else None
    if best is not None:
        lines += ["", f"## Folds for the best row ({best.variant} / {best.fee_model})", "", "| test start | regime | trades | net R total | month % |", "|---|---|---|---|---|"]
        for fr in best.fold_rows:
            lines.append(f"| {fr['test_start']} | {regimes[fr['test_start']]} | {fr['trades']} | {fr['total_r']} | {fr['ret_pct']} |")
    lines += ["", "Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, "
              "> 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.",
              "Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count."]
    (out_dir / f"{date}_{spec.name}.md").write_text("\n".join(lines) + "\n")
    idx = out_dir / "index.csv"
    rows = res.drop(columns=["fold_rows", "checks", "regime_exp", "r_series"], errors="ignore").assign(
        date=date, experiment=spec.name, family=spec.family,
        failed=[",".join(k for k, ok in c.items() if not ok) for c in res["checks"]],
        regime_exp=[";".join(f"{k}:{_f(v, 3)}" for k, v in d.items()) for d in res["regime_exp"]])
    cols = ["date", "experiment", "family", "variant", "fee_model", "trades", "trades_per_day", "win_rate", "gross_exp_r", "exp_r",
            "t_stat", "pos_fold_frac", "regimes_pos", "regime_exp", "max_dd_pct", "stress_exp_r", "missed_fill_pct", "avg_sl_pct",
            "avg_hold_h", "fee_r", "passed", "n_failed", "failed"]
    rows = rows[cols].round(4)
    if idx.exists():
        old = pd.read_csv(idx)
        old = old[~((old["date"] == date) & (old["experiment"] == spec.name))]  # re-running replaces the same day's rows
        rows = pd.concat([old, rows], ignore_index=True)
    rows.to_csv(idx, index=False)
