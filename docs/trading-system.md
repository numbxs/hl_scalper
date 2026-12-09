# BTC trading system spec — "book system" v1

Status: specified, implemented, backtested, running as a **paper trader** (no real orders). Owner: Hamed.
Code: `signals/book.py` (setup/entry/stop), `risk/manager.py` (sizing + every limit), `journal.py`
(SQLite journal + R statistics), `live/paper.py` (paper trader), `live/execution.py` (paper / matriix
executors), `dashboard/app.py` (monitoring). Results: `reports/book_system_results.md`.

The system follows the well-known frameworks of three books. No book text was available while writing this;
the rules below follow each book's widely known core ideas, cited by topic, not by quote or page.

- **John J. Murphy, *Technical Analysis of the Financial Markets*.** The analysis: trend, support/resistance, moving averages, volume, oscillators/divergence, multiple timeframes.
- **Van K. Tharp, *Trade Your Way to Financial Freedom*.** The system architecture: objectives, system components, R-multiples, expectancy, position sizing, and fitting the system to the trader.
- **Mark Douglas, *Trading in the Zone*.** The execution discipline: probabilistic thinking, an edge as a defined set of conditions, risk accepted in advance, consistency, and judging results over a sample.

The design goal is a **robust, mechanical, auditable system**, not the "best signal".

---

## 1. Objectives (Tharp: define objectives before the system)

| Objective | Value | Note |
|---|---|---|
| Market | BTC perpetual on Hyperliquid, via PerpX (app.matriix.ir) | paper first, then live |
| Capital | ~$100 | |
| Risk per trade (1R) | 0.5 % of equity | fixed fractional |
| Reward:risk | 3:1 on every position (TP at +3R, SL at −1R) | user rule |
| Max leverage | 20x isolated, with notional ≤ 5× equity | effective leverage ≤ 5x |
| Worst day | −8R (≈ −4 %) then stop for the UTC day | |
| Worst week | −10 % then stop for the ISO week | |
| Max drawdown | −20 % from peak → halt (manual restart after review) | |
| Trades per day | **user wish: ≥ 30. Realistic for this design: ~1.5/day** | see §8 |

The conflict between "≥ 30 trades/day" and the other objectives is a real objective conflict.

- A 3:1 bracket with a stop of at least 0.25 % needs a move of at least 0.75 % to win. One position at a time and fees of 0.3 % of notional round-trip make high frequency structurally unprofitable.
- Tharp's point that the system must fit the trader's objectives cuts both ways: the objectives must also be mutually consistent.
- This spec keeps every risk rule and is honest about frequency.

## 2. System components (Tharp)

| Component | Rule | Principle | Code |
|---|---|---|---|
| Market filter / setup | Higher-timeframe (HTF = 1h) trend must be up (close > EMA50, EMA20 > EMA50, EMA50 higher than 3 bars ago) for longs, mirror for shorts; otherwise no trades | Murphy: identify the major trend first and trade in its direction; moving averages as trend filters; Dow theory trend definition | `htf_trend()` |
| Timeframes | HTF 1h sets direction, entry TF 15m times the entry, 1m is used only for execution | Murphy: multiple-timeframe analysis (longer chart for trend, shorter chart for timing) | `BookParams.htf_min/tf_min` |
| Entry A: pullback | In an uptrend, the 15m low touched the 15m EMA20 within the last 3 bars (pullback to support/MA). Then a 15m bar closes above EMA20 *and* above the previous bar's high (trend resumption). MACD histogram rising (momentum confirmation). Volume ≥ 20-bar average (volume confirmation). Mirror for shorts. | Murphy: buy dips in uptrends; MAs as dynamic support; volume should confirm the trend; momentum oscillators for timing | `entry_frame()` |
| Entry B: breakout | In an uptrend, a 15m close above the highest high of the previous 20 bars (resistance), on volume ≥ 1.5× average. Rejected if RSI(14) is more than 5 points below its prior-20-bar high (bearish divergence: price high not confirmed by momentum). Mirror for shorts. | Murphy: support/resistance and breakouts; volume confirms breakouts; divergence between price and oscillator is a warning | `entry_frame()` |
| Conflict rule | If long and short conditions coincide, no trade. Pullback has priority over breakout on the same bar. | Keep rules unambiguous (Douglas: edge = a defined set of conditions) | |
| Initial stop (1R) | Structure stop: beyond the lowest low (long) / highest high (short) of the last 5 entry-TF bars, plus a 0.05 % buffer. If tighter than 0.25 % it is **widened** to 0.25 % (never tightened). If wider than 1 % the signal is **skipped** (journal: `skipped_wide_stop`). | Murphy: stops go where the market proves the idea wrong (beyond support/resistance). Tharp: the initial stop defines 1R. | `sl_pct`, `stop_px` |
| Profit-taking exit | Fixed TP at entry ± 3 × stop distance, placed together with the entry as one bracket. Default is pure 3:1, as the user asked. | Tharp: exits are part of the system and are defined in R | engine / executor |
| Time stop | Close at market after 24 h if neither TP nor SL is hit. This is a documented deviation for capital efficiency (one-position rule). | Tharp: exits include time-based exits | `max_hold_bars=1440` |
| Position sizing | size = (0.5 % × equity) / (entry × stop%), rounded down to 0.00001 BTC. Capped at 5× equity notional. Below $10 notional → no trade. | Tharp: position sizing is the main lever for meeting objectives; percent-risk model | `position_size()` |
| Risk limits | See §5 | Tharp + user rules | `RiskManager` |

