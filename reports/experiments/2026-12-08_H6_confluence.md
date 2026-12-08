# Experiment 2026-12-08 · H6_confluence

**Family:** f: confluence  
**Hypothesis:** Book 1h/4h signal plus ≥k of 3 independent confirmations (daily trend, funding not crowded, ADX ≥ 20).

OOS: 2025-05-03 → 2026-11-24, 19 folds (120 d train → 30 d test); fold regimes by BTC return ±5%: {'bull': 7, 'range': 7, 'bear': 5}. Base exec: 1440 bar time stop, slippage 0.5 bp (+1.0 bp on stops). Risk rules unchanged (0.5 % risk, 3:1, SL 0.25–1 %, ...); DD halt off for measurement, DD checked by the gate.

## Variants

- `confluence_2of3_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `confluence_3of3_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}

## Results (OOS)

| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| confluence_2of3_1h_4h | perpx_taker | 136 | 0.24 | 0.35 | 0.319 | **-0.121** | -0.76 | 42% | 2/3 | -13.3 | -0.350 | 0 | 0.71 | fail: trades, expectancy, t_stat, folds, cost_stress |
| confluence_2of3_1h_4h | perpx_maker | 137 | 0.24 | 0.32 | 0.235 | **-0.149** | -0.93 | 42% | 2/3 | -14.4 | -0.348 | 3 | 0.71 | fail: trades, expectancy, t_stat, folds, cost_stress |
| confluence_2of3_1h_4h | hl_taker | 136 | 0.24 | 0.35 | 0.319 | **0.182** | 1.15 | 58% | 2/3 | -8.4 | 0.105 | 0 | 0.71 | fail: trades, t_stat |
| confluence_2of3_1h_4h | hl_maker | 137 | 0.24 | 0.33 | 0.235 | **0.157** | 0.99 | 53% | 2/3 | -9.2 | 0.110 | 3 | 0.71 | fail: trades, t_stat |
| confluence_3of3_1h_4h | perpx_taker | 63 | 0.11 | 0.32 | 0.272 | **-0.175** | -0.74 | 47% | 2/3 | -9.3 | -0.407 | 0 | 0.70 | fail: trades, expectancy, t_stat, folds, cost_stress |
| confluence_3of3_1h_4h | perpx_maker | 63 | 0.11 | 0.30 | 0.211 | **-0.175** | -0.74 | 42% | 2/3 | -10.0 | -0.376 | 2 | 0.70 | fail: trades, expectancy, t_stat, folds, cost_stress |
| confluence_3of3_1h_4h | hl_taker | 63 | 0.11 | 0.33 | 0.272 | **0.134** | 0.57 | 47% | 2/3 | -6.3 | 0.055 | 0 | 0.70 | fail: trades, t_stat, folds |
| confluence_3of3_1h_4h | hl_maker | 63 | 0.11 | 0.32 | 0.211 | **0.133** | 0.56 | 47% | 2/3 | -6.0 | 0.086 | 2 | 0.70 | fail: trades, t_stat, folds |

## Folds for the best row (confluence_2of3_1h_4h / hl_taker)

| test start | regime | trades | net R total | month % |
|---|---|---|---|---|
| 2025-05-03 | bull | 9 | -2.26 | -1.13 |
| 2025-06-02 | range | 11 | 0.47 | 0.19 |
| 2025-07-02 | bull | 9 | 5.2 | 2.57 |
| 2025-08-01 | bear | 8 | 6.9 | 3.44 |
| 2025-08-31 | bull | 9 | -4.6 | -2.28 |
| 2025-09-30 | range | 8 | -1.1 | -0.58 |
| 2025-10-30 | bear | 5 | -1.56 | -0.81 |
| 2025-11-29 | range | 6 | 1.17 | 0.56 |
| 2025-12-29 | range | 8 | 6.76 | 3.38 |
| 2026-01-28 | bear | 1 | 2.9 | 1.43 |
| 2026-02-27 | range | 2 | 5.76 | 2.89 |
| 2026-03-29 | bull | 7 | 4.05 | 1.99 |
| 2026-04-28 | range | 9 | 8.93 | 4.48 |
| 2026-05-28 | bear | 5 | -1.76 | -0.89 |
| 2026-06-27 | bull | 7 | -8.11 | -3.97 |
| 2026-07-27 | bull | 8 | 1.86 | 0.91 |
| 2026-08-26 | bull | 7 | -4.15 | -2.06 |
| 2026-09-25 | range | 11 | -0.76 | -0.41 |
| 2026-10-25 | bear | 6 | 5.11 | 2.53 |

Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, > 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.
Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count.
