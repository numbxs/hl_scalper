# N5: Nobitex reruns at Hamed's VIP2 fee tier (2026-12-15)

Hamed's account: fee tier VIP2 (BTCIRT maker 0.15 % / taker 0.19 %; BTCUSDT maker 0.09 % / taker 0.11 %; nobitex.ir/pricing and
apiv2 /v2/options, checked 2026-12-15), user level 3 (no fee effect; allows > 2× leverage, not used). Pre-registered before the
runs (commit 994dcd7). Report: `reports/experiments/2026-12-15_N5_nobitex_vip2.md`. Development period only; the Nobitex holdout is spent.

| test | rows | VIP2 net R | best t | gate |
|---|---|---|---|---|
| N1 swing trend 1h/4h | 16 | −0.011…−0.262 | −0.16 | fail |
| N3 H9 weekdays on Nobitex | 8 | −0.275…−0.420 | −2.61 | fail |
| N4 daily Donchian | 16 | +2.58…+10.40 (13–30 trades) | 2.37 | fail: trades, folds |
| N2 lead-lag | — | catch-up 0.10–0.13 % < VIP2 taker RT 0.31–0.46 % | — | trigger not met |

**Verdict:** nothing becomes viable at VIP2. Index N = 96, Bonferroni t 3.28; primary DSR ≤ 0.004.

### خلاصه فارسی
با کارمزد VIP2 (بیت‌کوین/تومان ۰٫۱۵٪ میکر و ۰٫۱۹٪ تیکر؛ بیت‌کوین/تتر ۰٫۰۹٪ و ۰٫۱۱٪) تست‌های N1 و N3 هنوز منفی‌اند.
N4 روزانه مثبت است ولی فقط ۱۳ تا ۳۰ معامله دارد و در بیشتر foldها مثبت نیست. N2 هم شرط لازم را ندارد. هیچ گزینه‌ای از گیت عبور نکرد.

# N4: daily-bar Donchian trend — Nobitex spot and BTC perp (2026-12-14)

**Question:** on daily bars, where a 2×ATR stop is ~7 % wide, fees are a small fraction of R; does a standard trend rule then
make money after real costs? Pre-registered in `docs/research-backlog.md` ("N4 — pre-registration 2026-12-14", commit 3a45ef1)
before any N4 computation. 4 textbook variants: Turtle System 1 (20-day breakout / 10-day exit), System 2 (55/20), each ± a
200-day SMA filter; initial stop 2 × ATR20; channel exit at the next open. Reports:
`reports/experiments/2026-12-14_N4_nobitex_daily_trend.md`, `reports/experiments/2026-12-14_N4_perp_daily_trend.md`.

| test | trades | net R / trade (t) | regimes + | folds + (strict) | max DD | stress | out-of-sample check |
|---|---|---|---|---|---|---|---|
| Nobitex BTCIRT spot, dev 2020-01 → 2025-06 (8 rows) | 13–29 | +2.55…+10.37 (t 1.47–2.36) | 1/3 (bull only) | 8–24 % | −1.1…−2.1 % | ≥ +2.5 | holdout 2025-07 → 2026-12: +3.09…+4.36 (t 1.37–1.61), 4–6 trades → sign kept |
| Nobitex BTCUSDT spot, dev (8 rows) | 14–30 | +3.16…+5.34 (t 1.34–1.46) | 1–2/3 | 12–21 % | −0.7…−3.5 % | ≥ +3.1 | holdout: −0.50…+0.00 (t −1.33…0.00) → fails |
| BTC perp, 2022-05 → 2026-11, 55 folds (16 rows) | 19–49 | PerpX taker +0.24…+0.59, HL taker +0.27…+0.62, HL maker +0.27…+0.63 (t 0.84–1.55) | 2/3 (range ≈ −1) | 16–31 % | −1.7…−3.2 % | ≥ +0.21 | 2020-21 replication (3 variants): +4.5…+7.7, t 0.89–1.00 → not replicated |

**Verdict: no row passes the gate; nothing promoted.** As pre-registered, item 2 (≥ 150 trades) is structurally unreachable at
0.2–0.9 trades/month and is reported as a fail; item 5 also fails everywhere under the strict fold count (most months have no
trade entry). The fee idea worked: costs are only 0.01–0.10 R per trade. What remains is a lumpy trend-following payoff: a few
long trends carry the total (top trade = 30–75 % of total R on Nobitex), and the t-stats stay below 2 except BTCIRT 20/10.
The BTCIRT rows are long-only exposure to the rial-devaluation drift (BTCIRT +51 % over the holdout while BTCUSDT fell 56 %),
with 4–6 holdout trades. Closest rows: BTCIRT `n4_d20_10` taker (+2.74 R, t 2.36, holdout +3.36 R t 1.61; fails trades,
regimes, folds) and perp `n4_d20_10_sma200` HL maker (+0.63 R, t 1.55; replication t 1.00).
**Multiple testing:** index now 76 trials / 244 rows, Bonferroni t 3.21 (no N4 row reaches it). Primary DSR ≤ 0.34 for every
N4 row (V still dominated by degenerate trials). With the post-hoc V from ≥ 30-trade trials, BTCIRT `n4_d20_10` taker reaches
0.985 in development, but that is not decisive and the row fails gate items 2 and 5.
The Nobitex holdout 2025-07 → 2026-12 is now spent. H9 on HL fees remains the only candidate (waiting on H8, DSR caveat).