**Optional partial exits (not active).** One option would be to take part of the position at 1.5–2R and trail the rest. It is *not* implemented because the user asked for pure 3:1. If it is ever enabled, it must be:

- recorded as a deviation in this document;
- re-backtested;
- journaled with its own setup tag.

## 3. Parameters (deliberately few, fixed a priori)

`htf_min=60, tf_min=15, ema_fast=20, ema_slow=50, breakout_n=20, vol_mult=1.5, swing_n=5, stop_buffer=0.05 %`.
These are textbook defaults, chosen before testing, and are **not optimised**. Walk-forward compares only five pre-declared variants:

- 5m vs 15m entry timeframe;
- 1h vs 4h trend timeframe;
- pullback-only vs breakout-only vs both.

Changing a parameter is a system change: re-run `scripts/book_backtest.py`, record it here, bump the system name (`book_v2`, …).

## 4. Analysis method (Murphy) in plain terms

1. **Trend first.** Use the 1h chart and its EMA20/EMA50 structure. No trend means no trade, which happens about 18 % of the time on BTC.
2. **Location.** Buy pullbacks to the moving average in an uptrend, or buy breaks of resistance (mirror for downtrends).
3. **Confirmation.** Volume must expand on the trigger bar. Momentum (MACD histogram / RSI) must agree. An unconfirmed new high (divergence) vetoes a breakout.
4. **Invalidation.** The stop goes beyond the recent swing (market structure), not at an arbitrary percentage.
5. **Timing.** A 15m bar close triggers the entry; the order goes out at the next 1m bar.

All indicator values are computed only from **closed** bars:

- A 1h bar becomes visible at its last minute.
- A 15m signal fires on the 1m bar that closes the 15m bar.

Tests check that truncating history never changes a past signal (causality). They also check that the live decision function equals the backtest signal (parity).

## 5. Risk management (hard rules, `risk/manager.py`)

| Rule | Value | What happens |
|---|---|---|
| Risk per trade | 0.5 % equity at the stop | sizing formula |
| Notional cap | ≤ min(20, 5) × equity | size reduced (journal counts `capped_notional`) |
| Leverage / margin | 20x isolated | liquidation distance ≈ 3.8 % long / 3.7 % short |
| Stop range | 0.25 % – 1 % | outside: rejected (`sl_out_of_range`) |
| Liquidation buffer | liq distance ≥ 3 × stop | else rejected (`liq_too_close`) |
| Min order | $10 notional | else rejected |
| Positions | 1 at a time | new signals ignored while in a trade (journal: `signal_skipped`) |
| Daily stop | −8R realised in the UTC day | no entries until next UTC day |
| Cooldown | 2 min after a losing trade | |
| Loss streak | pause 30 min after 6 consecutive losses; stop for the day after 10 | |
| Weekly stop | −10 % from the week's starting equity | no entries until next ISO week |
| Drawdown halt | −20 % from peak equity | trader halts; restart only after review |

**One implementation for backtest and live.** The backtester and the paper trader call the *same* `RiskManager`. A regression check showed identical trades before and after the refactor. Its state is persisted in the journal, so a restart cannot reset the day or week counters.

## 6. Execution discipline (Douglas), implemented as code

