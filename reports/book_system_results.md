# Book system (Murphy / Tharp / Douglas) — backtest & walk-forward results

Generated 2026-12-07 (Asia/Tehran) by `scripts/book_backtest.py`. Data: Binance USD-M BTCUSDT 1m (proxy for Hyperliquid), OOS period **2025-05-03 → 2026-11-24 (570 days, 19 monthly folds)**.

Execution: taker entry at next 1m open + 0.5 bp, TP/SL as market triggers (SL +1 bp extra), SL first on ambiguous bars, 24 h time stop. Risk: all rules of `risk/manager.py` (0.5 % risk, 5× notional cap, SL 0.25–1 %, liq ≥ 3× SL, one position, −8R day, cooldowns, −10 % week); the −20 % drawdown halt is disabled here so every month is measured (live it is ON).

Parameters are the a-priori book defaults (`BookParams()`), **not fitted**. Each month therefore is out-of-sample. `$100 →` / `max DD` are one continuous compounding account; `+months` / `avg month` use a fresh $100 each month.

## Headline

- **Trade frequency: ~1.5 trades/day** (default 15m entries / 1h trend). 30/day is not achievable with this kind of system; even a 5m entry timeframe only reaches ~1–3/day after the one-position rule and stops.
- **Before fees the system is about break-even** (gross +0.01 R/trade; breakout setup +0.06 R). That is the honest finding: classical trend/pullback rules on BTC 15m/1h have no measurable edge in this period before costs.
- **After fees it loses.** PerpX (0.145 % taker): −0.61 R/trade, 0/19 positive months, a continuous $100 account ends at ~$8 (−92 % max DD; live, the −20 % halt would stop it in month 1–2). HL-direct fees: −0.17 R/trade, 5/19 positive months.
- Why: the average stop is ~0.55 %, so a PerpX taker round trip (0.29 % of notional) costs ≈ 0.53 R per trade and HL (0.09 %) ≈ 0.16 R. With TP fixed at 3R the gross edge would have to exceed that just to break even.
- Walk-forward *selection* among 5 pre-declared variants does not help (PerpX −0.48 R, HL −0.14 R); it mostly picks `breakout_only`, the least-bad variant.

## Fixed-parameter results (all variants, all fee schemes)