### خلاصه فارسی

- **پرسش:** روی نمودار روزانه، با حد ضرر ۲ برابر ATR (حدود ۷٪)، کارمزد سهم کوچکی از R می‌شود؛ آیا یک قانون روندگیری استاندارد (شکست کانال دانچیان ۲۰/۱۰ و ۵۵/۲۰، با و بدون فیلتر میانگین ۲۰۰ روزه) بعد از کارمزد واقعی سود می‌دهد؟ ۴ نسخه پیش از هر محاسبه ثبت و commit شد.
- **نوبیتکس اسپات (فقط خرید):** در دورهٔ توسعه (۲۰۲۰ تا ۲۰۲۵) همهٔ ۱۶ ردیف مثبت بودند (+۲٫۶ تا +۱۰٫۴ R)، اما فقط ۱۳ تا ۳۰ معامله داشتند. در هولدآوت ۲۰۲۵–۲۰۲۶، BTCIRT مثبت ماند (۴ تا ۶ معامله)، ولی BTCUSDT منفی یا صفر شد.
- **پرپ بیت‌کوین (خرید و فروش):** همهٔ ۱۶ ردیف مثبت بودند (+۰٫۲۴ تا +۰٫۶۳ R) با t بین ۰٫۸ تا ۱٫۵۵. در تکرار روی دادهٔ دست‌نخوردهٔ ۲۰۲۰–۲۱ علامت مثبت ماند، اما t کمتر از ۱ بود.
- **نتیجه:** هیچ ردیفی گیت را رد نمی‌کند. شرط ۱۵۰ معامله در این فرکانس ذاتاً دست‌نیافتنی است و بیشتر ماه‌ها معامله‌ای ندارند. کارمزد دیگر مشکل نیست، اما سود از چند روند بزرگ می‌آید. سود BTCIRT بیشتر از کاهش ارزش ریال است. چیزی به معاملهٔ آزمایشی ارتقا داده نشد.

---

# H13: multiple-testing control — Deflated Sharpe Ratio (2026-12-13)

**Question:** after 53 (experiment, variant) trials, do the strongest rows still beat the best result one would expect from
53 trials with no edge? Method: Deflated Sharpe Ratio (Bailey & López de Prado 2014) on per-trade net R, pre-registered in
`docs/research-backlog.md` (commit d3d02d0) before any number was computed; rule: survives iff DSR ≥ 0.95. Per-trade series
regenerated by re-running the H9/H14/H11 specs unchanged (all 12 rows reproduce the index exactly). Report:
`reports/experiments/2026-12-13_H13_deflated_sharpe.md`. Helpers in `hl_scalper.research.experiment`.

| row | SR̂ / trade (T) | PSR(0) PerpX taker / maker / HL taker / HL maker | DSR primary | DSR post-hoc V (≥ 30-trade trials) |
|---|---|---|---|---|
| H9 weekdays 1h/4h 2022-26 | −0.01 / 0.01 / 0.14 / 0.15 (236–241) | 0.43 / 0.53 / 0.987 / 0.993 | 0.000 all | 0.000 / 0.000 / 0.003–0.022 / 0.009–0.102 |
| H14 replication 2019-21 (context) | 0.10 / 0.15 / 0.24 / 0.30 (26–27) | 0.69 / 0.79 / 0.90 / 0.94 | 0.000 all | 0.13–0.64 |
| H11 `3d_8_0` (per episode) | 0.44 / 0.48 / 0.58 / 0.62 (15) | ≈ 1.00 | 0.000 all | 0.83–1.00 (unreliable, T = 15) |

**Verdict: no row survives multiple testing; nothing promoted; H9 stays "candidate, not promoted".** The pre-registered V is
blown up by one degenerate trial (H1 `book_4h_1d`, 4 near-identical losses, t −50…−161), so the primary DSR is 0 everywhere;
a disclosed post-hoc V from trials with ≥ 30 trades gives SR0 ≈ 0.23–0.31 per trade, still about twice H9's 0.14–0.15, so
H9's DSR stays ≤ 0.10. Bonferroni (t ≥ 3.11) agrees. H11's high post-hoc DSR comes from skew/kurtosis estimated on 15
episodes and is not evidence (H11 also fails item 2). No index rows added (H13 tests no new strategy). Whether DSR becomes a
gate item is for Hamed to decide.

### خلاصه فارسی

- **پرسش:** با ۵۳ آزمایش (ترکیب آزمایش و نسخه) تا امروز، آیا بهترین نتیجه‌ها از «بهترین نتیجهٔ شانسی» بین ۵۳ آزمایش بی‌لبه بهترند؟
- **روش:** نسبت شارپ تعدیل‌شده (Deflated Sharpe، بیلی و لوپز د پرادو ۲۰۱۴) روی R خالص هر معامله. روش و قاعدهٔ تصمیم (DSR ≥ ۰٫۹۵) پیش از محاسبه ثبت و commit شد. اجراهای H9/H14/H11 بدون تغییر پارامتر تکرار شد و دقیقاً همان نتایج قبلی را داد.
- **نتیجه:** هیچ ردیفی از آزمون چندگانه سالم بیرون نیامد. H9 روی کارمزد هایپرلیکوئید به‌تنهایی احتمال ۹۹٪ برای شارپ مثبت دارد، اما بعد از تعدیل برای ۵۳ آزمایش DSR حداکثر ۰٫۱۰ است (آستانه ۰٫۹۵). H9 همچنان «کاندید، ارتقا داده نشده» می‌ماند و چیزی به معاملهٔ آزمایشی نرفت.

