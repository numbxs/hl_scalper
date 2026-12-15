# Experiment 2026-12-15 · H15–H17 HL-direct follow-ups of H9 (repl)

Pre-registration: docs/research-backlog.md, section 'H15–H17 — pre-registration 2026-12-15' (commit 738251c). Fee models: HL-direct only (hl_taker 0.045 %, hl_maker 0.015 % / SL 0.045 %).

## H15 — H9 BTC with funding (replication)

| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h15_h9_btc_funding | hl_taker | 27 | 0.41 | 0.613 | **0.486** | 1.26 | 25% | 2/3 | -3.4 | 0.414 | funding 0.004 R/trade; fail: trades, t_stat, folds |
| h15_h9_btc_funding | hl_maker | 26 | 0.42 | 0.680 | **0.614** | 1.53 | 30% | 3/3 | -3.3 | 0.573 | funding 0.004 R/trade; fail: trades, t_stat, folds |

## H16 — unchanged H9 rule on other perps

| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| h16_ADA | hl_taker | 1 | 0.00 | -1.016 | **-1.112** | – | 0% | 0/3 | -0.6 | -1.167 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |
| h16_ADA | hl_maker | 1 | 0.00 | -1.016 | **-1.079** | – | 0% | 0/3 | -0.5 | -1.119 | fail: trades, expectancy, t_stat, regimes, folds, cost_stress |

runner consistency (matches experiment.run_experiment): all rows

## H17 — pooled multi-asset

| variant | fee model | trades | win | gross R | net R | t | +folds | regimes+ | max DD % | stress R | notes | gate 1-7 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|


Qualifying development variants (net exp > 0 and t >= 1 on hl_taker or hl_maker): h15_h9_btc_funding, h16_ADA
