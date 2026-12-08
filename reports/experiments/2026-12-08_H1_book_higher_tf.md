# Experiment 2026-12-08 · H1_book_higher_tf

**Family:** a: higher timeframes  
**Hypothesis:** Same book rules on 1h/4h and 4h/1d: wider structural stops shrink fee cost in R (fee_R ≈ 2·fee/SL).

OOS: 2025-05-03 → 2026-11-24, 19 folds (120 d train → 30 d test); fold regimes by BTC return ±5%: {'bull': 7, 'range': 7, 'bear': 5}. Base exec: 1440 bar time stop, slippage 0.5 bp (+1.0 bp on stops). Risk rules unchanged (0.5 % risk, 3:1, SL 0.25–1 %, ...); DD halt off for measurement, DD checked by the gate.

## Variants

- `book_15m_1h_ref`: phase-4 reference exec overrides {'max_hold_bars': 1440, 'maker_ttl_bars': 15}
- `book_1h_4h`:  exec overrides {'max_hold_bars': 4320, 'maker_ttl_bars': 60}
- `book_4h_1d`:  exec overrides {'max_hold_bars': 14400, 'maker_ttl_bars': 240}

## Results (OOS)

| variant | fee model | trades | /day | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| book_15m_1h_ref | perpx_taker | 903 | 1.58 | 0.27 | 0.019 | **-0.560** | -10.00 | 0% | 0/3 | -92.0 | -0.867 | 0 | 0.58 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_ref | perpx_maker | 891 | 1.56 | 0.27 | -0.009 | **-0.513** | -9.02 | 5% | 0/3 | -90.1 | -0.776 | 3 | 0.58 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_ref | hl_taker | 903 | 1.58 | 0.29 | 0.020 | **-0.160** | -2.86 | 32% | 0/3 | -58.7 | -0.266 | 0 | 0.58 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_15m_1h_ref | hl_maker | 891 | 1.56 | 0.28 | -0.008 | **-0.114** | -2.00 | 37% | 0/3 | -47.1 | -0.177 | 3 | 0.58 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| book_1h_4h | perpx_taker | 151 | 0.27 | 0.34 | 0.296 | **-0.139** | -0.93 | 37% | 2/3 | -14.6 | -0.366 | 0 | 0.72 | fail: expectancy, t_stat, folds, cost_stress |
| book_1h_4h | perpx_maker | 152 | 0.27 | 0.32 | 0.222 | **-0.155** | -1.04 | 37% | 1/3 | -15.6 | -0.351 | 3 | 0.72 | fail: expectancy, t_stat, regimes, folds, cost_stress |
| book_1h_4h | hl_taker | 151 | 0.27 | 0.34 | 0.296 | **0.161** | 1.08 | 58% | 2/3 | -9.0 | 0.085 | 0 | 0.72 | fail: t_stat |
| book_1h_4h | hl_maker | 152 | 0.27 | 0.32 | 0.222 | **0.145** | 0.97 | 53% | 2/3 | -9.7 | 0.099 | 3 | 0.72 | fail: t_stat |
| book_4h_1d | perpx_taker | 4 | 0.01 | 0.00 | -1.017 | **-1.356** | -49.59 | 0% | 0/3 | -2.7 | -1.534 | 0 | 0.87 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_4h_1d | perpx_maker | 4 | 0.01 | 0.00 | -1.017 | **-1.321** | -53.54 | 0% | 0/3 | -2.6 | -1.482 | 0 | 0.87 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_4h_1d | hl_taker | 4 | 0.01 | 0.00 | -1.017 | **-1.123** | -119.21 | 0% | 0/3 | -2.2 | -1.184 | 0 | 0.87 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| book_4h_1d | hl_maker | 4 | 0.01 | 0.00 | -1.017 | **-1.088** | -161.35 | 0% | 0/3 | -2.1 | -1.131 | 0 | 0.87 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |

## Folds for the best row (book_1h_4h / hl_taker)

| test start | regime | trades | net R total | month % |
|---|---|---|---|---|
| 2025-05-03 | bull | 9 | -2.26 | -1.13 |
| 2025-06-02 | range | 11 | 0.47 | 0.19 |
| 2025-07-02 | bull | 12 | 2.66 | 1.28 |
| 2025-08-01 | bear | 9 | 9.77 | 4.92 |
| 2025-08-31 | bull | 10 | -1.75 | -0.91 |
| 2025-09-30 | range | 9 | -2.38 | -1.21 |
| 2025-10-30 | bear | 5 | -1.56 | -0.81 |
| 2025-11-29 | range | 7 | 0.06 | 0.03 |
| 2025-12-29 | range | 8 | 6.82 | 3.4 |
| 2026-01-28 | bear | 1 | 2.9 | 1.43 |
| 2026-02-27 | range | 2 | 5.76 | 2.89 |
| 2026-03-29 | bull | 7 | 4.05 | 1.99 |
| 2026-04-28 | range | 9 | 8.93 | 4.48 |
| 2026-05-28 | bear | 5 | -1.76 | -0.89 |
| 2026-06-27 | bull | 11 | -9.86 | -4.8 |
| 2026-07-27 | bull | 8 | 1.86 | 0.91 |
| 2026-08-26 | bull | 10 | -3.53 | -1.77 |
| 2026-09-25 | range | 12 | -0.94 | -0.51 |
| 2026-10-25 | bear | 6 | 5.11 | 2.53 |

Gate (docs/research-backlog.md): ≥150 OOS trades, net expectancy ≥ +0.10R, t ≥ 2, positive in ≥ 2 of 3 regimes, > 50 % of folds positive, max DD ≤ 20 %, expectancy ≥ 0 with fees & slippage ×1.5, parameters fixed before OOS.
Multiple testing: every row here is one more hypothesis tested; see reports/experiments/index.csv for the running count.