---

# H11: delta-neutral funding carry (2026-12-12)

**Question:** does perp funding (Binance USD-M BTCUSDT 8h funding as the HL proxy) pay for a delta-neutral carry (short perp + long spot)
after round-trip costs? Pre-registered in `docs/research-backlog.md` (commit 7f55b36) before any strategy run; 4 variants × 4 fee models,
55 folds 2022-05 → 2026-11, replication on untouched 2020-21. Report: `reports/experiments/2026-12-12_H11_funding_carry.md`.
**R adaptation (stated in the pre-registration):** 1R = 1 % of leg notional, one trade = one carry episode, account = 50 % spot / 50 % perp margin.

| variant | episodes | net R (PerpX taker / HL taker / HL maker) | t (episode, HL taker) | +folds (HL) | DD | gate |
|---|---|---|---|---|---|---|
| always-on benchmark | 1 | +29.7 / +30.1 / +30.3 | n/a (fold t 7.9) | 91 % | −0.2 % | fail: trades, t |
| 3d avg > 15 % / exit < 5 % | 4 | +2.5 / +2.9 / +3.0 | 1.5 | 20 % | −0.1 % | fail: trades, t, folds |
| 3d avg > 8 % / exit < 0 % | 15 | +1.3 / +1.7 / +1.8 | 2.2 (maker 2.4) | 80–85 % | −0.2 % | fail: trades only (HL fees) |
| 7d avg > 12 % / exit < 3 % | 3 | +4.6 / +5.0 / +5.1 | 1.8 | 31 % | −0.1 % | fail: trades, t, folds |

**Verdict: no row passes the strict gate; nothing promoted.** The only failure of `3d_8_0` on HL fees is item 2 (15 episodes < 150),
which is structural for a slow carry; items 3–7 hold (3/3 regimes, stress +1.6 R). Replication on 2020-21 keeps the sign
(t ≥ 1) for all rows, but funding then was ~2× higher, so it is not independent evidence for today's level. Fees do not matter here;
the funding level does: ≈ 6–7 % apr on leg notional in 2022-26 (≈ 3.3 % on the account, below a risk-free rate), and in 2025-26 the
higher-threshold variants almost never entered. The tiny DD and huge Sharpe only reflect near-deterministic funding — basis blow-ups,
margin on a big rally, exchange/custody risk and the spot-leg route (PerpX has no spot) are **not** modelled. Conclusion: carry is real
but small and not a gate candidate; if ever pursued it needs a venue/route decision (H8) and a risk model (H11b: skewed carry).
Multiple testing: 53 tests, Bonferroni t ≈ 3.11.

### خلاصه فارسی

- **پرسش:** آیا کری نرخ تأمین مالی (شورت پرپ + خرید اسپات، بدون ریسک جهت) بعد از کارمزد سود می‌دهد؟
- **روش:** ۴ نسخه از پیش ثبت و commit شد؛ ۵۵ ماه خارج از نمونه (۲۰۲۲ تا ۲۰۲۶) و تکرار روی ۲۰۲۰–۲۱. چون کری حد ضرر ۳:۱ ندارد، ۱R برابر ۱٪ ارزش هر پا و هر «معامله» یک دورهٔ نگهداری گرفته شد.
- **نتیجه:** هیچ ردیفی گیت را کامل رد نمی‌کند، اما هیچ‌کدام قبول هم نیست: بهترین ردیف (روی کارمزد هایپرلیکوئید) فقط شرط تعداد معامله (۱۵ از ۱۵۰) را رد می‌شود که ذاتی کری کند است. بازده واقعی کم است (حدود ۳٫۳٪ سالانه روی حساب در ۲۰۲۲–۲۶، کمتر از نرخ بدون ریسک) و ریسک‌های اصلی (بیس، مارجین، صرافی) مدل نشده‌اند. چیزی به معاملهٔ آزمایشی ارتقا داده نشد.

---

# H10: wider stops (1–3 %), 5×, slow trend following (2026-12-11)

**Question:** if stops are widened to 1–3 % (research-only rule change; the paper trader keeps 0.25–1 %), do fees
shrink enough in R for slow 4h/1d trend following to be net positive? Pre-registered in `docs/research-backlog.md`
(commit 6558a6e) before the run. 4 variants × 4 fee models, development = H9 sample 2022-01 → 2026-12, 55 monthly
walk-forward folds, parameters fixed. Report: `reports/experiments/2026-12-11_H10_wide_stops_4h_1d.md`.

| variant | trades | gross R | PerpX taker | PerpX maker | HL taker | HL maker | +folds (HL) | max DD (HL) | stress (HL taker) |
|---|---|---|---|---|---|---|---|---|---|
| book 4h/1d, structure stop | 161–163 | −0.02 / −0.08 | −0.18 (t −1.4) | −0.21 | −0.07 (t −0.56) | −0.11 | 40 % | −9.7 % | −0.10 |
| book 4h/1d, 2×ATR(4h) stop | 137–139 | −0.09 / −0.14 | −0.23 | −0.26 | −0.14 (t −1.0) | −0.16 | 35 % | −12.4 % | −0.16 |
| book 4h/1d, weekdays only | 139–141 | −0.14 / −0.18 | −0.29 | −0.31 | −0.19 (t −1.4) | −0.21 | 36 % | −12.4 % | −0.21 |
| book 1h/1d, structure stop | 534–537 | +0.05 / +0.03 | −0.15 (t −2.0) | −0.15 | −0.01 (t −0.13) | −0.005 (t −0.07) | 53 % | −16.5 % | −0.05 |

