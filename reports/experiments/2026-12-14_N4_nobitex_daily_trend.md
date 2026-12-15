# Experiment 2026-12-14 · N4_nobitex_daily_trend

**Family:** nobitex: daily-bar Donchian trend, spot long-only  
**Hypothesis:** on daily bars a standard Donchian trend rule (20/10, 55/20, ± 200-day SMA filter) with a 2×ATR20 stop makes Nobitex fees a small fraction of R and leaves a positive net expectancy on BTCIRT / BTCUSDT spot.

Pre-registered 2026-12-14 in `docs/research-backlog.md` ("N4 — pre-registration 2026-12-14", commit 3a45ef1) before any N4 signal or P&L was computed; parameters unchanged. Simulator `hl_scalper.research.daily_trend`, runner `scripts/run_n4.py`.

Rules: long if the daily close > highest high of the prior 20 (55) bars; exit on a close < lowest low of the prior 10 (20) bars, executed at the next open; initial stop 2 × ATR20 (Wilder) from the entry fill, checked intrabar (gaps at the open); SMA variants: long only if close > SMA200. Spot, long only, one position, 0.5 % risk per 1R, notional ≤ 1× equity; 1R = initial stop distance × notional.

Costs: base tier as N1–N3 (BTCIRT 0.25 % maker/taker; BTCUSDT 0.10 % / 0.13 %), taker fills pay the frozen half-spread (BTCIRT 2.01 bp, BTCUSDT 2.64 bp) + 2 bp, stop exits +5 bp; maker = post-only at the signal close for one daily bar, trade-through. Stress = all costs × 1.5.

Development: consecutive 30-day folds from 2020-01-01 to 2025-06-02 (66 folds; the last partial stretch before 2025-06-30 is not a full fold). Trades are simulated continuously and assigned to the fold of their entry. **Folds counted strictly: all folds, a fold without a trade entry is not positive** (pre-registered). Nobitex daily bars are Tehran days (start 20:30 UTC).

- BTCIRT: buy & hold development +9635%, holdout +51%
- BTCUSDT: buy & hold development +1402%, holdout -56%

## Development results

| variant | market | costs | trades | /day | L/S | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed % | avg SL % | avg hold h | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | BTCIRT | nobitex_taker | 28 | 0.014 | 28/0 | 0.57 | 2.815 | **2.738** | 2.36 | 24% | 1/3 | -2.1 | 2.693 | 0 | 7.52 | 903 | 0.077 | fail: trades, regimes, folds |
| n4_d20_10 | BTCIRT | nobitex_maker | 29 | 0.015 | 29/0 | 0.55 | 2.677 | **2.600** | 2.32 | 24% | 1/3 | -2.1 | 2.557 | 3 | 7.52 | 854 | 0.077 | fail: trades, regimes, folds |
| n4_d55_20 | BTCIRT | nobitex_taker | 16 | 0.008 | 16/0 | 0.38 | 7.585 | **7.493** | 1.50 | 8% | 1/3 | -1.3 | 7.440 | 0 | 7.44 | 1514 | 0.092 | fail: trades, t_stat, regimes, folds |
| n4_d55_20 | BTCIRT | nobitex_maker | 15 | 0.008 | 15/0 | 0.40 | 9.022 | **8.925** | 1.47 | 8% | 1/3 | -1.3 | 8.870 | 0 | 7.30 | 1614 | 0.097 | fail: trades, t_stat, regimes, folds |
| n4_d20_10_sma200 | BTCIRT | nobitex_taker | 25 | 0.013 | 25/0 | 0.56 | 2.787 | **2.707** | 2.18 | 20% | 1/3 | -1.1 | 2.660 | 0 | 7.18 | 912 | 0.081 | fail: trades, regimes, folds |
| n4_d20_10_sma200 | BTCIRT | nobitex_maker | 26 | 0.013 | 26/0 | 0.54 | 2.632 | **2.552** | 2.14 | 20% | 1/3 | -1.1 | 2.507 | 7 | 7.19 | 857 | 0.080 | fail: trades, regimes, folds |
| n4_d55_20_sma200 | BTCIRT | nobitex_taker | 14 | 0.007 | 14/0 | 0.36 | 8.724 | **8.627** | 1.53 | 8% | 1/3 | -1.3 | 8.571 | 0 | 7.30 | 1687 | 0.096 | fail: trades, t_stat, regimes, folds |
| n4_d55_20_sma200 | BTCIRT | nobitex_maker | 13 | 0.007 | 13/0 | 0.38 | 10.470 | **10.368** | 1.49 | 8% | 1/3 | -1.3 | 10.310 | 0 | 7.13 | 1817 | 0.102 | fail: trades, t_stat, regimes, folds |
| n4_d20_10 | BTCUSDT | nobitex_taker | 29 | 0.015 | 29/0 | 0.48 | 3.385 | **3.342** | 1.46 | 21% | 2/3 | -3.5 | 3.313 | 0 | 7.47 | 788 | 0.043 | fail: trades, t_stat, folds |
| n4_d20_10 | BTCUSDT | nobitex_maker | 30 | 0.015 | 30/0 | 0.43 | 3.194 | **3.156** | 1.43 | 18% | 2/3 | -3.5 | 3.132 | 3 | 7.58 | 761 | 0.037 | fail: trades, t_stat, folds |
| n4_d55_20 | BTCUSDT | nobitex_taker | 15 | 0.008 | 15/0 | 0.67 | 5.262 | **5.214** | 1.41 | 15% | 1/3 | -0.7 | 5.182 | 0 | 6.74 | 1219 | 0.048 | fail: trades, t_stat, regimes, folds |
| n4_d55_20 | BTCUSDT | nobitex_maker | 15 | 0.008 | 15/0 | 0.67 | 5.275 | **5.232** | 1.41 | 15% | 1/3 | -0.7 | 5.205 | 0 | 6.74 | 1219 | 0.043 | fail: trades, t_stat, regimes, folds |
| n4_d20_10_sma200 | BTCUSDT | nobitex_taker | 20 | 0.010 | 20/0 | 0.60 | 4.773 | **4.727** | 1.45 | 18% | 2/3 | -0.8 | 4.696 | 0 | 7.00 | 955 | 0.046 | fail: trades, t_stat, folds |
| n4_d20_10_sma200 | BTCUSDT | nobitex_maker | 20 | 0.010 | 20/0 | 0.55 | 4.714 | **4.673** | 1.43 | 17% | 2/3 | -0.8 | 4.648 | 5 | 7.01 | 959 | 0.041 | fail: trades, t_stat, folds |
| n4_d55_20_sma200 | BTCUSDT | nobitex_taker | 14 | 0.007 | 14/0 | 0.57 | 5.380 | **5.331** | 1.34 | 12% | 1/3 | -1.2 | 5.298 | 0 | 6.63 | 1253 | 0.049 | fail: trades, t_stat, regimes, folds |
| n4_d55_20_sma200 | BTCUSDT | nobitex_maker | 14 | 0.007 | 14/0 | 0.57 | 5.387 | **5.343** | 1.34 | 12% | 1/3 | -1.2 | 5.315 | 0 | 6.63 | 1253 | 0.044 | fail: trades, t_stat, regimes, folds |

