# Experiment 2026-12-10 · N3_nobitex_book_weekdays

**Family:** nobitex: H9 candidate on Nobitex costs  
**Hypothesis:** The H9 candidate (book 1h/4h, weekdays) keeps a positive net expectancy on Nobitex spot / margin costs.

Pre-registered 2026-12-10 in docs/research-backlog.md (commit 9303e9b) before any run; parameters unchanged.
Window: development; per market start/end below; consecutive 30-day folds; regime of a fold = market return > +5 % bull, < −5 % bear, else range (in the market's own quote currency).

Costs: base fee tier (BTCIRT 0.25 % maker / 0.25 % taker; BTCUSDT 0.10 % / 0.13 %), taker fills pay the sampled half-spread + 2 bp (stops +5 bp); maker = post-only at the signal close for one bar, fills only on trade-through; margin adds the extension fee (0.05 %/day of the delegated value, per started 8 h, assumed always charged) and the 0.5 %/extension-day pool share of profits; leverage cap 2×, risk 0.5 % of equity per 1 R, spot notional ≤ 1× equity. Stress = all costs × 1.5.

- BTCIRT: window 2020-01-01 → 2025-06-30; sampled half-spread 2.01 bp (median of n=54 order-book snapshots / 2, 2026-12-10, frozen); buy & hold over the window +9605 %
- BTCUSDT: window 2020-01-01 → 2025-06-30; sampled half-spread 2.64 bp (median of n=55 order-book snapshots / 2, 2026-12-10, frozen); buy & hold over the window +1357 %

## Results

| variant | market | costs | trades | /day | L/S | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | missed % | avg SL % | avg hold h | cost R | gate |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| N3_book_wd_spot | BTCIRT | nobitex_taker | 340 | 0.170 | 340/0 | 0.34 | 0.239 | **-0.438** | -4.21 | 32% | 0/3 | -52.6 | -0.865 | 0 | 0.78 | 15 | 0.677 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_spot | BTCIRT | nobitex_maker | 335 | 0.168 | 335/0 | 0.31 | 0.152 | **-0.530** | -5.14 | 28% | 0/3 | -58.9 | -0.912 | 6 | 0.77 | 14 | 0.681 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCIRT | nobitex_taker | 500 | 0.251 | 340/160 | 0.32 | 0.152 | **-0.578** | -6.90 | 23% | 0/3 | -77.1 | -1.057 | 0 | 0.78 | 15 | 0.730 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCIRT | nobitex_maker | 492 | 0.247 | 335/157 | 0.30 | 0.101 | **-0.628** | -7.55 | 21% | 0/3 | -79.3 | -1.035 | 6 | 0.77 | 14 | 0.729 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_spot | BTCUSDT | nobitex_taker | 300 | 0.150 | 300/0 | 0.28 | -0.026 | **-0.389** | -3.77 | 28% | 0/3 | -46.3 | -0.669 | 0 | 0.76 | 13 | 0.363 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_spot | BTCUSDT | nobitex_maker | 275 | 0.138 | 275/0 | 0.29 | -0.014 | **-0.324** | -2.94 | 26% | 0/3 | -36.8 | -0.527 | 16 | 0.76 | 13 | 0.310 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCUSDT | nobitex_taker | 500 | 0.251 | 300/200 | 0.27 | -0.052 | **-0.478** | -6.01 | 25% | 0/3 | -71.2 | -0.789 | 0 | 0.75 | 14 | 0.425 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| N3_book_wd_margin | BTCUSDT | nobitex_maker | 468 | 0.235 | 275/193 | 0.27 | -0.061 | **-0.430** | -5.21 | 25% | 0/3 | -64.6 | -0.663 | 16 | 0.75 | 13 | 0.368 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |

## Regime split (net R per trade)

| variant | market | costs | bull | bear | range |
|---|---|---|---|---|---|
| N3_book_wd_spot | BTCIRT | nobitex_taker | -0.248 | -1.254 | -0.560 |
| N3_book_wd_spot | BTCIRT | nobitex_maker | -0.372 | -1.110 | -0.686 |
| N3_book_wd_margin | BTCIRT | nobitex_taker | -0.435 | -0.803 | -0.647 |
| N3_book_wd_margin | BTCIRT | nobitex_maker | -0.542 | -0.719 | -0.705 |
| N3_book_wd_spot | BTCUSDT | nobitex_taker | -0.194 | -1.088 | -0.504 |
| N3_book_wd_spot | BTCUSDT | nobitex_maker | -0.141 | -1.016 | -0.398 |
| N3_book_wd_margin | BTCUSDT | nobitex_taker | -0.415 | -0.771 | -0.331 |
| N3_book_wd_margin | BTCUSDT | nobitex_maker | -0.357 | -0.662 | -0.363 |

Gate: ≥150 trades, net expectancy ≥ +0.10 R, t ≥ 2, ≥ 2 of 3 regimes positive, > 50 % folds positive, max DD ≤ 20 %, stress expectancy ≥ 0, parameters fixed before the run; holdout: same sign, t ≥ 1.
Multiple testing: 24 rows in this batch.