(gross R: taker / maker entry.) **Verdict: rejected; all 16 rows fail the gate.** Wider stops do what was intended:
fee cost falls to 0.03–0.06 R on HL and 0.13–0.20 R on PerpX at 1.6–2.2 % average stops. But the gross edge
disappears with them. These systems make money only in bull folds (1 of 3 regimes). Cost stress is negative everywhere.
No row met the pre-registered entry rule for replication (dev exp > 0 and t ≥ 1), so the 2020–21 untouched data
was not used. The H9 weekday effect does not transfer to 4h/1d. Multiple testing: 45 tests so far (Bonferroni t ≈ 3.06),
so no single t ≈ 2 means much. H9 on HL fees is still the only candidate (it is waiting on H8).

### خلاصه فارسی

- **پرسش:** اگر حد ضرر را به ۱ تا ۳ درصد باز کنیم (فقط در پژوهش؛ قوانین معاملهٔ آزمایشی تغییر نکرد)، اهرم ۵ برابر و ریسک ۰٫۵٪،
  آیا روندگیری کند (روند روزانه، ورود ۴ساعته یا ۱ساعته) بعد از کارمزد سودده می‌شود؟
- **روش:** ۴ نسخه از پیش ثبت شد و پیش از اجرا commit شد. هر نسخه با ۴ مدل کارمزد (PerpX تیکر/میکر، هایپرلیکوئید مستقیم تیکر/میکر)
  روی داده‌های ۲۰۲۲ تا ۲۰۲۶ آزمایش شد: ۵۵ ماه خارج از نمونه، بدون هیچ تنظیم پارامتر.
- **نتیجه:** هر ۱۶ ردیف رد شدند. کارمزد دیگر مشکل اصلی نیست (روی هایپرلیکوئید فقط ۰٫۰۳ تا ۰٫۰۶ R).
  اما لبهٔ خام هم تقریباً صفر یا منفی است. بهترین ردیف (۱ساعته/روزانه، هایپرلیکوئید میکر) ‎−0.005 R است با t ≈ 0.
  فقط در ماه‌های صعودی سود می‌دهد. در آزمون فشار هزینه (×۱٫۵) همهٔ ردیف‌ها منفی‌اند.
- هیچ ردیفی شرط آزمون تکرار روی دادهٔ دست‌نخوردهٔ ۲۰۲۰–۲۰۲۱ را نداشت، پس آن داده دست‌نخورده ماند.
- تا اینجا ۴۵ فرضیه آزموده شده است. پس یک t حدود ۲ به‌تنهایی معنادار نیست (آستانهٔ بونفرونی ≈ ۳٫۰۶).
- **جمع‌بندی:** چیزی به معاملهٔ آزمایشی نمی‌رود. تنها کاندید هنوز H9 با کارمزد هایپرلیکوئید مستقیم است و منتظر پاسخ H8 (مسیر کارمزد) می‌ماند.

# Nobitex spot + margin, BTC swing (2026-12-10)

**Question:** can a BTC swing system on Nobitex (spot long-only, or margin long/short) be net positive after
Nobitex's real costs? Venue facts with sources: `docs/nobitex-venue.md`. Pre-registration: `docs/research-backlog.md`
(commit 9303e9b, written before any run). Reports: `reports/experiments/2026-12-10_N1_*.md`, `_N2_*.md`, `_N3_*.md`.

**Costs that matter** (base tier; a ~$100 account never leaves it): BTCIRT **0.25 % maker and taker**; BTCUSDT
0.10 % maker / 0.13 % taker. Margin uses the same trade fees, plus an extension fee (public rate 0.05 %/day of the
borrowed value, per 8 h, only when the pool is full; modelled as always charged) and a 0.5 %/day pool share of
profits. Max leverage 5× publicly (2× for level-1 users). Shorting is supported on BTCIRT and BTCUSDT. Live spreads
are 3–5 bp, so for small orders the round trip is about **0.55 % (BTCIRT)** / **0.31 % (BTCUSDT)** taker.

**Data:** Nobitex hourly candles from the public UDF endpoint. BTCIRT 2018-03 → 2026-12-10 (76,578 bars), BTCUSDT
2018-10 → 2026-12-10 (71,301 bars), USDTIRT, and daily bars. 1m/15m bars only cover the last 7 days (API limit).
**Caveats:** every bar before 2025-07-01 has volume = 0, and 2018–19 bars are flat. There is a 13-day hole
(2025-06-18 → 2025-07-01). Historical spreads are unknown; today's are used.
Development = 2020-01-01 → 2025-06-30 (66 thirty-day folds, parameters fixed). Holdout = 2025-07-01 → 2026-12-09,
untouched. The backtester was checked against H9: on Binance 1h data with HL fees it reproduces H9
(+0.265 R, t 2.19, 240 trades vs +0.25 R, t 2.12, 241).

## Results (development period, net R per trade; t in brackets)

