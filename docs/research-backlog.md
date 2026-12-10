# Research backlog

Living list of hypotheses. Each experiment is run with `scripts/run_phase1.py` (or a successor script built on
`hl_scalper.research.experiment.run_experiment`). Every run writes `reports/experiments/<date>_<name>.md` and
appends one row per (variant × fee model) to `reports/experiments/index.csv`.

Status values: **idea** → **running** → **rejected** | **promising** → **promoted** (paper) → live.

## Promotion gate (all must hold, `experiment.GATE`)

1. Walk-forward OOS (120-day train / 30-day test, rolled monthly), with **parameters fixed before the OOS run**.
2. **≥ 150 OOS trades.**
3. **Net expectancy ≥ +0.10 R** after the fee model of the route actually used (PerpX taker/maker or HL direct), with slippage.
4. **t-stat ≥ 2** on per-trade R.
5. Positive in **≥ 2 of 3 regimes** (fold BTC return > +5% bull, < −5% bear, else range), and positive in **more than half of the folds**.
6. Continuous-account **max DD ≤ 20 %** (the DD halt limit).
7. **Cost stress:** fees and slippage ×1.5 still give expectancy **≥ 0**.
8. Added after phase 1: because many variants are tested per batch, a candidate must also **replicate on an
   untouched period** (holdout 2022-01 → 2024-12, Binance 1m) with the same sign and t ≥ 1 before it goes to paper.

Paper trading (≥ 4 weeks, ≥ 30 trades, live slippage within 1.5× the model) is required before any live money.

## Hypotheses

| ID | Hypothesis | Status | Result (OOS exp R, PerpX taker / HL taker, trades) | Next |
|---|---|---|---|---|
| H0 | 1m–15m scalping signals (mean reversion, ML, breakouts, flow, stop runs) | rejected | all −0.7…−1.0 / −0.17…−0.34 (v1 findings) | — |
| H1a | Book system 15m/1h (current paper system) | rejected | −0.56 / −0.16, 903 | keep paper only as an ops test |
| H1b | Book system 1h/4h | rejected | −0.14 / +0.16 (152); holdout −0.40 / −0.08 | — |
| H1c | Book system 4h/1d | rejected (rule-incompatible) | 4 trades: structural 4h stops exceed the 1 % SL cap | revisit only with H10 |
| H2 | Maker pullback limit at EMA20 | rejected | perpx_maker −0.87 (15m) / −0.65 (1h); hl_maker −0.20 / −0.08 | — |
| H3a | ATR(2×) stops, 1h/4h | rejected on holdout | +0.07 / +0.35 (t 2.0, 110); holdout −0.56 / −0.25 | — |
| H3b | ADX>20 regime filter (+ATR) | rejected on holdout | best +0.11 / +0.39 (79); holdout −0.54 / −0.25 | — |
| H4a | Funding z-score mean reversion | rejected | −1.09 / −0.82 (25) | — |
| H4b | Premium/basis z mean reversion | rejected | −0.54 / −0.28 (64) | — |
| H4c | Book 1h/4h with crowded-funding filter | rejected | −0.14 / +0.16 (123) — same as H1b | — |
| H4d | OI + price trend (4h) | rejected (too few) | 9 trades | needs HL OI history |
| H5a | Weekday-only, 1h/4h | **promising (HL route only)** | +0.05 / +0.31 (93); holdout −0.14 / +0.14 (t 0.9, 136), hl_maker +0.19 (t 1.2) | see H9 (passes 1–8 on HL fees after H14) |
| H5b | EU/US session only | rejected | −0.11 / +0.19; holdout −0.32 / +0.02 | — |
| H6 | Confluence (trend + funding + session) | rejected | 2of3 −0.12 / +0.18; 3of3 −0.17 / +0.13 | — |
| H7 | Holdout replication of H1b/H3/H5 | done | only H5a kept its sign (HL fees) | — |
| H8 | **Fee route**: HL direct (or PerpX with referral + maker-only) | idea | every edge seen so far is < PerpX's ≈0.3–0.5 R round-trip fee | blocking question for Hamed: is HL direct from a non-Iran VM possible? |
| H9 | Weekday 1h/4h on full 2022-2026 (≈5 yr) as one pre-registered test, HL fees | **passes gate 1–8 on HL-direct fees only — candidate, awaiting decision (not promoted)** | 2026-12-09, 55 folds: −0.02 (t −0.17) / +0.25 (t 2.12), 241; hl_maker +0.28 (t 2.33, 236); perpx_maker +0.01 (t 0.08). HL: 3/3 regimes, 64 % folds +, DD −5.5 %, stress +0.18. Item 8 met by H14 (2026-12-10), but with only 27 trades | needs H8 (HL-direct route) before paper; Hamed to decide |
| H10 | Wider stops (1–3 %) with lower leverage (≤5×), 4h/1d trend following | idea | — | needs a rule change (SL cap 1 %); sizing stays 0.5 % risk |
| H11 | Funding carry (delta-neutral or skewed) | idea | — | different return profile (not 3:1 TP/SL) |
| H12 | HL-native data (recorder book/trades) for microstructure signals | idea | data collection only so far | revisit after ≥ 60 days recorded |
| H13 | Multiple-testing control: report Deflated Sharpe / Bonferroni-style t per batch | idea | ≈27 variants × 4 fee models so far | add to the runner |
| H14 | Untouched-period replication of H9 (book 1h/4h weekdays, params unchanged) on Binance USD-M BTCUSDT 1m (archive starts 2019-12-31, so 2020-01 → 2021-12) | **done — replicates on HL fees (item 8 met), low power** | 2026-12-10, 20 folds: +0.19 (t 0.49) / +0.48 (t 1.25), 27; hl_maker +0.61 (t 1.52, 26); perpx_maker +0.32 (t 0.79). Standalone fails trades/t/folds (25 % +); HL bull −0.09 | — |

## Cadence

- **Daily:** `cd /workspace/trader-bot && scripts/ops_check.sh` (health + paper stats; restarts dead services).
- **Weekly:** one pre-registered batch (≤ 5 variants), report + index row, update this table.
- **Monthly:** re-check paper stats against the backtest expectation of the promoted system (none yet).
