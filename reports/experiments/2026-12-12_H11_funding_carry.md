# Experiment 2026-12-12 · H11_funding_carry

**Family:** h: funding carry  
**Hypothesis:** delta-neutral funding carry (short perp + long spot, 1:1) earns more funding than its round-trip costs (pre-registered 2026-12-12, `docs/research-backlog.md`).

Funding: Binance USD-M BTCUSDT 8h (proxy for HL). Development OOS: 2022-05-03 → 2026-11-08, 55 folds ({'range': 20, 'bull': 19, 'bear': 16}). **R adaptation:** 1R = 1 % of leg notional; trade = carry episode; fold net = funding − event costs; account = 50 % spot / 50 % perp margin (account return = 0.5 × leg return); hedge assumed perfect; spot-leg fee = same schedule as the perp leg; maker models assume all legs fill (optimistic). Gate items 1–7 applied as mapped in the pre-registration (items 2 and 4 strictly on episodes).

### Development results (OOS)

| variant | fee model | episodes | gross R | net R | t (episode) | t (fold) | +folds | regimes+ | max DD % | stress R | in mkt % | acct ann % | daily Sharpe (t) | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h11_always | perpx_taker | 1 | 30.33 | **29.734** | – | 7.75 | 91% | 3/3 | -0.2 | 29.43 | 100 | 3.3 | 13.57 (28.86) | fail: trades, t_stat |
| h11_always | perpx_maker | 1 | 30.33 | **29.854** | – | 7.80 | 91% | 3/3 | -0.2 | 29.61 | 100 | 3.3 | 14.07 (29.91) | fail: trades, t_stat |
| h11_always | hl_taker | 1 | 30.33 | **30.134** | – | 7.91 | 91% | 3/3 | -0.2 | 30.03 | 100 | 3.3 | 14.94 (31.77) | fail: trades, t_stat |
| h11_always | hl_maker | 1 | 30.33 | **30.254** | – | 7.95 | 91% | 3/3 | -0.2 | 30.21 | 100 | 3.3 | 15.15 (32.21) | fail: trades, t_stat |
| h11_thr_3d_15_5 | perpx_taker | 4 | 3.08 | **2.480** | 1.31 | 2.42 | 20% | 3/3 | -0.5 | 2.18 | 16 | 1.1 | 3.80 (8.07) | fail: trades, t_stat, folds |
| h11_thr_3d_15_5 | perpx_maker | 4 | 3.08 | **2.600** | 1.38 | 2.53 | 20% | 3/3 | -0.4 | 2.36 | 16 | 1.2 | 4.37 (9.28) | fail: trades, t_stat, folds |
| h11_thr_3d_15_5 | hl_taker | 4 | 3.08 | **2.880** | 1.52 | 2.79 | 20% | 3/3 | -0.1 | 2.78 | 16 | 1.3 | 5.77 (12.26) | fail: trades, t_stat, folds |
| h11_thr_3d_15_5 | hl_maker | 4 | 3.08 | **3.000** | 1.59 | 2.88 | 22% | 3/3 | -0.0 | 2.96 | 16 | 1.3 | 6.24 (13.26) | fail: trades, t_stat, folds |
| h11_thr_3d_8_0 | perpx_taker | 15 | 1.88 | **1.283** | 1.70 | 4.05 | 58% | 3/3 | -0.8 | 0.98 | 71 | 2.1 | 4.62 (9.81) | fail: trades, t_stat |
| h11_thr_3d_8_0 | perpx_maker | 15 | 1.88 | **1.403** | 1.86 | 4.64 | 62% | 3/3 | -0.6 | 1.16 | 71 | 2.3 | 5.90 (12.54) | fail: trades, t_stat |
| h11_thr_3d_8_0 | hl_taker | 15 | 1.88 | **1.683** | 2.24 | 6.12 | 80% | 3/3 | -0.2 | 1.58 | 71 | 2.8 | 10.65 (22.65) | fail: trades |
| h11_thr_3d_8_0 | hl_maker | 15 | 1.88 | **1.803** | 2.40 | 6.79 | 85% | 3/3 | -0.1 | 1.76 | 71 | 3.0 | 13.25 (28.17) | fail: trades |
| h11_thr_7d_12_3 | perpx_taker | 3 | 5.15 | **4.553** | 1.64 | 3.20 | 27% | 3/3 | -0.3 | 4.25 | 26 | 1.5 | 5.43 (11.54) | fail: trades, t_stat, folds |
| h11_thr_7d_12_3 | perpx_maker | 3 | 5.15 | **4.673** | 1.68 | 3.29 | 29% | 3/3 | -0.2 | 4.43 | 26 | 1.6 | 6.01 (12.78) | fail: trades, t_stat, folds |
| h11_thr_7d_12_3 | hl_taker | 3 | 5.15 | **4.953** | 1.78 | 3.50 | 31% | 3/3 | -0.1 | 4.85 | 26 | 1.6 | 7.34 (15.61) | fail: trades, t_stat, folds |
| h11_thr_7d_12_3 | hl_maker | 3 | 5.15 | **5.073** | 1.82 | 3.58 | 31% | 3/3 | -0.0 | 5.03 | 26 | 1.7 | 7.76 (16.50) | fail: trades, t_stat, folds |

