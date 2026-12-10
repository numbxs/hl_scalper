# Experiment 2026-12-08 · H2_maker_pullback

**Family:** b: maker entries  
**Hypothesis:** A resting limit at the entry-TF EMA20 in the HTF trend direction buys the pullback as maker (lower fee, better price); fills only on trade-through, missed fills are counted.

OOS: 2025-05-03 → 2026-11-24, 19 folds (120 d train → 30 d test); fold regimes by BTC return ±5%: {'bull': 7, 'range': 7, 'bear': 5}. Base exec: 1440 bar time stop, slippage 0.5 bp (+1.0 bp on stops). Risk rules unchanged (0.5 % risk, 3:1, SL 0.25–1 %, ...); DD halt off for measurement, DD checked by the gate.

## Variants

- `maker_pb_15m_1h`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `maker_pb_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}

## Results (OOS)

| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| maker_pb_15m_1h | perpx_maker | 1377 | 2.42 | 0.26 | -0.012 | **-0.867** | -17.81 | 0% | 0/3 | -95.0 | -1.318 | 90 | 0.34 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| maker_pb_15m_1h | hl_maker | 1429 | 2.51 | 0.26 | -0.019 | **-0.196** | -4.14 | 5% | 0/3 | -80.5 | -0.304 | 90 | 0.34 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| maker_pb_1h_4h | perpx_maker | 569 | 1.00 | 0.28 | 0.070 | **-0.652** | -8.31 | 5% | 0/3 | -85.1 | -1.029 | 86 | 0.44 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| maker_pb_1h_4h | hl_maker | 569 | 1.00 | 0.28 | 0.070 | **-0.079** | -1.02 | 37% | 1/3 | -28.4 | -0.169 | 86 | 0.44 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |

## Folds for the best row (maker_pb_1h_4h / hl_maker)

| test start | regime | trades | net R total | month % |
|---|---|---|---|---|
| 2025-05-03 | bull | 26 | -6.05 | -3.1 |
| 2025-06-02 | range | 25 | -7.43 | -3.74 |
| 2025-07-02 | bull | 31 | -5.13 | -2.62 |
| 2025-08-01 | bear | 31 | 3.75 | 1.73 |
| 2025-08-31 | bull | 27 | -4.28 | -2.21 |
| 2025-09-30 | range | 29 | 2.25 | 1.01 |
| 2025-10-30 | bear | 39 | 23.1 | 12.07 |
| 2025-11-29 | range | 31 | -9.03 | -4.56 |
| 2025-12-29 | range | 30 | -7.71 | -3.89 |
| 2026-01-28 | bear | 33 | 17.51 | 8.94 |
| 2026-02-27 | range | 29 | -14.45 | -7.08 |
| 2026-03-29 | bull | 39 | -18.06 | -8.73 |
| 2026-04-28 | range | 30 | -16.37 | -7.93 |
| 2026-05-28 | bear | 33 | 5.88 | 2.81 |
| 2026-06-27 | bull | 25 | -1.68 | -0.95 |
| 2026-07-27 | bull | 24 | -11.99 | -5.89 |
| 2026-08-26 | bull | 33 | 14.89 | 7.52 |
| 2026-09-25 | range | 26 | -11.1 | -5.47 |
| 2026-10-25 | bear | 28 | 0.98 | 0.37 |

Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, > 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.
Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count.
