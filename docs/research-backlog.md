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
| H8 | **Fee route**: HL direct (or PerpX with referral + maker-only) | idea | every edge seen so far is < PerpX's ≈0.3–0.5 R round-trip fee | blocking question for Hamed: is HL direct from a non-Iran VM possible? (2026-12-15: still unanswered; not a backtest, nothing run) |
| H9 | Weekday 1h/4h on full 2022-2026 (≈5 yr) as one pre-registered test, HL fees | **passes gate 1–8 on HL-direct fees only — candidate, not promoted (does not survive H13 deflation)** | 2026-12-09, 55 folds: −0.02 (t −0.17) / +0.25 (t 2.12), 241; hl_maker +0.28 (t 2.33, 236); perpx_maker +0.01 (t 0.08). HL: 3/3 regimes, 64 % folds +, DD −5.5 %, stress +0.18. Item 8 met by H14 (2026-12-10), but with only 27 trades. **H13 (2026-12-13): does not survive multiple testing** — PSR(0) 0.987 / 0.993 (HL taker / maker), DSR 0.000 (pre-registered V, N = 53) and ≤ 0.10 with post-hoc V (≥ 30-trade trials, SR0 ≈ 0.23–0.31 vs SR̂ 0.14–0.15 per trade); PerpX DSR 0.000 | needs H8 (HL-direct route) before paper; Hamed to decide; DSR caveat (not promoted) |
| H10 | Wider stops (1–3 %) with lower leverage (≤5×), 4h/1d trend following | rejected | 2026-12-11, 55 folds, 4 pre-registered variants: 4h/1d structure −0.18 / −0.07 (t −0.56, 163); ATR2 −0.23 / −0.14 (139); weekdays −0.29 / −0.19 (141); 1h/1d −0.15 / −0.01 (t −0.13, 537), hl_maker −0.005. Fees fall to 0.03–0.06 R (HL) at 1.6–2.2 % stops, but gross edge is −0.02…+0.05 R; only bull folds positive; stress < 0 everywhere. No row qualified for the 2020–21 replication | — (wide stops remove the fee problem but reveal no gross edge) |
| H11 | Funding carry (delta-neutral; skewed = H11b not tested) | rejected under strict gate (item 2 structural) | 2026-12-12, 55 folds, R adapted (1R = 1 % leg notional, trade = episode): 4 variants; net +1.3…+30 R per episode, but ≤ 15 episodes (< 150); PerpX rows also fail t (1.3–1.9). Best `3d_8_0` on HL fees +1.68 R (t 2.24) / maker +1.80 (t 2.40), 15 ep., 3/3 regimes, 80–85 % folds +, DD −0.2 %, stress +1.6: passes items 3–7, fails item 2 only. 2020-21 replication keeps sign (funding ~2× higher). Account yield ≈ 3.3 %/yr (2022-26) | not promoted; basis/margin/venue risks unmodelled; H11b skewed carry would need a price-risk model |
| H12 | HL-native data (recorder book/trades) for microstructure signals | idea | data collection only so far | revisit after ≥ 60 days recorded (2026-12-15: 10 days on disk since 2026-12-06 15:18Z, 108 MB, all days present; 60 days ≈ 2027-02-04) |
| H13 | Multiple-testing control: report Deflated Sharpe / Bonferroni-style t per batch | done (reporting tool; gate unchanged) | 2026-12-13, pre-registered DSR (Bailey & López de Prado), N = 53 trials / 184 rows, rule DSR ≥ 0.95: **no row survives** (H9, H14, H11 `3d_8_0`, all 4 fee models; primary DSR 0.000 for all, V inflated by a degenerate 4-trade H1 row; post-hoc V from ≥ 30-trade trials: H9 HL 0.003–0.10). Bonferroni t 3.11. Helpers `experiment.deflated_sharpe` / `probabilistic_sharpe` / `trial_sharpes`, runner `scripts/run_h13.py` | report DSR + Bonferroni with every future batch; whether DSR becomes gate item 9 is Hamed's call |
| H14 | Untouched-period replication of H9 (book 1h/4h weekdays, params unchanged) on Binance USD-M BTCUSDT 1m (archive starts 2019-12-31, so 2020-01 → 2021-12) | **done — replicates on HL fees (item 8 met), low power** | 2026-12-10, 20 folds: +0.19 (t 0.49) / +0.48 (t 1.25), 27; hl_maker +0.61 (t 1.52, 26); perpx_maker +0.32 (t 0.79). Standalone fails trades/t/folds (25 % +); HL bull −0.09 | — |
| N4p | N4 rules as a BTC perp system (long/short) on Binance USD-M daily bars, H9/H10 grid 2022-05 → 2026-11 | rejected | 2026-12-14, 4 variants × 4 fee models: +0.24…+0.63 R, 19–49 trades, t 0.84–1.55, 2/3 regimes, folds + 16–31 %, DD −1.7…−3.2 %, stress > 0; fails trades (structural), t, folds. 2020-21 replication (3 qualifying variants): sign kept, t 0.89–1.00 < 1 → not replicated. DSR 0.000 | — |

## H10 — pre-registration 2026-12-11 (written and committed before any H10 run)

**Question:** do wider structural/volatility stops (1–3 %) on slow 4h/1d (and 1h/1d) trend-following entries shrink
fee cost in R enough to leave a net edge? Runner: `scripts/run_h10.py` on `hl_scalper.research.experiment.run_experiment`.

**Research-only rule change** (passed as a `RiskConfig` to the runner; the paper trader / live rules are NOT changed):
SL range 1.0 %–3.0 % (stops tighter than 1 % are widened to 1 %, wider than 3 % are skipped), leverage 5× isolated
(liquidation check `liq ≥ 3 × SL` still applies), risk 0.5 % of equity per 1R, notional ≤ 5× equity, TP fixed 3R,
one position, daily/weekly stops and cooldowns unchanged, DD halt off for measurement (DD judged by gate item 6).
At 0.5 % risk and a ≥ 1 % stop the notional is ≤ 0.5× equity, so leverage never binds.

**Variants (exactly these 4, parameters fixed here; no tuning, nothing changed after results):**

