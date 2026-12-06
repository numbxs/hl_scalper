# Phase 3 — order-flow / microstructure scalp signals (walk-forward OOS)

Generated 2026-12-06 (Asia/Tehran). Data: Binance USD-M BTCUSDT archive, **2026-09-05 → 2026-12-05**
(92 days), aggTrades → 1m flow bars + bookDepth (±0.2…5 % cumulative depth, ~30 s snapshots) +
5-min metrics (OI, long/short ratios). 37 MB parquet on disk (`data/binance_flow_BTCUSDT/`).
Binance `bookTicker` is not published for these dates, so **spread could not be measured**; HL
spread comes from the live recorder going forward.

Protocol: walk-forward with **30-day train → 7-day test, 8 OOS weeks (≈56 days, 2026-10-07 → 2026-12-02)**,
fresh $100 per test week. Params (and for `meta_micro` the ATR multiple and probability
cut) are chosen on the training window only. Same engine, fills and risk rules as phase 2 (0.5 % risk,
SL 0.25–1 %, 20x isolated, one position, daily/weekly stops). Entries: `taker` = market entry; `maker`
= post-only entry, filled only on trade-through, limit TP (maker-only sensitivity).

Strategies (`src/hl_scalper/signals/micro.py`): `burst_follow` (taker-imbalance / large-trade burst
continuation), `sweep_fade` (multi-fill sweep + wick + OI drop ⇒ liquidation-like, fade), `obi_flow`
(order-book imbalance aligned with flow), `cvd_divergence` (price new extreme without CVD), `oi_momentum`
(price + OI expansion), `meta_micro` (gradient boosting on all micro features, triple-barrier labels),
plus `mean_reversion` (candle baseline from phase 2) and `random_baseline`.

## Headline

**Nothing is viable under PerpX fees.** Best PerpX row: −0.25 R/trade (perpx_ref, maker). At PerpX fees
every strategy loses 0.25 R or more per trade (round-trip fees alone ≈ 0.5–0.6 R at a 0.5 % stop).

**HL-direct:** one row is positive — `mean_reversion` (n=120, z=3.5, k=6 — the same candle setup that
was the phase-2 best), taker, +0.05 R/trade over 99 trades, 5/8 weeks up. Standard error is 0.14 R, so
t ≈ 0.36: **statistically indistinguishable from zero**, and its "gated" variant (trade a week only if
training was positive) is negative. None of the new order-flow signals beat zero net, even at HL fees;
at zero fees their best is ≈ +0.02 R (meta_micro maker), i.e. no raw edge after the conservative fill model.

**Trade frequency:** 0.1–6.5 trades/day OOS. The ≥30/day goal is not reachable with 3:1 TP/SL at
≥0.25 % SL under these risk rules — even random entries reach only ~8–9/day, because a 3:1 bracket with a
0.3–0.6 % stop takes 30–100 min to resolve and only one position is open at a time.

**Sensitivities (not the user's rule):** 2:1 RR does not help (HL best +0.03 R, the same mean_reversion;
PerpX best −0.28 R). Maker entries/TPs cut the fee rate by ~20 % (PerpX) to ~65 % (HL) on those legs (stops are still taker) but adverse selection
(fills only when price trades through) roughly cancels it; maker beats taker for flow signals at HL fees
but none turn positive.

## Implied TP/SL distances

Average SL 0.26–0.68 % ⇒ TP 0.8–2.0 % at 3:1 (column `avg TP %`). At 20x, a 0.5 % stop is a 10 % move on margin; the
position is sized to lose 0.5 % equity at the stop, so notional ≈ equity (≈ $100), well inside the 5× cap.
Round-trip fee in R at a 0.5 % stop: PerpX taker 0.58 R, perpx_ref taker 0.48 R, HL taker 0.18 R, HL maker 0.06 R.
Break-even win rate at 3:1 = 25 % + fee drag (column `BE win`).

## Full OOS tables

Columns: per-trade figures are in R (1 R = the stop loss); "weeks" = OOS folds; "gated" = trade a week only
if the training window was net positive. `fee/gross` is fee as a share of |gross P&L|.

### `micro_rr3`

