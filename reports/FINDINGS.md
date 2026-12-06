# Walk-forward findings — v1 (2026-12-06)

**Data:** Binance USD-M BTCUSDT 1m (proxy for HL BTC-PERP), 2025-01-01 → 2026-12-05 UTC,
1,013,760 bars, 0 missing. Hyperliquid `candleSnapshot` answered HTTP 429 from the research
box, so no HL bars were used (the recorder will retry from another host).

**Protocol:** 120-day train → next 30-day test, rolled monthly: 19 out-of-sample months
(2025-05-03 → 2026-11-24, 570 days). Params picked per fold on train total R (2–16 combos per
strategy); the ML model is trained and thresholded inside the train window with label purging.
Each test month starts at $100; risk rules from plan §5 active (DD halt off for research).
Full tables: `walkforward_results.md`, raw: `walkforward_summary.csv`.

## OOS net expectancy per trade (R), best execution mode per cell

| Strategy | PerpX (0.145/0.115) | PerpX + referral | HL direct (0.045/0.015) | Zero fees (diagnostic) | Max trades/day |
|---|---|---|---|---|---|
| mean_reversion | −0.73 (maker) | −0.58 (maker) | **−0.17** (maker) | −0.002 | 1.6–3.9 |
| meta_ml (GBM) | −0.93 | −0.77 | −0.23 (maker) | −0.03 | 2–6.6 |
| session_breakout | −0.83 | −0.68 | −0.25 (maker) | −0.08 | 2.5–3.2 |
| squeeze_breakout | −0.97 | −0.80 | −0.28 (maker) | −0.09 | 3–5.7 |
| flow_momentum | −0.99 | −0.82 | −0.29 (maker) | −0.03 (fast) | 0.5–2 |
| stoprun_fade | −1.01 | −0.85 | −0.34 (fast) | −0.07 (fast) | 0.5–2 |
| random_baseline (control) | −0.83 | −0.68 | −0.24 (maker) | −0.04 (fast) | 4–15.6 |

Typical monthly result per $100 (taker): PerpX −8% … −41%, HL −3.5% … −28%. No strategy had a
positive OOS expectancy under any real fee scheme, and the "only trade if in-sample was
positive" gate does not rescue any of them (it mostly sits out, or loses a little).

## Conclusions

1. **None are viable.** Even with zero fees, no signal beats the random control by a useful
   margin (best: mean_reversion ≈ −0.002R vs random −0.04R, i.e. ~break-even before fees). There is
   no raw edge large enough to pay any realistic fee.
2. **PerpX fees are fatal for this style:** break-even win rate ≈ 42–50% at our SLs vs realized
   20–35%. Costs are 0.6–1.0R per trade. HL-direct cuts this to ~0.17–0.35R, still not enough.
3. **30 trades/day is not reachable under the risk rules.** One position, SL 0.25–1% and TP 3×SL
   give 30–140-minute holds; even random entries only reach ~10–16 trades/day. Forcing more
   trades means tighter stops, which the fee math (plan §3) already rules out.
4. The model is conservative (SL first on ambiguous bars, 0.5 bp taker + 1 bp stop slippage,
   trade-through maker fills). Optimism of ~0.03–0.07R would not change any conclusion.

## What could still be worth testing (not done here)
- Longer horizons (15m–4h) with wider stops so fees fall below ~0.1R, at far fewer trades/day.
- HL order-book / trade data (record via websocket) for microstructure signals; candles are too coarse.
- Maker-only execution with queue modelling, only relevant on HL-direct fees.
- Funding/basis or cross-venue signals rather than pure price patterns.

## Phase 3 update (2026-12-06): order-flow signals

Order-flow / order-book proxies from the Binance archive (aggTrades, bookDepth, OI metrics; 92 days,
30d→7d walk-forward, 8 OOS weeks) were tested: no strategy is positive under PerpX fees; at HL-direct fees only
the phase-2 `mean_reversion` setup is marginally positive (+0.05 R, t≈0.4, not significant). 2:1 RR and maker-only
entries do not change the conclusion. Max OOS frequency ~6 trades/day. Details:
`reports/microstructure_results.md`.