| variant | signals | stop | exec overrides |
|---|---|---|---|
| `h10_book_4h_1d` | book rules (`BookParams(htf_min=1440, tf_min=240)`: 1d EMA20/50 trend, 4h pullback/breakout) | structure: 5-bar 4h swing ± 0.05 %, widened to 1 %, skipped if > 3 % | `max_hold_bars=14400` (10 d), `maker_ttl_bars=240` |
| `h10_book_4h_1d_atr2` | same signals as above | 2 × ATR14(4h), clamped 1–3 % (skip > 3 %) | same |
| `h10_book_4h_1d_weekdays` | `h10_book_4h_1d`, Mon–Fri (UTC) signals only (transfer test of the H9 weekday effect) | structure 1–3 % | same |
| `h10_book_1h_1d` | book rules `BookParams(htf_min=1440, tf_min=60)`: 1d trend, 1h entries | structure: 5-bar 1h swing, widened to 1 %, skipped if > 3 % | `max_hold_bars=14400`, `maker_ttl_bars=60` |

**Fee models:** `perpx_taker`, `perpx_maker`, `hl_taker` (HL direct), `hl_maker`; slippage 0.5 bp (+1 bp on stops);
cost stress = fees and slippage × 1.5 (runner default).

**Development period:** the H9 sample = Binance USD-M BTCUSDT 1m 2022-01-01 → 2026-12-05 (holdout file + main file,
pooled), walk-forward 120 d train → 30 d test rolled monthly (fixed parameters, so every test fold is out of sample).

**Gate:** items 1–7 unchanged (`experiment.GATE`). **Item 8 (replication):** the nominal 2022–24 holdout is part of
the development sample, so the untouched period for H10 is Binance USD-M 2019-12-31 → 2021-12-31
(`data/binance_um_BTCUSDT_1m_untouched_2019_2021.parquet`, used once before only by H14 for a different system).
It is run **once, only for variants with a development row (any fee model) with net exp > 0 and t ≥ 1.0**, same
4 fee models, same parameters; replication = same sign and t ≥ 1 on that fee model. If no row qualifies, the
2019–21 data stays untouched by H10.

**Multiple testing (H13 context):** before H10 the index holds 41 (experiment, variant) tests / 136 rows
(incl. replications); H10 adds 4 variants × 4 fee models. With ~45 tries, a single t ≈ 2 is expected by chance;
the Bonferroni one-sided 5 % threshold for 45 tests is t ≈ 3.0. Reported alongside, not used to change the gate.

## Nobitex (spot + margin) — pre-registration 2026-12-10 (written before any N-run)

Venue facts and sources: `docs/nobitex-venue.md`. Data: Nobitex public `/market/udf/history` hourly bars for
BTCIRT and BTCUSDT (bars start at :30 UTC = whole Tehran hours). Code: `hl_scalper.venues.nobitex`
(`signals.py`, `swing.py`, `costs.py`), runner `scripts/run_nobitex.py`.

**Periods.** Development = first available hourly bar (not before 2020-01-01) → 2025-06-30, walked in
consecutive 30-day OOS folds with **fixed parameters** (nothing is fitted, so every fold is out of sample).
**Holdout = 2025-07-01 → last bar (2026-12-09), untouched**: one confirmatory run, only for rows whose
development result has net expectancy > 0 and t ≥ 1.0. No parameter changes after seeing any result.

