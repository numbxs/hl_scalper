# Experiment 2026-12-15 · N5 Nobitex reruns at VIP2 fees

Pre-registered 2026-12-15 in docs/research-backlog.md (N5 — pre-registration 2026-12-15) before any N5 P&L computation. Runner scripts/run_n5.py. **Development period only (2020-01 → 2025-06); the Nobitex holdout 2025-07 → 2026-12 was spent by N4 and is not re-run, so every result here is in-sample / exploratory and gate item 8 cannot be met.**

Costs: VIP2 (BTCIRT maker 0.15 % / taker 0.19 %; BTCUSDT maker 0.09 % / taker 0.11 %; https://nobitex.ir/pricing/, GET https://apiv2.nobitex.ir/v2/options, 2026-12-15). All other costs as N1–N4 (frozen half-spread + 2 bp, stop +5 bp, margin extension / pool share, 2× cap). Stress = all costs × 1.5.

+folds: N1/N3 as in the original runs (folds with ≥ 1 trade); N4 strict (all folds). 'strict +folds' counts all folds.

## N1 at VIP2 (N5_N1_vip2)

| variant | market | costs | trades | gross R | base net R | **VIP2 net R** | t | +folds | strict +folds | regimes+ | max DD % | stress R | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N1_trail_spot | BTCIRT | nobitex_vip2_taker | 693 | 0.217 | -0.103 | **-0.026** | -0.39 | 35% | 35% | 1/3 | -23.5 | -0.192 | 0.243 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_spot | BTCIRT | nobitex_vip2_maker | 690 | 0.207 | -0.113 | **-0.011** | -0.16 | 38% | 38% | 1/3 | -21.4 | -0.148 | 0.218 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCIRT | nobitex_vip2_taker | 1171 | 0.079 | -0.264 | **-0.191** | -4.18 | 27% | 27% | 0/3 | -70.3 | -0.365 | 0.270 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCIRT | nobitex_vip2_maker | 1169 | 0.064 | -0.279 | **-0.182** | -3.97 | 29% | 29% | 0/3 | -68.9 | -0.330 | 0.246 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCIRT | nobitex_vip2_taker | 693 | 0.115 | -0.205 | **-0.128** | -2.51 | 32% | 32% | 1/3 | -38.0 | -0.287 | 0.243 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCIRT | nobitex_vip2_maker | 690 | 0.110 | -0.209 | **-0.102** | -1.98 | 32% | 32% | 1/3 | -32.9 | -0.233 | 0.213 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCIRT | nobitex_vip2_taker | 1172 | 0.018 | -0.324 | **-0.252** | -7.01 | 23% | 23% | 0/3 | -77.6 | -0.420 | 0.269 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCIRT | nobitex_vip2_maker | 1169 | 0.007 | -0.335 | **-0.234** | -6.47 | 24% | 24% | 0/3 | -75.3 | -0.376 | 0.241 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_spot | BTCUSDT | nobitex_vip2_taker | 753 | 0.086 | -0.105 | **-0.075** | -1.07 | 27% | 27% | 1/3 | -39.7 | -0.213 | 0.161 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_spot | BTCUSDT | nobitex_vip2_maker | 736 | 0.068 | -0.099 | **-0.077** | -1.10 | 35% | 35% | 1/3 | -33.9 | -0.184 | 0.145 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCUSDT | nobitex_vip2_taker | 1376 | 0.003 | -0.222 | **-0.193** | -3.99 | 26% | 26% | 0/3 | -79.0 | -0.343 | 0.196 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCUSDT | nobitex_vip2_maker | 1355 | -0.038 | -0.239 | **-0.218** | -4.61 | 29% | 29% | 0/3 | -78.9 | -0.340 | 0.180 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCUSDT | nobitex_vip2_taker | 754 | -0.005 | -0.195 | **-0.166** | -3.28 | 23% | 23% | 1/3 | -49.1 | -0.300 | 0.161 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCUSDT | nobitex_vip2_maker | 738 | -0.019 | -0.181 | **-0.161** | -3.17 | 26% | 26% | 0/3 | -45.7 | -0.261 | 0.142 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCUSDT | nobitex_vip2_taker | 1377 | -0.053 | -0.277 | **-0.248** | -7.02 | 15% | 15% | 0/3 | -82.9 | -0.394 | 0.195 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCUSDT | nobitex_vip2_maker | 1358 | -0.085 | -0.282 | **-0.262** | -7.44 | 17% | 17% | 0/3 | -83.6 | -0.378 | 0.177 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |

## N3 at VIP2 (N5_N3_vip2)

| variant | market | costs | trades | gross R | base net R | **VIP2 net R** | t | +folds | strict +folds | regimes+ | max DD % | stress R | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N3_book_wd_spot | BTCIRT | nobitex_vip2_taker | 340 | 0.239 | -0.438 | **-0.275** | -2.65 | 40% | 36% | 0/3 | -38.5 | -0.621 | 0.514 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_spot | BTCIRT | nobitex_vip2_maker | 335 | 0.152 | -0.530 | **-0.295** | -2.83 | 35% | 32% | 0/3 | -39.6 | -0.561 | 0.447 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCIRT | nobitex_vip2_taker | 500 | 0.152 | -0.578 | **-0.415** | -4.98 | 29% | 29% | 0/3 | -65.8 | -0.814 | 0.567 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCIRT | nobitex_vip2_maker | 492 | 0.101 | -0.628 | **-0.396** | -4.71 | 33% | 33% | 0/3 | -63.3 | -0.686 | 0.497 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_spot | BTCUSDT | nobitex_vip2_taker | 300 | -0.026 | -0.389 | **-0.334** | -3.23 | 28% | 24% | 0/3 | -41.7 | -0.586 | 0.307 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_spot | BTCUSDT | nobitex_vip2_maker | 275 | -0.014 | -0.324 | **-0.286** | -2.61 | 28% | 24% | 0/3 | -33.6 | -0.470 | 0.272 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCUSDT | nobitex_vip2_taker | 500 | -0.052 | -0.478 | **-0.420** | -5.29 | 26% | 24% | 0/3 | -66.8 | -0.703 | 0.368 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCUSDT | nobitex_vip2_maker | 468 | -0.061 | -0.430 | **-0.390** | -4.75 | 28% | 26% | 0/3 | -61.3 | -0.604 | 0.329 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |

## N4 at VIP2 (N5_N4_vip2)

| variant | market | costs | trades | gross R | base net R | **VIP2 net R** | t | +folds | strict +folds | regimes+ | max DD % | stress R | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| n4_d20_10 | BTCIRT | nobitex_vip2_taker | 28 | 2.815 | 2.738 | **2.757** | 2.37 | 24% | 24% | 1/3 | -2.0 | 2.721 | 0.059 | fail: trades, regimes, folds |
| n4_d20_10 | BTCIRT | nobitex_vip2_maker | 29 | 2.677 | 2.600 | **2.624** | 2.34 | 24% | 24% | 1/3 | -2.0 | 2.593 | 0.053 | fail: trades, regimes, folds |
| n4_d55_20 | BTCIRT | nobitex_vip2_taker | 16 | 7.585 | 7.493 | **7.515** | 1.51 | 8% | 8% | 1/3 | -1.3 | 7.473 | 0.070 | fail: trades, t_stat, regimes, folds |
| n4_d55_20 | BTCIRT | nobitex_vip2_maker | 15 | 9.022 | 8.925 | **8.954** | 1.47 | 8% | 8% | 1/3 | -1.3 | 8.914 | 0.067 | fail: trades, t_stat, regimes, folds |
| n4_d20_10_sma200 | BTCIRT | nobitex_vip2_taker | 25 | 2.787 | 2.707 | **2.726** | 2.19 | 20% | 20% | 1/3 | -1.1 | 2.689 | 0.061 | fail: trades, regimes, folds |
| n4_d20_10_sma200 | BTCIRT | nobitex_vip2_maker | 26 | 2.632 | 2.552 | **2.577** | 2.16 | 20% | 20% | 1/3 | -1.1 | 2.545 | 0.055 | fail: trades, regimes, folds |
| n4_d55_20_sma200 | BTCIRT | nobitex_vip2_taker | 14 | 8.724 | 8.627 | **8.651** | 1.53 | 8% | 8% | 1/3 | -1.3 | 8.606 | 0.073 | fail: trades, t_stat, regimes, folds |
| n4_d55_20_sma200 | BTCIRT | nobitex_vip2_maker | 13 | 10.470 | 10.368 | **10.398** | 1.49 | 8% | 8% | 1/3 | -1.3 | 10.356 | 0.072 | fail: trades, t_stat, regimes, folds |
| n4_d20_10 | BTCUSDT | nobitex_vip2_taker | 29 | 3.385 | 3.342 | **3.349** | 1.47 | 21% | 21% | 2/3 | -3.5 | 3.323 | 0.036 | fail: trades, t_stat, folds |
| n4_d20_10 | BTCUSDT | nobitex_vip2_maker | 30 | 3.194 | 3.156 | **3.161** | 1.43 | 18% | 18% | 2/3 | -3.5 | 3.140 | 0.032 | fail: trades, t_stat, folds |
| n4_d55_20 | BTCUSDT | nobitex_vip2_taker | 15 | 5.262 | 5.214 | **5.222** | 1.41 | 15% | 15% | 1/3 | -0.7 | 5.193 | 0.041 | fail: trades, t_stat, regimes, folds |
| n4_d55_20 | BTCUSDT | nobitex_vip2_maker | 15 | 5.275 | 5.232 | **5.238** | 1.41 | 15% | 15% | 1/3 | -0.7 | 5.214 | 0.038 | fail: trades, t_stat, regimes, folds |
| n4_d20_10_sma200 | BTCUSDT | nobitex_vip2_taker | 20 | 4.773 | 4.727 | **4.734** | 1.45 | 18% | 18% | 2/3 | -0.8 | 4.707 | 0.039 | fail: trades, t_stat, folds |
| n4_d20_10_sma200 | BTCUSDT | nobitex_vip2_maker | 20 | 4.714 | 4.673 | **4.679** | 1.43 | 17% | 17% | 2/3 | -0.8 | 4.656 | 0.035 | fail: trades, t_stat, folds |
| n4_d55_20_sma200 | BTCUSDT | nobitex_vip2_taker | 14 | 5.380 | 5.331 | **5.338** | 1.34 | 12% | 12% | 1/3 | -1.2 | 5.309 | 0.041 | fail: trades, t_stat, regimes, folds |
| n4_d55_20_sma200 | BTCUSDT | nobitex_vip2_maker | 14 | 5.387 | 5.343 | **5.349** | 1.34 | 12% | 12% | 1/3 | -1.2 | 5.324 | 0.038 | fail: trades, t_stat, regimes, folds |

## Multiple testing: Deflated Sharpe and Bonferroni (H13 helpers, reporting only)

Index after N5: **96 (experiment, variant) trials / 284 rows**; Bonferroni one-sided t threshold **3.28**. DSR rule (H13): ≥ 0.95. V = variance of trial per-trade Sharpes of the same side (primary, min 2 trades; trials at the same fee model plus Nobitex rows of the same side, base and VIP2); DSR (V ≥30) = post-hoc V from trials with ≥ 30 trades (as disclosed in H13).

| experiment | variant | costs | T | mean R | SR/trade | t | PSR(0) | SR0 | **DSR** | DSR (V ≥30) | t ≥ Bonferroni |
|---|---|---|---|---|---|---|---|---|---|---|---|
| N5_N1_vip2 | N1_trail_spot@BTCIRT | nobitex_vip2_taker | 693 | -0.026 | -0.015 | -0.39 | 0.350 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_spot@BTCIRT | nobitex_vip2_maker | 690 | -0.011 | -0.006 | -0.16 | 0.437 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_margin@BTCIRT | nobitex_vip2_taker | 1171 | -0.191 | -0.122 | -4.18 | 0.000 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_margin@BTCIRT | nobitex_vip2_maker | 1169 | -0.182 | -0.116 | -3.97 | 0.000 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_spot@BTCIRT | nobitex_vip2_taker | 693 | -0.128 | -0.095 | -2.51 | 0.009 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_spot@BTCIRT | nobitex_vip2_maker | 690 | -0.102 | -0.076 | -1.98 | 0.029 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_margin@BTCIRT | nobitex_vip2_taker | 1172 | -0.252 | -0.205 | -7.01 | 0.000 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_margin@BTCIRT | nobitex_vip2_maker | 1169 | -0.234 | -0.189 | -6.47 | 0.000 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_spot@BTCUSDT | nobitex_vip2_taker | 753 | -0.075 | -0.039 | -1.07 | 0.161 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_spot@BTCUSDT | nobitex_vip2_maker | 736 | -0.077 | -0.041 | -1.10 | 0.154 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_margin@BTCUSDT | nobitex_vip2_taker | 1376 | -0.193 | -0.108 | -3.99 | 0.001 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_trail_margin@BTCUSDT | nobitex_vip2_maker | 1355 | -0.218 | -0.125 | -4.61 | 0.000 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_spot@BTCUSDT | nobitex_vip2_taker | 754 | -0.166 | -0.119 | -3.28 | 0.002 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_spot@BTCUSDT | nobitex_vip2_maker | 738 | -0.161 | -0.117 | -3.17 | 0.002 | 0.804 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_margin@BTCUSDT | nobitex_vip2_taker | 1377 | -0.248 | -0.189 | -7.02 | 0.000 | 0.810 | **0.000** | 0.000 | no |
| N5_N1_vip2 | N1_partial_margin@BTCUSDT | nobitex_vip2_maker | 1358 | -0.262 | -0.202 | -7.44 | 0.000 | 0.804 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_spot@BTCIRT | nobitex_vip2_taker | 340 | -0.275 | -0.144 | -2.65 | 0.006 | 0.810 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_spot@BTCIRT | nobitex_vip2_maker | 335 | -0.295 | -0.155 | -2.83 | 0.004 | 0.804 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_margin@BTCIRT | nobitex_vip2_taker | 500 | -0.415 | -0.223 | -4.98 | 0.000 | 0.810 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_margin@BTCIRT | nobitex_vip2_maker | 492 | -0.396 | -0.212 | -4.71 | 0.000 | 0.804 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_spot@BTCUSDT | nobitex_vip2_taker | 300 | -0.334 | -0.187 | -3.23 | 0.002 | 0.810 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_spot@BTCUSDT | nobitex_vip2_maker | 275 | -0.286 | -0.157 | -2.61 | 0.008 | 0.804 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_margin@BTCUSDT | nobitex_vip2_taker | 500 | -0.420 | -0.237 | -5.29 | 0.000 | 0.810 | **0.000** | 0.000 | no |
| N5_N3_vip2 | N3_book_wd_margin@BTCUSDT | nobitex_vip2_maker | 468 | -0.390 | -0.219 | -4.75 | 0.000 | 0.804 | **0.000** | 0.000 | no |
| N5_N4_vip2 | n4_d20_10@BTCIRT | nobitex_vip2_taker | 28 | 2.757 | 0.448 | 2.37 | 1.000 | 0.810 | **0.001** | 0.987 | no |
| N5_N4_vip2 | n4_d20_10@BTCIRT | nobitex_vip2_maker | 29 | 2.624 | 0.434 | 2.34 | 1.000 | 0.804 | **0.001** | 0.777 | no |
| N5_N4_vip2 | n4_d55_20@BTCIRT | nobitex_vip2_taker | 16 | 7.515 | 0.377 | 1.51 | 0.997 | 0.810 | **0.001** | 0.911 | no |
| N5_N4_vip2 | n4_d55_20@BTCIRT | nobitex_vip2_maker | 15 | 8.954 | 0.380 | 1.47 | 0.998 | 0.804 | **0.001** | 0.594 | no |
| N5_N4_vip2 | n4_d20_10_sma200@BTCIRT | nobitex_vip2_taker | 25 | 2.726 | 0.438 | 2.19 | 1.000 | 0.810 | **0.001** | 0.978 | no |
| N5_N4_vip2 | n4_d20_10_sma200@BTCIRT | nobitex_vip2_maker | 26 | 2.577 | 0.423 | 2.16 | 1.000 | 0.804 | **0.001** | 0.733 | no |
| N5_N4_vip2 | n4_d55_20_sma200@BTCIRT | nobitex_vip2_taker | 14 | 8.651 | 0.409 | 1.53 | 0.997 | 0.810 | **0.003** | 0.927 | no |
| N5_N4_vip2 | n4_d55_20_sma200@BTCIRT | nobitex_vip2_maker | 13 | 10.398 | 0.414 | 1.49 | 0.997 | 0.804 | **0.004** | 0.673 | no |
| N5_N4_vip2 | n4_d20_10@BTCUSDT | nobitex_vip2_taker | 29 | 3.349 | 0.272 | 1.47 | 1.000 | 0.810 | **0.000** | 0.849 | no |
| N5_N4_vip2 | n4_d20_10@BTCUSDT | nobitex_vip2_maker | 30 | 3.161 | 0.261 | 1.43 | 1.000 | 0.804 | **0.000** | 0.126 | no |
| N5_N4_vip2 | n4_d55_20@BTCUSDT | nobitex_vip2_taker | 15 | 5.222 | 0.363 | 1.41 | 0.999 | 0.810 | **0.000** | 0.926 | no |
| N5_N4_vip2 | n4_d55_20@BTCUSDT | nobitex_vip2_maker | 15 | 5.238 | 0.365 | 1.41 | 0.999 | 0.804 | **0.000** | 0.556 | no |
| N5_N4_vip2 | n4_d20_10_sma200@BTCUSDT | nobitex_vip2_taker | 20 | 4.734 | 0.324 | 1.45 | 1.000 | 0.810 | **0.000** | 0.919 | no |
| N5_N4_vip2 | n4_d20_10_sma200@BTCUSDT | nobitex_vip2_maker | 20 | 4.679 | 0.320 | 1.43 | 1.000 | 0.804 | **0.000** | 0.381 | no |
| N5_N4_vip2 | n4_d55_20_sma200@BTCUSDT | nobitex_vip2_taker | 14 | 5.338 | 0.358 | 1.34 | 0.997 | 0.810 | **0.000** | 0.897 | no |
| N5_N4_vip2 | n4_d55_20_sma200@BTCUSDT | nobitex_vip2_maker | 14 | 5.349 | 0.359 | 1.34 | 0.997 | 0.804 | **0.000** | 0.532 | no |

## N2 lead-lag trigger re-check at VIP2 costs (saved measurement, data/nobitex/leadlag.json, 2026-12-10)

| market | catch-up 5 min after ≥0.3 % move | ≥0.5 % move | VIP2 taker RT (fees + spread + slippage) | VIP2 maker RT (fees only) | trigger |
|---|---|---|---|---|---|
| BTCIRT | 0.125 % | 0.197 % | 0.460 % | 0.300 % | not met |
| BTCUSDT | 0.101 % | 0.136 % | 0.313 % | 0.180 % | not met |

The pre-registered step-1 trigger is not met, so step 2 (a strategy test) is not run. Even a maker-only round trip is above the catch-up.

## Verdict

Reproduction: the base-tier rerun with this runner matched all 40 original N1/N3/N4 development rows (trades, net R, t).
**No N5 row passes the promotion gate. N5 is rejected; nothing promoted.** Development period only (2020-01 → 2025-06); the
Nobitex holdout 2025-07 → 2026-12 is spent, so these results are in-sample / exploratory.

- N1: all 16 rows negative (best BTCIRT trail spot maker −0.011 R, t −0.16). VIP2 lowers cost by ≈ 0.07–0.10 R on BTCIRT, not enough.
- N3 (H9 on Nobitex): all 8 rows −0.275…−0.420 R.
- N4 daily trend: positive (+2.58…+10.40 R) but 13–30 trades, strict positive folds 8–24 %; fails items 2 and 5 (and item 8).
- DSR: primary ≤ 0.004; post-hoc (V from ≥ 30-trade trials) up to 0.987 for N4 BTCIRT n4_d20_10 taker, which fails items 2, 5, 8 and has t 2.37 < Bonferroni 3.28 (N = 96).