Replication qualifiers (net exp > 0 and t ≥ 1): ['h11_always', 'h11_thr_3d_15_5', 'h11_thr_3d_8_0', 'h11_thr_7d_12_3'].

### Item 8 replication, untouched 2020-01 → 2021-12 (run once)

| variant | fee model | episodes | gross R | net R | t (episode) | t (fold) | +folds | regimes+ | max DD % | stress R | in mkt % | acct ann % | daily Sharpe (t) | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h11_always | perpx_taker | 1 | 41.66 | **41.056** | – | 4.60 | 95% | 3/3 | -0.2 | 40.76 | 100 | 12.5 | 14.21 (18.22) | fail: trades, t_stat |
| h11_always | perpx_maker | 1 | 41.66 | **41.176** | – | 4.63 | 95% | 3/3 | -0.2 | 40.94 | 100 | 12.5 | 14.36 (18.41) | fail: trades, t_stat |
| h11_always | hl_taker | 1 | 41.66 | **41.456** | – | 4.68 | 95% | 3/3 | -0.2 | 41.36 | 100 | 12.6 | 14.63 (18.76) | fail: trades, t_stat |
| h11_always | hl_maker | 1 | 41.66 | **41.576** | – | 4.70 | 95% | 3/3 | -0.2 | 41.54 | 100 | 12.6 | 14.72 (18.87) | fail: trades, t_stat |
| h11_thr_3d_15_5 | perpx_taker | 6 | 6.37 | **5.769** | 1.38 | 3.55 | 75% | 3/3 | -0.4 | 5.47 | 64 | 10.5 | 10.55 (13.52) | fail: trades, t_stat |
| h11_thr_3d_15_5 | perpx_maker | 6 | 6.37 | **5.889** | 1.41 | 3.66 | 75% | 3/3 | -0.3 | 5.65 | 64 | 10.7 | 11.16 (14.31) | fail: trades, t_stat |
| h11_thr_3d_15_5 | hl_taker | 6 | 6.37 | **6.169** | 1.48 | 3.92 | 85% | 3/3 | -0.1 | 6.07 | 64 | 11.3 | 12.48 (16.00) | fail: trades, t_stat |
| h11_thr_3d_15_5 | hl_maker | 6 | 6.37 | **6.289** | 1.51 | 4.03 | 85% | 3/3 | -0.1 | 6.25 | 64 | 11.5 | 12.94 (16.59) | fail: trades, t_stat |
| h11_thr_3d_8_0 | perpx_taker | 10 | 4.15 | **3.549** | 1.34 | 3.60 | 85% | 3/3 | -1.0 | 3.25 | 86 | 10.8 | 10.24 (13.13) | fail: trades, t_stat |
| h11_thr_3d_8_0 | perpx_maker | 10 | 4.15 | **3.669** | 1.38 | 3.81 | 85% | 3/3 | -0.8 | 3.43 | 86 | 11.2 | 11.21 (14.37) | fail: trades, t_stat |
| h11_thr_3d_8_0 | hl_taker | 10 | 4.15 | **3.949** | 1.49 | 4.32 | 90% | 3/3 | -0.3 | 3.85 | 86 | 12.0 | 13.45 (17.24) | fail: trades, t_stat |
| h11_thr_3d_8_0 | hl_maker | 10 | 4.15 | **4.069** | 1.54 | 4.55 | 95% | 3/3 | -0.1 | 4.03 | 86 | 12.4 | 14.29 (18.33) | fail: trades, t_stat |
| h11_thr_7d_12_3 | perpx_taker | 5 | 7.70 | **7.102** | 1.45 | 3.68 | 75% | 3/3 | -0.5 | 6.80 | 69 | 10.8 | 11.03 (14.14) | fail: trades, t_stat |
| h11_thr_7d_12_3 | perpx_maker | 5 | 7.70 | **7.222** | 1.47 | 3.77 | 75% | 3/3 | -0.4 | 6.98 | 69 | 11.0 | 11.58 (14.84) | fail: trades, t_stat |
| h11_thr_7d_12_3 | hl_taker | 5 | 7.70 | **7.502** | 1.53 | 4.00 | 85% | 3/3 | -0.1 | 7.40 | 69 | 11.4 | 12.72 (16.30) | fail: trades, t_stat |
| h11_thr_7d_12_3 | hl_maker | 5 | 7.70 | **7.622** | 1.55 | 4.09 | 85% | 3/3 | -0.1 | 7.58 | 69 | 11.6 | 13.11 (16.81) | fail: trades, t_stat |