| strategy        | fee       | entry   |   RR |   trades/day |   avg SL % |   avg TP % |    win |   BE win |   gross R/trade |   net R/trade |   fee/gross |   avg week ret % |   pos weeks |   weeks |   gated avg week % |
|:----------------|:----------|:--------|-----:|-------------:|-----------:|-----------:|-------:|---------:|----------------:|--------------:|------------:|-----------------:|------------:|--------:|-------------------:|
| mean_reversion  | hl        | taker   |    3 |         1.77 |      0.513 |      1.539 | 0.4545 |   0.3051 |          0.2714 |        0.0509 |       0.301 |             0.31 |           5 |       8 |              -0.58 |
| mean_reversion  | hl        | maker   |    3 |         1.64 |      0.489 |      1.467 | 0.4239 |   0.286  |          0.1103 |       -0.0337 |       0.213 |            -0.18 |           4 |       8 |              -0.18 |
| burst_follow    | hl        | maker   |    3 |         5.79 |      0.52  |      1.56  | 0.3735 |   0.2839 |          0.0659 |       -0.0696 |       0.207 |            -1.44 |           4 |       8 |               0    |
| meta_micro      | hl        | maker   |    3 |         3.96 |      0.333 |      0.999 | 0.3153 |   0.2949 |          0.0347 |       -0.1447 |       0.251 |            -1.89 |           3 |       8 |              -0.27 |
| sweep_fade      | hl        | maker   |    3 |         1.84 |      0.291 |      0.873 | 0.3204 |   0.2992 |          0.0387 |       -0.1583 |       0.275 |            -1.05 |           1 |       8 |              -0.55 |
| cvd_divergence  | hl        | maker   |    3 |         3.96 |      0.518 |      1.554 | 0.3468 |   0.2823 |         -0.0319 |       -0.1609 |       0.214 |            -2.19 |           2 |       8 |              -1.2  |
| cvd_divergence  | hl        | taker   |    3 |         3.64 |      0.639 |      1.917 | 0.3529 |   0.291  |         -0.0717 |       -0.2355 |       0.325 |            -2.93 |           2 |       8 |               0    |
| random_baseline | hl        | maker   |    3 |         7.41 |      0.458 |      1.374 | 0.3398 |   0.2887 |         -0.0818 |       -0.2365 |       0.292 |            -5.97 |           1 |       8 |               0    |
| burst_follow    | hl        | taker   |    3 |         5.21 |      0.528 |      1.584 | 0.3322 |   0.3039 |         -0.0295 |       -0.245  |       0.365 |            -4.35 |           1 |       8 |               0    |
| meta_micro      | hl        | taker   |    3 |         3.43 |      0.337 |      1.011 | 0.2969 |   0.3241 |          0.0279 |       -0.2684 |       0.42  |            -3.13 |           2 |       8 |              -1.37 |
| oi_momentum     | hl        | maker   |    3 |         2.38 |      0.601 |      1.803 | 0.2932 |   0.2777 |         -0.1617 |       -0.2723 |       0.21  |            -2.21 |           1 |       8 |              -0.42 |
| sweep_fade      | hl        | taker   |    3 |         1.77 |      0.299 |      0.897 | 0.3131 |   0.3308 |          0.0369 |       -0.2863 |       0.447 |            -1.79 |           2 |       8 |               0    |
| oi_momentum     | hl        | taker   |    3 |         2.05 |      0.686 |      2.058 | 0.3217 |   0.2889 |         -0.1455 |       -0.3009 |       0.304 |            -2.14 |           1 |       8 |               0    |
| random_baseline | hl        | taker   |    3 |         7.55 |      0.454 |      1.362 | 0.3121 |   0.312  |         -0.0892 |       -0.337  |       0.472 |            -8.56 |           0 |       8 |               0    |
| obi_flow        | hl        | maker   |    3 |         0.11 |      0.263 |      0.789 | 0      |   0.3075 |         -0.7916 |       -1.0217 |     inf     |            -0.38 |           0 |       8 |              -0.08 |
| obi_flow        | hl        | taker   |    3 |         0.11 |      0.263 |      0.789 | 0      |   0.3363 |         -0.7975 |       -1.1428 |     inf     |            -0.43 |           0 |       8 |               0    |
| mean_reversion  | perpx     | maker   |    3 |         1.68 |      0.526 |      1.578 | 0.3511 |   0.4026 |          0.2437 |       -0.3665 |       0.824 |            -2.12 |           1 |       8 |               0    |
| mean_reversion  | perpx     | taker   |    3 |         1.77 |      0.513 |      1.539 | 0.303  |   0.4277 |          0.2714 |       -0.4392 |       0.97  |            -2.68 |           1 |       8 |               0    |
| oi_momentum     | perpx     | maker   |    3 |         1.89 |      0.837 |      2.511 | 0.3302 |   0.3324 |         -0.1133 |       -0.4428 |       0.734 |            -2.87 |           1 |       8 |               0    |
| oi_momentum     | perpx     | taker   |    3 |         1.91 |      0.839 |      2.517 | 0.2991 |   0.3425 |         -0.1279 |       -0.4978 |       0.836 |            -3.25 |           1 |       8 |               0    |
| cvd_divergence  | perpx     | maker   |    3 |         3.3  |      0.682 |      2.046 | 0.2973 |   0.3548 |         -0.0869 |       -0.5061 |       0.901 |            -5.57 |           2 |       8 |               0    |
| cvd_divergence  | perpx     | taker   |    3 |         3.21 |      0.675 |      2.025 | 0.2722 |   0.3685 |         -0.1166 |       -0.5908 |       1.073 |            -6.34 |           0 |       8 |               0    |
| burst_follow    | perpx     | maker   |    3 |         4.77 |      0.546 |      1.638 | 0.2884 |   0.3984 |          0.0001 |       -0.5937 |       0.963 |            -9.32 |           0 |       8 |               0    |
| burst_follow    | perpx     | taker   |    3 |         4.79 |      0.539 |      1.617 | 0.2537 |   0.4202 |         -0.0562 |       -0.7369 |       1.187 |           -11.55 |           0 |       8 |               0    |
| random_baseline | perpx     | maker   |    3 |         6.2  |      0.466 |      1.398 | 0.2565 |   0.4233 |         -0.0746 |       -0.7676 |       1.279 |           -15.38 |           0 |       8 |               0    |
| meta_micro      | perpx     | maker   |    3 |         2.66 |      0.324 |      0.972 | 0.2483 |   0.4638 |         -0.0128 |       -0.868  |       1.231 |            -7.69 |           0 |       8 |               0    |
| random_baseline | perpx     | taker   |    3 |         5.68 |      0.452 |      1.356 | 0.2516 |   0.4492 |         -0.0754 |       -0.8722 |       1.467 |           -15.96 |           0 |       8 |               0    |
| sweep_fade      | perpx     | maker   |    3 |         1.38 |      0.309 |      0.927 | 0.2208 |   0.4743 |         -0.0444 |       -0.9416 |       1.383 |            -4.44 |           0 |       8 |               0    |
| meta_micro      | perpx     | taker   |    3 |         2.3  |      0.312 |      0.936 | 0.2558 |   0.4982 |          0.0243 |       -0.9684 |       1.371 |            -7.46 |           0 |       8 |               0    |
| sweep_fade      | perpx     | taker   |    3 |         1.36 |      0.311 |      0.933 | 0.2237 |   0.5039 |         -0.0531 |       -1.0688 |       1.584 |            -4.97 |           0 |       8 |               0    |
| obi_flow        | perpx     | maker   |    3 |         0.09 |      0.266 |      0.798 | 0      |   0.4973 |         -0.6727 |       -1.662  |      31.022 |            -0.52 |           0 |       8 |               0    |
| obi_flow        | perpx     | taker   |    3 |         0.09 |      0.266 |      0.798 | 0      |   0.5255 |         -0.6797 |       -1.7817 |      39.704 |            -0.56 |           0 |       8 |               0    |
| mean_reversion  | perpx_ref | maker   |    3 |         1.68 |      0.526 |      1.578 | 0.383  |   0.3726 |          0.2437 |       -0.2468 |       0.662 |            -1.43 |           2 |       8 |               0    |
| mean_reversion  | perpx_ref | taker   |    3 |         1.77 |      0.513 |      1.539 | 0.3737 |   0.397  |          0.2714 |       -0.3167 |       0.802 |            -1.94 |           1 |       8 |               0    |
| oi_momentum     | perpx_ref | taker   |    3 |         1.93 |      0.84  |      2.52  | 0.3333 |   0.3264 |         -0.1201 |       -0.4257 |       0.687 |            -2.8  |           1 |       8 |               0    |
| cvd_divergence  | perpx_ref | maker   |    3 |         3.32 |      0.682 |      2.046 | 0.3226 |   0.3345 |         -0.0919 |       -0.4301 |       0.731 |            -4.78 |           2 |       8 |               0    |
| oi_momentum     | perpx_ref | maker   |    3 |         1.93 |      0.756 |      2.268 | 0.3056 |   0.3297 |         -0.145  |       -0.4636 |       0.685 |            -3.07 |           0 |       8 |               0    |
| cvd_divergence  | perpx_ref | taker   |    3 |         3.3  |      0.681 |      2.043 | 0.3081 |   0.3475 |         -0.1116 |       -0.5017 |       0.872 |            -5.55 |           1 |       8 |               0    |
| burst_follow    | perpx_ref | maker   |    3 |         4.96 |      0.536 |      1.608 | 0.2842 |   0.372  |         -0.0284 |       -0.5162 |       0.828 |            -8.5  |           1 |       8 |               0    |
| burst_follow    | perpx_ref | taker   |    3 |         4.89 |      0.539 |      1.617 | 0.292  |   0.3909 |         -0.0179 |       -0.5814 |       0.924 |            -9.37 |           1 |       8 |               0    |
| random_baseline | perpx_ref | maker   |    3 |         6.66 |      0.466 |      1.398 | 0.2869 |   0.3902 |         -0.0575 |       -0.6183 |       1.016 |           -13.44 |           0 |       8 |               0    |
| sweep_fade      | perpx_ref | maker   |    3 |         1.48 |      0.305 |      0.915 | 0.2771 |   0.4311 |          0.0601 |       -0.6644 |       0.996 |            -3.41 |           0 |       8 |               0    |
| meta_micro      | perpx_ref | maker   |    3 |         3.12 |      0.325 |      0.975 | 0.24   |   0.4218 |         -0.0403 |       -0.7276 |       1.048 |            -7.56 |           0 |       8 |              -0.7  |
| random_baseline | perpx_ref | taker   |    3 |         6.18 |      0.451 |      1.353 | 0.2514 |   0.4155 |         -0.0935 |       -0.7555 |       1.256 |           -15.1  |           0 |       8 |               0    |
| meta_micro      | perpx_ref | taker   |    3 |         2.5  |      0.334 |      1.002 | 0.2714 |   0.4474 |          0.0152 |       -0.7744 |       1.182 |            -6.49 |           0 |       8 |               0    |
| sweep_fade      | perpx_ref | taker   |    3 |         1.41 |      0.309 |      0.927 | 0.2152 |   0.4613 |         -0.0689 |       -0.914  |       1.349 |            -4.43 |           0 |       8 |               0    |
| obi_flow        | perpx_ref | taker   |    3 |         0.09 |      0.266 |      0.798 | 0      |   0.478  |         -0.6797 |       -1.5917 |      32.858 |            -0.5  |           0 |       8 |               0    |
| obi_flow        | perpx_ref | maker   |    3 |         0.11 |      0.263 |      0.789 | 0      |   0.4514 |         -0.7916 |       -1.5971 |     inf     |            -0.6  |           0 |       8 |               0    |
| mean_reversion  | zero      | taker   |    3 |         3.12 |      0.344 |      1.032 | 0.3543 |   0.25   |          0.0397 |        0.0397 |       0     |             0.4  |           5 |       8 |               0.4  |
| meta_micro      | zero      | maker   |    3 |         4.39 |      0.332 |      0.996 | 0.3293 |   0.25   |          0.0197 |        0.0197 |       0     |             0.41 |           4 |       8 |               0.98 |
| cvd_divergence  | zero      | maker   |    3 |         7.29 |      0.382 |      1.146 | 0.3358 |   0.25   |          0.0003 |        0.0003 |       0     |            -0.01 |           3 |       8 |              -1.38 |
| meta_micro      | zero      | taker   |    3 |         4.59 |      0.313 |      0.939 | 0.2996 |   0.25   |         -0.018  |       -0.018  |       0     |            -0.2  |           4 |       8 |               0.4  |
| burst_follow    | zero      | maker   |    3 |         6.5  |      0.469 |      1.407 | 0.3462 |   0.25   |         -0.028  |       -0.028  |       0     |            -0.62 |           4 |       8 |              -1.72 |
| cvd_divergence  | zero      | taker   |    3 |         7.71 |      0.337 |      1.011 | 0.3241 |   0.25   |         -0.0313 |       -0.0313 |       0     |            -0.95 |           4 |       8 |              -1.24 |
| burst_follow    | zero      | taker   |    3 |         6.02 |      0.487 |      1.461 | 0.3442 |   0.25   |         -0.0446 |       -0.0446 |       0     |            -0.96 |           3 |       8 |              -2.1  |
| mean_reversion  | zero      | maker   |    3 |         2.48 |      0.377 |      1.131 | 0.3381 |   0.25   |         -0.0644 |       -0.0644 |       0     |            -0.56 |           4 |       8 |              -0.56 |
| random_baseline | zero      | maker   |    3 |         8.04 |      0.42  |      1.26  | 0.3622 |   0.25   |         -0.076  |       -0.076  |       0     |            -2.18 |           2 |       8 |              -2.39 |
| oi_momentum     | zero      | taker   |    3 |         3.7  |      0.521 |      1.563 | 0.343  |   0.25   |         -0.1047 |       -0.1047 |       0     |            -1.35 |           3 |       8 |              -1.61 |
| random_baseline | zero      | taker   |    3 |         8.64 |      0.387 |      1.161 | 0.3471 |   0.25   |         -0.1082 |       -0.1082 |       0     |            -3.28 |           2 |       8 |              -3.46 |
| oi_momentum     | zero      | maker   |    3 |         3.64 |      0.522 |      1.566 | 0.3333 |   0.25   |         -0.1193 |       -0.1193 |       0     |            -1.52 |           3 |       8 |              -1.86 |
| sweep_fade      | zero      | taker   |    3 |         3.23 |      0.282 |      0.846 | 0.2597 |   0.25   |         -0.1563 |       -0.1563 |       0     |            -1.73 |           4 |       8 |              -1.87 |
| sweep_fade      | zero      | maker   |    3 |         2.93 |      0.286 |      0.858 | 0.2561 |   0.25   |         -0.1755 |       -0.1755 |       0     |            -1.77 |           3 |       8 |              -1.91 |
| obi_flow        | zero      | maker   |    3 |         0.11 |      0.263 |      0.789 | 0      |   0.25   |         -0.7916 |       -0.7916 |     inf     |            -0.3  |           0 |       8 |              -0.14 |
| obi_flow        | zero      | taker   |    3 |         0.11 |      0.263 |      0.789 | 0      |   0.25   |         -0.7975 |       -0.7975 |     inf     |            -0.3  |           0 |       8 |              -0.08 |

