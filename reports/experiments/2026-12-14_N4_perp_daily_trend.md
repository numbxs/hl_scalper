# Experiment 2026-12-14 · N4_perp_daily_trend

**Family:** i: daily-bar trend (perp)  
**Hypothesis:** the same pre-registered daily Donchian rules (long and short) are net positive as a BTC perp system after PerpX / Hyperliquid costs.

Pre-registered 2026-12-14 in `docs/research-backlog.md` (commit 3a45ef1) before any N4 run; parameters unchanged. Data: Binance USD-M BTCUSDT 1m (H9/H10 sample: holdout file 2022-01-01 → 2024-12-31 + main file → 2026-12-05) resampled to UTC daily bars. Fold grid = H9/H10 (120 d train → 30 d test, monthly): 55 folds, 2022-05-03 → 2026-11-07. Continuous simulation, trade → fold of entry; all folds counted (a fold without a trade entry is not positive). Long and short; notional ≤ 5× equity; slippage 0.5 bp (+1 bp stops); maker models: maker entry fee, exits taker. Perp funding not modelled. Stress = fees and slippage × 1.5.

## Development results (OOS)

| variant | fee model | trades | /month | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed fills % | avg SL % | fee R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | perpx_taker | 49 | 0.90 | 0.37 | 0.280 | **0.237** | 0.84 | 31% | 2/3 | -2.8 | 0.215 | 0 | 7.33 | 0.043 | fail: trades, t_stat, folds |
| n4_d20_10 | perpx_maker | 49 | 0.90 | 0.37 | 0.281 | **0.242** | 0.85 | 31% | 2/3 | -2.8 | 0.222 | 0 | 7.33 | 0.039 | fail: trades, t_stat, folds |
| n4_d20_10 | hl_taker | 49 | 0.90 | 0.37 | 0.280 | **0.267** | 0.94 | 31% | 2/3 | -2.7 | 0.259 | 0 | 7.33 | 0.013 | fail: trades, t_stat, folds |
| n4_d20_10 | hl_maker | 49 | 0.90 | 0.37 | 0.281 | **0.272** | 0.96 | 31% | 2/3 | -2.7 | 0.266 | 0 | 7.33 | 0.009 | fail: trades, t_stat, folds |
| n4_d55_20 | perpx_taker | 24 | 0.44 | 0.42 | 0.489 | **0.445** | 1.16 | 16% | 2/3 | -2.1 | 0.421 | 0 | 6.99 | 0.045 | fail: trades, t_stat, folds |
| n4_d55_20 | perpx_maker | 24 | 0.44 | 0.42 | 0.490 | **0.450** | 1.17 | 16% | 2/3 | -2.1 | 0.429 | 0 | 6.99 | 0.040 | fail: trades, t_stat, folds |
| n4_d55_20 | hl_taker | 24 | 0.44 | 0.42 | 0.489 | **0.475** | 1.24 | 16% | 2/3 | -2.1 | 0.468 | 0 | 6.99 | 0.014 | fail: trades, t_stat, folds |
| n4_d55_20 | hl_maker | 24 | 0.44 | 0.42 | 0.490 | **0.480** | 1.25 | 16% | 2/3 | -2.1 | 0.475 | 0 | 6.99 | 0.009 | fail: trades, t_stat, folds |
| n4_d20_10_sma200 | perpx_taker | 28 | 0.52 | 0.46 | 0.636 | **0.591** | 1.47 | 24% | 2/3 | -3.2 | 0.568 | 0 | 7.07 | 0.045 | fail: trades, t_stat, folds |
| n4_d20_10_sma200 | perpx_maker | 28 | 0.52 | 0.46 | 0.636 | **0.596** | 1.48 | 24% | 2/3 | -3.2 | 0.575 | 0 | 7.07 | 0.040 | fail: trades, t_stat, folds |
| n4_d20_10_sma200 | hl_taker | 28 | 0.52 | 0.46 | 0.636 | **0.622** | 1.54 | 24% | 2/3 | -3.1 | 0.614 | 0 | 7.07 | 0.014 | fail: trades, t_stat, folds |
| n4_d20_10_sma200 | hl_maker | 28 | 0.52 | 0.46 | 0.636 | **0.627** | 1.55 | 24% | 2/3 | -3.1 | 0.622 | 0 | 7.07 | 0.009 | fail: trades, t_stat, folds |
| n4_d55_20_sma200 | perpx_taker | 19 | 0.35 | 0.47 | 0.512 | **0.466** | 1.12 | 16% | 2/3 | -1.8 | 0.442 | 0 | 6.83 | 0.046 | fail: trades, t_stat, folds |
| n4_d55_20_sma200 | perpx_maker | 19 | 0.35 | 0.47 | 0.512 | **0.471** | 1.13 | 16% | 2/3 | -1.8 | 0.449 | 0 | 6.83 | 0.041 | fail: trades, t_stat, folds |
| n4_d55_20_sma200 | hl_taker | 19 | 0.35 | 0.47 | 0.512 | **0.497** | 1.19 | 16% | 2/3 | -1.7 | 0.489 | 0 | 6.83 | 0.014 | fail: trades, t_stat, folds |
| n4_d55_20_sma200 | hl_maker | 19 | 0.35 | 0.47 | 0.512 | **0.503** | 1.21 | 16% | 2/3 | -1.7 | 0.497 | 0 | 6.83 | 0.010 | fail: trades, t_stat, folds |