## Regime split (net R per trade, trades by entry fold)

| variant | market / fee model | bull | bear | range |
|---|---|---|---|---|
| n4_d20_10 | BTCIRT nobitex_taker | 3.368 | -1.030 | -1.081 |
| n4_d20_10 | BTCIRT nobitex_maker | 3.183 | -1.028 | -1.081 |
| n4_d55_20 | BTCIRT nobitex_taker | 8.067 | -1.111 | – |
| n4_d55_20 | BTCIRT nobitex_maker | 9.642 | -1.111 | – |
| n4_d20_10_sma200 | BTCIRT nobitex_taker | 3.225 | -1.097 | -1.081 |
| n4_d20_10_sma200 | BTCIRT nobitex_maker | 3.027 | -1.097 | -1.081 |
| n4_d55_20_sma200 | BTCIRT nobitex_taker | 9.377 | -1.111 | – |
| n4_d55_20_sma200 | BTCIRT nobitex_maker | 11.324 | -1.111 | – |
| n4_d20_10 | BTCUSDT nobitex_taker | 6.623 | -1.042 | 0.175 |
| n4_d20_10 | BTCUSDT nobitex_maker | 6.063 | -1.038 | 0.185 |
| n4_d55_20 | BTCUSDT nobitex_taker | 6.178 | – | -1.049 |
| n4_d55_20 | BTCUSDT nobitex_maker | 6.198 | – | -1.045 |
| n4_d20_10_sma200 | BTCUSDT nobitex_taker | 7.634 | -1.041 | 0.568 |
| n4_d20_10_sma200 | BTCUSDT nobitex_maker | 7.539 | -1.037 | 0.576 |
| n4_d55_20_sma200 | BTCUSDT nobitex_taker | 5.822 | – | -1.054 |
| n4_d55_20_sma200 | BTCUSDT nobitex_maker | 5.834 | – | -1.049 |

## Context (non-gate)