| Hypothesis / variant | BTCIRT taker | BTCIRT maker | BTCUSDT taker | BTCUSDT maker | trades/day | gross R (before costs) | cost R |
|---|---|---|---|---|---|---|---|
| N1 trend, trailing stop, **spot long-only** | −0.10 (−1.5) | −0.11 (−1.7) | −0.10 (−1.5) | −0.10 (−1.4) | 0.35–0.38 | IRT +0.21, USDT +0.07…+0.09 | 0.32 / 0.17–0.19 |
| N1 trend, trailing, margin long/short | −0.26 (−5.8) | −0.28 (−6.1) | −0.22 (−4.6) | −0.24 (−5.1) | 0.59–0.69 | +0.06…+0.08 / −0.04…0.00 | 0.34 / 0.20–0.23 |
| N1 trend, partial + trail, spot | −0.21 (−4.0) | −0.21 (−4.1) | −0.20 (−3.9) | −0.18 (−3.6) | 0.35–0.38 | +0.11 / −0.02…−0.01 | 0.32 / 0.16–0.19 |
| N1 trend, partial + trail, margin | −0.32 (−9.0) | −0.34 (−9.3) | −0.28 (−7.8) | −0.28 (−8.0) | 0.59–0.69 | ≈ 0 / −0.05…−0.09 | 0.34 / 0.20–0.22 |
| N3 = H9 (book 1h/4h weekdays, 3R), spot | −0.44 (−4.2) | −0.53 (−5.1) | −0.39 (−3.8) | −0.32 (−2.9) | 0.14–0.17 | +0.15…+0.24 / −0.03…−0.01 | 0.68 / 0.31–0.36 |
| N3 = H9, margin long/short | −0.58 (−6.9) | −0.63 (−7.6) | −0.48 (−6.0) | −0.43 (−5.2) | 0.24–0.25 | +0.10…+0.15 / −0.06…−0.05 | 0.73 / 0.37–0.43 |
| N2 lead-lag | — | — | — | — | — | Nobitex lags Binance by 1–2 min (≈ 30 % of the move), catch-up after a ≥ 0.3 % move = 0.10–0.13 % | trigger not met (cost 0.31–0.54 %) → no strategy test |

All 24 strategy rows fail the gate. Each fails expectancy, t, regimes, folds, max DD and cost stress. **No row
qualified for the holdout** (rule: dev expectancy > 0 and t ≥ 1), so the 2025-07 → 2026-12 holdout is still
untouched. Positive folds 12–35 %. Max DD at 0.5 % risk per trade: −37 % to −86 %. Regimes: only N1 spot-trail is positive in bull folds
(+0.05…+0.12 R); every bear-fold result is −0.29…−1.25 R.

## Verdict

1. **No system passes on Nobitex costs**, and none is close. The best rows (N1 spot with a trailing stop) lose about
   0.10 R per trade. Before costs they made +0.21 R (BTCIRT) and +0.07–0.09 R (BTCUSDT); costs took
   0.32 R and 0.17–0.19 R.
2. **Fees are the wall.** At a typical 1.7–1.8 % swing stop, BTCIRT's 0.25 %-per-side fee costs ~0.3 R per trade.
   BTCUSDT is cheaper (0.13 % taker), but the gross edge there is smaller. Break-even for N1-spot-trail on BTCIRT
   would need a round trip ≤ ~0.38 %, i.e. roughly the VIP3 tier (1–5 billion toman of 30-day volume). That is out of
   reach for a ~$100 account.
3. **Margin/short side makes it worse.** Shorts lose: BTCIRT's long drift comes from rial devaluation plus BTC.
   The margin extension fee adds ~0.02 R. Long-only spot is the less bad mode.
4. **N3 (the H9 candidate) does not transfer.** Its 0.25–1 % structural stops make Nobitex fees cost 0.31–0.73 R
   per trade. Also, pre-2025 Nobitex bars have no volume, so its volume filters were inactive in development
   (a data limit, reported rather than patched).
5. **Lead-lag is real but too small.** Nobitex follows Binance with a ~1–2 minute delay. The catch-up is a quarter
   to a third of the round-trip cost.
6. Frequency: N1 0.35–0.7 trades/day, N3 0.15–0.25/day.

**Recommended next step:** do not trade Nobitex with these systems, not even on paper as a money test. Two
things could change the picture, and both should be pre-registered as new hypotheses:
(a) a much slower, lower-turnover system, e.g. daily-bar trend on BTCIRT spot with fewer than ~2 trades/month, where
0.5 % round trips are small next to multi-week moves (the BTCIRT rial-devaluation drift helps long-only);
(b) checking whether Hamed's account gets lower personal fees (VIP tier, maker rebates) or larger leverage. Both
need his account information, which we did not access. Meanwhile the existing H9/HL-direct question (H8) is still
the only route where a candidate cleared the gate.

### خلاصه فارسی

- **هدف:** نوسان‌گیری بیت‌کوین در نوبیتکس، هم اسپات (فقط خرید) و هم تعهدی (خرید و فروش).
- **کارمزد واقعی:** با حساب ~۱۰۰ دلاری در سطح پایه هستیم. بازار تومانی ۰٫۲۵٪ برای هر طرف (میکر و تیکر یکسان)،
  بازار تتری ۰٫۱۰٪ میکر و ۰٫۱۳٪ تیکر. در تعهدی هم همین کارمزد است، به‌علاوهٔ کارمزد تمدید (۰٫۰۵٪ روزانه، هر ۸ ساعت،
  فقط وقتی ظرفیت استخر پر باشد) و سهم ۰٫۵٪ استخر از سود برای هر روز تمدید. اهرم عمومی تا ۵ برابر است و برای سطح یک تا ۲ برابر.
  فروش تعهدی (شورت) روی BTCIRT و BTCUSDT فعال است.