| Principle (Douglas, paraphrased) | Implementation |
|---|---|
| Think in probabilities: any single trade can lose even when the edge is valid | Evaluation is never per trade. The dashboard shows expectancy and SQN over all trades, over the last 30, and in **blocks of 20 trades**. |
| An edge is a defined set of conditions, nothing more | Signals are pure functions of closed bars (`signals/book.py`); there is no discretionary input. |
| Define and accept the risk before entering | The stop, 1R in dollars and the TP are computed and journaled *before* the position opens. The bracket goes out with the entry. |
| Take every valid signal (consistency) | The trader enters on every signal that passes the risk manager. Skips are logged with a reason: position open, data health, or risk rule. |
| No discretionary override | There is **no** manual entry/exit/resize command and no "skip next trade" flag. The only human controls are stopping the process and changing code (a new system version). |
| Judge the system over a sample (e.g. 20–30 trades), not on the last trade | The review rule is to change nothing until a 20-trade block is complete, then compare its expectancy and win rate to the backtest distribution. |
| Every trade is recorded | `journal.py` stores per trade: setup, side, the signal bar's indicator values, entry/SL/TP, size, 1R in $, exit reason, fees, PnL, R and equity after. It also stores every risk event, halt and rejection. |

## 7. Statistics (Tharp)

- **R-multiple** = PnL / initial risk in dollars, after fees.
- **Expectancy** = mean R.
- **SQN** = √N × mean(R) / stdev(R); SQN(100) caps N at 100 for comparison.
- All three are computed by `journal.r_stats()` and shown on the dashboard.
- **Break-even win rate at 3:1** = 25 % plus the fee drag. At PerpX taker fees with a 0.55 % stop, the fee drag is ≈ 0.5R per trade.

## 8. Expected performance (honest, from `reports/book_system_results.md`)

Test period: 19 OOS months (2025-05 → 2026-11), Binance 1m data as a proxy, default parameters.

| | trades/day | win rate | expectancy (R) | SQN | $100 continuous | positive months |
|---|---|---|---|---|---|---|
| zero fees (diagnostic) | 1.57 | 28.9 % | +0.01 | +0.25 | $103 | 12/19 |
| HL-direct fees | 1.57 | 28.4 % | −0.17 | −2.95 | $46 | 5/19 |
| PerpX fees | 1.45 | 26.7 % | −0.61 | −10.2 | $8 | 0/19 |

Conclusions:

- **The design is sound and fully mechanical, but on this data the classical rules have no edge before costs.** PerpX fees make the system lose.
- The paper phase validates mechanics: signals, sizing, brackets, journal, halts, dashboard.
- Going live at PerpX fees is expected to lose roughly 0.45 % of equity per day until the −20 % halt triggers. Levers are listed in the results report:
  - lower fees (HL direct / maker);
  - wider structural stops on higher timeframes;
  - accepting low frequency.

## 9. Operating procedure

