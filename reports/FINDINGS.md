# H14 untouched-period replication of H9 (2026-12-10)

**Run:** \`scripts/run_h14.py\` — one pre-registered run of H9 \`book_1h_4h_weekdays\` (parameters unchanged) on
never-used Binance USD-M BTCUSDT 1m data. Planned 2019-09 → 2021-12, but the USD-M archive only starts at
2019-12-31, so the sample is 2019-12-31 → 2021-12-31 (data availability, not a choice). Walk-forward 120 d / 30 d,
20 OOS folds 2020-05-01 → 2021-12-22 (10 bull, 7 bear, 3 range). Report: \`reports/experiments/2026-12-10_H14_untouched_2019_2021.md\`.

| Fee model | Trades | Win | Net exp R | t | +folds | Regimes + | Max DD % | Stress ×1.5 R | Item 8 (sign +, t ≥ 1) |
|---|---|---|---|---|---|---|---|---|---|
| PerpX taker | 27 | 0.41 | +0.191 | 0.49 | 15 % | 2/3 | −4.3 | −0.027 | no |
| PerpX maker-entry | 26 | 0.42 | +0.317 | 0.79 | 20 % | 2/3 | −4.2 | +0.130 | no |
| HL direct taker | 27 | 0.41 | +0.482 | 1.25 | 25 % | 2/3 (bull −0.09) | −3.4 | +0.410 | **yes** |
| HL direct maker | 26 | 0.42 | +0.610 | 1.52 | 30 % | 3/3 | −3.3 | +0.569 | **yes** |

**Verdict:** gate item 8 is formally met on HL-direct fees (same positive sign, t 1.25 / 1.52), so H9 now satisfies
all eight gate items **on the HL-direct route only** (items 1–7 from the 2022-26 run, item 8 here). As a standalone
run H14 fails items 2, 4 and 5 (27 trades, t < 2, only 25–30 % of folds positive). Caveats: the replication has
very low power (27 trades, ≈ 0.045/day vs 0.15/day in 2022-26 — the 1 % SL cap skips most structural stops in the
high-volatility 2020-21 market), and most of the result comes from bear/range folds. On PerpX fees it still fails.
**Not promoted** (the routine never promotes): flagged for Hamed. Paper trading it requires an HL-direct route (H8);
if that is not possible, H9 is not tradeable as is.

---

# H9 pooled weekday test (2026-12-09)

**Run:** `scripts/run_h9.py` — one pre-registered run of H5a `book_1h_4h_weekdays` (parameters unchanged) on Binance
USD-M BTCUSDT 1m 2022-01 → 2026-12-05 pooled; walk-forward 120 d / 30 d, 55 OOS folds 2022-05-03 → 2026-11-08
(20 range, 19 bull, 16 bear). Report: `reports/experiments/2026-12-09_H9_pooled_weekdays_2022_2026.md`.

| Fee model | Trades | Win | Net exp R | t | +folds | Regimes + | Max DD % | Stress ×1.5 R | Gate 1–7 |
|---|---|---|---|---|---|---|---|---|---|
| PerpX taker | 241 | 0.36 | −0.021 | −0.17 | 44 % | 1/3 | −13.1 | −0.227 | fail (exp, t, regimes, folds, stress) |
| PerpX maker-entry | 236 | 0.35 | +0.010 | 0.08 | 47 % | 1/3 | −10.8 | −0.167 | fail (exp, t, regimes, folds, stress) |
| HL direct taker | 241 | 0.36 | +0.254 | 2.12 | 64 % | 3/3 | −5.5 | +0.184 | **pass** |
| HL direct maker | 236 | 0.35 | +0.284 | 2.33 | 62 % | 3/3 | −5.3 | +0.243 | **pass** |

**Verdict:** first row in the index to clear gate items 1–7 — **only on Hyperliquid-direct fees**; on PerpX it is
break-even at best and fails. It is **not promoted**: (a) gate item 8 requires an untouched period, and both
sub-periods were already used (H5 found it, H7 checked it), so this pooled run is largely the sum of two known
results, not new evidence; (b) the variant was chosen out of ~27 tested variants × 4 fee models, so t ≈ 2.1–2.3
is weaker than it looks; (c) it trades ≈ 0.15/day (≈ 1 per week). Next: H14 (fresh 2019-09 → 2021-12 data,
run once) and H8 (is an HL-direct route available?). The paper trader keeps running book 15m/1h as an ops test only.

---

# Phase-1 findings (2026-12-08)

**Question:** is there any BTC-perp system that stays positive *after real fees, out of sample*?
**Data:** Binance USD-M BTCUSDT 1m 2025-01 → 2026-11 (walk-forward OOS 2025-05-03 → 2026-11-24, 19 folds) and an
untouched holdout 2022-01 → 2024-12 (32 folds). Funding/premium/OI from the Binance archive (HL `fundingHistory`
answered 429). Fee models: PerpX taker 0.145 %, PerpX maker-entry 0.115 % (fills only on trade-through; missed
fills counted), HL taker 0.045 %, HL maker 0.015 %. Gate: see `docs/research-backlog.md`.
Per-experiment reports: `reports/experiments/2026-12-08_H*.md`; all rows: `reports/experiments/index.csv`.

## Ranked results (OOS expectancy R per trade, t-stat in brackets)

| Rank | Variant | PerpX taker | PerpX maker | HL taker | HL maker | Trades | /day | Holdout 2022-24 (PerpX taker / HL maker) |
|---|---|---|---|---|---|---|---|---|
| 1 | atr2_adx20_1h_4h | +0.11 (0.5) | +0.08 (0.4) | +0.39 (1.8) | +0.36 (1.7) | 79 | 0.14 | −0.54 / −0.18 ✗ |
| 2 | atr2_1h_4h | +0.07 (0.4) | +0.05 (0.3) | +0.35 (2.0) | +0.34 (1.9) | 110 | 0.19 | −0.56 / −0.23 ✗ |
| 3 | book_1h_4h_weekdays | +0.05 (0.2) | +0.07 (0.3) | +0.31 (1.6) | +0.33 (1.7) | 93 | 0.16 | −0.14 / **+0.19 (1.2)** |
| 4 | book_1h_4h_eu_us | −0.11 | −0.12 | +0.19 (1.1) | +0.17 | 122 | 0.21 | −0.32 / +0.05 ✗ |
| 5 | confluence_2of3_1h_4h | −0.12 | −0.15 | +0.18 (1.1) | +0.16 | 137 | 0.24 | not run (needs funding 2022-24) |
| 6 | book_1h_4h | −0.14 | −0.16 | +0.16 (1.1) | +0.14 | 152 | 0.27 | −0.40 / −0.05 ✗ |
| 7 | book_1h_4h_funding_filter | −0.14 | −0.17 | +0.16 (1.0) | +0.13 | 123 | 0.22 | — |
| 8 | adx20_1h_4h | −0.18 | −0.18 | +0.12 (0.7) | +0.11 | 114 | 0.20 | −0.39 / −0.03 ✗ |
| 9 | confluence_3of3_1h_4h | −0.17 | −0.18 | +0.13 (0.6) | +0.13 | 63 | 0.11 | — |
| … | maker_pb_1h_4h | — | −0.65 | — | −0.08 | 569 | 1.0 | — |
| … | all 15m/1h variants (book, ATR, ADX, sessions) | −0.53…−0.61 | −0.45…−0.55 | −0.10…−0.19 | −0.03…−0.16 | 600–980 | 1.1–1.7 | — |
| … | maker_pb_15m_1h | — | −0.87 | — | −0.20 | 1429 | 2.5 | — |
| … | basis_mr / funding_mr / oi_trend / book_4h_1d | −0.3…−1.4 | | −0.1…−1.1 | | 4–64 | ≤0.1 | — |

**No variant passes the gate under any fee model** (0 of 108 rows in index.csv).

## Verdict

1. **On PerpX fees nothing works.** The best PerpX result is +0.11 R with t 0.5 on 79 trades, and it flips to
   −0.54 R on the holdout. The ≈0.29 % taker round trip costs 0.3–0.6 R per trade at our 0.5–1 % stops; no tested
   edge is that large.
2. **On HL-direct fees, 1h/4h trend following is roughly break-even to slightly positive** in 2025-26, but the
   most promising candidates (ATR stops, ADX filter, t ≈ 1.8–2.0) **did not replicate** on 2022-24. With ~27
   variants × 4 fee models tested, a t ≈ 2 is what chance alone produces; the holdout confirms that.
3. The only variant that kept its sign on the holdout is **book 1h/4h weekdays-only on HL fees** (+0.31 R in
   2025-26, +0.14…+0.19 R, t ≈ 1 on 2022-24). It is still far from the gate (t < 2, < 150 trades per period) and
   it is negative on PerpX in the holdout. Treat it as a hypothesis, not a system.
4. **Frequency:** everything that is even close to break-even trades 0.1–0.3 times per day. Everything that
   trades ≥ 1/day loses (−0.1…−0.2 R even at HL fees). **30 trades/day is incompatible** with positive
   expectancy at these costs; the data say "fewer, slower trades, cheaper route".
5. The current paper system (book 15m/1h) is negative in research (−0.56 R PerpX); it stays on paper only as an
   operations test of the pipeline. **No live trading is justified.**

## Next experiments (see backlog)

- **H8 — fee route (decision for Hamed):** HL direct from a VM outside Iran (0.045/0.015 %) or PerpX with a
  referral + maker-only is a precondition for any of these edges.
- **H9:** one pre-registered pooled test of book 1h/4h weekdays on 2022-2026 under HL fees (no tuning).
- **H10:** 4h/1d trend following with wider (1–3 %) stops at ≤5× leverage — needs a rule change on the 1 % SL cap.
- **H13:** add multiple-testing control (deflated Sharpe) to the runner.
- **H12:** HL-native microstructure once ≥ 60 days of recorder data exist.

---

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
