# Experiment 2026-12-10 · N1_nobitex_swing_trend

**Family:** nobitex: swing trend 1h/4h  
**Hypothesis:** Murphy 4h trend filter + 1h pullback/breakout entries with ATR stops and trailing / partial exits are net positive on Nobitex costs.

Pre-registered 2026-12-10 in docs/research-backlog.md (commit 9303e9b) before any run; parameters unchanged.
Window: development; per market start/end below; consecutive 30-day folds; regime of a fold = market return > +5 % bull, < −5 % bear, else range (in the market's own quote currency).

Costs: base fee tier (BTCIRT 0.25 % maker / 0.25 % taker; BTCUSDT 0.10 % / 0.13 %), taker fills pay the sampled half-spread + 2 bp (stops +5 bp); maker = post-only at the signal close for one bar, fills only on trade-through; margin adds the extension fee (0.05 %/day of the delegated value, per started 8 h, assumed always charged) and the 0.5 %/extension-day pool share of profits; leverage cap 2×, risk 0.5 % of equity per 1 R, spot notional ≤ 1× equity. Stress = all costs × 1.5.

- BTCIRT: window 2020-01-01 → 2025-06-30; sampled half-spread 2.01 bp (median of n=54 order-book snapshots / 2, 2026-12-10, frozen); buy & hold over the window +9605 %
- BTCUSDT: window 2020-01-01 → 2025-06-30; sampled half-spread 2.64 bp (median of n=55 order-book snapshots / 2, 2026-12-10, frozen); buy & hold over the window +1357 %

## Results

| variant | market | costs | trades | /day | L/S | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed % | avg SL % | avg hold h | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N1_trail_spot | BTCIRT | nobitex_taker | 693 | 0.347 | 693/0 | 0.32 | 0.217 | **-0.103** | -1.55 | 35% | 1/3 | -38.9 | -0.308 | 0 | 1.83 | 26 | 0.320 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_spot | BTCIRT | nobitex_maker | 690 | 0.346 | 690/0 | 0.31 | 0.207 | **-0.113** | -1.68 | 32% | 1/3 | -41.0 | -0.302 | 5 | 1.83 | 26 | 0.320 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCIRT | nobitex_taker | 1171 | 0.587 | 693/478 | 0.27 | 0.079 | **-0.264** | -5.77 | 23% | 0/3 | -79.8 | -0.474 | 0 | 2.02 | 25 | 0.343 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCIRT | nobitex_maker | 1169 | 0.586 | 690/479 | 0.27 | 0.064 | **-0.279** | -6.09 | 21% | 0/3 | -81.7 | -0.475 | 4 | 2.01 | 24 | 0.343 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCIRT | nobitex_taker | 693 | 0.347 | 693/0 | 0.35 | 0.115 | **-0.205** | -4.02 | 29% | 0/3 | -51.7 | -0.403 | 0 | 1.83 | 26 | 0.320 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCIRT | nobitex_maker | 690 | 0.346 | 690/0 | 0.36 | 0.110 | **-0.209** | -4.07 | 23% | 0/3 | -52.7 | -0.393 | 5 | 1.83 | 26 | 0.320 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCIRT | nobitex_taker | 1172 | 0.587 | 693/479 | 0.32 | 0.018 | **-0.324** | -9.03 | 12% | 0/3 | -85.4 | -0.529 | 0 | 2.02 | 25 | 0.342 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCIRT | nobitex_maker | 1169 | 0.586 | 690/479 | 0.32 | 0.007 | **-0.335** | -9.28 | 15% | 0/3 | -86.2 | -0.526 | 4 | 2.01 | 24 | 0.342 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_spot | BTCUSDT | nobitex_taker | 753 | 0.377 | 753/0 | 0.29 | 0.086 | **-0.105** | -1.49 | 26% | 1/3 | -44.1 | -0.257 | 0 | 1.66 | 20 | 0.190 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_spot | BTCUSDT | nobitex_maker | 736 | 0.369 | 736/0 | 0.30 | 0.068 | **-0.099** | -1.42 | 33% | 1/3 | -37.4 | -0.217 | 12 | 1.66 | 20 | 0.166 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCUSDT | nobitex_taker | 1376 | 0.690 | 753/623 | 0.27 | 0.003 | **-0.222** | -4.59 | 24% | 0/3 | -82.4 | -0.386 | 0 | 1.76 | 20 | 0.225 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_trail_margin | BTCUSDT | nobitex_maker | 1355 | 0.679 | 736/619 | 0.27 | -0.038 | **-0.239** | -5.06 | 26% | 0/3 | -81.5 | -0.373 | 12 | 1.77 | 19 | 0.201 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCUSDT | nobitex_taker | 754 | 0.378 | 754/0 | 0.33 | -0.005 | **-0.195** | -3.86 | 21% | 0/3 | -53.8 | -0.343 | 0 | 1.66 | 20 | 0.190 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_spot | BTCUSDT | nobitex_maker | 738 | 0.370 | 738/0 | 0.33 | -0.019 | **-0.181** | -3.57 | 24% | 0/3 | -49.7 | -0.292 | 12 | 1.66 | 20 | 0.163 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCUSDT | nobitex_taker | 1377 | 0.690 | 754/623 | 0.31 | -0.053 | **-0.277** | -7.84 | 15% | 0/3 | -85.9 | -0.437 | 0 | 1.76 | 19 | 0.224 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N1_partial_margin | BTCUSDT | nobitex_maker | 1358 | 0.681 | 738/620 | 0.31 | -0.085 | **-0.282** | -8.00 | 14% | 0/3 | -85.7 | -0.409 | 12 | 1.77 | 19 | 0.197 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |

## Regime split (net R per trade)

| variant | market | costs | bull | bear | range |
|---|---|---|---|---|---|
| N1_trail_spot | BTCIRT | nobitex_taker | 0.062 | -0.723 | -0.321 |
| N1_trail_spot | BTCIRT | nobitex_maker | 0.051 | -0.754 | -0.319 |
| N1_trail_margin | BTCIRT | nobitex_taker | -0.158 | -0.365 | -0.434 |
| N1_trail_margin | BTCIRT | nobitex_maker | -0.170 | -0.385 | -0.453 |
| N1_partial_spot | BTCIRT | nobitex_taker | -0.074 | -0.710 | -0.371 |
| N1_partial_spot | BTCIRT | nobitex_maker | -0.084 | -0.709 | -0.363 |
| N1_partial_margin | BTCIRT | nobitex_taker | -0.257 | -0.383 | -0.441 |
| N1_partial_margin | BTCIRT | nobitex_maker | -0.267 | -0.389 | -0.460 |
| N1_trail_spot | BTCUSDT | nobitex_taker | 0.120 | -0.644 | -0.289 |
| N1_trail_spot | BTCUSDT | nobitex_maker | 0.102 | -0.572 | -0.297 |
| N1_trail_margin | BTCUSDT | nobitex_taker | -0.082 | -0.287 | -0.364 |
| N1_trail_margin | BTCUSDT | nobitex_maker | -0.115 | -0.293 | -0.374 |
| N1_partial_spot | BTCUSDT | nobitex_taker | -0.021 | -0.654 | -0.310 |
| N1_partial_spot | BTCUSDT | nobitex_maker | -0.021 | -0.591 | -0.320 |
| N1_partial_margin | BTCUSDT | nobitex_taker | -0.185 | -0.329 | -0.360 |
| N1_partial_margin | BTCUSDT | nobitex_maker | -0.202 | -0.317 | -0.369 |

Gate: ≥150 trades, net expectancy ≥ +0.10 R, t ≥ 2, ≥ 2 of 3 regimes positive, > 50 % folds positive, max DD ≤ 20 %, stress expectancy ≥ 0, parameters fixed before the run; holdout: same sign, t ≥ 1.
Multiple testing: 24 rows in this batch.