- **نقدشوندگی:** اسپرد حدود ۳ تا ۵ واحد پایه است. برای حساب کوچک لغزش مسئله نیست؛ مسئلهٔ اصلی کارمزد است.
  رفت‌وبرگشت تومانی حدود ۰٫۵۵٪ و تتری حدود ۰٫۳۱٪ می‌شود.
- **نتیجه:** ۲۴ نسخهٔ از پیش ثبت‌شده آزمایش شد (سیستم روند ۱ساعته/۴ساعته با حد ضرر ATR و حد ضرر متحرک، و کاندید H9).
  **هیچ‌کدام از دروازهٔ پذیرش رد نشد.** بهترین نسخه (اسپات، فقط خرید، حد ضرر متحرک) قبل از کارمزد حدود ۰٫۲R سود
  داشت، ولی کارمزد ۰٫۳۲R آن را خورد و نتیجه حدود ۰٫۱۰R- در هر معامله شد. شورت و تعهدی نتیجه را بدتر کرد.
- **تأخیر قیمت نوبیتکس نسبت به بایننس:** واقعی است (۱ تا ۲ دقیقه)، ولی بازگشت قیمت فقط ۰٫۱ تا ۰٫۲٪ است، که از کارمزد
  کمتر است؛ پس قابل معامله نیست.
- **داده‌ها:** کندل‌های نوبیتکس پیش از تیر ۱۴۰۴ حجم صفر دارند و یک وقفهٔ ۱۳روزه در خرداد/تیر ۱۴۰۴ هست.
  کندل ۱ دقیقه‌ای فقط برای ۷ روز اخیر موجود است.
- **پیشنهاد:** فعلاً با این سیستم‌ها در نوبیتکس معامله نکنیم. دو راه بررسی‌شدنی:
  (۱) سیستم روند روزانه با معاملات خیلی کم روی BTCIRT اسپات؛
  (۲) بررسی کارمزد و اهرم واقعی حساب شما (سطح VIP یا تخفیف)، که نیاز به اطلاعات حساب دارد و ما به آن دسترسی نداشتیم.

---

# H14 untouched-period replication of H9 (2026-12-10)

**Run:** `scripts/run_h14.py` — one pre-registered run of H9 `book_1h_4h_weekdays` (parameters unchanged) on
never-used Binance USD-M BTCUSDT 1m data. Planned 2019-09 → 2021-12, but the USD-M archive only starts at
2019-12-31, so the sample is 2019-12-31 → 2021-12-31 (data availability, not a choice). Walk-forward 120 d / 30 d,
20 OOS folds 2020-05-01 → 2021-12-22 (10 bull, 7 bear, 3 range). Report: `reports/experiments/2026-12-10_H14_untouched_2019_2021.md`.

| Fee model | Trades | Win | Net exp R | t | +folds | Regimes + | Max DD % | Stress ×1.5 R | Item 8 (sign +, t ≥ 1) |
|---|---|---|---|---|---|---|---|---|---|
| PerpX taker | 27 | 0.41 | +0.191 | 0.49 | 15 % | 2/3 | −4.3 | −0.027 | no |
| PerpX maker-entry | 26 | 0.42 | +0.317 | 0.79 | 20 % | 2/3 | −4.2 | +0.130 | no |
| HL direct taker | 27 | 0.41 | +0.482 | 1.25 | 25 % | 2/3 (bull −0.09) | −3.4 | +0.410 | **yes** |
| HL direct maker | 26 | 0.42 | +0.610 | 1.52 | 30 % | 3/3 | −3.3 | +0.569 | **yes** |

**Verdict:** gate item 8 is formally met on HL-direct fees (same positive sign, t 1.25 / 1.52), so H9 now satisfies
all eight gate items **on the HL-direct route only** (items 1–7 from the 2022-26 run, item 8 here). As a standalone
run H14 fails items 2, 4 and 5 (27 trades, t < 2, only 25–30 % of folds positive). Caveats: the replication has
very low power (27 trades, ≈ 0.045/day vs 0.15/day in 2022-26 — the 1 % SL cap skips most structural stops in the
high-volatility 2020-21 market), and most of the result comes from bear/range folds. On PerpX fees it still fails.
**Not promoted** (the routine never promotes): flagged for Hamed. Paper trading it requires an HL-direct route (H8);
if that is not possible, H9 is not tradeable as is.

---

# H9 pooled weekday test (2026-12-09)

**Run:** `scripts/run_h9.py` — one pre-registered run of H5a `book_1h_4h_weekdays` (parameters unchanged) on Binance
USD-M BTCUSDT 1m 2022-01 → 2026-12-05 pooled; walk-forward 120 d / 30 d, 55 OOS folds 2022-05-03 → 2026-11-08
(20 range, 19 bull, 16 bear). Report: `reports/experiments/2026-12-09_H9_pooled_weekdays_2022_2026.md`.

