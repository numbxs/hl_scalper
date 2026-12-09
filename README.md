# hl_scalper

Research toolkit (and, later, the execution bot) for short-term BTC perpetual scalping on
**Hyperliquid**, traded through the **PerpX / matriix** API (`app.matriix.ir`) for now, with
direct Hyperliquid API as a later option.

Status: **paper trading** the rule-based "book system" (docs/trading-system.md). Nothing in this repo
signs or sends real orders; the live executor is a stub that is OFF by default and reads keys from env only.

## What's here

| Area | Path | Notes |
|---|---|---|
| Data loader/recorder | `src/hl_scalper/data/` | Binance USD-M BTCUSDT 1m archive (data.binance.vision) as a price proxy; Hyperliquid `candleSnapshot` (last 5000 bars) recorder; parquet store in `data/` (git-ignored) |
| Backtester | `src/hl_scalper/backtest/` | Event-driven, one position at a time, entry with attached TP/SL at exactly 3:1, conservative intrabar fills, 20x isolated, risk manager, fee schemes |
| Signals | `src/hl_scalper/signals/` | squeeze breakout, taker-flow momentum, mean reversion, stop-run fade, session breakout, random baseline |
| ML meta-labeler | `src/hl_scalper/research/meta.py` | gradient boosting on triple-barrier labels, trained inside each fold |
| Walk-forward | `src/hl_scalper/research/walkforward.py` | 120-day train → 30-day test, rolled monthly; OOS only |
| Order-flow data | `src/hl_scalper/data/binance_flow.py` | Binance aggTrades/bookDepth/metrics → 1m flow bars (CVD, imbalance, large trades, sweeps, depth, OI) |
| Micro signals | `src/hl_scalper/signals/micro.py` | burst follow, sweep fade, OBI+flow, CVD divergence, OI momentum, `meta_micro` |
| Live HL recorder | `src/hl_scalper/live/`, `deploy/` | Hyperliquid WS recorder (l2Book, trades, bbo, activeAssetCtx) + health check; Dockerfile / systemd unit |
| Book system | `src/hl_scalper/signals/book.py`, `risk/`, `journal.py` | MTF trend + pullback/breakout, structure stops; RiskManager shared by backtest and live; SQLite journal |
| Paper / dashboard | `src/hl_scalper/live/paper.py`, `live/execution.py`, `dashboard/` | paper trader with swappable executor (matriix stub OFF), FastAPI dashboard |
| Docs | `docs/research-plan.md`, `reports/walkforward_results.md` | API/fee research, results |
| Tests | `tests/` | engine fill rules, risk rules, sizing, no-look-ahead, store |

## Quick start

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
pytest -q

hl-scalper data-bootstrap --start 2025-01-01          # ~1M 1m bars, ~2 min
hl-scalper data-update                                 # append recent days + try Hyperliquid
hl-scalper backtest --strategy mean_reversion --fee hl --exec-mode taker \
    --params '{"n":120,"z":3.5,"k":6.0,"er_max":0.3}' --no-halt
hl-scalper walkforward --fees perpx,perpx_ref,hl,zero --modes taker,maker,fast --out reports/runs/wf
python scripts/make_report.py reports/runs/wf > reports/walkforward_results.md
```

Data lives in `data/` (override with `HL_SCALPER_DATA_DIR`); run outputs in `reports/runs/`.
Both are git-ignored.

## Book system: paper trader + dashboard (phase 4)

Spec: `docs/trading-system.md` (Murphy trend/pullback/breakout rules, Tharp components & sizing, Douglas
execution discipline). Results: `reports/book_system_results.md`.

```bash
OMP_NUM_THREADS=1 python scripts/book_backtest.py                # backtest + walk-forward, PerpX/HL fees
deploy/run_paper.sh recorder                                     # paper trader + dashboard in background (this box)
deploy/run_paper.sh ws                                           # same on a VPS (own Hyperliquid websocket)
open http://127.0.0.1:8050                                       # dashboard
```

Paper journal: `data/journal_paper.sqlite`; status: `data/paper_status.json`; logs `data/paper.log`,
`data/dashboard.log`. VPS: `deploy/docker-compose.yml` or `deploy/hl-paper.service` + `deploy/hl-dashboard.service`.

## Order-flow research (phase 3)

```bash
python -c "from hl_scalper.data.binance_flow import fetch_range; fetch_range('2026-09-05','2026-12-05', workers=2)"
hl-scalper walkforward --dataset flow --train-days 30 --test-days 7 \
    --fees perpx,perpx_ref,hl,zero --modes taker,maker --rr 3 --out reports/runs/micro_rr3