**Costs (base fee tier — Hamed's ~$100 account stays < 100M toman / 30 d).**
BTCIRT maker 0.25 % / taker 0.25 %; BTCUSDT maker 0.10 % / taker 0.13 %. Taker fills also pay the
half-spread = median of the 2026-12-10 public order-book samples / 2 (data/nobitex/books.jsonl), plus 2 bp
slippage; stop/forced exits +5 bp more. Maker = post-only limit at the signal close for one bar, fills only on
trade-through (missed fills counted). Margin: extension fee 0.05 %/day of the delegated value, charged per
started 8 h period and **assumed always charged** (Nobitex charges it only when the pool is full), pool share
0.5 % of profit per extension day, liquidation at commitment ratio 1.10, leverage cap 2× (sizing is by risk,
0.5 % of equity per 1R; spot notional ≤ 1× equity). No 20×. Cost stress = all costs × 1.5.

**Gate.** The promotion gate above, unchanged in thresholds (≥ 150 dev trades, net exp ≥ +0.10 R, t ≥ 2,
≥ 2 of 3 regimes with fold return ±5 %, > 50 % folds positive, max DD ≤ 20 %, stress exp ≥ 0), plus holdout:
same sign and t ≥ 1.

| ID | Hypothesis (parameters fixed here) | Variants (each × BTCIRT/BTCUSDT × taker/maker) | Status |
|---|---|---|---|
| N1 | BTC swing trend system on 1h bars with a 4h Murphy trend filter (close > EMA50, EMA20 > EMA50, EMA50 rising over 3 bars; mirror short). Entry on a 1h close with the trend: pullback-resumption (close back above EMA20(1h) after a close below it in the last 3 bars, and above the prior high) or breakout (close > prior 20-bar high); mirror for shorts. Initial stop 2 × ATR14(1h), clamped 0.5–6 %. One position at a time, time stop 336 h. | exits: `trail` = chandelier 3 × ATR14 from the best price; `partial` = 50 % at +1.5 R, stop to break-even, rest trails 3 × ATR. Modes: `spot` (longs only) vs `margin` (long + short, 2× cap) → 16 rows | **rejected (2026-12-10)**: all 16 rows negative in development (best spot-trail −0.10 R, t −1.5; gross +0.21 R BTCIRT eaten by 0.32 R costs); none qualified for the holdout |
| N2 | Lead-lag: Nobitex BTCUSDT / BTCIRT lags Binance (and Hyperliquid) enough to trade after costs. **Step 1 (measurement only):** lead-lag of 1m returns (Binance USD-M archive vs Nobitex 1m, last 7 days) and of sub-second mids (Nobitex public websocket vs the HL recorder), cross-correlation at lags −5…+5 and the catch-up after large reference moves. **Step 2 only if** the mean Nobitex catch-up in the 1–5 min after a ≥ 0.3 % reference 1m move exceeds the taker round trip (BTCUSDT ≈ 0.26 % fees + spread; BTCIRT ≈ 0.50 % + spread) | step 2 rule if triggered: enter taker in the reference direction at the next Nobitex bar, exit after 5 min | **rejected at step 1**: Nobitex lags Binance by 1–2 min (β ≈ 0.24 at 1 min), but the catch-up after ≥ 0.3 % moves is 0.10 % (BTCUSDT) / 0.13 % (BTCIRT) < 0.31 % / 0.54 % costs → no strategy test |
| N3 | H9 candidate unchanged on Nobitex costs: book 1h/4h signals (structure stop 0.25–1 %), Monday–Friday (UTC) only, fixed 3 R target, 72 h time stop | `fixed` exit; `spot` vs `margin` → 8 rows | **rejected**: −0.32…−0.63 R; costs 0.31–0.73 R per trade at 0.25–1 % stops. Note: pre-2025 Nobitex bars have volume 0, so the volume filters were inactive in development |

| N4 | Daily-bar Donchian trend on BTCIRT / BTCUSDT spot (20/10, 55/20, ± SMA200; 2×ATR20 stop) | **rejected (2026-12-14)**: no row passes; item 2 structural | 4 variants × 2 markets × taker/maker = 16 rows; dev 2020-01 → 2025-06: all positive, +2.6…+10.4 R, 13–30 trades, t 1.34–2.36, strict folds + 8–24 %, DD −0.7…−3.5 %, stress ≥ +2.5 R. Holdout (run once, all rows qualified): BTCIRT +3.1…+4.4 R (t 1.37–1.61, 4–6 trades) keeps sign; BTCUSDT −0.50…+0.00 R fails. DSR (N = 76) ≤ 0.34 | not promoted; BTCIRT long-only rides the rial drift, few trades |
Holdout 2025-07-01 → 2026-12-09 was **untouched until N4** (no N1–N3 row qualified); N4 used it once on 2026-12-14 for its 16 qualifying rows, so it is now spent for Nobitex daily-trend ideas.

Next Nobitex ideas (not yet pre-registered): ~~N4 daily-bar trend on BTCIRT spot~~ (tested 2026-12-14, rejected); ~~N5 re-run N1 with Hamed's real fee tier / maker rebate if lower~~ (tested 2026-12-15 at VIP2, rejected; see N5 section).

Multiple testing: N1 + N3 = 24 rows; with ~24 tries, one t ≈ 2 is expected by chance, so a single pass
without holdout replication is not a result.

## H11 — pre-registration 2026-12-12 (written and committed before any H11 strategy run)

**Question:** does the perp funding premium (Binance USD-M BTCUSDT funding as proxy for HL BTC-PERP; mean ≈ 11.6 % apr, median
9.6 %) pay for a delta-neutral carry (short perp + long spot, 1:1 notional) after the round-trip fees of the four
fee models? Only descriptive statistics of the funding series were looked at before this entry (no strategy P&L).
Runner: `hl_scalper.research.carry` (successor built on `experiment.FEE_MODELS`, `GATE`, `t_stat`, `make_folds`,
`regime_of`) driven by `scripts/run_h11.py`. Skewed/directional carry (long perp when funding < 0) is **not** tested
(needs a price-risk model; left as H11b).

**Adaptation of the R framework (carry has no 3:1 TP/SL):**
- return unit = fraction of one leg's notional; **1R := 1 % of leg notional** (the live SL cap). Net exp R = mean net
  return per episode / 1 %. So gate item 3 (≥ +0.10 R) = **≥ 10 bp of notional net per episode**.
- **trade = one carry episode** (entry → exit), assigned to the fold of its exit. Gate item 2 (≥ 150 episodes) and
  item 4 (t ≥ 2 on per-episode R) are applied **strictly**; a slow carry may fail item 2 structurally — that is
  reported as a fail, and an extra (non-gate) fold-level t and daily-return Sharpe/t are shown for context.
- item 5: a fold's net R = funding received in the fold − costs of entry/exit events in the fold (÷1 %); "positive
  fold" needs net > 0 (a fold spent flat is not positive); regime = BTC return of the fold ±5 % as in the runner,
  regime "positive" = mean fold net R > 0.
- item 6: continuous compounding account over the whole OOS span, capital split 50/50 spot/perp margin (1x), account
  return = 0.5 × leg return; max DD ≤ 20 %.
- item 7: all fees and slippage ×1.5, funding unchanged; mean episode R ≥ 0.
- Hedge assumed perfect (basis P&L ignored) and no counterparty/transfer risk; a basis sensitivity (Binance premium
  index, 2025-01 → 2026-11 only, non-gate) is reported. Spot-leg fee proxy: the **same fee schedule as the perp leg**
  of the model (PerpX has no spot; HL spot fees are not verified here). Maker models assume all 4 legs fill as maker
  (no fill risk modelled — optimistic).

**Mechanics (fixed):** settlements at 00/08/16 UTC; decision at settlement k uses rates ≤ k and takes effect for k+1
(no look-ahead); a position earns the rate of every settlement it holds across; cost per leg = fee + 0.5 bp slippage,
2 legs on entry, 2 on exit; forced flat at the end of the OOS span.

**Variants (exactly these 4, no tuning; trailing average of the last L settlements, annualised ×1095):**

| variant | rule |
|---|---|
| `h11_always` | benchmark: in from the first OOS settlement to the end (1 episode) |
| `h11_thr_3d_15_5` | L = 9 (3 d); enter if avg > 15 % apr, exit if < 5 % |
| `h11_thr_3d_8_0` | L = 9; enter if > 8 %, exit if < 0 % |
| `h11_thr_7d_12_3` | L = 21 (7 d); enter if > 12 %, exit if < 3 % |

**Fee models:** `perpx_taker`, `perpx_maker`, `hl_taker`, `hl_maker` (leg costs: 0.145+0.005, 0.115+0.005,
0.045+0.005, 0.015+0.005 %; round trip = 4 legs).

**Development period:** OOS span of the H9 fold grid on 2022-01-01 → 2026-11-30 (funding data end 2026-11-30):
folds of 30 days, first test start = 2022-01-01 + 122 d (train 120 d is unused by fixed-rule variants but keeps the
grid identical to H9/H10). Regimes from Binance 1m BTCUSDT closes.

**Gate:** items 1–7 as defined above (`experiment.GATE` on the mapped metrics). **Item 8:** untouched period
2020-01-01 → 2021-12-31 (funding series + 1m price file, same grid rule), run once, for variants having a development
row with net exp > 0 and t ≥ 1 (t = episode t if ≥ 30 episodes, else fold-level t); replication = same sign and t ≥ 1.
Caveat: 2020–21 funding was unusually high (bull); a replication there says little about 2022+ regimes.
**Non-gate robustness (reported, not indexed):** Hyperliquid's own hourly funding (2023-05-12 →) summarised as 8h
sums for the same variants over its span; basis sensitivity as above.

Multiple testing: index has 45 tests before H11; this adds 4 (16 rows).

## H13 — pre-registration 2026-12-13 (written and committed before any DSR number was computed)

**Question:** after accounting for the number of (experiment, variant) trials run so far, does the strongest row
(H9) still look like more than the best of many noisy trials? Method: **Deflated Sharpe Ratio** (Bailey & López de
Prado 2014), implemented in `hl_scalper.research.experiment` next to `multiple_testing_context`. Reporting only:
the promotion gate (items 1–8) is **not** changed, nothing is promoted, H9 stays "candidate, not promoted".

**Definitions (fixed here):**

- Return series = per-trade net R of the candidate row (H11: per-episode net R, its pre-registered R adaptation).
  SR̂ = mean / std (ddof = 1), not annualised; T = number of trades; γ̂3 = sample skewness, γ̂4 = sample kurtosis
  (Pearson, normal = 3), both biased (population-moment) estimators.
- PSR(SR*) = Φ( (SR̂ − SR*) · √(T − 1) / √(1 − γ̂3·SR̂ + (γ̂4 − 1)/4 · SR̂²) ).
- SR0 = √V · ( (1 − γ)·Φ⁻¹(1 − 1/N) + γ·Φ⁻¹(1 − 1/(N·e)) ), γ = Euler–Mascheroni ≈ 0.5772; DSR = PSR(SR0).
- **N** = number of distinct (experiment, variant) pairs in `reports/experiments/index.csv` at run time
  (53 after H11). H13 adds no new strategy trials, so it appends **no** index rows and does not change N.
- **V** = variance (ddof = 1) of the per-trade Sharpe of the trials, each trial's SR = t_stat / √trades from its
  index row **at the same fee model as the candidate** (Nobitex rows: `nobitex_taker` for taker models,
  `nobitex_maker` for maker models; trials without such a row, or with undefined t, e.g. 1-episode rows, are left
  out of V but still count in N).
- Primary V uses all trials (incl. H11 per-episode and Nobitex rows). **Sensitivity (reported, not decisive):**
  (a) V from trade-R Binance/HL trials only (excluding H11 and Nobitex), (b) N = 184 index rows instead of 53,
  (c) PSR(0) (no deflation) and the Bonferroni t from `multiple_testing_context`.

**Candidates (no tuning; existing runners/parameters re-run unchanged only to recover the per-trade series):**
H9 `book_1h_4h_weekdays` 2022–2026 under `perpx_taker`, `perpx_maker`, `hl_taker`, `hl_maker` (`scripts/run_h9.py`
spec, `write=False`); H14 replication (same variant, 2019-09 → 2021-12, `scripts/run_h14.py` spec); H11
`h11_thr_3d_8_0` development rows (`scripts/run_h11.py` simulator). Reproduction check: re-runs must match the index
row (trades, net exp R, t) to 3 decimals; otherwise the mismatch is reported and the row is flagged.

**Decision rule:** a candidate row "survives multiple testing" iff **DSR ≥ 0.95** under the primary N and V. The
verdict is recorded in the report/backlog whatever it is; it can only add a caveat (or remove one) — it can never
promote. H14 is a replication on an untouched period (one trial), so its DSR is shown for context only.

**Result (added after the run, 2026-12-13):** no row survives (report `reports/experiments/2026-12-13_H13_deflated_sharpe.md`).
Disclosed deviation: the pre-registered V is dominated by H1 `book_4h_1d` (4 trades, t −50…−161); a post-hoc V from
≥ 30-trade trials is reported as non-decisive sensitivity and does not change the H9 verdict. No index rows added.

## Cadence

- **Daily:** `cd /workspace/trader-bot && scripts/ops_check.sh` (health + paper stats; restarts dead services).
- **Weekly:** one pre-registered batch (≤ 5 variants), report + index row, update this table.
- 2026-12-15: both remaining **idea** rows are blocked (H8 = Hamed's decision, H12 = data span), so no new batch was
  pre-registered or run today.
- **Monthly:** re-check paper stats against the backtest expectation of the promoted system (none yet).

## N4 — pre-registration 2026-12-14 (written and committed before any N4 signal/P&L computation)

**Question (backlog idea "N4 daily-bar trend on BTCIRT spot, < 2 trades/month"):** on *daily* bars, where a 2×ATR stop is
several percent wide, fees become a small fraction of R; does a standard textbook trend rule then leave a positive net
edge after real costs? Before this entry only file metadata (date ranges, gaps, flat early bars) of the daily files was
looked at; no N4 signal, trade or P&L was computed.

**Variants (exactly these 4, textbook defaults, no tuning, nothing changed after results):** Turtle-style Donchian
channel breakouts (Faith, *Way of the Turtle*: System 1 = 20/10, System 2 = 55/20, initial stop 2N, N = 20-day ATR),
each without and with a 200-day SMA trend filter.

| variant | entry (at the daily close) | exit | filter |
|---|---|---|---|
| `n4_d20_10` | long if close > highest high of the prior 20 bars; short if close < lowest low of the prior 20 bars | long: close < lowest low of the prior 10 bars; short: close > highest high of the prior 10 bars; or the 2N stop | none |
| `n4_d55_20` | long if close > highest high of the prior 55 bars; short if close < lowest low of the prior 55 bars | opposite 20-bar channel close, or the 2N stop | none |
| `n4_d20_10_sma200` | as `n4_d20_10` | as `n4_d20_10` | long only if close > SMA200 (daily closes), short only if close < SMA200 |
| `n4_d55_20_sma200` | as `n4_d55_20` | as `n4_d55_20` | same SMA200 filter |

Channels exclude the signal bar. No pyramiding, no Turtle "skip after a winner" rule, no time stop, one position at a
time. After an exit, a new entry needs a fresh breakout signal on a later bar (the bar after the exit bar at the earliest).

**Execution / R (fixed):**
- Signal known at the close of daily bar t, acted on at bar t+1. Taker entry = open[t+1] ± costs. Maker entry =
  post-only limit at close[t], valid for bar t+1 only, filled only on trade-through (strictly beyond the limit).
- **Initial stop = 2 × ATR20 (Wilder) at the signal close**, measured from the entry fill. The stop is checked inside
  every bar including the entry bar; gaps fill at the open; stop exits pay taker costs + stop slippage.
- Channel exit: decided at a close, executed at the next bar's open (taker costs). An open position at the end of the
  evaluation window is closed at the last close of the window (taker costs).
- **1R = initial stop distance × position notional**; per-trade R is net of all costs. Sizing: 0.5 % of equity per 1R;
  spot notional ≤ 1× equity; perp notional ≤ 5× equity (at 0.5 % risk and multi-percent stops the cap never binds).
  No SL clamp/skip (daily stops are not bounded to 0.25–1 % or 1–3 %). Research only; paper/live rules unchanged.
- Nobitex: **spot, long only** (short signals ignored). Perp: long and short.
- Indicators are computed on the full history (warm-up before the window); only trades *entered* inside the window count.

**Tests:**
- (a) **Nobitex** BTCIRT and BTCUSDT daily bars (`data/nobitex/*_D.parquet`, Tehran days starting 20:30 UTC), costs as
  pre-registered for N1–N3 (base tier; BTCIRT 0.25 % maker/taker, BTCUSDT 0.10 % / 0.13 %; taker fills pay the frozen
  half-spread BTCIRT 2.01 bp / BTCUSDT 2.64 bp + 2 bp, stop exits +5 bp more; maker = post-only one bar, trade-through).
  Cost stress = all costs × 1.5. Development = 2020-01-01 → 2025-06-30 in consecutive 30-day folds (as N1/N3);
  **holdout 2025-07-01 → last bar (still untouched) is run once, only for rows with development net exp > 0 and t ≥ 1.0**;
  holdout confirmation = same sign and t ≥ 1. Rows: 4 variants × 2 markets × {nobitex_taker, nobitex_maker} = 16.
- (b) **BTC perp**: Binance USD-M BTCUSDT 1m resampled to UTC daily bars (open first, high max, low min, close last).
  Development = the H9/H10 sample (holdout file 2022-01-01 → 2024-12-31 + main file → 2026-12-05, pooled), evaluated on
  the H9/H10 fold grid (120 d train → 30 d test rolled monthly; parameters fixed, so the 120 d train is unused).
  Because positions are held for weeks, the simulation is **continuous** over the OOS span (no forced close at fold
  ends); a trade belongs to the fold containing its entry. Fee models: `perpx_taker`, `perpx_maker`, `hl_taker`
  (HL direct), `hl_maker`; slippage 0.5 bp (+1 bp on stops); maker models: maker entry fee, exits as taker except none are
  targets; stress = fees and slippage × 1.5. Perp funding is not modelled (as in the H9/H10 engine). Rows: 4 × 4 = 16.
  **Item 8:** untouched Binance 2019-12-31 → 2021-12-31 on the same grid rule, run once, only for variants with a
  development row (any fee model) with net exp > 0 and t ≥ 1.0; replication = same sign and t ≥ 1.

**Gate mapping (items 1–8, thresholds unchanged):**
1. Walk-forward folds with parameters fixed before the run (above).
2. ≥ 150 OOS trades, applied **strictly**. **Stated up front: structurally unreachable at this frequency.** The idea
   itself says "< 2 trades/month"; 150 trades would need ≥ 75 months at 2/month, while the Nobitex development span is
   ≈ 66 months and the perp OOS span ≈ 55 months (and long-only spot trades less). As in H11, a row with < 150 trades
   is reported as **fail (item 2, structural)**; non-gate context is shown next to it: fold-level t (t of per-fold net R),
   trades per month, and the account result.
3. Net expectancy ≥ +0.10 R after the route's costs. 4. t ≥ 2 on per-trade net R.
5. Positive in ≥ 2 of 3 regimes (fold market return ±5 %; regime positive = mean net R of trades entered in its folds > 0),
   and net > 0 in more than half of the folds. **Primary (strict, as the perp runner and H11): all folds count, a fold
   without a trade entry is not positive.** Context (non-gate): positive fraction among folds with ≥ 1 trade.
6. Continuous-account max DD ≤ 20 % at 0.5 % risk. 7. Stress (costs × 1.5) expectancy ≥ 0.
8. Holdout (Nobitex) / untouched 2020–21 (perp) as above.

**Multiple testing:** the index holds 53 (experiment, variant) trials / 184 rows before N4. DSR and Bonferroni
(H13 helpers `experiment.deflated_sharpe`, `probabilistic_sharpe`, `trial_sharpes`, `multiple_testing_context`; same
definitions as the H13 pre-registration, including the disclosed post-hoc V from trials with ≥ 30 trades) are reported
with this batch using the **updated N** after the N4 index rows are written. Reporting only; the gate is unchanged.

**N4 result (added after the runs, 2026-12-14):** reports `reports/experiments/2026-12-14_N4_nobitex_daily_trend.md` and
`reports/experiments/2026-12-14_N4_perp_daily_trend.md`. No row passes the gate; nothing promoted. All 16 Nobitex rows and
3 of 4 perp variants met the pre-registered qualification (dev exp > 0, t ≥ 1), so the Nobitex holdout and the perp
2020–21 replication were each run once. Index after N4: 76 (experiment, variant) trials / 244 rows; Bonferroni t 3.21;
primary DSR ≤ 0.34 for every N4 row (V still dominated by degenerate trials; post-hoc V ≥ 30-trade trials: BTCIRT
`n4_d20_10` taker development 0.985, but that row fails gate items 2 and 5 and t 2.36 < 3.21). Disclosed process notes:
the first holdout/replication invocation found no N4 rows in the index (they are written by the report step) and ran
nothing; the guard was changed to read the saved development rows, then each stage ran once. The committed code had two
small follow-up fixes (an unused variable) before any run.


## H9 forward paper test — pre-registration (2026-12-15, written before the run was started)

Hamed confirmed on 2026-12-15 that HL-direct trading is possible (H8 route question). H9 stays **candidate, not promoted**
(it passes gate items 1–8 on HL-direct fees but does not survive H13 deflation). This forward paper run is registered as
the **out-of-sample test for H9** on data that did not exist when H9 was selected.

* **Start:** 2026-12-15. The exact start is the forward_start event / start field written by the trader at first launch
  (first forward 1m bar = the minute after launch); signals on 1h bars closing before it are not forward trades.
* **Rule (unchanged, no re-tuning):** book_1h_4h_weekdays exactly as scripts/run_h9.py: book 1h entry / 4h trend,
  Monday–Friday (UTC) signals only, structure stop 0.25–1 %, TP 3R, 72 h time stop (max_hold_bars=4320),
  maker_ttl_bars=60, risk rules of RiskConfig with max_dd_halt=None as in the H9 research runs.
* **Execution / fees:** primary = hl_maker (HL direct: maker 0.015 %, taker 0.045 %); the hl_taker result on the same
  signals is logged as a shadow (separate journal). Paper only: public candles, no keys, no orders, no signing.
* **Market data:** Hyperliquid BTC perp candles (native 1h candles for signals — HL 1m candles only reach ~3.5 days,
  too short for the 4h EMA50; 1m candles for execution). Note: H9 was researched on Binance USD-M BTCUSDT bars; HL prices
  and volumes differ slightly, so live signals can differ from Binance-based signals at the margin.
* **Rule hash:** 368f0a2a7fde3f68a5011d0b1f17d11aac6254acbc3a60f54332b19edba37375 = sha256 over the sha256 of
  signals/book.py, signals/phase1.py, backtest/engine.py, backtest/config.py, backtest/fees.py,
  risk/manager.py, live/h9_engine.py, live/h9_paper.py (see docs/h9_forward_prereg.json). The trader logs a
  rule_hash_mismatch event if the running code differs. Code commit: the commit that adds this section on local main.
* **Implementation check:** live/h9_engine.py reproduces run_backtest trade for trade on the H9 sample
  (242 hl_maker / 246 hl_taker continuous-sample trades, identical entries, exits, R), tested in tests/test_h9_paper.py.
* **VM pauses:** the box pauses when idle; every closed 1m bar is replayed in order on resume from a persisted cursor, and
  each detected pause is logged as a vm_pause event. Coverage = evaluated signal hours / expected signal hours
  (status coverage, dashboard /h9).

**Judgement (fixed now):**
1. No judgement before **≥ 30 closed primary trades and ≥ 28 days** (the backlog's paper-trading minimum), and only if
   signal-hour evaluation coverage is **≥ 90 %**; otherwise extend until it is.
2. Interim **pass** (H9 stays candidate, forward evidence supportive): primary (hl_maker) net expectancy **≥ +0.10 R**
   (gate item 3), primary total net R > 0, continuous max DD **≤ 20 %** (item 6), and hl_taker shadow total net R > 0.
3. Interim **fail**: primary total net R **≤ 0** at the first judgement point → H9 rejected as a forward candidate.
4. Anything else: inconclusive, continue to 60 closed trades and judge again with the same rules.
5. **Promotion** is not decided by this run alone: the promotion gate is unchanged, including ≥ 150 trades (item 2),
   t ≥ 2, regimes/folds, cost stress, and the DSR caveat. At ≈0.15 trades/day, 30 trades take ≈ 200 days and 150 trades
   ≈ 2.7 years, so the forward run is evidence, not a promotion path on its own.

## H8 — resolved 2026-12-15 (owner decision)

Hamed answered the H8 question on 2026-12-15: **yes, he can trade on Hyperliquid directly** (not through the PerpX /
matriix builder fee). From now on the venue costs used for gate item 3 are the **HL-direct** fee models `hl_taker`
(0.045 % taker on every leg) and `hl_maker` (maker entry / maker TP 0.015 %, SL taker 0.045 %), slippage 0.5 bp
(+1 bp on stops) as before. Checked 2026-12-15 against the Hyperliquid fee docs
(https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees): perps base tier 0 = taker 0.045 % / maker 0.015 %,
unchanged from `backtest/fees.py`. PerpX rows stay in the index for the record but no longer decide anything.

Unblocked by this: H9 (passes items 1–8 on HL fees, fails DSR) can be judged on its real venue costs, and HL-direct
variants of H9 become worth testing (H15–H17 below). Not unblocked: live trading (needs a promoted system, ≥ 4 weeks
paper, and Hamed's approval for order signing); nothing here designs any geo workaround. H9 stays **candidate, not
promoted** until it survives multiple-testing deflation.

## H15–H17 — pre-registration 2026-12-15 (written and committed before any H15/H16/H17 signal, trade or P&L was computed)

**Goal:** use the HL-direct route to test, without parameter search, whether the H9 weekday 1h/4h trend edge (a) survives
when perp funding is charged, (b) generalises to other liquid perps, and (c) gains statistical power from pooling assets.
Only data availability (file listings / HTTP status of the Binance archive) was checked before this entry.

**Rule (all three, unchanged from H9/H5a):** `book_signals(BookParams(htf_min=240, tf_min=60))` with
`session_filter(weekdays_only=True)`; exec overrides `max_hold_bars=4320`, `maker_ttl_bars=60`; standard risk rules
(0.5 % risk, 3:1, SL 0.25–1 %, notional ≤ 5× equity). No tuning.

**Data:** Binance USD-M 1m klines as the perp price proxy (as in every BTC run). Development = 2022-01-01 → 2026-12-05
(BTC: holdout file + main file pooled, as H9). Walk-forward 120 d train → 30 d test rolled monthly; parameters fixed, so
every test fold is OOS. **Fee models: `hl_taker`, `hl_maker` only** (the real venue after H8).

| ID | Hypothesis | Variant(s) (indexed trials) |
|---|---|---|
| H15 | H9 on BTC with perp funding included: the edge is not an artefact of ignoring funding. | `h15_h9_btc_funding` |
| H16 | The unchanged H9 rule has positive net expectancy on other liquid perps (cross-asset generalisation, data never used by any earlier experiment). | `h16_ETH`, `h16_SOL`, `h16_XRP`, `h16_DOGE`, `h16_BNB`, `h16_LINK`, `h16_ADA`, `h16_AVAX`, `h16_LTC` — 9 trials, each judged alone |
| H17 | Pooling the same rule over BTC + the 9 H16 assets raises trade count / power enough for the edge to be credible. | `h17_pool_ex_btc` (9 H16 assets), `h17_pool_all` (BTC + 9) — 2 trials |

Universe fixed here: the 9 non-BTC assets are liquid HL perps that are also Binance USD-M USDT perps listed by
2021-06. Assets = 12 indexed trials; with HL taker + maker rows = 24 index rows.

**H15 funding (fixed):** Binance USD-M BTCUSDT funding (`data/derivs/binance_funding_full.parquet`, proxy for HL BTC
funding) — H11 used the same proxy. A position pays/receives `−side × rate × notional_at_entry` at every settlement with
`entry_time < settlement_time ≤ exit_time` (HL settles hourly, Binance 8-hourly; the 8h Binance rate is the funding paid
over that 8h, so the per-trade sum is comparable). Funding in R = funding PnL / (size × |entry − sl_px|), added to net R.
Stress: funding unchanged (as H11). Everything else as the H9 runner.

**H16 per asset:** the H9 runner (`experiment.run_experiment`) unchanged on that asset's 1m series, same fold grid rule.
Regime of a fold = that asset's own fold return ±5 %. Funding not included in H16/H17 rows (as H9); the funding drag
measured by H15 on BTC is reported next to them as context.

**H17 pooling (fixed):**
- each asset is simulated on its own (one position per asset, its own risk-manager state), on the **BTC H9 fold grid**
  (same 55 development folds); an asset trade belongs to the fold containing its entry.
- pooled per-trade R series = all assets' OOS trades. Item 2 = pooled trade count. Item 4 = **primary t on the pooled
  per-trade R** (as the gate text); because simultaneous trades on correlated coins are not independent, a
  **cluster-robust t (clusters = fold × ISO week)** and a t on weekly pooled R sums are reported next to it, and a
  pooled row whose cluster-robust t < 2 is **not** counted as passing item 4.
- item 5: fold net = sum of R of trades entered in the fold, all 55 folds count (strict); regime = **BTC** fold return ±5 %.
- item 6: one account, trades in exit-time order, equity ×= (1 + 0.005 × R) per trade (realised-at-exit approximation;
  concurrent positions on several assets are allowed, so open risk can exceed 0.5 %).
- item 7: fees and slippage ×1.5 on every asset.
- DSR on the pooled per-trade series (same caveat about dependence).

**Gate:** items 1–7 unchanged (`experiment.GATE`). **Item 8:** the untouched period for all three is Binance USD-M
2019-12-31 → 2021-12-31 (BTC file exists; the 9 assets are fetched for the same span; assets listed later start at
listing). Run **once**, only for variants with a development row (hl_taker or hl_maker) with net exp > 0 and t ≥ 1.0;
replication = same sign and t ≥ 1 on that fee model (H17 pooled: also cluster t reported). H15 replication applies
funding the same way (Binance funding from 2020-01). Variants that do not qualify leave 2020–21 unused by them.

**Multiple testing:** index holds 76 (experiment, variant) trials / 244 rows before this batch; this batch adds 12 trials
→ N = 88 if all are indexed; Bonferroni one-sided 5 % t for 88 ≈ 3.25. DSR (H13 definitions, primary V and the disclosed
post-hoc V from ≥ 30-trade trials) reported with the updated N. DSR is reporting only unless Hamed makes it gate item 9;
a row is called a **serious result** only if it passes items 1–8 and DSR ≥ 0.95 and Bonferroni.

**H15–H17 result (added after the runs, 2026-12-15):** reports `reports/experiments/2026-12-15_H15_H17_hl_direct_dev.md`
and `reports/experiments/2026-12-15_H15_H17_hl_direct_repl.md`; code `hl_scalper.research.hl_direct`, runner
`scripts/run_h15_h17.py`. Nothing new passes the gate; nothing promoted.

| ID | Status | Development 2022–2026 (hl_taker / hl_maker: net R, t, trades) | Item 8 (2019-12-31 → 2021-12-31) | DSR (N, ≥30-trade V) |
|---|---|---|---|---|
| H15 | same as H9: passes 1–8 on HL fees, fails DSR | +0.254 t 2.13 (241) / +0.285 t 2.34 (236); funding ≈ +0.001 R/trade; folds + 62 %, 3/3 regimes, DD −5.4 %, stress ≥ +0.19 | +0.486 t 1.26 (27) / +0.614 t 1.53 (26): replicated | 0.0004 / 0.0004 |
| H16 | rejected (no cross-asset generalisation) | 7 of 9 assets ≤ ≈0; ADA +0.563 t 1.73 (37) / +0.661 t 1.98 (36) fails items 2, 5; XRP −0.46 t −2.8, DOGE −0.30, BNB −0.10/−0.05 (179) | only ADA qualified: 1 trade, −1.11 R → not replicated | best ADA 0.35 / 0.43 |
| H17 | rejected | ex-BTC pool −0.105 t −1.54 (640) / −0.065 t −0.94 (632); all pool −0.007 t −0.12 (881) / +0.030 t 0.49 (868); cluster t similar; DD −31…−44 % | none qualified | 0.000 |

Multiple testing: index after this batch = 90 (experiment, variant) trials / 272 rows (76 + 12 development + 2 replication
experiments); Bonferroni one-sided 5 % t = 3.26. Disclosed: the first replication invocation crashed on a file-name bug
after printing H15's replication numbers and before loading ADA; fixed and re-run, identical H15 numbers.

## N5 — pre-registration 2026-12-15 (written and committed before any N5 P&L computation)

**Trigger:** Hamed (2026-12-15) reported his real Nobitex account: **fee tier VIP2**, **user level 3**. The N5 idea listed
above was "re-run N1 with Hamed's real fee tier / maker rebate if lower". Scope for this run (parent brief): rerun the
Nobitex tests N1, N3 (H9 on Nobitex), N4 (Nobitex daily trend) with VIP2 costs, and re-check the N2 step-1 trigger.

**VIP2 fees (verified 2026-12-15 from public sources):** BTCIRT maker 0.15 % / taker 0.19 %; BTCUSDT maker 0.09 % /
taker 0.11 % (https://nobitex.ir/pricing/; `GET https://apiv2.nobitex.ir/v2/options` → `nobitex.tradingFees`). Margin
trading fees use the same schedule (help "how are fees and pool share…"). Everything else unchanged from N1–N4:
frozen half-spreads (BTCIRT 2.01 bp, BTCUSDT 2.64 bp) + 2 bp taker slippage, +5 bp stop exits, maker trade-through,
margin extension 0.05 %/day worst case, pool share 0.5 %/extension day, 2× cap, 0.5 % risk. Stress = all costs × 1.5.
User level 3 does not change fees (fees depend on 30-day volume, "at all user levels"); it allows leverage above 2×,
but sizing stays risk-based (0.5 % per 1R) and the cap stays as pre-registered, so leverage is not changed.

**Design (fixed here):**
- Same code, signals, parameters, windows and folds as the original runs: N1/N3 = `run_nobitex` development window
  (start + 60 d warm-up → 2025-06-30), N4 = Nobitex development 2020-01-01 → 2025-07-01. Only the fee rates change
  (base → VIP2); fee models are labelled `nobitex_vip2_taker` / `nobitex_vip2_maker`.
- Rows: N1 16, N3 8, N4 16 = **40 rows / 20 (experiment, variant) trials**, experiments `N5_N1_vip2`, `N5_N3_vip2`,
  `N5_N4_vip2`.
- **Reproduction check first:** the same runner at base-tier fees must reproduce the original index rows
  (trades, net R, t) within rounding before the VIP2 rows are trusted.
- **Holdout:** the Nobitex holdout 2025-07 → 2026-12 was spent by N4 (2026-12-14). It is **not** re-run. Therefore every
  N5 result is **in-sample / exploratory** with respect to 2020-01 → 2025-06 (already seen for these rules), and gate
  item 8 cannot be met by any N5 row without new forward data. A row could at most become a *candidate for forward
  paper testing*, never be promoted from this run.
- N2: re-evaluate the step-1 trigger with saved `data/nobitex/leadlag.json` catch-ups vs the VIP2 taker round trip
  (2 × taker fee + full frozen spread + 2 × 2 bp slippage). Step 2 only if the trigger is met.
- **Gate:** unchanged (items 1–8). Positive folds: reported as in each original run — N1/N3 count folds with ≥ 1 trade;
  N4 counts all folds strictly (a fold without an entry is not positive); the strict fraction is also shown for N1/N3.
- **Multiple testing:** DSR (H13 helpers) and Bonferroni t with the **updated N** after the N5 index rows are written
  (expected 76 + 20 = 96); primary V and post-hoc V (≥ 30-trade trials), trial Sharpe variance taken over the same-side
  fee models (`*_taker` incl. `nobitex_taker` and `nobitex_vip2_taker`, likewise maker). Reporting only.

**N5 result (added after the runs, 2026-12-15):** report `reports/experiments/2026-12-15_N5_nobitex_vip2.md`. Reproduction check:
the base-tier rerun matched all 40 original N1/N3/N4 development rows. **No row passes the gate; nothing promoted; N5 rejected.**
Development period only; the Nobitex holdout is spent, so all N5 numbers are in-sample / exploratory.
- N1 (16 rows): still negative everywhere. Best `N1_trail_spot` BTCIRT maker −0.011 R (t −0.16; base −0.113), taker −0.026 R
  (t −0.39); all others −0.07…−0.26 R; fails expectancy, t, regimes, folds, DD, stress.
- N3 / H9 on Nobitex (8 rows): −0.275…−0.420 R (base −0.32…−0.63); still fails on costs at 0.25–1 % stops.
- N4 daily trend (16 rows): +2.58…+10.40 R, 13–30 trades, t 1.34–2.37, strict folds + 8–24 %; fails item 2 (structural),
  item 5 (folds), most rows t < 2, and item 8 (holdout spent; BTCUSDT holdout had failed at base tier).
- N2: step-1 trigger still not met (catch-up 5 min after ≥ 0.3 % moves 0.125 % BTCIRT / 0.101 % BTCUSDT vs VIP2 taker
  round trip 0.460 % / 0.313 %); no strategy test.
- Multiple testing: index after N5 = 96 (experiment, variant) trials / 284 rows; Bonferroni t 3.28. Primary DSR ≤ 0.004 for
  every N5 row; post-hoc V (≥ 30-trade trials) best 0.987 (N4 BTCIRT `n4_d20_10` taker), but that row fails items 2, 5 and 8
  and t 2.37 < 3.28. Largest positive t among N5 rows: 2.37.
- Fees are not the binding constraint for N4 (cost 0.03–0.07 R per trade at VIP2); trade count and fold consistency are.

N2 re-check at VIP2 costs (saved lead-lag measurement of 2026-12-10):

| market | catch-up 5 min after ≥0.3 % move | ≥0.5 % move | VIP2 taker RT (fees + spread + slippage) | VIP2 maker RT (fees only) | trigger |
|---|---|---|---|---|---|
| BTCIRT | 0.125 % | 0.197 % | 0.460 % | 0.300 % | not met |
| BTCUSDT | 0.101 % | 0.136 % | 0.313 % | 0.180 % | not met |

## Combined multiple-testing count (2026-12-15)

N5 and H15–H17 were each indexed from the post-N4 count of 76 (experiment, variant) trials, so their own logs stay as written (N5: 96 trials / Bonferroni t 3.28; H15–H17: 90 trials / Bonferroni t 3.26). Counted together: 76 + 20 (N5) + 14 (H15–H17, including replication) = **110** trials, 312 index rows. The Bonferroni one-sided 5 % t threshold for N = 110 is **3.32** (`NormalDist().inv_cdf(1 − 0.05/110)`). No experiment numbers were recomputed.
