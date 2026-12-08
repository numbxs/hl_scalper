# Experiment 2026-12-08 · H4_funding_basis_oi

**Family:** d: positioning (funding/basis/OI)  
**Hypothesis:** Crowded positioning mean-reverts (extreme funding / premium); new OI confirms trend moves. Binance archive used as proxy: Hyperliquid fundingHistory was rate-limited (HTTP 429) from this box.

OOS: 2025-05-03 → 2026-11-24, 19 folds (120 d train → 30 d test); fold regimes by BTC return ±5%: {'bull': 7, 'range': 7, 'bear': 5}. Base exec: 1440 bar time stop, slippage 0.5 bp (+1.0 bp on stops). Risk rules unchanged (0.5 % risk, 3:1, SL 0.25–1 %, ...); DD halt off for measurement, DD checked by the gate.

## Variants

- `funding_mr_z2`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `basis_mr_z2.5`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 60}
- `book_1h_4h_funding_filter`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `oi_trend_4h`:  exec overrides {'max_hold_bars': 14400, 'maker_ttl_bars': 240}

## Results (OOS)

| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| funding_mr_z2 | perpx_taker | 25 | 0.04 | 0.08 | -0.699 | **-1.087** | -4.78 | 0% | 0/3 | -13.8 | -1.291 | 0 | 0.79 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| funding_mr_z2 | perpx_maker | 25 | 0.04 | 0.08 | -0.699 | **-1.044** | -4.56 | 0% | 0/3 | -13.5 | -1.226 | 0 | 0.79 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| funding_mr_z2 | hl_taker | 25 | 0.04 | 0.08 | -0.699 | **-0.820** | -3.66 | 5% | 0/3 | -11.3 | -0.889 | 0 | 0.79 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| funding_mr_z2 | hl_maker | 25 | 0.04 | 0.08 | -0.699 | **-0.776** | -3.45 | 5% | 0/3 | -10.9 | -0.825 | 0 | 0.79 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| basis_mr_z2.5 | perpx_taker | 64 | 0.11 | 0.30 | -0.164 | **-0.542** | -3.12 | 21% | 1/3 | -15.9 | -0.739 | 0 | 0.81 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| basis_mr_z2.5 | perpx_maker | 63 | 0.11 | 0.32 | -0.090 | **-0.421** | -2.32 | 21% | 1/3 | -12.5 | -0.594 | 2 | 0.81 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| basis_mr_z2.5 | hl_taker | 64 | 0.11 | 0.31 | -0.164 | **-0.281** | -1.63 | 26% | 1/3 | -8.8 | -0.348 | 0 | 0.81 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| basis_mr_z2.5 | hl_maker | 63 | 0.11 | 0.33 | -0.090 | **-0.162** | -0.89 | 32% | 1/3 | -5.3 | -0.205 | 2 | 0.81 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_1h_4h_funding_filter | perpx_taker | 123 | 0.22 | 0.34 | 0.295 | **-0.145** | -0.88 | 47% | 2/3 | -14.9 | -0.373 | 0 | 0.72 | fail: trades, expectancy, t_stat, folds, cost_stress |
| book_1h_4h_funding_filter | perpx_maker | 123 | 0.22 | 0.32 | 0.213 | **-0.173** | -1.05 | 42% | 1/3 | -16.7 | -0.374 | 2 | 0.71 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_1h_4h_funding_filter | hl_taker | 123 | 0.22 | 0.35 | 0.295 | **0.159** | 0.96 | 63% | 2/3 | -7.4 | 0.081 | 0 | 0.72 | fail: trades, t_stat |
| book_1h_4h_funding_filter | hl_maker | 123 | 0.22 | 0.33 | 0.213 | **0.133** | 0.81 | 58% | 2/3 | -8.4 | 0.086 | 2 | 0.71 | fail: trades, t_stat |
| oi_trend_4h | perpx_taker | 9 | 0.02 | 0.33 | 0.043 | **-0.324** | -0.54 | 11% | 1/3 | -3.5 | -0.515 | 0 | 0.83 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| oi_trend_4h | perpx_maker | 9 | 0.02 | 0.33 | 0.045 | **-0.277** | -0.46 | 11% | 1/3 | -3.4 | -0.444 | 0 | 0.83 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| oi_trend_4h | hl_taker | 9 | 0.02 | 0.33 | 0.043 | **-0.071** | -0.12 | 11% | 1/3 | -2.5 | -0.136 | 0 | 0.83 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| oi_trend_4h | hl_maker | 9 | 0.02 | 0.33 | 0.045 | **-0.024** | -0.04 | 11% | 1/3 | -2.3 | -0.065 | 0 | 0.83 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |

## Folds for the best row (book_1h_4h_funding_filter / hl_taker)

| test start | regime | trades | net R total | month % |
|---|---|---|---|---|
| 2025-05-03 | bull | 4 | 3.42 | 1.69 |
| 2025-06-02 | range | 11 | 0.47 | 0.19 |
| 2025-07-02 | bull | 7 | -3.35 | -1.67 |
| 2025-08-01 | bear | 8 | 6.9 | 3.44 |
| 2025-08-31 | bull | 10 | -5.71 | -2.81 |
| 2025-09-30 | range | 6 | -2.88 | -1.44 |
| 2025-10-30 | bear | 4 | -0.44 | -0.25 |
| 2025-11-29 | range | 7 | 0.06 | 0.03 |
| 2025-12-29 | range | 7 | 3.98 | 1.96 |
| 2026-01-28 | bear | 1 | 2.9 | 1.43 |
| 2026-02-27 | range | 2 | 5.76 | 2.89 |
| 2026-03-29 | bull | 7 | 4.05 | 1.99 |
| 2026-04-28 | range | 8 | 9.96 | 5.04 |
| 2026-05-28 | bear | 5 | -1.76 | -0.89 |
| 2026-06-27 | bull | 8 | -6.47 | -3.18 |
| 2026-07-27 | bull | 7 | 2.97 | 1.47 |
| 2026-08-26 | bull | 5 | -5.84 | -2.87 |
| 2026-09-25 | range | 10 | 0.37 | 0.15 |
| 2026-10-25 | bear | 6 | 5.11 | 2.53 |

Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, > 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.
Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count.
