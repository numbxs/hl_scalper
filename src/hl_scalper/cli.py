"""Command line entry point: ``python -m hl_scalper <command>`` (or the ``hl_scalper`` script)."""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

# One OpenMP thread per worker: sklearn HGB under a process pool otherwise oversubscribes and stalls.
os.environ.setdefault("OMP_NUM_THREADS", "1")

import pandas as pd

from .backtest import FEE_SCHEMES, ExecConfig, RiskConfig, run_backtest
from .data import recorder, store

EXEC_MODES = {
    "taker": ExecConfig(),
    "maker": ExecConfig(entry_mode="maker", tp_mode="maker"),
    # higher-frequency variant: same entries, 45-minute time stop
    "fast": ExecConfig(max_hold_bars=45),
}


def _load(args) -> pd.DataFrame:
    df = store.load(store.store_path(args.source, args.symbol), args.start, args.end)
    if df.empty:
        sys.exit(f"no data for {args.source}/{args.symbol}; run `hl_scalper data-bootstrap` first")
    return df


def cmd_data_bootstrap(a):
    df = recorder.bootstrap_binance(a.start, a.end, a.symbol, a.market)
    print(store.gap_report(df))


def cmd_data_update(a):
    df = recorder.update_binance(a.symbol, a.market)
    print(store.gap_report(df))
    recorder.update_hyperliquid("BTC")


def cmd_backtest(a):
    from .signals import STRATEGIES
    from .signals.indicators import Features
    df = _load(a)
    strat = STRATEGIES[a.strategy]
    params = json.loads(a.params) if a.params else strat.param_sets()[0]
    sig = strat.fn(Features(df), **params)
    risk = RiskConfig(max_dd_halt=None if a.no_halt else 0.20)
    r = run_backtest(df, sig, FEE_SCHEMES[a.fee], EXEC_MODES[a.exec_mode], risk)
    print(json.dumps({"strategy": a.strategy, "params": params, **r.metrics,
                      "rejections": dict(r.rejections)}, indent=1, default=str))
    if a.trades_out:
        r.trades.to_csv(a.trades_out, index=False)


def _load_dataset(dataset, source, symbol, start, end):
    if dataset == "flow":
        from .data.binance_flow import load_flow
        df = load_flow(store.default_data_dir() / f"binance_flow_{symbol}")
        if start:
            df = df[df.index >= pd.Timestamp(start, tz="UTC")]
        if end:
            df = df[df.index < pd.Timestamp(end, tz="UTC")]
        return df
    return store.load(store.store_path(source, symbol), start, end)


def _wf_job(job: dict):
    from dataclasses import replace

    from .research.walkforward import make_folds, walk_forward
    from .signals import STRATEGIES
    from .signals.indicators import Features
    name, out_dir = job["name"], job["out_dir"]
    df = _load_dataset(job["dataset"], job["source"], job["symbol"], job["start"], job["end"])
    fx = Features(df)
    folds = make_folds(df.index, job["train_days"], job["test_days"])
    risk = replace(RiskConfig(max_dd_halt=None), sl_min=job["sl_min"], sl_max=job["sl_max"])
    modes = {m: replace(EXEC_MODES[m], rr=job["rr"]) for m in job["modes"]}
    registry = STRATEGIES
    if job["dataset"] == "flow":
        from .signals.micro import MICRO_STRATEGIES
        registry = MICRO_STRATEGIES
    out = []
    t0 = time.time()
    if name in ("meta_ml", "meta_micro"):
        from .research.meta import MetaLabeler, features, walk_forward_meta
        feat = features
        if name == "meta_micro":
            from .signals.micro import micro_features as feat
        X = feat(fx)
        labelers = {k: MetaLabeler(fx, k, rr=job["rr"], X=X) for k in (3.0, 6.0)}
        for fee in job["fees"]:
            for mode, ec in modes.items():
                out.append(walk_forward_meta(df, fx, folds, FEE_SCHEMES[fee], ec, risk,
                                             exec_mode=mode, labelers=labelers, name=name))
    else:
        strat = registry[name]
        sets = [(p, strat.fn(fx, **p)) for p in strat.param_sets()]
        for fee in job["fees"]:
            for mode, ec in modes.items():
                out.append(walk_forward(df, sets, folds, FEE_SCHEMES[fee], ec, risk,
                                        strategy=name, exec_mode=mode, min_train_trades=job["min_train_trades"]))
    rows = []
    for r in out:
        tag = f"{r.strategy}__{r.fee}__{r.exec_mode}"
        if len(r.oos_trades):
            r.oos_trades.to_parquet(out_dir / "trades" / f"{tag}.parquet")
        (out_dir / "folds" / f"{tag}.json").write_text(json.dumps(r.fold_rows, indent=1, default=str))
        rows.append({"strategy": r.strategy, "fee": r.fee, "exec": r.exec_mode, "rr": job["rr"], **r.summary})
    print(f"{name}: done in {time.time() - t0:.0f}s", flush=True)
    return rows