| variant | market | costs | trades/month | median R | top-1 trade share of total R | fold t | +folds (folds with trades) | final equity (100 start) | exits |
|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | BTCIRT | nobitex_taker | 0.43 | 0.31 | 0.30 | 2.26 | 59% | 144.6 | channel 19, stop 9 |
| n4_d20_10 | BTCIRT | nobitex_maker | 0.45 | 0.29 | 0.30 | 2.23 | 57% | 143.7 | channel 19, stop 10 |
| n4_d55_20 | BTCIRT | nobitex_taker | 0.25 | -0.72 | 0.63 | 1.48 | 38% | 169.7 | stop 8, channel 8 |
| n4_d55_20 | BTCIRT | nobitex_maker | 0.23 | -0.38 | 0.66 | 1.43 | 38% | 178.6 | channel 8, stop 7 |
| n4_d20_10_sma200 | BTCIRT | nobitex_taker | 0.38 | 0.28 | 0.34 | 2.08 | 54% | 138.4 | channel 17, stop 8 |
| n4_d20_10_sma200 | BTCIRT | nobitex_maker | 0.40 | 0.19 | 0.34 | 2.05 | 52% | 137.5 | channel 17, stop 9 |
| n4_d55_20_sma200 | BTCIRT | nobitex_taker | 0.22 | -0.37 | 0.62 | 1.49 | 42% | 170.5 | channel 8, stop 6 |
| n4_d55_20_sma200 | BTCIRT | nobitex_maker | 0.20 | -0.34 | 0.65 | 1.44 | 42% | 179.4 | channel 8, stop 5 |
| n4_d20_10 | BTCUSDT | nobitex_taker | 0.45 | -0.09 | 0.67 | 1.45 | 50% | 154.8 | channel 17, stop 11, end 1 |
| n4_d20_10 | BTCUSDT | nobitex_maker | 0.46 | -0.41 | 0.69 | 1.41 | 43% | 153.1 | channel 17, stop 12, end 1 |
| n4_d55_20 | BTCUSDT | nobitex_taker | 0.23 | 0.45 | 0.72 | 1.37 | 67% | 142.8 | channel 11, stop 3, end 1 |
| n4_d55_20 | BTCUSDT | nobitex_maker | 0.23 | 0.46 | 0.71 | 1.38 | 67% | 142.9 | channel 11, stop 3, end 1 |
| n4_d20_10_sma200 | BTCUSDT | nobitex_taker | 0.31 | 0.74 | 0.69 | 1.42 | 63% | 153.1 | channel 14, stop 5, end 1 |
| n4_d20_10_sma200 | BTCUSDT | nobitex_maker | 0.31 | 0.42 | 0.70 | 1.40 | 58% | 152.3 | channel 14, stop 5, end 1 |
| n4_d55_20_sma200 | BTCUSDT | nobitex_taker | 0.22 | 0.37 | 0.75 | 1.31 | 57% | 140.2 | channel 10, stop 3, end 1 |
| n4_d55_20_sma200 | BTCUSDT | nobitex_maker | 0.22 | 0.37 | 0.75 | 1.31 | 57% | 140.4 | channel 10, stop 3, end 1 |

Holdout qualifiers (dev net exp > 0 and t ≥ 1): 16 of 16 rows.

## Holdout 2025-07-01 → last bar (one confirmatory run; this holdout had been untouched since N1–N3)

