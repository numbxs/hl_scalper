# Experiment 2026-12-15 · H15–H17 HL-direct follow-ups of H9 (dev)

Pre-registration: docs/research-backlog.md, section 'H15–H17 — pre-registration 2026-12-15' (commit 738251c). Fee models: HL-direct only (hl_taker 0.045 %, hl_maker 0.015 % / SL 0.045 %).

## H15 — H9 BTC with funding

| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h15_h9_btc_funding | hl_taker | 241 | 0.36 | 0.377 | **0.254** | 2.13 | 62% | 3/3 | -5.4 | 0.185 | funding 0.001 R/trade; PASS |
| h15_h9_btc_funding | hl_maker | 236 | 0.35 | 0.352 | **0.285** | 2.34 | 62% | 3/3 | -5.3 | 0.244 | funding 0.001 R/trade; PASS |

Reproduction check, H9 without funding (index: hl_taker 241 trades +0.254 t 2.12; hl_maker 236 +0.284 t 2.33): hl_taker: 241 trades 0.254 t 2.12; hl_maker: 236 trades 0.284 t 2.33

## H16 — unchanged H9 rule on other perps

| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h16_ETH | hl_taker | 111 | 0.29 | 0.113 | **-0.006** | -0.04 | 31% | 1/3 | -5.6 | -0.074 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_ETH | hl_maker | 110 | 0.28 | 0.089 | **0.021** | 0.12 | 31% | 2/3 | -4.4 | -0.021 | fail: trades, expectancy, t_stat, folds, cost_stress |
| h16_SOL | hl_taker | 30 | 0.27 | 0.052 | **-0.055** | -0.17 | 11% | 1/3 | -5.2 | -0.115 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_SOL | hl_maker | 29 | 0.28 | 0.091 | **0.029** | 0.09 | 11% | 1/3 | -4.5 | -0.008 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_XRP | hl_taker | 84 | 0.17 | -0.350 | **-0.460** | -2.80 | 16% | 0/3 | -21.3 | -0.522 | fail: trades, expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| h16_XRP | hl_maker | 83 | 0.16 | -0.389 | **-0.456** | -2.80 | 15% | 0/3 | -21.2 | -0.498 | fail: trades, expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| h16_DOGE | hl_taker | 57 | 0.23 | -0.190 | **-0.303** | -1.44 | 15% | 1/3 | -12.5 | -0.439 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_DOGE | hl_maker | 56 | 0.21 | -0.246 | **-0.315** | -1.51 | 15% | 1/3 | -11.7 | -0.357 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_BNB | hl_taker | 179 | 0.27 | 0.022 | **-0.099** | -0.76 | 31% | 1/3 | -23.5 | -0.168 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| h16_BNB | hl_maker | 178 | 0.26 | 0.018 | **-0.053** | -0.40 | 33% | 1/3 | -22.3 | -0.096 | fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| h16_LINK | hl_taker | 18 | 0.28 | 0.097 | **-0.009** | -0.02 | 7% | 2/3 | -2.2 | -0.069 | fail: trades, expectancy, t_stat, folds, cost_stress |
| h16_LINK | hl_maker | 18 | 0.28 | 0.098 | **0.037** | 0.08 | 7% | 2/3 | -2.2 | 0.001 | fail: trades, expectancy, t_stat, folds |
| h16_ADA | hl_taker | 37 | 0.43 | 0.668 | **0.563** | 1.73 | 16% | 3/3 | -3.0 | 0.504 | fail: trades, t_stat, folds |
| h16_ADA | hl_maker | 36 | 0.44 | 0.716 | **0.661** | 1.98 | 16% | 3/3 | -2.8 | 0.629 | fail: trades, t_stat, folds |
| h16_AVAX | hl_taker | 40 | 0.28 | 0.084 | **-0.026** | -0.09 | 9% | 1/3 | -5.2 | -0.087 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_AVAX | hl_maker | 39 | 0.28 | 0.116 | **0.053** | 0.18 | 9% | 1/3 | -5.0 | 0.015 | fail: trades, expectancy, t_stat, regimes, folds |
| h16_LTC | hl_taker | 84 | 0.26 | -0.021 | **-0.133** | -0.71 | 20% | 1/3 | -9.8 | -0.196 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_LTC | hl_maker | 83 | 0.27 | -0.008 | **-0.074** | -0.38 | 20% | 1/3 | -8.0 | -0.113 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |

