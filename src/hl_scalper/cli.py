"""Command line entry point: ``python -m hl_scalper <command>`` (or the ``hl_scalper`` script)."""
from __future__ import annotations

import argparse
import json
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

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


def _wf_job(job):
    name, fees, modes, source, symbol, start, end, train_days, test_days, out_dir = job
    from .research.walkforward import make_folds, walk_forward
    from .signals import STRATEGIES
    from .signals.indicators import Features
    df = store.load(store.store_path(source, symbol), start, end)
    fx = Features(df)
    folds = make_folds(df.index, train_days, test_days)
    risk = RiskConfig(max_dd_halt=None)
    out = []
    t0 = time.time()
    if name == "meta_ml":
        from .research.meta import MetaLabeler, features, walk_forward_meta
        X = features(fx)
        labelers = {k: MetaLabeler(fx, k, X=X) for k in (3.0, 6.0)}
        for fee in fees:
            for mode in modes:
                out.append(walk_forward_meta(df, fx, folds, FEE_SCHEMES[fee], EXEC_MODES[mode], risk,
                                             exec_mode=mode, labelers=labelers))
    else:
        strat = STRATEGIES[name]
        sets = [(p, strat.fn(fx, **p)) for p in strat.param_sets()]
        for fee in fees:
            for mode in modes:
                out.append(walk_forward(df, sets, folds, FEE_SCHEMES[fee], EXEC_MODES[mode], risk,
                                        strategy=name, exec_mode=mode))
    rows = []
    for r in out:
        tag = f"{r.strategy}__{r.fee}__{r.exec_mode}"
        if len(r.oos_trades):
            r.oos_trades.to_parquet(out_dir / "trades" / f"{tag}.parquet")
        (out_dir / "folds" / f"{tag}.json").write_text(json.dumps(r.fold_rows, indent=1, default=str))
        rows.append({"strategy": r.strategy, "fee": r.fee, "exec": r.exec_mode, **r.summary})
    print(f"{name}: done in {time.time() - t0:.0f}s", flush=True)
    return rows


def cmd_walkforward(a):
    from .signals import STRATEGIES
    out_dir = Path(a.out)
    (out_dir / "trades").mkdir(parents=True, exist_ok=True)
    (out_dir / "folds").mkdir(parents=True, exist_ok=True)
    names = a.strategies.split(",") if a.strategies else list(STRATEGIES) + ["meta_ml"]
    jobs = [(n, a.fees.split(","), a.modes.split(","), a.source, a.symbol, a.start, a.end,
             a.train_days, a.test_days, out_dir) for n in names]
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
    sp.set_defaults(fn=cmd_walkforward)

    a = p.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