## Regime split (net R per trade, trades by entry fold)

| variant | market / fee model | bull | bear | range |
|---|---|---|---|---|
| n4_d20_10 | perpx_taker | 1.045 | 0.747 | -0.770 |
| n4_d20_10 | perpx_maker | 1.050 | 0.752 | -0.765 |
| n4_d20_10 | hl_taker | 1.075 | 0.773 | -0.739 |
| n4_d20_10 | hl_maker | 1.080 | 0.777 | -0.734 |
| n4_d55_20 | perpx_taker | 1.250 | 0.270 | -1.047 |
| n4_d55_20 | perpx_maker | 1.256 | 0.274 | -1.043 |
| n4_d55_20 | hl_taker | 1.284 | 0.296 | -1.016 |
| n4_d55_20 | hl_maker | 1.290 | 0.300 | -1.012 |
| n4_d20_10_sma200 | perpx_taker | 1.996 | 0.674 | -1.012 |
| n4_d20_10_sma200 | perpx_maker | 2.001 | 0.679 | -1.007 |
| n4_d20_10_sma200 | hl_taker | 2.030 | 0.701 | -0.982 |
| n4_d20_10_sma200 | hl_maker | 2.035 | 0.706 | -0.977 |
| n4_d55_20_sma200 | perpx_taker | 1.513 | 0.093 | -1.047 |
| n4_d55_20_sma200 | perpx_maker | 1.519 | 0.097 | -1.043 |
| n4_d55_20_sma200 | hl_taker | 1.548 | 0.120 | -1.016 |
| n4_d55_20_sma200 | hl_maker | 1.554 | 0.124 | -1.012 |

## Context (non-gate)