runner consistency (matches experiment.run_experiment): all rows

## H17 — pooled multi-asset

| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h17_pool_ex_btc | hl_taker | 640 | 0.26 | 0.009 | **-0.105** | -1.54 | 40% | 0/3 | -44.4 | -0.177 | cluster t -1.30, weekly-sum t -1.28; fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| h17_pool_all | hl_taker | 881 | 0.29 | 0.110 | **-0.007** | -0.12 | 51% | 2/3 | -39.1 | -0.078 | cluster t -0.10, weekly-sum t -0.09; fail: expectancy, t_stat, max_dd, cost_stress |
| h17_pool_ex_btc | hl_maker | 632 | 0.26 | 0.002 | **-0.065** | -0.94 | 38% | 1/3 | -38.8 | -0.106 | cluster t -0.79, weekly-sum t -0.78; fail: expectancy, t_stat, regimes, folds, max_dd, cost_stress |
| h17_pool_all | hl_maker | 868 | 0.29 | 0.097 | **0.030** | 0.49 | 55% | 2/3 | -31.4 | -0.011 | cluster t 0.39, weekly-sum t 0.39; fail: expectancy, t_stat, max_dd, cost_stress |

- h17_pool_ex_btc / hl_taker trades per asset: {'ETH': 111, 'SOL': 30, 'XRP': 84, 'DOGE': 57, 'BNB': 179, 'LINK': 18, 'ADA': 37, 'AVAX': 40, 'LTC': 84}
- h17_pool_all / hl_taker trades per asset: {'BTC': 241, 'ETH': 111, 'SOL': 30, 'XRP': 84, 'DOGE': 57, 'BNB': 179, 'LINK': 18, 'ADA': 37, 'AVAX': 40, 'LTC': 84}
- h17_pool_ex_btc / hl_maker trades per asset: {'ETH': 110, 'SOL': 29, 'XRP': 83, 'DOGE': 56, 'BNB': 178, 'LINK': 18, 'ADA': 36, 'AVAX': 39, 'LTC': 83}
- h17_pool_all / hl_maker trades per asset: {'BTC': 236, 'ETH': 110, 'SOL': 29, 'XRP': 83, 'DOGE': 56, 'BNB': 178, 'LINK': 18, 'ADA': 36, 'AVAX': 39, 'LTC': 83}

## DSR / Bonferroni (H13 definitions, development rows)

N after the development rows = 88 (experiment, variant) trials; Bonferroni one-sided 5 % t = 3.25. After the replication
rows (2 more (experiment, variant) pairs) N = 90, Bonferroni t = 3.26. Primary V is still dominated by the degenerate
H1 `book_4h_1d` trial (SR0 ≈ 16–22), so the disclosed post-hoc V from trials with ≥ 30 trades is shown too.