| variant        | fee       |   trades |   trades/day |   win |   exp R (net) |   exp R (gross) |    SQN |   SQN(100) |   avg SL % |   avg hold min |   TP % |   timeout % |   $100 → |   max DD % |   +months /19 |   avg month % |
|:---------------|:----------|---------:|-------------:|------:|--------------:|----------------:|-------:|-----------:|-----------:|---------------:|-------:|------------:|---------:|-----------:|--------------:|--------------:|
| default_15m_1h | perpx     |      828 |         1.45 | 0.267 |        -0.606 |           0.013 | -10.2  |      -3.55 |      0.538 |            394 |   23.4 |         5.9 |     8.18 |      -92   |             0 |        -12.39 |
| pullback_only  | perpx     |      798 |         1.4  | 0.269 |        -0.614 |           0.014 | -10.17 |      -3.6  |      0.529 |            395 |   23.2 |         6.1 |     8.69 |      -91.5 |             0 |        -12.14 |
| breakout_only  | perpx     |      496 |         0.87 | 0.296 |        -0.476 |           0.056 |  -6.27 |      -2.82 |      0.625 |            493 |   22.4 |        10.7 |    30.46 |      -70.5 |             2 |         -6.06 |
| entry_5m_1h    | perpx     |      637 |         1.12 | 0.234 |        -0.951 |          -0.111 | -14.25 |      -5.65 |      0.394 |            253 |   22   |         3.1 |     4.98 |      -95   |             0 |        -27.13 |
| entry_15m_4h   | perpx     |      776 |         1.36 | 0.262 |        -0.629 |          -0.014 | -10.39 |      -3.73 |      0.545 |            393 |   22.4 |         6.7 |     8.8  |      -91.5 |             0 |        -11.68 |
| default_15m_1h | perpx_ref |      879 |         1.54 | 0.273 |        -0.48  |           0.011 |  -8.44 |      -2.85 |      0.56  |            414 |   22.4 |         8   |    12.14 |      -88.4 |             0 |        -10.3  |
| pullback_only  | perpx_ref |      835 |         1.46 | 0.271 |        -0.498 |           0.006 |  -8.52 |      -2.95 |      0.545 |            405 |   22.5 |         7.2 |    12.5  |      -88   |             0 |        -10.1  |
| breakout_only  | perpx_ref |      496 |         0.87 | 0.298 |        -0.384 |           0.056 |  -5.07 |      -2.28 |      0.625 |            493 |   22.4 |        10.7 |    38.13 |      -63.3 |             3 |         -4.93 |
| entry_5m_1h    | perpx_ref |      784 |         1.38 | 0.244 |        -0.772 |          -0.072 | -12.67 |      -4.52 |      0.392 |            249 |   23   |         3.2 |     4.96 |      -95   |             0 |        -23.56 |
| entry_15m_4h   | perpx_ref |      817 |         1.43 | 0.266 |        -0.495 |          -0.002 |  -8.38 |      -2.93 |      0.56  |            401 |   22.5 |         7   |    13.15 |      -87.5 |             0 |         -9.7  |
| default_15m_1h | hl        |      897 |         1.57 | 0.284 |        -0.165 |           0.014 |  -2.95 |      -0.98 |      0.576 |            424 |   22.3 |         8.2 |    46.44 |      -58.7 |             5 |         -3.72 |
| pullback_only  | hl        |      853 |         1.5  | 0.283 |        -0.172 |           0.013 |  -2.98 |      -1.02 |      0.559 |            412 |   22.5 |         7.5 |    46.92 |      -58.5 |             6 |         -3.66 |
| breakout_only  | hl        |      496 |         0.87 | 0.3   |        -0.109 |           0.056 |  -1.45 |      -0.65 |      0.625 |            493 |   22.4 |        10.7 |    75.1  |      -28.5 |             5 |         -1.48 |
| entry_5m_1h    | hl        |     1718 |         3.01 | 0.255 |        -0.292 |          -0.054 |  -7.12 |      -1.72 |      0.44  |            277 |   23   |         3.6 |     7.89 |      -92.2 |             2 |        -10.81 |
| entry_15m_4h   | hl        |      834 |         1.46 | 0.282 |        -0.165 |           0.017 |  -2.82 |      -0.98 |      0.573 |            406 |   22.8 |         7.3 |    48.92 |      -55.8 |             5 |         -3.52 |
| default_15m_1h | zero      |      897 |         1.57 | 0.289 |         0.014 |           0.014 |   0.25 |       0.09 |      0.576 |            424 |   22.3 |         8.2 |   103.47 |      -19.2 |            12 |          0.45 |
| pullback_only  | zero      |      853 |         1.5  | 0.287 |         0.013 |           0.013 |   0.23 |       0.08 |      0.559 |            412 |   22.5 |         7.5 |   102.67 |      -21.2 |            12 |          0.41 |
| breakout_only  | zero      |      496 |         0.87 | 0.304 |         0.056 |           0.056 |   0.74 |       0.33 |      0.625 |            493 |   22.4 |        10.7 |   112.89 |      -13.9 |             9 |          0.65 |
| entry_5m_1h    | zero      |     1710 |         3    | 0.268 |        -0.021 |          -0.021 |  -0.52 |      -0.12 |      0.466 |            300 |   23.5 |         4.5 |    78.41 |      -36.8 |            10 |         -0.86 |
| entry_15m_4h   | zero      |      834 |         1.46 | 0.287 |         0.017 |           0.017 |   0.29 |       0.1  |      0.573 |            406 |   22.8 |         7.3 |   104.09 |      -16.8 |            11 |          0.42 |

## By setup (default system)

| fee       | setup    |   trades |   expectancy_r |   win_rate |   sqn |
|:----------|:---------|---------:|---------------:|-----------:|------:|
| perpx     | breakout |       76 |         -0.543 |      0.25  | -2.86 |
| perpx     | pullback |      752 |         -0.613 |      0.269 | -9.79 |
| perpx_ref | breakout |       89 |         -0.471 |      0.27  | -2.83 |
| perpx_ref | pullback |      790 |         -0.481 |      0.273 | -7.95 |
| hl        | breakout |       90 |         -0.156 |      0.289 | -0.91 |
| hl        | pullback |      807 |         -0.167 |      0.284 | -2.8  |
| zero      | breakout |       90 |         -0.018 |      0.289 | -0.1  |
| zero      | pullback |      807 |          0.018 |      0.289 |  0.3  |