| variant | market | costs | trades | /day | L/S | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed % | avg SL % | avg hold h | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | BTCIRT | nobitex_taker | 6 | 0.012 | 6/0 | 1.00 | 3.459 | **3.363** | 1.61 | 35% | 1/3 | 0.0 | 3.307 | 0 | 6.00 | 1160 | 0.096 | fail: trades, t_stat, regimes, folds |
| n4_d20_10 | BTCIRT | nobitex_maker | 6 | 0.012 | 6/0 | 1.00 | 3.481 | **3.385** | 1.61 | 35% | 1/3 | 0.0 | 3.333 | 0 | 6.00 | 1160 | 0.096 | fail: trades, t_stat, regimes, folds |
| n4_d55_20 | BTCIRT | nobitex_taker | 4 | 0.008 | 4/0 | 0.75 | 4.450 | **4.351** | 1.43 | 18% | 1/3 | -0.2 | 4.294 | 0 | 5.78 | 1500 | 0.099 | fail: trades, t_stat, regimes, folds |
| n4_d55_20 | BTCIRT | nobitex_maker | 4 | 0.008 | 4/0 | 0.75 | 4.457 | **4.358** | 1.43 | 18% | 1/3 | -0.2 | 4.304 | 0 | 5.78 | 1500 | 0.099 | fail: trades, t_stat, regimes, folds |
| n4_d20_10_sma200 | BTCIRT | nobitex_taker | 6 | 0.012 | 6/0 | 1.00 | 3.188 | **3.090** | 1.44 | 35% | 1/3 | 0.0 | 3.033 | 0 | 5.76 | 1092 | 0.098 | fail: trades, t_stat, regimes, folds |
| n4_d20_10_sma200 | BTCIRT | nobitex_maker | 6 | 0.012 | 6/0 | 1.00 | 3.200 | **3.102** | 1.44 | 35% | 1/3 | 0.0 | 3.048 | 0 | 5.76 | 1092 | 0.098 | fail: trades, t_stat, regimes, folds |
| n4_d55_20_sma200 | BTCIRT | nobitex_taker | 4 | 0.008 | 4/0 | 0.75 | 4.311 | **4.211** | 1.37 | 18% | 1/3 | -0.2 | 4.152 | 0 | 5.66 | 1452 | 0.100 | fail: trades, t_stat, regimes, folds |
| n4_d55_20_sma200 | BTCIRT | nobitex_maker | 4 | 0.008 | 4/0 | 0.75 | 4.331 | **4.230** | 1.37 | 18% | 1/3 | -0.2 | 4.176 | 0 | 5.66 | 1452 | 0.100 | fail: trades, t_stat, regimes, folds |
| n4_d20_10 | BTCUSDT | nobitex_taker | 11 | 0.022 | 11/0 | 0.27 | -0.276 | **-0.325** | -0.94 | 18% | 1/3 | -2.8 | -0.359 | 0 | 5.62 | 345 | 0.049 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d20_10 | BTCUSDT | nobitex_maker | 11 | 0.022 | 11/0 | 0.27 | -0.269 | **-0.313** | -0.90 | 18% | 1/3 | -2.8 | -0.341 | 0 | 5.62 | 347 | 0.044 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d55_20 | BTCUSDT | nobitex_taker | 5 | 0.010 | 5/0 | 0.20 | 0.041 | **-0.010** | -0.02 | 6% | 1/3 | -0.7 | -0.044 | 0 | 5.21 | 480 | 0.051 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d55_20 | BTCUSDT | nobitex_maker | 5 | 0.010 | 5/0 | 0.40 | 0.047 | **0.002** | 0.00 | 12% | 1/3 | -0.7 | -0.027 | 0 | 5.21 | 480 | 0.045 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d20_10_sma200 | BTCUSDT | nobitex_taker | 6 | 0.012 | 6/0 | 0.33 | -0.437 | **-0.495** | -1.33 | 12% | 1/3 | -1.7 | -0.535 | 0 | 4.49 | 300 | 0.058 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d20_10_sma200 | BTCUSDT | nobitex_maker | 6 | 0.012 | 6/0 | 0.33 | -0.427 | **-0.478** | -1.28 | 12% | 1/3 | -1.7 | -0.512 | 0 | 4.49 | 304 | 0.051 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d55_20_sma200 | BTCUSDT | nobitex_taker | 3 | 0.006 | 3/0 | 0.33 | -0.010 | **-0.064** | -0.11 | 6% | 0/3 | -0.5 | -0.101 | 0 | 4.86 | 456 | 0.054 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| n4_d55_20_sma200 | BTCUSDT | nobitex_maker | 3 | 0.006 | 3/0 | 0.67 | -0.003 | **-0.051** | -0.09 | 12% | 0/3 | -0.5 | -0.081 | 0 | 4.86 | 456 | 0.048 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |

## Regime split (net R per trade, trades by entry fold)

| variant | market / fee model | bull | bear | range |
|---|---|---|---|---|
| n4_d20_10 | BTCIRT nobitex_taker | 3.363 | – | – |
| n4_d20_10 | BTCIRT nobitex_maker | 3.385 | – | – |
| n4_d55_20 | BTCIRT nobitex_taker | 4.351 | – | – |
| n4_d55_20 | BTCIRT nobitex_maker | 4.358 | – | – |
| n4_d20_10_sma200 | BTCIRT nobitex_taker | 3.090 | – | – |
| n4_d20_10_sma200 | BTCIRT nobitex_maker | 3.102 | – | – |
| n4_d55_20_sma200 | BTCIRT nobitex_taker | 4.211 | – | – |
| n4_d55_20_sma200 | BTCIRT nobitex_maker | 4.230 | – | – |
| n4_d20_10 | BTCUSDT nobitex_taker | 0.421 | – | -0.947 |
| n4_d20_10 | BTCUSDT nobitex_maker | 0.432 | – | -0.933 |
| n4_d55_20 | BTCUSDT nobitex_taker | 0.254 | – | -1.066 |
| n4_d55_20 | BTCUSDT nobitex_maker | 0.267 | – | -1.060 |
| n4_d20_10_sma200 | BTCUSDT nobitex_taker | 0.094 | – | -1.085 |
| n4_d20_10_sma200 | BTCUSDT nobitex_maker | 0.107 | – | -1.063 |
| n4_d55_20_sma200 | BTCUSDT nobitex_taker | -0.064 | – | – |
| n4_d55_20_sma200 | BTCUSDT nobitex_maker | -0.051 | – | – |

## Context (non-gate)