| variant | fee model | long/short | trades/month | median R | top-1 trade share of total R | fold t | +folds (folds with trades) | final equity (100 start) | exits |
|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | perpx_taker | 25/24 | 0.90 | -0.70 | 0.59 | 0.88 | 45% | 105.7 | channel 26, stop 22, end 1 |
| n4_d20_10 | perpx_maker | 25/24 | 0.90 | -0.69 | 0.58 | 0.89 | 45% | 105.9 | channel 26, stop 22, end 1 |
| n4_d20_10 | hl_taker | 25/24 | 0.90 | -0.67 | 0.53 | 0.99 | 45% | 106.5 | channel 26, stop 22, end 1 |
| n4_d20_10 | hl_maker | 25/24 | 0.90 | -0.66 | 0.52 | 1.00 | 45% | 106.6 | channel 26, stop 22, end 1 |
| n4_d55_20 | perpx_taker | 14/10 | 0.44 | -0.49 | 0.51 | 1.16 | 41% | 105.4 | channel 15, stop 9 |
| n4_d55_20 | perpx_maker | 14/10 | 0.44 | -0.49 | 0.51 | 1.18 | 41% | 105.4 | channel 15, stop 9 |
| n4_d55_20 | hl_taker | 14/10 | 0.44 | -0.46 | 0.48 | 1.24 | 41% | 105.8 | channel 15, stop 9 |
| n4_d55_20 | hl_maker | 14/10 | 0.44 | -0.45 | 0.48 | 1.25 | 41% | 105.8 | channel 15, stop 9 |
| n4_d20_10_sma200 | perpx_taker | 17/11 | 0.52 | -0.40 | 0.41 | 1.51 | 52% | 108.5 | channel 17, stop 11 |
| n4_d20_10_sma200 | perpx_maker | 17/11 | 0.52 | -0.39 | 0.41 | 1.53 | 52% | 108.5 | channel 17, stop 11 |
| n4_d20_10_sma200 | hl_taker | 17/11 | 0.52 | -0.38 | 0.40 | 1.59 | 52% | 108.9 | channel 17, stop 11 |
| n4_d20_10_sma200 | hl_maker | 17/11 | 0.52 | -0.37 | 0.39 | 1.60 | 52% | 109.0 | channel 17, stop 11 |
| n4_d55_20_sma200 | perpx_taker | 12/7 | 0.35 | -0.44 | 0.62 | 1.12 | 47% | 104.4 | channel 12, stop 7 |
| n4_d55_20_sma200 | perpx_maker | 12/7 | 0.35 | -0.44 | 0.61 | 1.12 | 47% | 104.5 | channel 12, stop 7 |
| n4_d55_20_sma200 | hl_taker | 12/7 | 0.35 | -0.41 | 0.58 | 1.19 | 47% | 104.8 | channel 12, stop 7 |
| n4_d55_20_sma200 | hl_maker | 12/7 | 0.35 | -0.41 | 0.58 | 1.20 | 47% | 104.8 | channel 12, stop 7 |

Replication qualifiers (dev net exp > 0 and t ≥ 1, any fee model): ['n4_d20_10_sma200', 'n4_d55_20', 'n4_d55_20_sma200'].

## Item 8: untouched 2019-12-31 → 2021-12-31 (run once)

| variant | fee model | trades | net R | t | +folds | regimes+ | max DD % | stress R | item 8 (same sign, t ≥ 1) |
|---|---|---|---|---|---|---|---|---|---|
| n4_d55_20 | perpx_taker | 8 | **4.512** | 0.89 | 20% | 2/3 | -1.5 | 4.492 | no |
| n4_d55_20 | perpx_maker | 8 | **4.515** | 0.89 | 20% | 2/3 | -1.5 | 4.498 | no |
| n4_d55_20 | hl_taker | 8 | **4.537** | 0.90 | 20% | 2/3 | -1.5 | 4.531 | no |
| n4_d55_20 | hl_maker | 8 | **4.541** | 0.90 | 20% | 2/3 | -1.5 | 4.536 | no |
| n4_d20_10_sma200 | perpx_taker | 9 | **6.609** | 0.99 | 15% | 1/3 | -2.1 | 6.588 | no |
| n4_d20_10_sma200 | perpx_maker | 9 | **6.613** | 0.99 | 15% | 1/3 | -2.1 | 6.593 | no |
| n4_d20_10_sma200 | hl_taker | 9 | **6.638** | 1.00 | 15% | 1/3 | -2.0 | 6.630 | no |
| n4_d20_10_sma200 | hl_maker | 9 | **6.641** | 1.00 | 15% | 1/3 | -2.0 | 6.636 | no |
| n4_d55_20_sma200 | perpx_taker | 5 | **7.627** | 0.95 | 15% | 2/3 | -0.5 | 7.604 | no |
| n4_d55_20_sma200 | perpx_maker | 5 | **7.631** | 0.95 | 15% | 2/3 | -0.5 | 7.610 | no |
| n4_d55_20_sma200 | hl_taker | 5 | **7.658** | 0.95 | 15% | 2/3 | -0.5 | 7.650 | no |
| n4_d55_20_sma200 | hl_maker | 5 | **7.662** | 0.95 | 15% | 2/3 | -0.5 | 7.656 | no |