## Walk-forward selection among variants (120 d train → 30 d test)

| fee       |   trades |   trades_per_day |   win_rate |   exp_r |   months |   pos_months |   avg_month_ret_pct |   worst_month_dd_pct |   gated_avg_month_ret_pct |   sqn |
|:----------|---------:|-----------------:|-----------:|--------:|---------:|-------------:|--------------------:|---------------------:|--------------------------:|------:|
| perpx     |      498 |             0.87 |     0.2932 | -0.4795 |       19 |            2 |               -6.06 |               -12.6  |                      0    | -6.37 |
| perpx_ref |      498 |             0.87 |     0.2972 | -0.3879 |       19 |            3 |               -4.93 |               -11.33 |                     -0.81 | -5.16 |
| hl        |      591 |             1.04 |     0.2944 | -0.1433 |       19 |            5 |               -2.19 |               -12.75 |                     -0.83 | -2.11 |
| zero      |      837 |             1.47 |     0.2843 | -0.019  |       19 |           11 |               -0.3  |               -18.74 |                     -1.22 | -0.33 |

Chosen variant per fold is in `reports/runs/book/wf_select.csv` (git-ignored run output; regenerate with the script).

## Monthly OOS, default system

| month start | trades | PerpX exp R | PerpX month % | HL exp R | HL month % |
|---|---|---|---|---|---|
| 2025-05-03 | 51 | -0.74 | -17.4 | -0.36 | -8.8 |
| 2025-06-02 | 45 | -0.59 | -12.4 | -0.17 | -3.8 |
| 2025-07-02 | 56 | -0.91 | -22.4 | -0.49 | -12.8 |
| 2025-08-01 | 53 | -0.54 | -13.5 | -0.11 | -3.0 |
| 2025-08-31 | 49 | -0.64 | -14.7 | -0.13 | -3.4 |
| 2025-09-30 | 49 | -0.38 | -8.8 | -0.02 | -0.6 |
| 2025-10-30 | 50 | -0.53 | -12.3 | -0.21 | -5.3 |
| 2025-11-29 | 43 | -1.13 | -21.7 | -0.71 | -14.2 |
| 2025-12-29 | 41 | -0.25 | -5.2 | 0.21 | 4.2 |
| 2026-01-28 | 45 | -0.27 | -6.1 | 0.07 | 1.4 |
| 2026-02-27 | 41 | -0.32 | -6.4 | 0.00 | -0.1 |
| 2026-03-29 | 51 | -0.54 | -13.0 | -0.14 | -3.6 |
| 2026-04-28 | 48 | -0.44 | -10.2 | -0.03 | -0.9 |
| 2026-05-28 | 46 | -0.25 | -5.8 | 0.10 | 2.2 |
| 2026-06-27 | 43 | -0.33 | -7.0 | 0.09 | 1.7 |
| 2026-07-27 | 46 | -0.72 | -15.3 | -0.29 | -6.5 |
| 2026-08-26 | 53 | -0.79 | -19.1 | -0.40 | -10.1 |
| 2026-09-25 | 50 | -0.84 | -19.0 | -0.40 | -9.6 |
| 2026-10-25 | 43 | -0.24 | -5.1 | 0.13 | 2.6 |

## What this means for going live

The paper trader exists to verify the *mechanics* (signals, sizing, brackets, journaling, halts) on live Hyperliquid data — it cannot turn a negative backtest into a positive one. Expected live result at PerpX fees with these rules: about −0.6 R × 1.5 trades/day ≈ −0.9 R/day ≈ −0.45 %/day of equity, until the −20 % drawdown halt stops the system. Levers that change the arithmetic (to be decided by Hamed, each would be a documented rule change and re-tested, not tuned on this data):

1. Lower costs: HL-direct API fees (0.045 %/0.015 %) or maker entries; PerpX builder fee is the dominant cost.
2. Wider structural stops (closer to the 1 % maximum, i.e. higher timeframes such as 1h entries / 4h trend), which shrinks fees in R terms and lowers frequency further.
3. Accept far fewer trades: the 30 trades/day objective conflicts with every other rule (3:1, 0.25 % min stop, one position, fees).