1. **Paper (now).** `python -m hl_scalper.live.paper` runs on live Hyperliquid BTC data, with PerpX fees (0.1 % builder + HL taker 0.045 %) and slippage. Fills are simulated at the touch; TP/SL trigger on trade prints. The dashboard is `python -m hl_scalper.dashboard` on port 8050.
2. **Review gate.** After at least 20 paper trades (~2 weeks at ~1.5/day), compare the block statistics with the backtest. Check that no mechanical errors occurred: every trade has SL and TP, sizing is right, halts fire.
3. **Live (later, Hamed's decision).** Implement the signing in `MatriixExecutor`:
   - EIP-191 request auth + EIP-712 action, via `/v1/actions/prepare` → `submit`;
   - `intent.tpSl` carries TP/SL on the entry;
   - leverage via `/v1/account/leverage` (isolated 20x);
   - builder fee read from `/v1/meta`.

   Start with the minimum size. The key comes only from the environment (`MATRIIX_API_KEY_ID`, `MATRIIX_API_WALLET_KEY`), from a 0600 secrets file outside git. Live mode needs both `--live` and `HL_SCALPER_LIVE_TRADING=1`, and it is OFF by default.
4. **Never.** Use the master key, commit a key, or override a signal or limit by hand.

---

## خلاصه فارسی

**هدف:** سیستمی مکانیکی و قابل‌ممیزی برای معامله‌ی بیت‌کوین پرپچوال روی هایپرلیکوئید (از طریق متریکس/PerpX)، بر اساس اصول سه کتاب. تمرکز روی طراحی و منطق درست است، نه پیدا کردن «بهترین سیگنال».

**مورفی (تحلیل):**
- روند را در تایم‌فریم بالاتر (۱ ساعته: قیمت بالای EMA50، EMA20 بالای EMA50 و شیب مثبت) تشخیص بده و فقط هم‌جهت با روند معامله کن.
- ورود را در تایم‌فریم پایین‌تر (۱۵ دقیقه) زمان‌بندی کن، با یکی از دو الگو:
  - **پولبک:** برگشت قیمت به EMA20 و سپس بسته شدن کندل بالای سقف کندل قبل.
  - **شکست:** شکست مقاومتِ ۲۰ کندل اخیر.
- تأیید با حجم (حجم بیشتر از میانگین) و مومنتوم (هیستوگرام MACD). واگرایی RSI ورود شکستی را رد می‌کند.
- حد ضرر ساختاری است: پشت کف/سقف ۵ کندل اخیر.

**تارپ (ساختار سیستم):**
- هر جزء سیستم مشخص و جداگانه تعریف شده: ستاپ، تریگر ورود، حد ضرر اولیه (۱R)، خروج با سود (TP روی ۳R)، و اندازه‌ی پوزیشن.
- اندازه‌ی پوزیشن اهرم اصلی است: ریسک ثابت ۰٫۵٪ از سرمایه در هر معامله.
- سیستم با R-multiple، امید ریاضی (Expectancy) و SQN سنجیده می‌شود. اهداف باید با هم سازگار باشند: ۳۰ معامله در روز با نسبت ۳:۱ و کارمزد PerpX سازگار نیست.

**داگلاس (اجرا و ذهنیت):**
- هر معامله‌ی تکی ممکن است ببازد. «لبه» فقط مجموعه‌ای از شرایط تعریف‌شده است.
- ریسک قبل از ورود تعیین و پذیرفته می‌شود.
- همه‌ی سیگنال‌های معتبر بدون استثنا اجرا می‌شوند و هیچ دخالت دستی وجود ندارد: در کد هیچ دستوری برای ورود یا خروج دستی نیست.
- هر معامله در ژورنال ثبت می‌شود و قضاوت فقط روی نمونه‌های ۲۰ تا ۳۰ معامله‌ای انجام می‌شود.

**مدیریت ریسک (بدون تغییر):**
- ریسک هر معامله ۰٫۵٪، اهرم ۲۰x ایزوله، ارزش پوزیشن حداکثر ۵ برابر سرمایه.
- حد ضرر بین ۰٫۲۵٪ و ۱٪، و فاصله‌ی لیکوئید شدن حداقل ۳ برابر حد ضرر.
- فقط یک پوزیشن باز در هر زمان.
- توقف روزانه در −۸R، کول‌داون بعد از ضرر، توقف هفتگی در −۱۰٪، و توقف کامل در افت ۲۰٪.
- هر پوزیشن TP و SL با نسبت ۳ به ۱ دارد.

**نتیجه‌ی صادقانه‌ی بک‌تست (۱۹ ماه خارج از نمونه):**
- حدود ۱٫۵ معامله در روز (نه ۳۰).
- بدون کارمزد تقریباً سر به سر (+۰٫۰۱R در هر معامله).
- با کارمزد هایپرلیکوئید مستقیم: −۰٫۱۷R.
- با کارمزد PerpX: −۰٫۶۱R، یعنی سیستم در حالت فعلی سودده نیست. دلیل اصلی کارمزد است: هر رفت‌وبرگشت در PerpX حدود ۰٫۵R هزینه دارد.

**مسیر پیشنهادی:**
۱. پیپرترید کوتاه برای اطمینان از درستی مکانیک‌ها: سیگنال، سایز، TP/SL، ژورنال و توقف‌ها.
۲. بازبینی بعد از ۲۰ معامله.
۳. تصمیم درباره‌ی نسخه‌ی اصلی. اهرم‌های قابل‌تغییر: کارمزد کمتر (API مستقیم هایپرلیکوئید یا سفارش میکر)، حد ضرر بازتر در تایم‌فریم بالاتر، یا پذیرفتن تعداد معامله‌ی کمتر.

کلید API فقط از متغیر محیطی خوانده می‌شود و حالت لایو به‌طور پیش‌فرض خاموش است.