python scripts/make_micro_report.py reports/runs/micro_rr3
```

`--rr` other than 3 is a sensitivity only (the trading rule is 3:1).

## Hyperliquid WebSocket recorder

```bash
deploy/run_recorder.sh                      # starts in background (setsid nohup) unless already running
.venv/bin/python -m hl_scalper.live.health  # exit 0 = healthy; shows per-channel message age and file sizes
```

Writes `data/hl_ws/<COIN>/<UTC-day>/<channel>.jsonl.gz` (one JSON line per message: `{"rx": recv_ts, "m": raw}`;
multi-member gzip, flushed every 5 s, new folder each UTC day), status in `data/hl_ws/status.json`, log in
`data/hl_ws/recorder.log`. One connection, app-level ping every 20 s, reconnect with exponential backoff + jitter
(max 300 s), 45 s stale-feed watchdog. Hyperliquid allows ~15 WS connections per IP; on a shared IP you will see
`1008 Cannot open more than 15 connections` and the recorder backs off and retries. For a dedicated host use
`deploy/Dockerfile` (`docker run -v /srv/hl-data:/data ...`) or `deploy/hl-recorder.service` (systemd). Read-only
public data — no keys needed.

## Backtest model

- Signal from bar *t* (data up to its close) → order from bar *t+1*. Entry + TP + SL are one
  unit (Hyperliquid `normalTpsl`): TP = entry ± 3 × SL distance.
- Execution modes: `taker` (entry at next open + slippage, TP/SL as market triggers),
  `maker` (post-only entry at signal close, filled only on trade-through within 3 bars; limit TP),
  `fast` (taker with a 45-minute time stop).
- Conservative intrabar: SL wins when SL and TP are both inside a bar; a bar that opens through
  the stop fills at the open; no TP on the bar a maker entry fills; slippage 0.5 bp per taker
  fill + 1 bp extra on stops; time stop 240 bars by default.
- Sizing/risk (plan §5): 0.5% equity at the stop, size step 0.00001 BTC, min notional $10,
  notional ≤ 5× equity, 20x isolated, SL within 0.25–1.0%, liquidation distance ≥ 3× SL,
  one position, −8R daily stop, 2-bar cooldown after a loss, 30-min pause after 6 straight
  losses, day stop after 10, −10% weekly stop, optional −20% drawdown halt.
- Fee schemes (`backtest/fees.py`): `perpx` 0.145%/0.115%, `perpx_ref` 0.120%/0.090%,
  `hl` 0.045%/0.015% (taker/maker), `zero` for diagnostics.
- Not modelled: funding (0.00125%/h baseline — negligible at these holds), HL vs Binance basis,
  queue position, latency. Prices are a Binance proxy, not Hyperliquid prints.

## Current results (v1)

Out-of-sample walk-forward on 23 months of 1m data: **no strategy is profitable after fees
under PerpX or HL-direct fees, and none show a meaningful raw edge even at zero fees.** See
`reports/FINDINGS.md` and `reports/walkforward_results.md`.

## Security

No secrets belong in this repo. The future executor will read the PerpX API key id / API-wallet
private key from environment variables or a secret store (`.env*`, `secrets/`, `*.key` are
git-ignored). The API wallet can trade but cannot withdraw.
