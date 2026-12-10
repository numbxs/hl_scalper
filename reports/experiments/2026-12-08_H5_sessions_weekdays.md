# Experiment 2026-12-08 · H5_sessions_weekdays

**Family:** e: time-of-day / weekday  
**Hypothesis:** Trend signals are more reliable when EU/US liquidity is present (07–17 UTC) and on weekdays.

OOS: 2025-05-03 → 2026-11-24, 19 folds (120 d train → 30 d test); fold regimes by BTC return ±5%: {'bull': 7, 'range': 7, 'bear': 5}. Base exec: 1440 bar time stop, slippage 0.5 bp (+1.0 bp on stops). Risk rules unchanged (0.5 % risk, 3:1, SL 0.25–1 %, ...); DD halt off for measurement, DD checked by the gate.

## Variants

- `book_15m_1h_weekdays`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `book_15m_1h_eu_us`:  exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `book_1h_4h_weekdays`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `book_1h_4h_eu_us`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}

## Results (OOS)

| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| book_15m_1h_weekdays | perpx_taker | 680 | 1.19 | 0.26 | -0.031 | **-0.560** | -8.81 | 0% | 0/3 | -86.1 | -0.840 | 0 | 0.61 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_weekdays | perpx_maker | 666 | 1.17 | 0.26 | -0.064 | **-0.524** | -8.12 | 5% | 0/3 | -83.0 | -0.761 | 4 | 0.61 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_weekdays | hl_taker | 681 | 1.20 | 0.27 | -0.030 | **-0.194** | -3.07 | 16% | 1/3 | -52.0 | -0.295 | 0 | 0.61 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_weekdays | hl_maker | 667 | 1.17 | 0.27 | -0.063 | **-0.160** | -2.49 | 32% | 0/3 | -43.9 | -0.219 | 3 | 0.61 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_eu_us | perpx_taker | 603 | 1.06 | 0.29 | 0.089 | **-0.530** | -7.53 | 0% | 0/3 | -81.7 | -0.852 | 0 | 0.55 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_eu_us | perpx_maker | 599 | 1.05 | 0.29 | 0.083 | **-0.449** | -6.25 | 5% | 0/3 | -76.5 | -0.726 | 3 | 0.56 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_eu_us | hl_taker | 603 | 1.06 | 0.30 | 0.090 | **-0.102** | -1.46 | 42% | 0/3 | -36.1 | -0.211 | 0 | 0.55 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_eu_us | hl_maker | 599 | 1.05 | 0.30 | 0.084 | **-0.026** | -0.37 | 53% | 1/3 | -30.0 | -0.092 | 3 | 0.56 | fail: expectancy, t_stat, regimes, max_dd, cost_stress |
| book_1h_4h_weekdays | perpx_taker | 93 | 0.16 | 0.38 | 0.426 | **0.046** | 0.24 | 42% | 2/3 | -5.9 | -0.151 | 0 | 0.79 | fail: trades, expectancy, t_stat, folds, cost_stress |
| book_1h_4h_weekdays | perpx_maker | 91 | 0.16 | 0.36 | 0.391 | **0.065** | 0.33 | 58% | 2/3 | -6.5 | -0.104 | 3 | 0.80 | fail: trades, expectancy, t_stat, cost_stress |
| book_1h_4h_weekdays | hl_taker | 93 | 0.16 | 0.39 | 0.426 | **0.308** | 1.61 | 63% | 3/3 | -3.4 | 0.242 | 0 | 0.79 | fail: trades, t_stat |
| book_1h_4h_weekdays | hl_maker | 91 | 0.16 | 0.37 | 0.391 | **0.325** | 1.66 | 68% | 3/3 | -3.4 | 0.286 | 3 | 0.80 | fail: trades, t_stat |
| book_1h_4h_eu_us | perpx_taker | 122 | 0.21 | 0.34 | 0.321 | **-0.111** | -0.67 | 37% | 1/3 | -10.4 | -0.335 | 0 | 0.72 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_1h_4h_eu_us | perpx_maker | 121 | 0.21 | 0.32 | 0.249 | **-0.124** | -0.74 | 37% | 1/3 | -12.4 | -0.317 | 3 | 0.72 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_1h_4h_eu_us | hl_taker | 122 | 0.21 | 0.35 | 0.321 | **0.187** | 1.12 | 53% | 2/3 | -6.6 | 0.112 | 0 | 0.72 | fail: trades, t_stat |
| book_1h_4h_eu_us | hl_maker | 121 | 0.21 | 0.33 | 0.249 | **0.174** | 1.03 | 53% | 2/3 | -6.5 | 0.129 | 3 | 0.72 | fail: trades, t_stat |

## Folds for the best row (book_1h_4h_weekdays / hl_maker)

| test start | regime | trades | net R total | month % |
|---|---|---|---|---|
| 2025-05-03 | bull | 6 | -2.53 | -1.24 |
| 2025-06-02 | range | 8 | 0.6 | 0.26 |
| 2025-07-02 | bull | 6 | 2.6 | 1.29 |
| 2025-08-01 | bear | 8 | 7.47 | 3.74 |
| 2025-08-31 | bull | 7 | 2.25 | 1.09 |
| 2025-09-30 | range | 4 | 3.74 | 1.84 |
| 2025-10-30 | bear | 4 | -0.28 | -0.17 |
| 2025-11-29 | range | 2 | -2.31 | -1.14 |
| 2025-12-29 | range | 4 | 3.76 | 1.85 |
| 2026-01-28 | bear | 1 | 2.97 | 1.47 |
| 2026-02-27 | range | 1 | 2.95 | 1.47 |
| 2026-03-29 | bull | 3 | 0.79 | 0.38 |
| 2026-04-28 | range | 4 | 2.99 | 1.49 |
| 2026-05-28 | bear | 4 | -0.35 | -0.19 |
| 2026-06-27 | bull | 5 | -2.75 | -1.37 |
| 2026-07-27 | bull | 6 | 2.12 | 1.05 |
| 2026-08-26 | bull | 5 | -1.39 | -0.69 |
| 2026-09-25 | range | 8 | 0.25 | 0.09 |
| 2026-10-25 | bear | 5 | 6.7 | 3.36 |

Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, > 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.
Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count.