| Fee model | Trades | Win | Net exp R | t | +folds | Regimes + | Max DD % | Stress ×1.5 R | Gate 1–7 |
|---|---|---|---|---|---|---|---|---|---|
| PerpX taker | 241 | 0.36 | −0.021 | −0.17 | 44 % | 1/3 | −13.1 | −0.227 | fail (exp, t, regimes, folds, stress) |
| PerpX maker-entry | 236 | 0.35 | +0.010 | 0.08 | 47 % | 1/3 | −10.8 | −0.167 | fail (exp, t, regimes, folds, stress) |
| HL direct taker | 241 | 0.36 | +0.254 | 2.12 | 64 % | 3/3 | −5.5 | +0.184 | **pass** |
| HL direct maker | 236 | 0.35 | +0.284 | 2.33 | 62 % | 3/3 | −5.3 | +0.243 | **pass** |

**Verdict:** first row in the index to clear gate items 1–7 — **only on Hyperliquid-direct fees**; on PerpX it is
break-even at best and fails. It is **not promoted**: (a) gate item 8 requires an untouched period, and both
sub-periods were already used (H5 found it, H7 checked it), so this pooled run is largely the sum of two known
results, not new evidence; (b) the variant was chosen out of ~27 tested variants × 4 fee models, so t ≈ 2.1–2.3
is weaker than it looks; (c) it trades ≈ 0.15/day (≈ 1 per week). Next: H14 (fresh 2019-09 → 2021-12 data,
run once) and H8 (is an HL-direct route available?). The paper trader keeps running book 15m/1h as an ops test only.

---

# Phase-1 findings (2026-12-08)

**Question:** is there any BTC-perp system that stays positive *after real fees, out of sample*?
**Data:** Binance USD-M BTCUSDT 1m 2025-01 → 2026-11 (walk-forward OOS 2025-05-03 → 2026-11-24, 19 folds) and an
untouched holdout 2022-01 → 2024-12 (32 folds). Funding/premium/OI from the Binance archive (HL `fundingHistory`
answered 429). Fee models: PerpX taker 0.145 %, PerpX maker-entry 0.115 % (fills only on trade-through; missed
fills counted), HL taker 0.045 %, HL maker 0.015 %. Gate: see `docs/research-backlog.md`.
Per-experiment reports: `reports/experiments/2026-12-08_H*.md`; all rows: `reports/experiments/index.csv`.

## Ranked results (OOS expectancy R per trade, t-stat in brackets)

| Rank | Variant | PerpX taker | PerpX maker | HL taker | HL maker | Trades | /day | Holdout 2022-24 (PerpX taker / HL maker) |
|---|---|---|---|---|---|---|---|---|
| 1 | atr2_adx20_1h_4h | +0.11 (0.5) | +0.08 (0.4) | +0.39 (1.8) | +0.36 (1.7) | 79 | 0.14 | −0.54 / −0.18 ✗ |
| 2 | atr2_1h_4h | +0.07 (0.4) | +0.05 (0.3) | +0.35 (2.0) | +0.34 (1.9) | 110 | 0.19 | −0.56 / −0.23 ✗ |
| 3 | book_1h_4h_weekdays | +0.05 (0.2) | +0.07 (0.3) | +0.31 (1.6) | +0.33 (1.7) | 93 | 0.16 | −0.14 / **+0.19 (1.2)** |
| 4 | book_1h_4h_eu_us | −0.11 | −0.12 | +0.19 (1.1) | +0.17 | 122 | 0.21 | −0.32 / +0.05 ✗ |
| 5 | confluence_2of3_1h_4h | −0.12 | −0.15 | +0.18 (1.1) | +0.16 | 137 | 0.24 | not run (needs funding 2022-24) |
| 6 | book_1h_4h | −0.14 | −0.16 | +0.16 (1.1) | +0.14 | 152 | 0.27 | −0.40 / −0.05 ✗ |
| 7 | book_1h_4h_funding_filter | −0.14 | −0.17 | +0.16 (1.0) | +0.13 | 123 | 0.22 | — |
| 8 | adx20_1h_4h | −0.18 | −0.18 | +0.12 (0.7) | +0.11 | 114 | 0.20 | −0.39 / −0.03 ✗ |
| 9 | confluence_3of3_1h_4h | −0.17 | −0.18 | +0.13 (0.6) | +0.13 | 63 | 0.11 | — |
| … | maker_pb_1h_4h | — | −0.65 | — | −0.08 | 569 | 1.0 | — |
| … | all 15m/1h variants (book, ATR, ADX, sessions) | −0.53…−0.61 | −0.45…−0.55 | −0.10…−0.19 | −0.03…−0.16 | 600–980 | 1.1–1.7 | — |
| … | maker_pb_15m_1h | — | −0.87 | — | −0.20 | 1429 | 2.5 | — |
| … | basis_mr / funding_mr / oi_trend / book_4h_1d | −0.3…−1.4 | | −0.1…−1.1 | | 4–64 | ≤0.1 | — |

**No variant passes the gate under any fee model** (0 of 108 rows in index.csv).

## Verdict

1. **On PerpX fees nothing works.** The best PerpX result is +0.11 R with t 0.5 on 79 trades, and it flips to
   −0.54 R on the holdout. The ≈0.29 % taker round trip costs 0.3–0.6 R per trade at our 0.5–1 % stops; no tested
   edge is that large.
2. **On HL-direct fees, 1h/4h trend following is roughly break-even to slightly positive** in 2025-26, but the
   most promising candidates (ATR stops, ADX filter, t ≈ 1.8–2.0) **did not replicate** on 2022-24. With ~27
   variants × 4 fee models tested, a t ≈ 2 is what chance alone produces; the holdout confirms that.