Replicates (same sign, t ≥ 1): h11_always/perpx_taker=True, h11_always/perpx_maker=True, h11_always/hl_taker=True, h11_always/hl_maker=True, h11_thr_3d_15_5/perpx_taker=True, h11_thr_3d_15_5/perpx_maker=True, h11_thr_3d_15_5/hl_taker=True, h11_thr_3d_15_5/hl_maker=True, h11_thr_3d_8_0/perpx_taker=True, h11_thr_3d_8_0/perpx_maker=True, h11_thr_3d_8_0/hl_taker=True, h11_thr_3d_8_0/hl_maker=True, h11_thr_7d_12_3/perpx_taker=True, h11_thr_7d_12_3/perpx_maker=True, h11_thr_7d_12_3/hl_taker=True, h11_thr_7d_12_3/hl_maker=True

### Robustness (non-gate): Hyperliquid's own funding, 2023-09-01 → 2026-12-12

| variant | fee model | episodes | gross R | net R | in mkt % | acct ann % |
|---|---|---|---|---|---|---|
| h11_always | perpx_taker | 1 | 47.19 | 46.594 | 100 | 7.1 |
| h11_always | hl_taker | 1 | 47.19 | 46.994 | 100 | 7.2 |
| h11_always | hl_maker | 1 | 47.19 | 47.114 | 100 | 7.2 |
| h11_thr_3d_15_5 | perpx_taker | 10 | 3.68 | 3.081 | 49 | 4.7 |
| h11_thr_3d_15_5 | hl_taker | 10 | 3.68 | 3.481 | 49 | 5.3 |
| h11_thr_3d_15_5 | hl_maker | 10 | 3.68 | 3.601 | 49 | 5.5 |
| h11_thr_3d_8_0 | perpx_taker | 16 | 2.91 | 2.308 | 87 | 5.6 |
| h11_thr_3d_8_0 | hl_taker | 16 | 2.91 | 2.708 | 87 | 6.6 |
| h11_thr_3d_8_0 | hl_maker | 16 | 2.91 | 2.828 | 87 | 6.9 |
| h11_thr_7d_12_3 | perpx_taker | 5 | 8.30 | 7.696 | 66 | 5.9 |
| h11_thr_7d_12_3 | hl_taker | 5 | 8.30 | 8.096 | 66 | 6.2 |
| h11_thr_7d_12_3 | hl_maker | 5 | 8.30 | 8.216 | 66 | 6.3 |

### Basis sensitivity (non-gate): Binance premium index, 2025-01-01 → 2026-11-30, hl_taker costs

| variant | funding − costs (% of leg notional) | basis P&L (%) | total (%) | account ann % incl. basis |
|---|---|---|---|---|
| h11_always | 8.01 | 0.04 | 8.05 | 2.1 |
| h11_thr_3d_15_5 | 0.00 | 0.00 | 0.00 | 0.0 |
| h11_thr_3d_8_0 | 5.63 | 0.08 | 5.71 | 1.5 |
| h11_thr_7d_12_3 | 0.00 | 0.00 | 0.00 | 0.0 |

## Folds for best row (h11_always / hl_maker)