| variant | market | costs | trades/month | median R | top-1 trade share of total R | fold t | +folds (folds with trades) | final equity (100 start) | exits |
|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | BTCIRT | nobitex_taker | 0.36 | 1.37 | 0.68 | 1.48 | 100% | 110.4 | channel 6 |
| n4_d20_10 | BTCIRT | nobitex_maker | 0.36 | 1.39 | 0.68 | 1.48 | 100% | 110.4 | channel 6 |
| n4_d55_20 | BTCIRT | nobitex_taker | 0.24 | 2.33 | 0.76 | 1.30 | 75% | 108.8 | channel 4 |
| n4_d55_20 | BTCIRT | nobitex_maker | 0.24 | 2.31 | 0.76 | 1.30 | 75% | 108.9 | channel 4 |
| n4_d20_10_sma200 | BTCIRT | nobitex_taker | 0.36 | 1.31 | 0.74 | 1.36 | 100% | 109.5 | channel 6 |
| n4_d20_10_sma200 | BTCIRT | nobitex_maker | 0.36 | 1.33 | 0.74 | 1.36 | 100% | 109.5 | channel 6 |
| n4_d55_20_sma200 | BTCIRT | nobitex_taker | 0.24 | 2.05 | 0.79 | 1.26 | 75% | 108.5 | channel 4 |
| n4_d55_20_sma200 | BTCIRT | nobitex_maker | 0.24 | 2.05 | 0.79 | 1.26 | 75% | 108.6 | channel 4 |
| n4_d20_10 | BTCUSDT | nobitex_taker | 0.66 | -1.04 | -0.67 | -0.87 | 30% | 98.2 | stop 6, channel 5 |
| n4_d20_10 | BTCUSDT | nobitex_maker | 0.66 | -1.03 | -0.71 | -0.84 | 30% | 98.3 | channel 6, stop 5 |
| n4_d55_20 | BTCUSDT | nobitex_taker | 0.30 | -0.32 | -50.03 | -0.02 | 20% | 100.0 | channel 3, stop 2 |
| n4_d55_20 | BTCUSDT | nobitex_maker | 0.30 | -0.31 | 266.80 | 0.00 | 40% | 100.0 | channel 3, stop 2 |
| n4_d20_10_sma200 | BTCUSDT | nobitex_taker | 0.36 | -1.07 | -0.30 | -1.27 | 33% | 98.5 | stop 4, channel 2 |
| n4_d20_10_sma200 | BTCUSDT | nobitex_maker | 0.36 | -1.05 | -0.31 | -1.24 | 33% | 98.6 | channel 3, stop 3 |
| n4_d55_20_sma200 | BTCUSDT | nobitex_taker | 0.18 | -0.01 | -4.58 | -0.13 | 33% | 99.9 | channel 2, stop 1 |
| n4_d55_20_sma200 | BTCUSDT | nobitex_maker | 0.18 | 0.01 | -5.86 | -0.10 | 67% | 99.9 | channel 2, stop 1 |

| variant | market | costs | holdout net R | holdout t | item 8 (same sign, t ≥ 1) |
|---|---|---|---|---|---|
| n4_d20_10 | BTCIRT | nobitex_taker | 3.363 | 1.61 | yes |
| n4_d20_10 | BTCIRT | nobitex_maker | 3.385 | 1.61 | yes |
| n4_d55_20 | BTCIRT | nobitex_taker | 4.351 | 1.43 | yes |
| n4_d55_20 | BTCIRT | nobitex_maker | 4.358 | 1.43 | yes |
| n4_d20_10_sma200 | BTCIRT | nobitex_taker | 3.090 | 1.44 | yes |
| n4_d20_10_sma200 | BTCIRT | nobitex_maker | 3.102 | 1.44 | yes |
| n4_d55_20_sma200 | BTCIRT | nobitex_taker | 4.211 | 1.37 | yes |
| n4_d55_20_sma200 | BTCIRT | nobitex_maker | 4.230 | 1.37 | yes |
| n4_d20_10 | BTCUSDT | nobitex_taker | -0.325 | -0.94 | no |
| n4_d20_10 | BTCUSDT | nobitex_maker | -0.313 | -0.90 | no |
| n4_d55_20 | BTCUSDT | nobitex_taker | -0.010 | -0.02 | no |
| n4_d55_20 | BTCUSDT | nobitex_maker | 0.002 | 0.00 | no |
| n4_d20_10_sma200 | BTCUSDT | nobitex_taker | -0.495 | -1.33 | no |
| n4_d20_10_sma200 | BTCUSDT | nobitex_maker | -0.478 | -1.28 | no |
| n4_d55_20_sma200 | BTCUSDT | nobitex_taker | -0.064 | -0.11 | no |
| n4_d55_20_sma200 | BTCUSDT | nobitex_maker | -0.051 | -0.09 | no |