### `micro_rr2`

| strategy        | fee       | entry   |   RR |   trades/day |   avg SL % |   avg TP % |    win |   BE win |   gross R/trade |   net R/trade |   fee/gross |   avg week ret % |   pos weeks |   weeks |   gated avg week % |
|:----------------|:----------|:--------|-----:|-------------:|-----------:|-----------:|-------:|---------:|----------------:|--------------:|------------:|-----------------:|------------:|--------:|-------------------:|
| mean_reversion  | hl        | taker   |    2 |         1.79 |      0.516 |      1.032 | 0.46   |   0.3049 |          0.2538 |        0.0343 |       0.308 |             0.23 |           5 |       8 |              -0.7  |
| burst_follow    | hl        | maker   |    2 |         6.09 |      0.55  |      1.1   | 0.3842 |   0.2805 |          0.0051 |       -0.1169 |       0.208 |            -2.5  |           2 |       8 |               0    |
| mean_reversion  | hl        | maker   |    2 |         1.71 |      0.479 |      0.958 | 0.4062 |   0.2851 |          0.0107 |       -0.1295 |       0.232 |            -0.75 |           3 |       8 |              -0.75 |
| meta_micro      | hl        | maker   |    2 |         4.52 |      0.365 |      0.73  | 0.3636 |   0.2897 |          0.0141 |       -0.1445 |       0.255 |            -2.15 |           3 |       8 |              -0.81 |
| oi_momentum     | hl        | maker   |    2 |         2.2  |      0.641 |      1.282 | 0.3902 |   0.2761 |         -0.0431 |       -0.1474 |       0.182 |            -1.14 |           1 |       8 |               0    |
| cvd_divergence  | hl        | maker   |    2 |         4.46 |      0.566 |      1.132 | 0.38   |   0.2781 |         -0.0411 |       -0.1536 |       0.211 |            -2.31 |           2 |       8 |              -1.06 |
| cvd_divergence  | hl        | taker   |    2 |         3.71 |      0.69  |      1.38  | 0.3942 |   0.2861 |         -0.0373 |       -0.1817 |       0.295 |            -2.32 |           3 |       8 |               0    |
| random_baseline | hl        | maker   |    2 |         8.05 |      0.47  |      0.94  | 0.3747 |   0.2857 |         -0.0479 |       -0.1908 |       0.273 |            -5.18 |           1 |       8 |               0    |
| sweep_fade      | hl        | maker   |    2 |         3.25 |      0.291 |      0.582 | 0.3516 |   0.2958 |         -0.0115 |       -0.1946 |       0.28  |            -2.21 |           2 |       8 |              -0.28 |
| oi_momentum     | hl        | taker   |    2 |         1.93 |      0.83  |      1.66  | 0.4259 |   0.2806 |         -0.0738 |       -0.1964 |       0.26  |            -1.32 |           2 |       8 |               0    |
| burst_follow    | hl        | taker   |    2 |         5.88 |      0.561 |      1.122 | 0.3495 |   0.3009 |         -0.0649 |       -0.2686 |       0.375 |            -5.37 |           1 |       8 |               0    |
| random_baseline | hl        | taker   |    2 |         8.07 |      0.47  |      0.94  | 0.3496 |   0.31   |         -0.0587 |       -0.2985 |       0.466 |            -8.08 |           1 |       8 |               0    |
| sweep_fade      | hl        | taker   |    2 |         1.64 |      0.31  |      0.62  | 0.3587 |   0.3288 |         -0.0164 |       -0.3315 |       0.5   |            -1.9  |           2 |       8 |               0    |
| meta_micro      | hl        | taker   |    2 |         4.05 |      0.364 |      0.728 | 0.3348 |   0.3197 |         -0.0576 |       -0.3364 |       0.473 |            -4.55 |           2 |       8 |              -3.21 |
| obi_flow        | hl        | maker   |    2 |         0.11 |      0.263 |      0.526 | 0.1667 |   0.3037 |         -0.4011 |       -0.6161 |       0.645 |            -0.23 |           1 |       8 |              -0.19 |
| obi_flow        | hl        | taker   |    2 |         0.11 |      0.263 |      0.526 | 0.1667 |   0.3363 |         -0.4068 |       -0.7519 |       1.043 |            -0.28 |           1 |       8 |               0    |
| mean_reversion  | perpx_ref | maker   |    2 |         1.7  |      0.529 |      1.058 | 0.3895 |   0.3695 |          0.2015 |       -0.2767 |       0.688 |            -1.61 |           1 |       8 |               0    |
| oi_momentum     | perpx_ref | maker   |    2 |         1.93 |      0.862 |      1.724 | 0.3889 |   0.3131 |         -0.0501 |       -0.3023 |       0.522 |            -2.02 |           1 |       8 |               0    |
| mean_reversion  | perpx_ref | taker   |    2 |         1.79 |      0.516 |      1.032 | 0.38   |   0.3963 |          0.2538 |       -0.3314 |       0.821 |            -2.03 |           1 |       8 |               0    |
| oi_momentum     | perpx_ref | taker   |    2 |         1.91 |      0.864 |      1.728 | 0.3925 |   0.3237 |         -0.0394 |       -0.3343 |       0.609 |            -2.2  |           2 |       8 |               0    |
| cvd_divergence  | perpx_ref | maker   |    2 |         3.66 |      0.689 |      1.378 | 0.3561 |   0.3322 |         -0.0143 |       -0.343  |       0.656 |            -4.25 |           2 |       8 |               0    |
| cvd_divergence  | perpx_ref | taker   |    2 |         3.66 |      0.687 |      1.374 | 0.3415 |   0.3466 |         -0.0377 |       -0.4241 |       0.792 |            -5.23 |           1 |       8 |               0    |
| burst_follow    | perpx_ref | maker   |    2 |         5.23 |      0.568 |      1.136 | 0.3242 |   0.3646 |         -0.0708 |       -0.5293 |       0.847 |            -9.16 |           0 |       8 |               0    |
| random_baseline | perpx_ref | maker   |    2 |         7.14 |      0.486 |      0.972 | 0.325  |   0.3811 |         -0.0407 |       -0.5653 |       0.995 |           -13.15 |           0 |       8 |               0    |
| random_baseline | perpx_ref | taker   |    2 |         6.84 |      0.488 |      0.976 | 0.3107 |   0.4035 |         -0.0415 |       -0.6557 |       1.16  |           -14.54 |           0 |       8 |               0    |
| burst_follow    | perpx_ref | taker   |    2 |         5.46 |      0.561 |      1.122 | 0.2974 |   0.3869 |         -0.1087 |       -0.6563 |       1.048 |           -11.71 |           0 |       8 |               0    |
| meta_micro      | perpx_ref | maker   |    2 |         3.3  |      0.37  |      0.74  | 0.2919 |   0.404  |         -0.1055 |       -0.7215 |       1.101 |            -7.89 |           0 |       8 |              -0.31 |
| sweep_fade      | perpx_ref | maker   |    2 |         1.34 |      0.314 |      0.628 | 0.2933 |   0.4257 |         -0.0871 |       -0.7898 |       1.207 |            -3.64 |           0 |       8 |               0    |
| meta_micro      | perpx_ref | taker   |    2 |         3.04 |      0.409 |      0.818 | 0.2529 |   0.4174 |         -0.2001 |       -0.8699 |       1.415 |            -8.65 |           0 |       8 |               0    |
| sweep_fade      | perpx_ref | taker   |    2 |         1.38 |      0.315 |      0.63  | 0.2727 |   0.4582 |         -0.1128 |       -0.9456 |       1.473 |            -4.45 |           0 |       8 |               0    |
| obi_flow        | perpx_ref | maker   |    2 |         0.11 |      0.263 |      0.526 | 0.1667 |   0.4475 |         -0.4011 |       -1.1911 |       2.368 |            -0.45 |           1 |       8 |              -0.12 |
| obi_flow        | perpx_ref | taker   |    2 |         0.11 |      0.263 |      0.526 | 0.1667 |   0.4801 |         -0.4068 |       -1.3273 |       2.778 |            -0.5  |           1 |       8 |               0    |
| meta_micro      | zero      | maker   |    2 |         5.11 |      0.342 |      0.684 | 0.3881 |   0.25   |          0.0244 |        0.0244 |       0     |             0.54 |           4 |       8 |               1.15 |
| burst_follow    | zero      | maker   |    2 |         6.86 |      0.517 |      1.034 | 0.3984 |   0.25   |          0.0073 |        0.0073 |       0     |             0.11 |           4 |       8 |              -0.85 |
| meta_micro      | zero      | taker   |    2 |         5.11 |      0.336 |      0.672 | 0.3741 |   0.25   |         -0.0168 |       -0.0168 |       0     |            -0.23 |           5 |       8 |               0.37 |
| mean_reversion  | zero      | taker   |    2 |         2.66 |      0.37  |      0.74  | 0.3758 |   0.25   |         -0.0328 |       -0.0328 |       0     |            -0.24 |           4 |       8 |              -0.24 |
| cvd_divergence  | zero      | taker   |    2 |         9.5  |      0.366 |      0.732 | 0.3703 |   0.25   |         -0.0347 |       -0.0347 |       0     |            -1.24 |           3 |       8 |              -1.24 |
| cvd_divergence  | zero      | maker   |    2 |         7.68 |      0.369 |      0.738 | 0.3581 |   0.25   |         -0.0366 |       -0.0366 |       0     |            -1.01 |           3 |       8 |              -0.84 |
| oi_momentum     | zero      | taker   |    2 |         4.79 |      0.435 |      0.87  | 0.3619 |   0.25   |         -0.0407 |       -0.0407 |       0     |            -0.69 |           4 |       8 |              -1.28 |
| oi_momentum     | zero      | maker   |    2 |         4.73 |      0.431 |      0.862 | 0.3623 |   0.25   |         -0.0644 |       -0.0644 |       0     |            -1.08 |           4 |       8 |              -1.66 |
| sweep_fade      | zero      | maker   |    2 |         4.14 |      0.283 |      0.566 | 0.3405 |   0.25   |         -0.071  |       -0.071  |       0     |            -1.05 |           3 |       8 |              -1.08 |
| random_baseline | zero      | taker   |    2 |         8.84 |      0.43  |      0.86  | 0.3919 |   0.25   |         -0.0715 |       -0.0715 |       0     |            -2.22 |           2 |       8 |              -1.35 |
| sweep_fade      | zero      | taker   |    2 |         4.41 |      0.282 |      0.564 | 0.336  |   0.25   |         -0.0732 |       -0.0732 |       0     |            -1.12 |           3 |       8 |              -1.59 |
| burst_follow    | zero      | taker   |    2 |         7.05 |      0.499 |      0.998 | 0.3519 |   0.25   |         -0.0751 |       -0.0751 |       0     |            -1.81 |           3 |       8 |              -2.13 |
| random_baseline | zero      | maker   |    2 |         8.34 |      0.453 |      0.906 | 0.3897 |   0.25   |         -0.0822 |       -0.0822 |       0     |            -2.32 |           3 |       8 |              -1.4  |
| mean_reversion  | zero      | maker   |    2 |         2.16 |      0.386 |      0.772 | 0.3554 |   0.25   |         -0.1052 |       -0.1052 |       0     |            -0.78 |           2 |       8 |              -0.78 |
| obi_flow        | zero      | maker   |    2 |         0.11 |      0.263 |      0.526 | 0.1667 |   0.25   |         -0.4011 |       -0.4011 |       0     |            -0.15 |           1 |       8 |              -0.14 |
| obi_flow        | zero      | taker   |    2 |         0.11 |      0.263 |      0.526 | 0.1667 |   0.25   |         -0.4068 |       -0.4068 |       0     |            -0.15 |           1 |       8 |              -0.08 |