## Context (non-gate)

| variant | fee model | long/short | trades/month | median R | top-1 trade share of total R | fold t | +folds (folds with trades) | final equity (100 start) | exits |
|---|---|---|---|---|---|---|---|---|---|
| n4_d55_20 | perpx_taker | 6/2 | 0.41 | -0.51 | 1.10 | 0.90 | 50% | 117.7 | stop 4, channel 3, end 1 |
| n4_d55_20 | perpx_maker | 6/2 | 0.41 | -0.50 | 1.10 | 0.90 | 50% | 117.7 | stop 4, channel 3, end 1 |
| n4_d55_20 | hl_taker | 6/2 | 0.41 | -0.49 | 1.10 | 0.90 | 50% | 117.8 | stop 4, channel 3, end 1 |
| n4_d55_20 | hl_maker | 6/2 | 0.41 | -0.49 | 1.10 | 0.90 | 50% | 117.8 | stop 4, channel 3, end 1 |
| n4_d20_10_sma200 | perpx_taker | 6/3 | 0.46 | -0.67 | 1.00 | 0.99 | 33% | 129.7 | channel 5, stop 4 |
| n4_d20_10_sma200 | perpx_maker | 6/3 | 0.46 | -0.67 | 1.00 | 0.99 | 33% | 129.7 | channel 5, stop 4 |
| n4_d20_10_sma200 | hl_taker | 6/3 | 0.46 | -0.66 | 1.00 | 1.00 | 33% | 129.8 | channel 5, stop 4 |
| n4_d20_10_sma200 | hl_maker | 6/3 | 0.46 | -0.65 | 1.00 | 1.00 | 33% | 129.9 | channel 5, stop 4 |
| n4_d55_20_sma200 | perpx_taker | 4/1 | 0.25 | 0.13 | 1.04 | 0.95 | 60% | 118.9 | channel 3, stop 2 |
| n4_d55_20_sma200 | perpx_maker | 4/1 | 0.25 | 0.14 | 1.04 | 0.96 | 60% | 118.9 | channel 3, stop 2 |
| n4_d55_20_sma200 | hl_taker | 4/1 | 0.25 | 0.14 | 1.04 | 0.96 | 60% | 119.0 | channel 3, stop 2 |
| n4_d55_20_sma200 | hl_maker | 4/1 | 0.25 | 0.14 | 1.04 | 0.96 | 60% | 119.0 | channel 3, stop 2 |

Gate as in docs/research-backlog.md; item 2 (≥ 150 trades) structurally unreachable at this frequency (pre-registered).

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

**No row passes; nothing promoted.** All 16 development rows are net positive (+0.24…+0.63 R) with small costs
(0.01–0.05 R), DD −1.7…−3.2 % and positive stress, and bull + bear regimes positive (2/3; range negative ≈ −1 R).
They fail item 2 (19–49 trades, structural at 0.35–0.9 trades/month), item 4 (t 0.84–1.55) and item 5 (strict positive
folds 16–31 %). Item 8: `n4_d55_20`, `n4_d20_10_sma200`, `n4_d55_20_sma200` qualified and were run once on untouched
2020–21: same (positive) sign, +4.5…+7.7 R, but t 0.89–1.00 < 1 on 5–9 trades → **does not replicate**. `n4_d20_10`
did not qualify (t < 1 in development).

Closest row: `n4_d20_10_sma200` HL maker — +0.63 R, t 1.55, 28 trades, 2/3 regimes, DD −3.1 %, stress +0.62; replication
+6.64 R but t 1.00 (fails).