Gate: ≥ 150 trades, net expectancy ≥ +0.10 R, t ≥ 2, ≥ 2 of 3 regimes positive, > 50 % folds positive, max DD ≤ 20 %, stress expectancy ≥ 0, parameters fixed before the run; holdout: same sign, t ≥ 1. Item 2 is structurally unreachable at < 2 trades/month (pre-registered) and is reported as a fail.

## Multiple testing: Deflated Sharpe / Bonferroni (H13 helpers, updated N = 76)

N = 76 distinct (experiment, variant) trials in `reports/experiments/index.csv` after the N4 rows (244 rows); V = variance of trial per-trade Sharpes at the same fee model (Nobitex rows by side), as pre-registered in H13. Post-hoc V from trials with ≥ 30 trades (H13 disclosed sensitivity). Survives iff DSR ≥ 0.95 (primary). Bonferroni one-sided 5 % t for N = 76: **3.21**. Series reproduce the index rows: yes.

| experiment | variant | fee model | T | net R | SR̂ / trade | t | PSR(0) | SR0 | **DSR** | DSR (V ≥ 30 trades) | t ≥ Bonferroni |
|---|---|---|---|---|---|---|---|---|---|---|---|
| N4_nobitex_daily_trend | n4_d20_10@BTCIRT | nobitex_taker | 28 | 2.738 | 0.445 | 2.36 | 1.000 | 0.878 | **0.000** | 0.985 | no |
| N4_nobitex_daily_trend | n4_d20_10@BTCIRT | nobitex_maker | 29 | 2.600 | 0.430 | 2.32 | 1.000 | 0.875 | **0.000** | 0.723 | no |
| N4_nobitex_daily_trend | n4_d55_20@BTCIRT | nobitex_taker | 16 | 7.493 | 0.376 | 1.50 | 0.997 | 0.878 | **0.000** | 0.907 | no |
| N4_nobitex_daily_trend | n4_d55_20@BTCIRT | nobitex_maker | 15 | 8.925 | 0.379 | 1.47 | 0.997 | 0.875 | **0.000** | 0.546 | no |
| N4_nobitex_daily_trend | n4_d20_10_sma200@BTCIRT | nobitex_taker | 25 | 2.707 | 0.435 | 2.18 | 1.000 | 0.878 | **0.000** | 0.975 | no |
| N4_nobitex_daily_trend | n4_d20_10_sma200@BTCIRT | nobitex_maker | 26 | 2.552 | 0.419 | 2.14 | 1.000 | 0.875 | **0.000** | 0.677 | no |
| N4_nobitex_daily_trend | n4_d55_20_sma200@BTCIRT | nobitex_taker | 14 | 8.627 | 0.408 | 1.53 | 0.997 | 0.878 | **0.001** | 0.924 | no |
| N4_nobitex_daily_trend | n4_d55_20_sma200@BTCIRT | nobitex_maker | 13 | 10.368 | 0.413 | 1.49 | 0.997 | 0.875 | **0.001** | 0.632 | no |
| N4_nobitex_daily_trend | n4_d20_10@BTCUSDT | nobitex_taker | 29 | 3.342 | 0.272 | 1.46 | 1.000 | 0.878 | **0.000** | 0.839 | no |
| N4_nobitex_daily_trend | n4_d20_10@BTCUSDT | nobitex_maker | 30 | 3.156 | 0.260 | 1.43 | 1.000 | 0.875 | **0.000** | 0.089 | no |
| N4_nobitex_daily_trend | n4_d55_20@BTCUSDT | nobitex_taker | 15 | 5.214 | 0.363 | 1.41 | 0.999 | 0.878 | **0.000** | 0.922 | no |
| N4_nobitex_daily_trend | n4_d55_20@BTCUSDT | nobitex_maker | 15 | 5.232 | 0.364 | 1.41 | 0.999 | 0.875 | **0.000** | 0.502 | no |
| N4_nobitex_daily_trend | n4_d20_10_sma200@BTCUSDT | nobitex_taker | 20 | 4.727 | 0.324 | 1.45 | 1.000 | 0.878 | **0.000** | 0.914 | no |
| N4_nobitex_daily_trend | n4_d20_10_sma200@BTCUSDT | nobitex_maker | 20 | 4.673 | 0.319 | 1.43 | 1.000 | 0.875 | **0.000** | 0.320 | no |
| N4_nobitex_daily_trend | n4_d55_20_sma200@BTCUSDT | nobitex_taker | 14 | 5.331 | 0.358 | 1.34 | 0.997 | 0.878 | **0.000** | 0.893 | no |
| N4_nobitex_daily_trend | n4_d55_20_sma200@BTCUSDT | nobitex_maker | 14 | 5.343 | 0.358 | 1.34 | 0.997 | 0.875 | **0.000** | 0.484 | no |
| N4_perp_daily_trend | n4_d20_10 | perpx_taker | 49 | 0.237 | 0.120 | 0.84 | 0.825 | 7.171 | **0.000** | 0.066 | no |
| N4_perp_daily_trend | n4_d20_10 | perpx_maker | 49 | 0.242 | 0.122 | 0.85 | 0.831 | 7.628 | **0.000** | 0.041 | no |
| N4_perp_daily_trend | n4_d20_10 | hl_taker | 49 | 0.267 | 0.134 | 0.94 | 0.857 | 17.137 | **0.000** | 0.061 | no |
| N4_perp_daily_trend | n4_d20_10 | hl_maker | 49 | 0.272 | 0.137 | 0.96 | 0.862 | 22.859 | **0.000** | 0.056 | no |
| N4_perp_daily_trend | n4_d55_20 | perpx_taker | 24 | 0.445 | 0.237 | 1.16 | 0.904 | 7.171 | **0.000** | 0.341 | no |
| N4_perp_daily_trend | n4_d55_20 | perpx_maker | 24 | 0.450 | 0.240 | 1.17 | 0.906 | 7.628 | **0.000** | 0.283 | no |
| N4_perp_daily_trend | n4_d55_20 | hl_taker | 24 | 0.475 | 0.253 | 1.24 | 0.920 | 17.137 | **0.000** | 0.337 | no |
| N4_perp_daily_trend | n4_d55_20 | hl_maker | 24 | 0.480 | 0.256 | 1.25 | 0.922 | 22.859 | **0.000** | 0.328 | no |
| N4_perp_daily_trend | n4_d20_10_sma200 | perpx_taker | 28 | 0.591 | 0.277 | 1.47 | 0.962 | 7.171 | **0.000** | 0.412 | no |
| N4_perp_daily_trend | n4_d20_10_sma200 | perpx_maker | 28 | 0.596 | 0.279 | 1.48 | 0.963 | 7.628 | **0.000** | 0.338 | no |
| N4_perp_daily_trend | n4_d20_10_sma200 | hl_taker | 28 | 0.622 | 0.291 | 1.54 | 0.970 | 17.137 | **0.000** | 0.403 | no |
| N4_perp_daily_trend | n4_d20_10_sma200 | hl_maker | 28 | 0.627 | 0.293 | 1.55 | 0.971 | 22.859 | **0.000** | 0.391 | no |
| N4_perp_daily_trend | n4_d55_20_sma200 | perpx_taker | 19 | 0.466 | 0.257 | 1.12 | 0.898 | 7.171 | **0.000** | 0.393 | no |
| N4_perp_daily_trend | n4_d55_20_sma200 | perpx_maker | 19 | 0.471 | 0.259 | 1.13 | 0.900 | 7.628 | **0.000** | 0.338 | no |
| N4_perp_daily_trend | n4_d55_20_sma200 | hl_taker | 19 | 0.497 | 0.274 | 1.19 | 0.914 | 17.137 | **0.000** | 0.392 | no |
| N4_perp_daily_trend | n4_d55_20_sma200 | hl_maker | 19 | 0.503 | 0.277 | 1.21 | 0.916 | 22.859 | **0.000** | 0.384 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10@BTCIRT | nobitex_taker | 6 | 3.363 | 0.656 | 1.61 | 0.999 | 0.878 | **0.142** | 0.987 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10@BTCIRT | nobitex_maker | 6 | 3.385 | 0.658 | 1.61 | 0.999 | 0.875 | **0.146** | 0.923 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20@BTCIRT | nobitex_taker | 4 | 4.351 | 0.716 | 1.43 | 0.967 | 0.878 | **0.339** | 0.909 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20@BTCIRT | nobitex_maker | 4 | 4.358 | 0.714 | 1.43 | 0.967 | 0.875 | **0.338** | 0.816 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10_sma200@BTCIRT | nobitex_taker | 6 | 3.090 | 0.589 | 1.44 | 0.995 | 0.878 | **0.102** | 0.957 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10_sma200@BTCIRT | nobitex_maker | 6 | 3.102 | 0.588 | 1.44 | 0.995 | 0.875 | **0.104** | 0.837 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20_sma200@BTCIRT | nobitex_taker | 4 | 4.211 | 0.686 | 1.37 | 0.962 | 0.878 | **0.310** | 0.897 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20_sma200@BTCIRT | nobitex_maker | 4 | 4.230 | 0.686 | 1.37 | 0.962 | 0.875 | **0.312** | 0.798 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10@BTCUSDT | nobitex_taker | 11 | -0.325 | -0.284 | -0.94 | 0.229 | 0.878 | **0.001** | 0.104 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10@BTCUSDT | nobitex_maker | 11 | -0.313 | -0.272 | -0.90 | 0.237 | 0.875 | **0.001** | 0.047 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20@BTCUSDT | nobitex_taker | 5 | -0.010 | -0.007 | -0.02 | 0.495 | 0.878 | **0.039** | 0.342 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20@BTCUSDT | nobitex_maker | 5 | 0.002 | 0.001 | 0.00 | 0.501 | 0.875 | **0.040** | 0.234 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10_sma200@BTCUSDT | nobitex_taker | 6 | -0.495 | -0.542 | -1.33 | 0.159 | 0.878 | **0.004** | 0.086 | no |
| N4_nobitex_daily_trend_holdout | n4_d20_10_sma200@BTCUSDT | nobitex_maker | 6 | -0.478 | -0.524 | -1.28 | 0.166 | 0.875 | **0.005** | 0.050 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20_sma200@BTCUSDT | nobitex_taker | 3 | -0.064 | -0.066 | -0.11 | 0.463 | 0.878 | **0.090** | 0.355 | no |
| N4_nobitex_daily_trend_holdout | n4_d55_20_sma200@BTCUSDT | nobitex_maker | 3 | -0.051 | -0.052 | -0.09 | 0.471 | 0.875 | **0.094** | 0.278 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20 | perpx_taker | 8 | 4.512 | 0.316 | 0.89 | 0.903 | 7.171 | **0.000** | 0.507 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20 | perpx_maker | 8 | 4.515 | 0.316 | 0.89 | 0.903 | 7.628 | **0.000** | 0.454 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20 | hl_taker | 8 | 4.537 | 0.317 | 0.90 | 0.905 | 17.137 | **0.000** | 0.481 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20 | hl_maker | 8 | 4.541 | 0.318 | 0.90 | 0.905 | 22.859 | **0.000** | 0.470 | no |
| N4_perp_untouched_2020_2021 | n4_d20_10_sma200 | perpx_taker | 9 | 6.609 | 0.331 | 0.99 | 0.942 | 7.171 | **0.000** | 0.537 | no |
| N4_perp_untouched_2020_2021 | n4_d20_10_sma200 | perpx_maker | 9 | 6.613 | 0.331 | 0.99 | 0.942 | 7.628 | **0.000** | 0.475 | no |
| N4_perp_untouched_2020_2021 | n4_d20_10_sma200 | hl_taker | 9 | 6.638 | 0.332 | 1.00 | 0.943 | 17.137 | **0.000** | 0.506 | no |
| N4_perp_untouched_2020_2021 | n4_d20_10_sma200 | hl_maker | 9 | 6.641 | 0.332 | 1.00 | 0.943 | 22.859 | **0.000** | 0.493 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20_sma200 | perpx_taker | 5 | 7.627 | 0.424 | 0.95 | 0.892 | 7.171 | **0.000** | 0.628 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20_sma200 | perpx_maker | 5 | 7.631 | 0.424 | 0.95 | 0.893 | 7.628 | **0.000** | 0.592 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20_sma200 | hl_taker | 5 | 7.658 | 0.425 | 0.95 | 0.893 | 17.137 | **0.000** | 0.610 | no |
| N4_perp_untouched_2020_2021 | n4_d55_20_sma200 | hl_maker | 5 | 7.662 | 0.425 | 0.95 | 0.893 | 22.859 | **0.000** | 0.603 | no |