## Best candidates (honest ranking)

1. `mean_reversion` (n=120, z=3.5, k=6, er_max=0.3), HL-direct fees, taker: +0.05 R/trade, 1.8 trades/day —
   not significant; worth keeping only as a candidate to paper-trade on real HL prints.
2. `burst_follow` maker at HL fees: gross +0.07 R, net −0.07 R, 5.8 trades/day — the most frequent signal near
   break-even; would need fees below HL tier-0 maker or better fills.
3. `meta_micro` maker at HL fees: gross +0.03 R, net −0.14 R.

Under PerpX fees (the current route) **no candidate is close**.

## Caveats

- 8 OOS weeks is a small sample; Binance prints and depth are a proxy for Hyperliquid's book.
- 1-minute bars cannot resolve sub-minute microstructure (queue position, true spread, latency); the HL
  recorder data (tick-level bbo/trades/l2Book) is the way to test that properly.
- Funding and HL–Binance basis not modelled.

## Next steps

1. Let the HL recorder collect ≥2–4 weeks (preferably from a VPS where the per-IP connection cap is not an issue),
   then rebuild the features on real HL bbo/trades and re-run this exact walk-forward.
2. If trading continues through PerpX, the rules (≥30 trades/day, 3:1, $100) are incompatible with its fee
   level; options to discuss: HL-direct with an API wallet, fewer trades with wider targets, or maker-only
   execution with a sub-minute engine.
3. Only paper-trade (no capital) any candidate until it shows positive OOS on HL data.