def cmd_walkforward(a):
    from .signals import STRATEGIES
    out_dir = Path(a.out)
    (out_dir / "trades").mkdir(parents=True, exist_ok=True)
    (out_dir / "folds").mkdir(parents=True, exist_ok=True)
    if a.strategies:
        names = a.strategies.split(",")
    elif a.dataset == "flow":
        from .signals.micro import MICRO_STRATEGIES
        names = list(MICRO_STRATEGIES) + ["meta_micro"]
    else:
        names = list(STRATEGIES) + ["meta_ml"]
    jobs = [dict(name=n, fees=a.fees.split(","), modes=a.modes.split(","), dataset=a.dataset, source=a.source,
                 symbol=a.symbol, start=a.start, end=a.end, train_days=a.train_days, test_days=a.test_days,
                 rr=a.rr, sl_min=a.sl_min, sl_max=a.sl_max, min_train_trades=a.min_train_trades,
                 out_dir=out_dir) for n in names]
    rows = []
    with ProcessPoolExecutor(max_workers=a.workers) as ex:
        for r in ex.map(_wf_job, jobs):
            rows.extend(r)
    summary = pd.DataFrame(rows)
    summary.to_csv(out_dir / "summary.csv", index=False)
    print(summary.to_string())


def main(argv=None):
    p = argparse.ArgumentParser(prog="hl-scalper")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp):
        sp.add_argument("--source", default="binance_um")
        sp.add_argument("--symbol", default="BTCUSDT")
        sp.add_argument("--start"); sp.add_argument("--end")

    sp = sub.add_parser("data-bootstrap", help="download Binance 1m history into data/")
    sp.add_argument("--start", default="2025-01-01"); sp.add_argument("--end")
    sp.add_argument("--symbol", default="BTCUSDT"); sp.add_argument("--market", default="um", choices=["um", "spot"])
    sp.set_defaults(fn=cmd_data_bootstrap)

    sp = sub.add_parser("data-update", help="append recent Binance bars + Hyperliquid candleSnapshot")
    sp.add_argument("--symbol", default="BTCUSDT"); sp.add_argument("--market", default="um")
    sp.set_defaults(fn=cmd_data_update)

    sp = sub.add_parser("backtest", help="single backtest of one strategy/param set")
    common(sp)
    sp.add_argument("--strategy", required=True); sp.add_argument("--params")
    sp.add_argument("--fee", default="hl", choices=list(FEE_SCHEMES))
    sp.add_argument("--exec-mode", default="taker", choices=list(EXEC_MODES))
    sp.add_argument("--no-halt", action="store_true"); sp.add_argument("--trades-out")
    sp.set_defaults(fn=cmd_backtest)

    sp = sub.add_parser("walkforward", help="rolling walk-forward over strategies x fees x exec modes")
    common(sp)
    sp.add_argument("--strategies"); sp.add_argument("--fees", default="perpx,perpx_ref,hl")
    sp.add_argument("--modes", default="taker,maker")
    sp.add_argument("--train-days", type=int, default=120); sp.add_argument("--test-days", type=int, default=30)
    sp.add_argument("--workers", type=int, default=4); sp.add_argument("--out", default="reports/runs/latest")
    sp.add_argument("--dataset", default="candles", choices=["candles", "flow"],
                    help="candles = Binance 1m klines; flow = aggTrades/bookDepth/metrics 1m bars")
    sp.add_argument("--rr", type=float, default=3.0, help="TP/SL reward:risk (rule is 3.0; other values = sensitivity)")
    sp.add_argument("--sl-min", type=float, default=0.0025); sp.add_argument("--sl-max", type=float, default=0.010)
    sp.add_argument("--min-train-trades", type=int, default=30)
    sp.set_defaults(fn=cmd_walkforward)

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