## Verdict (strict gate)

**No row passes; nothing promoted.** Development, all 16 rows: item 2 fails everywhere (13–30 trades; structural at
0.2–0.45 trades/month) and item 5 fails everywhere (strict positive folds 8–24 %; only bull regimes are positive on
BTCIRT → 1/3, BTCUSDT d20_10 / d20_10_sma200 reach 2/3). Items 3, 6 and 7 hold on every row (net +2.6…+10.4 R,
DD −0.7…−3.5 %, stress ≥ +2.5 R); item 4 (t ≥ 2) holds only for BTCIRT `n4_d20_10` (t 2.36 / 2.32) and
`n4_d20_10_sma200` (t 2.18 / 2.14). Costs are indeed small (0.04–0.10 R per trade at ~7 % stops).

Holdout (item 8, run once; all 16 rows qualified): **BTCIRT keeps its sign with t ≥ 1** (4–6 trades, +3.1…+4.4 R,
t 1.37–1.61, all trades in bull folds; BTCIRT buy & hold +51 % over the holdout, driven by the rial). **BTCUSDT fails**
(−0.50…+0.00 R, t −1.33…0.00; BTCUSDT buy & hold −56 %). The BTCIRT result is a long-only ride of the rial-devaluation
drift with 0.2–0.45 trades/month, concentrated in a few trades (top trade = 30–75 % of total R), not a gate candidate.

Closest row: BTCIRT `n4_d20_10` taker — dev +2.74 R, t 2.36, DD −2.1 %, stress +2.69, holdout +3.36 R (t 1.61);
fails items 2, 5 (and is below the Bonferroni t 3.21).
