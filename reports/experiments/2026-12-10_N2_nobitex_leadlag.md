# Experiment 2026-12-10 · N2_nobitex_leadlag

**Family:** nobitex: lead-lag vs global markets (measurement first)  
**Hypothesis:** Nobitex BTCUSDT / BTCIRT lag Binance / Hyperliquid enough to trade after costs.

Pre-registered 2026-12-10 (docs/research-backlog.md, commit 9303e9b): step 2 (a strategy test) runs **only if** the
mean Nobitex catch-up in the 1–5 min after a ≥ 0.3 % reference 1m move exceeds the taker round trip
(BTCUSDT ≈ 0.26 % fees + spread, BTCIRT ≈ 0.50 % + spread). Code: `hl_scalper.venues.nobitex.leadlag`,
`scripts/nobitex_leadlag.py`; raw numbers `data/nobitex/leadlag.json`.

## 1-minute bars: Nobitex vs Binance USD-M BTCUSDT (2026-12-03 13:20 → 2026-12-09 23:59 UTC, 9,280 overlapping minutes)

Nobitex 1m candles exist only for the last 7 days (API limit), so this is the whole usable overlap.

| | lag 0 | Binance leads 1 min | 2 min | 3 min | 4–5 min |
|---|---|---|---|---|---|
| corr, Nobitex BTCUSDT | 0.593 | **0.226** | 0.052 | 0.003 | ≈ 0 |
| share of the Binance move (β), BTCUSDT | 0.63 | 0.24 | 0.06 | 0.00 | ≈ 0 |
| corr, Nobitex BTCIRT | 0.437 | **0.239** | 0.079 | −0.015 | ≈ 0 |
| β, BTCIRT | 0.46 | 0.25 | 0.08 | −0.02 | ≈ 0 |

So Nobitex does lag: about 30 % of a Binance 1-minute move shows up on Nobitex in the next 1–2 minutes.
Nothing is left after ~2 minutes. Nothing leads the other way (negative lags ≈ 0).

**Catch-up after large Binance moves** (Nobitex return in the move's direction, from the close of the move minute;
this is optimistic, because it assumes an entry at that close with zero latency):

| reference move | events | next 1 min, BTCUSDT | next 5 min, BTCUSDT | next 1 min, BTCIRT | next 5 min, BTCIRT |
|---|---|---|---|---|---|
| ≥ 0.2 % | 1,539 | +0.085 % | +0.090 % | +0.093 % | +0.113 % |
| ≥ 0.3 % | 724 | +0.095 % | **+0.101 %** | +0.115 % | **+0.125 %** |
| ≥ 0.5 % | 212 | +0.115 % | +0.136 % | +0.165 % | +0.197 % |

Taker round trip: BTCUSDT 0.26 % fees + ≈ 0.05 % spread ≈ **0.31 %**; BTCIRT 0.50 % + ≈ 0.04 % ≈ **0.54 %**.
The catch-up is a third (BTCUSDT) and a quarter (BTCIRT) of the cost. Even the largest moves (≥ 0.5 %) give
less than half of the round trip.

## Sub-second: Nobitex public websocket vs the Hyperliquid recorder (2026-12-10 13:48 → 14:27 Tehran, ~40 min)

- Nobitex top-of-book updates: BTCUSDT 3,290, BTCIRT 3,457 (5-level, 100 ms channel). Median websocket spread BTCUSDT 5.5 bp, BTCIRT 3.3 bp.
- Correlations are low at 1 s, because Nobitex updates are sparse. In 5 s steps the peak is at a 10 s lag (0.14).
  In 10 s steps it is at 10–30 s (0.19–0.20), and in 30 s steps at 30 s (0.28). Nobitex BTCUSDT trades about 0.1 %
  above HL BTC (USDT vs USDC basis).
- In this window HL had only 7 ten-second moves ≥ 0.05 % and one ≥ 0.1 %. That is far too few events, and the
  moves are far smaller than the 0.31 % round trip.

## Verdict

The pre-registered trigger is **not met**: the lag is real (~1–2 min, about 30 % of the move), but the catch-up is
much smaller than Nobitex's fees, so **no strategy test was run (step 2 skipped)**. A lag strategy would need
maker-only round trips (BTCUSDT 0.20 %) *and* a catch-up above that. Neither holds here, and the sample is one week.
No index.csv rows (no strategy was tested).