| variant | fee model | T | SR̂/trade | PSR(0) | SR0 primary | DSR primary | SR0 (≥30) | DSR (≥30) |
|---|---|---|---|---|---|---|---|---|
| h15_h9_btc_funding | hl_taker | 241 | 0.137 | 0.987 | 16.16 | 0.000 | 0.344 | 0.0004 |
| h15_h9_btc_funding | hl_maker | 236 | 0.152 | 0.993 | 21.61 | 0.000 | 0.359 | 0.0004 |
| h16_ETH | hl_taker | 111 | −0.004 | 0.485 | 16.16 | 0.000 | 0.344 | 0.0001 |
| h16_ETH | hl_maker | 110 | 0.012 | 0.548 | 21.61 | 0.000 | 0.359 | 0.0001 |
| h16_SOL | hl_taker | 30 | −0.030 | 0.436 | 16.16 | 0.000 | 0.344 | 0.024 |
| h16_SOL | hl_maker | 29 | 0.016 | 0.534 | 21.61 | 0.000 | 0.359 | 0.033 |
| h16_XRP | hl_taker | 84 | −0.305 | 0.015 | 16.16 | 0.000 | 0.344 | 0.000 |
| h16_XRP | hl_maker | 83 | −0.307 | 0.016 | 21.61 | 0.000 | 0.359 | 0.000 |
| h16_DOGE | hl_taker | 57 | −0.191 | 0.105 | 16.16 | 0.000 | 0.344 | 0.0002 |
| h16_DOGE | hl_maker | 56 | −0.202 | 0.099 | 21.61 | 0.000 | 0.359 | 0.0002 |
| h16_BNB | hl_taker | 179 | −0.057 | 0.230 | 16.16 | 0.000 | 0.344 | 0.000 |
| h16_BNB | hl_maker | 178 | −0.030 | 0.347 | 21.61 | 0.000 | 0.359 | 0.000 |
| h16_LINK | hl_taker | 18 | −0.005 | 0.492 | 16.16 | 0.000 | 0.344 | 0.076 |
| h16_LINK | hl_maker | 18 | 0.020 | 0.533 | 21.61 | 0.000 | 0.359 | 0.079 |
| h16_ADA | hl_taker | 37 | 0.285 | 0.963 | 16.16 | 0.000 | 0.344 | 0.355 |
| h16_ADA | hl_maker | 36 | 0.330 | 0.979 | 21.61 | 0.000 | 0.359 | 0.427 |
| h16_AVAX | hl_taker | 40 | −0.014 | 0.465 | 16.16 | 0.000 | 0.344 | 0.013 |
| h16_AVAX | hl_maker | 39 | 0.029 | 0.571 | 21.61 | 0.000 | 0.359 | 0.019 |
| h16_LTC | hl_taker | 84 | −0.077 | 0.250 | 16.16 | 0.000 | 0.344 | 0.0001 |
| h16_LTC | hl_maker | 83 | −0.042 | 0.354 | 21.61 | 0.000 | 0.359 | 0.0002 |
| h17_pool_ex_btc | hl_taker | 640 | −0.061 | 0.068 | 16.16 | 0.000 | 0.344 | 0.000 |
| h17_pool_all | hl_taker | 881 | −0.004 | 0.452 | 16.16 | 0.000 | 0.344 | 0.000 |
| h17_pool_ex_btc | hl_maker | 632 | −0.038 | 0.178 | 21.61 | 0.000 | 0.359 | 0.000 |
| h17_pool_all | hl_maker | 868 | 0.017 | 0.688 | 21.61 | 0.000 | 0.359 | 0.000 |

No row reaches DSR ≥ 0.95; no row reaches the Bonferroni t.

## Verdict

- **H15** (H9 + funding): funding changes H9 by ≈ +0.001 R/trade (longs and shorts roughly offset). Passes items 1–7 on
  HL fees like H9; 2019-12-31 → 2021-12-31 replication keeps the sign with t ≥ 1 (+0.49 t 1.26 / +0.61 t 1.53, 26–27 trades).
  DSR ≈ 0.0004 (≥ 30-trade V). Same status as H9: candidate, not promoted.
- **H16**: the unchanged H9 rule does **not** generalise. 7 of 9 assets are negative or ≈ 0 on both fee models; ADA is
  positive (+0.56 t 1.73 / +0.66 t 1.98, 36–37 trades) but fails items 2 and 5, and its 2020–21 replication produced
  **1 trade (−1.11 R)** → not replicated. Most raw ADA signals are skipped because the structure stop is wider than the
  1 % SL cap (median raw stop ≈ 2.8 % on ADA).
- **H17**: pooling does not help. Ex-BTC pool −0.105 R (t −1.54) / −0.065 R (t −0.94); all-asset pool −0.007 / +0.030 R
  (t −0.12 / 0.49); pooled max DD −31…−44 %. No pooled row passes.
- Nothing new is promoted. H9 remains the only candidate, on BTC only.

Process notes: the first replication invocation crashed on a file-name bug (alt replication files are `*_untouched`)
after H15's replication numbers were printed and before ADA was loaded; the bug was fixed and the stage re-run, giving
the same H15 numbers. No parameter or rule changed after seeing results.