3. The only variant that kept its sign on the holdout is **book 1h/4h weekdays-only on HL fees** (+0.31 R in
   2025-26, +0.14…+0.19 R, t ≈ 1 on 2022-24). It is still far from the gate (t < 2, < 150 trades per period) and
   it is negative on PerpX in the holdout. Treat it as a hypothesis, not a system.
4. **Frequency:** everything that is even close to break-even trades 0.1–0.3 times per day. Everything that
   trades ≥ 1/day loses (−0.1…−0.2 R even at HL fees). **30 trades/day is incompatible** with positive
   expectancy at these costs; the data say "fewer, slower trades, cheaper route".
5. The current paper system (book 15m/1h) is negative in research (−0.56 R PerpX); it stays on paper only as an
   operations test of the pipeline. **No live trading is justified.**

## Next experiments (see backlog)

- **H8 — fee route (decision for Hamed):** HL direct from a VM outside Iran (0.045/0.015 %) or PerpX with a
  referral + maker-only is a precondition for any of these edges.
- **H9:** one pre-registered pooled test of book 1h/4h weekdays on 2022-2026 under HL fees (no tuning).
- **H10:** 4h/1d trend following with wider (1–3 %) stops at ≤5× leverage — needs a rule change on the 1 % SL cap.
- **H13:** add multiple-testing control (deflated Sharpe) to the runner.
- **H12:** HL-native microstructure once ≥ 60 days of recorder data exist.

---

# Walk-forward findings — v1 (2026-12-06)

**Data:** Binance USD-M BTCUSDT 1m (proxy for HL BTC-PERP), 2025-01-01 → 2026-12-05 UTC,
1,013,760 bars, 0 missing. Hyperliquid `candleSnapshot` answered HTTP 429 from the research
box, so no HL bars were used (the recorder will retry from another host).

**Protocol:** 120-day train → next 30-day test, rolled monthly: 19 out-of-sample months
(2025-05-03 → 2026-11-24, 570 days). Params picked per fold on train total R (2–16 combos per
strategy); the ML model is trained and thresholded inside the train window with label purging.
Each test month starts at $100; risk rules from plan §5 active (DD halt off for research).
Full tables: `walkforward_results.md`, raw: `walkforward_summary.csv`.

## OOS net expectancy per trade (R), best execution mode per cell

| Strategy | PerpX (0.145/0.115) | PerpX + referral | HL direct (0.045/0.015) | Zero fees (diagnostic) | Max trades/day |
|---|---|---|---|---|---|
| mean_reversion | −0.73 (maker) | −0.58 (maker) | **−0.17** (maker) | −0.002 | 1.6–3.9 |
| meta_ml (GBM) | −0.93 | −0.77 | −0.23 (maker) | −0.03 | 2–6.6 |
| session_breakout | −0.83 | −0.68 | −0.25 (maker) | −0.08 | 2.5–3.2 |
| squeeze_breakout | −0.97 | −0.80 | −0.28 (maker) | −0.09 | 3–5.7 |
| flow_momentum | −0.99 | −0.82 | −0.29 (maker) | −0.03 (fast) | 0.5–2 |
| stoprun_fade | −1.01 | −0.85 | −0.34 (fast) | −0.07 (fast) | 0.5–2 |
| random_baseline (control) | −0.83 | −0.68 | −0.24 (maker) | −0.04 (fast) | 4–15.6 |

Typical monthly result per $100 (taker): PerpX −8% … −41%, HL −3.5% … −28%. No strategy had a
positive OOS expectancy under any real fee scheme, and the "only trade if in-sample was
positive" gate does not rescue any of them (it mostly sits out, or loses a little).

## Conclusions

1. **None are viable.** Even with zero fees, no signal beats the random control by a useful
   margin (best: mean_reversion ≈ −0.002R vs random −0.04R, i.e. ~break-even before fees). There is
   no raw edge large enough to pay any realistic fee.
2. **PerpX fees are fatal for this style:** break-even win rate ≈ 42–50% at our SLs vs realized
   20–35%. Costs are 0.6–1.0R per trade. HL-direct cuts this to ~0.17–0.35R, still not enough.
3. **30 trades/day is not reachable under the risk rules.** One position, SL 0.25–1% and TP 3×SL
   give 30–140-minute holds; even random entries only reach ~10–16 trades/day. Forcing more
   trades means tighter stops, which the fee math (plan §3) already rules out.
4. The model is conservative (SL first on ambiguous bars, 0.5 bp taker + 1 bp stop slippage,
   trade-through maker fills). Optimism of ~0.03–0.07R would not change any conclusion.

## What could still be worth testing (not done here)
- Longer horizons (15m–4h) with wider stops so fees fall below ~0.1R, at far fewer trades/day.
- HL order-book / trade data (record via websocket) for microstructure signals; candles are too coarse.
- Maker-only execution with queue modelling, only relevant on HL-direct fees.
- Funding/basis or cross-venue signals rather than pure price patterns.

## Phase 3 update (2026-12-06): order-flow signals

Order-flow / order-book proxies from the Binance archive (aggTrades, bookDepth, OI metrics; 92 days,
30d→7d walk-forward, 8 OOS weeks) were tested: no strategy is positive under PerpX fees; at HL-direct fees only
the phase-2 `mean_reversion` setup is marginally positive (+0.05 R, t≈0.4, not significant). 2:1 RR and maker-only
entries do not change the conclusion. Max OOS frequency ~6 trades/day. Details:
`reports/microstructure_results.md`.
