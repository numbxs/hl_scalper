# Experiment 2026-12-08 · H3_atr_stops_adx_regime

**Family:** c: volatility stops / regime  
**Hypothesis:** 2×ATR(14) stops adapt to volatility; ADX(14) ≥ 20 on the trend timeframe keeps only trending regimes (Wilder/Murphy).

OOS: 2025-05-03 → 2026-11-24, 19 folds (120 d train → 30 d test); fold regimes by BTC return ±5%: {'bull': 7, 'range': 7, 'bear': 5}. Base exec: 1440 bar time stop, slippage 0.5 bp (+1.0 bp on stops). Risk rules unchanged (0.5 % risk, 3:1, SL 0.25–1 %, ...); DD halt off for measurement, DD checked by the gate.

## Variants

- `atr2_15m_1h`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `adx20_15m_1h`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `atr2_adx20_15m_1h`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `atr2_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `adx20_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `atr2_adx20_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}

## Results (OOS)

| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| atr2_15m_1h | perpx_taker | 975 | 1.71 | 0.27 | 0.041 | **-0.615** | -11.07 | 5% | 0/3 | -92.4 | -0.952 | 0 | 0.50 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_15m_1h | perpx_maker | 972 | 1.71 | 0.27 | 0.027 | **-0.548** | -9.69 | 5% | 0/3 | -91.9 | -0.840 | 3 | 0.50 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_15m_1h | hl_taker | 978 | 1.72 | 0.28 | 0.039 | **-0.165** | -2.99 | 16% | 0/3 | -59.7 | -0.284 | 0 | 0.50 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_15m_1h | hl_maker | 974 | 1.71 | 0.28 | 0.026 | **-0.093** | -1.66 | 37% | 1/3 | -42.7 | -0.165 | 3 | 0.50 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| adx20_15m_1h | perpx_taker | 684 | 1.20 | 0.28 | 0.025 | **-0.541** | -8.40 | 0% | 0/3 | -86.2 | -0.841 | 0 | 0.59 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| adx20_15m_1h | perpx_maker | 675 | 1.18 | 0.28 | 0.013 | **-0.481** | -7.32 | 11% | 0/3 | -81.4 | -0.737 | 3 | 0.59 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| adx20_15m_1h | hl_taker | 684 | 1.20 | 0.29 | 0.026 | **-0.150** | -2.34 | 32% | 0/3 | -48.1 | -0.256 | 0 | 0.59 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| adx20_15m_1h | hl_maker | 675 | 1.18 | 0.29 | 0.014 | **-0.090** | -1.37 | 47% | 1/3 | -33.9 | -0.152 | 3 | 0.59 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_adx20_15m_1h | perpx_taker | 734 | 1.29 | 0.28 | 0.077 | **-0.551** | -8.56 | 5% | 0/3 | -87.3 | -0.882 | 0 | 0.52 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_adx20_15m_1h | perpx_maker | 732 | 1.28 | 0.28 | 0.079 | **-0.470** | -7.13 | 5% | 0/3 | -83.0 | -0.759 | 2 | 0.52 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_adx20_15m_1h | hl_taker | 734 | 1.29 | 0.29 | 0.077 | **-0.118** | -1.83 | 26% | 1/3 | -42.5 | -0.230 | 0 | 0.52 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| atr2_adx20_15m_1h | hl_maker | 732 | 1.28 | 0.29 | 0.079 | **-0.034** | -0.52 | 58% | 2/3 | -23.4 | -0.102 | 2 | 0.52 | fail: expectancy, t_stat, max_dd, cost_stress |
| atr2_1h_4h | perpx_taker | 109 | 0.19 | 0.39 | 0.481 | **0.066** | 0.37 | 63% | 2/3 | -11.9 | -0.150 | 0 | 0.74 | fail: trades, expectancy, t_stat, cost_stress |
| atr2_1h_4h | perpx_maker | 110 | 0.19 | 0.37 | 0.411 | **0.046** | 0.25 | 68% | 2/3 | -12.0 | -0.144 | 4 | 0.73 | fail: trades, expectancy, t_stat, cost_stress |
| atr2_1h_4h | hl_taker | 109 | 0.19 | 0.40 | 0.481 | **0.352** | 1.96 | 68% | 3/3 | -7.6 | 0.280 | 0 | 0.74 | fail: trades, t_stat |
| atr2_1h_4h | hl_maker | 110 | 0.19 | 0.38 | 0.411 | **0.339** | 1.88 | 68% | 3/3 | -7.3 | 0.295 | 4 | 0.73 | fail: trades, t_stat |
| adx20_1h_4h | perpx_taker | 114 | 0.20 | 0.32 | 0.252 | **-0.176** | -1.03 | 53% | 1/3 | -14.2 | -0.399 | 0 | 0.73 | fail: trades, expectancy, t_stat, regimes, cost_stress |
| adx20_1h_4h | perpx_maker | 114 | 0.20 | 0.31 | 0.184 | **-0.184** | -1.08 | 47% | 1/3 | -14.8 | -0.376 | 3 | 0.73 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| adx20_1h_4h | hl_taker | 114 | 0.20 | 0.33 | 0.252 | **0.119** | 0.69 | 53% | 2/3 | -9.4 | 0.044 | 0 | 0.73 | fail: trades, t_stat |
| adx20_1h_4h | hl_maker | 114 | 0.20 | 0.32 | 0.184 | **0.109** | 0.64 | 53% | 2/3 | -8.7 | 0.064 | 3 | 0.73 | fail: trades, t_stat |
| atr2_adx20_1h_4h | perpx_taker | 79 | 0.14 | 0.41 | 0.515 | **0.106** | 0.50 | 42% | 2/3 | -8.4 | -0.158 | 0 | 0.76 | fail: trades, t_stat, folds, cost_stress |
| atr2_adx20_1h_4h | perpx_maker | 78 | 0.14 | 0.38 | 0.434 | **0.082** | 0.38 | 47% | 1/3 | -7.7 | -0.101 | 4 | 0.76 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| atr2_adx20_1h_4h | hl_taker | 79 | 0.14 | 0.42 | 0.515 | **0.388** | 1.82 | 63% | 3/3 | -4.5 | 0.265 | 0 | 0.76 | fail: trades, t_stat |
| atr2_adx20_1h_4h | hl_maker | 78 | 0.14 | 0.40 | 0.434 | **0.364** | 1.69 | 68% | 3/3 | -4.4 | 0.323 | 4 | 0.76 | fail: trades, t_stat |

## Folds for the best row (atr2_adx20_1h_4h / hl_taker)

| test start | regime | trades | net R total | month % |
|---|---|---|---|---|
| 2025-05-03 | bull | 1 | -1.13 | -0.56 |
| 2025-06-02 | range | 8 | 0.27 | 0.12 |
| 2025-07-02 | bull | 2 | 5.71 | 2.85 |
| 2025-08-01 | bear | 7 | 12.07 | 6.11 |
| 2025-08-31 | bull | 6 | 1.71 | 0.84 |
| 2025-09-30 | range | 4 | 3.57 | 1.74 |
| 2025-10-30 | bear | 1 | -1.12 | -0.56 |
| 2025-11-29 | range | 2 | -2.25 | -1.12 |
| 2025-12-29 | range | 4 | 3.42 | 1.68 |
| 2026-01-28 | bear | 0 | 0.0 | 0.0 |
| 2026-02-27 | range | 1 | 2.89 | 1.43 |
| 2026-03-29 | bull | 3 | 0.65 | 0.32 |
| 2026-04-28 | range | 7 | 8.03 | 4.04 |
| 2026-05-28 | bear | 2 | 1.73 | 0.86 |
| 2026-06-27 | bull | 5 | -5.68 | -2.79 |
| 2026-07-27 | bull | 8 | -0.24 | -0.14 |
| 2026-08-26 | bull | 3 | 0.58 | 0.27 |
| 2026-09-25 | range | 11 | -2.95 | -1.48 |
| 2026-10-25 | bear | 4 | 3.4 | 1.68 |

Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, > 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.
Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count.