| test start | regime | net R |
|---|---|---|
| 2022-05-03 | bear | 0.4 |
| 2022-06-02 | bear | 0.2 |
| 2022-07-02 | bull | 0.6 |
| 2022-08-01 | bear | 0.2 |
| 2022-08-31 | range | 0.3 |
| 2022-09-30 | bull | 0.6 |
| 2022-10-30 | bear | -0.2 |
| 2022-11-29 | range | 0.4 |
| 2022-12-29 | bull | 0.8 |
| 2023-01-28 | range | 0.8 |
| 2023-02-27 | bull | 0.5 |
| 2023-03-29 | bull | 0.5 |
| 2023-04-28 | bear | 0.5 |
| 2023-05-28 | bull | 0.6 |
| 2023-06-27 | range | 0.6 |
| 2023-07-27 | bear | 0.6 |
| 2023-08-26 | range | 0.1 |
| 2023-09-25 | bull | 0.2 |
| 2023-10-25 | bull | 1.0 |
| 2023-11-24 | bull | 1.1 |
| 2023-12-24 | bear | 1.6 |
| 2024-01-23 | bull | 0.9 |
| 2024-02-22 | bull | 3.1 |
| 2024-03-23 | range | 1.4 |
| 2024-04-22 | bull | 0.4 |
| 2024-05-22 | bear | 0.9 |
| 2024-06-21 | range | 0.6 |
| 2024-07-21 | bear | 0.3 |
| 2024-08-20 | range | -0.0 |
| 2024-09-19 | bull | 0.5 |
| 2024-10-19 | bull | 1.1 |
| 2024-11-18 | bull | 1.4 |
| 2024-12-18 | bear | 0.7 |
| 2025-01-17 | range | 0.6 |
| 2025-02-16 | bear | 0.3 |
| 2025-03-18 | range | 0.3 |
| 2025-04-17 | bull | 0.2 |
| 2025-05-17 | range | 0.4 |
| 2025-06-16 | bull | 0.4 |
| 2025-07-16 | range | 0.8 |
| 2025-08-15 | range | 0.5 |
| 2025-09-14 | range | 0.4 |
| 2025-10-14 | bear | 0.3 |
| 2025-11-13 | bear | 0.3 |
| 2025-12-13 | range | 0.5 |
| 2026-01-12 | bear | 0.2 |
| 2026-02-11 | range | -0.0 |
| 2026-03-13 | range | -0.0 |
| 2026-04-12 | bull | -0.2 |
| 2026-05-12 | bear | 0.4 |
| 2026-06-11 | range | 0.3 |
| 2026-07-11 | range | 0.5 |
| 2026-08-10 | bull | 0.6 |
| 2026-09-09 | range | 0.4 |
| 2026-10-09 | bear | 0.5 |

## Reading the result

- **Strict gate: no row passes.** `h11_always` fails item 2 (1 episode) and item 4 (t undefined with n = 1); the three threshold variants with
  PerpX fees also fail t (episode t 1.3–1.9) and, for the 3d_15_5 / 7d_12_3 variants, folds (they are flat in most 2024-26 folds: funding
  rarely exceeds 12–15 % apr). The closest rows are `h11_thr_3d_8_0` on HL fees (taker +1.68 R / t 2.24, maker +1.80 R / t 2.40, 15 episodes,
  3/3 regimes, 80–85 % positive folds, DD −0.2 %, stress +1.6 R): they pass items 3–7 and fail **only item 2** (15 episodes < 150), a structural
  property of a slow carry rather than evidence against it. Flag only — nothing is promoted.
- **Economics are small.** Gross funding in 2022-26 ≈ 6–7 % apr on leg notional (≈ 3.3 % on the 50/50 account), ~12.5 % in 2020-21. That is
  below a risk-free rate, and the near-zero DD / huge daily Sharpe only reflect that funding is almost deterministic: **the real risks
  (basis blow-ups, perp margin/liquidation on a large rally with 1× margin, exchange/transfer risk, spot custody, funding flipping negative while
  held) are not in the model.** Fees are irrelevant for carry (0.1–0.6 R vs 30 R of funding over the span); the edge is entirely the funding level.
- **Replication (item 8):** all 16 rows keep the sign with t ≥ 1 on 2020-21 (episode t 1.3–1.6; always-on fold t 4.6), but 2020-21 had
  roughly twice the funding (12.5 % account ann.), so this is the same effect in a richer regime, not independent evidence on today's level.
- **Robustness (non-gate):** HL's own funding 2023-09 → 2026-12 gives a similar picture (5–7 % account ann.). Basis sensitivity (2025-26): basis P&L
  ≈ +0.04…+0.08 % of notional over 23 months, i.e. negligible on average (path risk not measured). In 2025-26 the 3d_15_5 and 7d_12_3 variants never entered.

Multiple testing (after H11): 53 (experiment, variant) tests, 184 index rows, Bonferroni one-sided 5 % t ≈ 3.11.
