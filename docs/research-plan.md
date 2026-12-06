# BTC perp scalping bot on Hyperliquid via PerpX (app.matriix.ir) — research & design

Status: research/design only. No keys were requested, no orders placed, no accounts touched.
Prepared 2026-12-06 (Asia/Tehran). Owner: Hamed Mirz.

## 0. TL;DR (فارسی)

- `app.matriix.ir` یک فرانت‌اند به نام **PerpX** روی **Hyperliquid mainnet** است (غیرنگهدار؛ کلید اصلی پشت پس‌کی/کیف پول کاربر). خودش **API عمومی** دارد: «کلید API» = همان API wallet هایپرلیکوئید (فقط معامله، بدون برداشت).
- **PerpX روی هر سفارش یک builder fee اضافه می‌کند: ۰٫۱۰٪ (با کد معرف ۰٫۰۷۵٪)** علاوه بر کارمزد هایپرلیکوئید. یعنی کارمزد all-in تیکر ۰٫۱۴۵٪ در هر طرف، رفت‌وبرگشت ≈ ۰٫۲۹٪ از نوتیونال. در اهرم ۲۰x و کل مارجین ≈ ۵٫۸٪ مارجین فقط برای کارمزد.
- با این کارمزد، اسکالپ تیکر با SL زیر ~۱٪ عملاً ضرر قطعی است (win-rate لازم برای سربه‌سر در RR=3 و SL=۰٫۳٪ می‌شود ≈ ۴۹٪؛ روی HL مستقیم ≈ ۳۲٫۵٪).
- اگر همان API wallet را مستقیم به `api.hyperliquid.xyz` وصل کنیم (بدون builder) کارمزد تیکر/تیکر ≈ ۰٫۰۹٪ و میکر/میکر ≈ ۰٫۰۳٪ است. این از نظر فنی طبق مستندات HL ممکن است، ولی باید شرایط PerpX را بررسی کنیم.
- **مانع دسترسی/حقوقی:** شرایط استفاده HL افراد/ساکنان مناطق تحریمی را «Restricted Person» می‌داند و منابع ثالث می‌گویند API هایپرلیکوئید برای IP ایران `restrictions=a` (مسدود) برمی‌گرداند. این باید قبل از هر کار لایو توسط خود حامد روشن شود؛ ما راه دور زدن (VPN و …) را طراحی نمی‌کنیم.
- BTC: حداکثر اهرم ۴۰x، اهرم ۲۰x مجاز؛ حداقل ارزش سفارش ۱۰ دلار؛ اندازهٔ گام سایز ۰٫۰۰۰۰۱ BTC.

## 1. How app.matriix.ir relates to Hyperliquid

Method: fetched the SPA shell, its JS bundles and the public `/meta` and `/meta/openapi.json` endpoints, plus the in-app docs (bundled in the JS). Raw material is in `research/` and `research/src/` (e.g. `research/en_fees.md`, `research/api_en.md`, `research/en_endpoints.md`, `research/src/mx_meta.json`, `research/src/mx_meta_openapi.json.json`). WebFetch cannot render it (JS app); curl on the bundles works.

Facts (all from matriix's own pages/bundle):
- Product name is **PerpX** (`<title>PerpX</title>`, manifest), domains `matriix.ir` (marketing), `app.matriix.ir` (app), `docs.matriix.ir` (docs), `signer.matriix.ir` (passkey signer). Sources: https://app.matriix.ir/ , https://app.matriix.ir/site.webmanifest , https://matriix.ir
- `GET https://app.matriix.ir/meta` returns `"hlNetwork":"mainnet","hlApiUrl":"https://api.hyperliquid.xyz","chainId":42161` → it is a front-end/relay on **Hyperliquid mainnet** (Arbitrum chainId). Same on-chain account as the Hyperliquid account of that address. Marketing: "orders go straight to Hyperliquid's on-chain order book", "PerpX never holds funds or keys; each order is signed on your device".
- Account model: passkey (or connected wallet). The master key stays behind the passkey in the browser and never leaves it. There is a recovery/backup ceremony. So we **cannot** (and should not) get the master key; bots must use an API wallet.
- Deposits: USDC from Nobitex or from Arbitrum/HyperEVM wallets; withdrawals need the master key (in browser).
- **Builder code / extra fee: yes.** The app approves a builder fee ("The {{platform}} fee could not be approved…", "Each account can approve at most ten builder fees"). In-app Fees doc (bundled): "The rate you see is two pieces: the exchange's base schedule and PerpX's own platform fee… same on maker and taker." Starting tier all-in: **taker 0.145% / maker 0.115% (no referral); taker 0.120% / maker 0.090% (with referral code)**. PerpX fee = 0.100% (0.075% with referral) at tier 0, falling with 14-day volume (0.088% >$5M, …). A referral code can only be entered **before the first trade** and can't be changed later. Hyperliquid's own builder cap is 0.1% on perps ([builder codes](https://hyperliquid.gitbook.io/hyperliquid-docs/trading/builder-codes.md)), so PerpX charges the maximum.
- **PerpX has its own public REST API** (`/v1/...`, OpenAPI at https://app.matriix.ir/meta/openapi.json, "PerpX Public Trading API v0.1.0"):
  - Key = a Hyperliquid **API wallet**: can place/modify/cancel orders and read the account; can never withdraw/transfer/approve other keys. Created in app: Settings → API keys → Create; shows `keyId` (pk_…) and the private key once. **One live key per account.** On-chain approval expires (HL max 180 days — [exchange endpoint, approveAgent](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/exchange-endpoint.md)); `GET /v1/account/limits` reports expiry.
  - Auth: 4 headers `X-Api-Key, X-Api-Ts, X-Api-Nonce, X-Api-Sign` (EIP-191 signature over `perpx-api-v1\n<deploymentId>\n<keyId>\n<METHOD>\n<path>\n<sha256(body)>\n<ts>\n<nonce>`).
  - Actions are **signed by us** (API wallet, EIP-712); platform only relays. Easiest: `POST /v1/actions/prepare` → sign digest → `POST /v1/actions/submit`. Fee is on the order: read `builder` from `GET /v1/meta` and send `builderFee`; mismatch → `409 BUILDER_FEE_CHANGED`.
  - Endpoints: read `/v1/meta, /v1/markets, /v1/markets/meta, /v1/markets/:coin/book|mid, /v1/account/summary|orders|fills|limits`; trade `/v1/orders, /v1/orders/cancel, /v1/orders/modify, /v1/account/leverage, /v1/account/isolated-margin, /v1/actions/prepare|submit`. No websocket, no withdrawals, no "close all", no TWAP via API.
  - Order intent schema supports `orderType: market|limit|trigger|positionTpsl`, `tif: Gtc|Ioc|Alo`, `reduceOnly`, `tpsl`, `triggerPx`, `slippage` (market, default 8%), and **`tpSl: {tpPrice, slPrice}`** attached to an order (so TP+SL on entry is supported).
  - Limits (per key): HL read-weight budget, separate signed-action budget, 600 req/min HTTP counter by default; the exchange's per-address limit applies on top. Error `IP_NOT_ALLOWED` exists (meaning not documented — maybe a per-key IP allowlist; ask PerpX).
  - Unverified: the `/v1` base host. `GET https://app.matriix.ir/v1/...` returned the SPA HTML for unauthenticated GETs, so the API origin/path routing must be confirmed with a real key (or PerpX docs `docs.matriix.ir/docs/api/...`).
- Matriix testnet: bundle has a testnet mode/watermark (`/meta.hlNetwork === "testnet"`) but no public testnet URL was found; the deployed `/meta` says mainnet.

### What this means for the bot — two execution paths

| | Path A: PerpX `/v1` API (API key) | Path B: our own code → `api.hyperliquid.xyz` using the same API wallet key |
|---|---|---|
| Signing | API wallet | API wallet (same key; HL accepts agent signatures for the master account — [nonces & API wallets](https://hyperliquid.gitbook.io/hyperliquid-docs/for-developers/api/nonces-and-api-wallets.md)) |
| Fee | HL fee + PerpX 0.10% (0.075% w/ referral) per fill | HL fee only (builder is optional per order) |
| Data/WS | REST only, per-key read budget | Full HL info + websocket, higher flexibility |
| Extras | Simple | `scheduleCancel` dead-man's switch, `expiresAfter`, batched orders, `normalTpsl` grouping |
| Risk | Relay dependency; fee kills scalping | PerpX ToS stance unknown (needs checking); account data must be queried by master address, not agent address; registering another unnamed agent deregisters this one (1 unnamed + 3 named agents per account) |

Conclusion: **Path A is not viable for 30+/day scalping at 0.29% round-trip (see §3). Path B (or a native HL account) is needed for the numbers to have any chance.** Path B still trades the very same account/funds; the master key is never needed. Ask PerpX (support) whether orders sent directly to HL with the API wallet are acceptable, and note one caveat: PerpX's own UI will keep working and its builder-fee approval stays on-chain but unused.

## 2. Hyperliquid facts (official docs: https://hyperliquid.gitbook.io/hyperliquid-docs/)

| Topic | Fact | Source |
|---|---|---|
| API wallets | Agent/API wallets sign on behalf of a master or sub-account; "only used to sign" (cannot withdraw — withdraw/transfer need the account key); query data with the **master address**, not the agent. 1 unnamed + up to 3 named agents per account; named agents may carry `valid_until` (max 180 days). Registering a new unnamed agent deregisters the old one. Don't reuse deregistered agent addresses (nonce pruning/replay). Nonces: 100 highest per signer, must be in (T−2d, T+1d); one API wallet per trading process. | nonces-and-api-wallets; exchange-endpoint (approveAgent) |
| Python SDK | `hyperliquid-python-sdk` 0.24.1 on PyPI (Python ≥3.9). Examples: `basic_order.py`, `basic_tpsl.py`, `basic_builder_fee.py`, `basic_ws.py`. | https://pypi.org/project/hyperliquid-python-sdk/ , https://github.com/hyperliquid-dex/hyperliquid-python-sdk/tree/master/examples |
| TP/SL attached | `order` action with `grouping: "normalTpsl"` = parent + child TP/SL in one action; `"positionTpsl"` = TP/SL tied to the position. Trigger order: `t: {trigger: {isMarket, triggerPx, tpsl: "tp"|"sl"}}`, `r: true` (reduce-only). Triggers use **mark price**; TP/SL market orders have 10% slippage tolerance; limit-TP/SL lets you bound slippage. Children of a parent order are placed only if the parent fully fills (or partially fills then cancels for insufficient margin); cancelling an unfilled/partial parent cancels the children. | exchange-endpoint; trading/take-profit-and-stop-loss-orders-tp-sl; SDK `basic_tpsl.py` |
| BTC max leverage | **40x** (margin tier 0–$150M notional; 20x above). Testnet meta `BTC: maxLeverage 40, szDecimals 5`. Any integer leverage 1..max can be set; so 20x is allowed. | trading/margin-tiers; trading/margining; testnet `meta` (mainnet `meta` returned HTTP 429 from the box IP, so mainnet values are from the docs) |
| Cross vs isolated | Cross default; isolated supported per position (isolated margin can be added/removed). Maintenance margin = ½ of initial margin at max leverage → **1.25% of notional for BTC** (40x max). | trading/margining; trading/liquidations; margin-tiers |
| Liquidation price | `liq = p − side·margin_available/size/(1 − l·side)`, `l = 1/maintenance_leverage`; isolated: `margin_available = isolated_margin − maintenance_margin`. At 20x isolated BTC: **long liq ≈ −3.80%, short ≈ +3.70%** from entry (before fees/funding; computed). Liquidation uses mark price; backstop liquidation (<⅔ maintenance) keeps the maintenance margin. | trading/liquidations |
| Min order | "Order must have minimum value of $10." (API error text) | exchange-endpoint (order response example) |
| Tick/lot | Prices: ≤5 significant figures and ≤ `6 − szDecimals` decimals (integers always allowed). BTC `szDecimals=5` → size step **0.00001 BTC** (≈$0.45 at the recent ~$45k price). At ~$45,000 price tick is effectively **$1** (derived from the rule). | for-developers/api/tick-and-lot-size |
| Fees (tier 0, base) | **Perp taker 0.045%, maker 0.015%.** Tiers need 14d weighted volume >$5M for the next step; staking discounts need ≥10 HYPE for 5%. HL referral code: 4% discount on fees for first $25M volume. Maker rebate only above 0.5% of 14d maker volume. Fee is on notional, charged on every fill; fills' `fee` field includes builder fee. | trading/fees; referrals; info-endpoint (userFills) |
| Funding | Hourly. Interest component 0.01%/8h = 0.00125%/h; cap 0.5%/h. Negligible for minutes-long holds but must be logged. | trading/funding |
| Rate limits | Per IP: REST weight 1200/min (exchange action weight `1+floor(n/40)`; most info calls 20, light ones 2); ≤10 WS connections, 30 new/min, 1000 subscriptions, 2000 WS msgs/min. Per address: 1 request per 1 USDC traded since inception + initial buffer of 10,000; batched orders count n; when throttled 1 req/10s; cancels get a larger budget; open-order cap 1000. | for-developers/api/rate-limits-and-user-limits |
| Dead-man switch | `scheduleCancel` action cancels all open orders at a scheduled time (Path B only). | exchange-endpoint (Schedule cancel) |
| Testnet | `https://api.hyperliquid-testnet.xyz`, app `app.hyperliquid-testnet.xyz`. Faucet: **1,000 mock USDC**, requires a prior **mainnet deposit from the same address**: https://app.hyperliquid-testnet.xyz/drip | onboarding/testnet-faucet |
| WebSocket | `wss://api.hyperliquid.xyz/ws`: `candle` (1m,3m,5m,15m… intervals), `trades`, `l2Book`, `bbo`, `orderUpdates`, `userEvents`, `userFills`, `webData3`. Server closes after 60s silence → send `{"method":"ping"}`. | websocket/subscriptions; timeouts-and-heartbeats |
| Dashboard data | `info`: `userFills` (≤2000 latest), `userFillsByTime` (paginate 500), `userFunding`, `historicalOrders`, `portfolio`, `clearinghouseState`, `userFees`, `userRateLimit`, `candleSnapshot` (only the latest 5000 candles → we must record our own history). Fill fields include `closedPnl, dir, fee, crossed, startPosition`. | info-endpoint |
| Geo | ToS §1.6: not available to Restricted Persons (US, Ontario, residents/citizens of sanctioned jurisdictions); §3.1.5 prohibits concealing location (VPN/proxy). The app calls `info {"type":"legalCheck","user":..}`; `restrictions:"a"` = actions blocked. Third-party monitor (cp0x, probe 2026-10-28) reports Iran residential IP → API `restrictions=a`. | https://app.hyperliquid.xyz/terms ; https://restricted.cp0x.com/monitor/hyperliquid ; https://nktkas.gitbook.io/hyperliquid/api-reference/info-methods/legalcheck |

Note: HL mainnet `/info` returned HTTP 429 from this box's IP (shared egress, France) on every try, so I did not test `legalCheck` from here and used testnet `meta` for BTC specs.

## 3. Fee math (BTC, tier 0, no volume discounts)

Definitions: `f` = round-trip fee as % of **notional**; at 20x with the whole margin used, % of margin = 20·f. TP = 3·SL (SL distance `d` in % of price). Win = +3d−f, loss = −(d+f) (fees on both; SL slippage ignored → real life slightly worse). Break-even win rate `p* = (d+f)/(4d)`; with no fees p* = 25%.

Inputs: HL base taker 0.045% / maker 0.015% (https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md); PerpX all-in taker 0.145% / maker 0.115% (0.120% / 0.090% with referral) (PerpX in-app Fees doc, bundled in https://app.matriix.ir/assets/TestnetWatermark-Vu0xDoY4.js).

| Scheme | RT fee % notional | RT fee % of margin @20x full-notional | $ per round trip on $2000 notional |
|---|---|---|---|
| HL direct taker/taker | 0.090% | 1.8% | $1.80 |
| HL direct maker entry + taker exit | 0.060% | 1.2% | $1.20 |
| HL direct maker/maker | 0.030% | 0.6% | $0.60 |
| PerpX no-ref taker/taker | 0.290% | 5.8% | $5.80 |
| PerpX no-ref maker entry+taker exit | 0.260% | 5.2% | $5.20 |
| PerpX no-ref maker/maker | 0.230% | 4.6% | $4.60 |
| PerpX ref taker/taker | 0.240% | 4.8% | $4.80 |
| PerpX ref maker entry+taker exit | 0.210% | 4.2% | $4.20 |
| PerpX ref maker/maker | 0.180% | 3.6% | $3.60 |

Break-even win rate at TP=3*SL: p*=(d+f)/(4d)
| Scheme (RT fee) | SL 0.15% | SL 0.2% | SL 0.3% | SL 0.5% | SL 1.0% |
|---|---|---|---|---|---|
| HL direct taker/taker (0.090%) | 40.0% | 36.3% | 32.5% | 29.5% | 27.3% |
| HL direct maker entry + taker exit (0.060%) | 35.0% | 32.5% | 30.0% | 28.0% | 26.5% |
| HL direct maker/maker (0.030%) | 30.0% | 28.7% | 27.5% | 26.5% | 25.8% |
| PerpX no-ref taker/taker (0.290%) | 73.3% | 61.2% | 49.2% | 39.5% | 32.2% |
| PerpX no-ref maker entry+taker exit (0.260%) | 68.3% | 57.5% | 46.7% | 38.0% | 31.5% |
| PerpX no-ref maker/maker (0.230%) | 63.3% | 53.8% | 44.2% | 36.5% | 30.8% |
| PerpX ref taker/taker (0.240%) | 65.0% | 55.0% | 45.0% | 37.0% | 31.0% |
| PerpX ref maker entry+taker exit (0.210%) | 60.0% | 51.2% | 42.5% | 35.5% | 30.2% |
| PerpX ref maker/maker (0.180%) | 55.0% | 47.5% | 40.0% | 34.0% | 29.5% |

Min SL distance d so fee <= X of risk (d >= f/X)
| Scheme | fee<=25% of R | fee<=10% of R |
|---|---|---|
| HL direct taker/taker | 0.36% (TP 1.08%) | 0.90% (TP 2.70%) |
| HL direct maker entry + taker exit | 0.24% (TP 0.72%) | 0.60% (TP 1.80%) |
| HL direct maker/maker | 0.12% (TP 0.36%) | 0.30% (TP 0.90%) |
| PerpX no-ref taker/taker | 1.16% (TP 3.48%) | 2.90% (TP 8.70%) |
| PerpX no-ref maker entry+taker exit | 1.04% (TP 3.12%) | 2.60% (TP 7.80%) |
| PerpX no-ref maker/maker | 0.92% (TP 2.76%) | 2.30% (TP 6.90%) |
| PerpX ref taker/taker | 0.96% (TP 2.88%) | 2.40% (TP 7.20%) |
| PerpX ref maker entry+taker exit | 0.84% (TP 2.52%) | 2.10% (TP 6.30%) |
| PerpX ref maker/maker | 0.72% (TP 2.16%) | 1.80% (TP 5.40%) |

liq dist 20x isolated BTC: long 3.80% short 3.70%

Daily fee drag at 30 trades/day, equity $100, risk 1% ($1)/trade
| SL % | notional/trade | daily volume | HL taker/taker | HL maker+taker | PerpX no-ref taker/taker | PerpX ref taker/taker |
|---|---|---|---|---|---|---|
| 0.2 | $500 (margin@20x $25.0) | $15,000 | $13.50 (13.5% eq) | $9.00 (9.0% eq) | $43.50 (43.5% eq) | $36.00 (36.0% eq) |
| 0.3 | $333 (margin@20x $16.7) | $10,000 | $9.00 (9.0% eq) | $6.00 (6.0% eq) | $29.00 (29.0% eq) | $24.00 (24.0% eq) |
| 0.5 | $200 (margin@20x $10.0) | $6,000 | $5.40 (5.4% eq) | $3.60 (3.6% eq) | $17.40 (17.4% eq) | $14.40 (14.4% eq) |
| 1.0 | $100 (margin@20x $5.0) | $3,000 | $2.70 (2.7% eq) | $1.80 (1.8% eq) | $8.70 (8.7% eq) | $7.20 (7.2% eq) |

Fee in R-units (fee/d) and WR needed incl. 4pd-d-f: expectancy per trade at WR w:
HL direct taker/taker d=0.3 WR=0.25 EV=-0.300R
HL direct taker/taker d=0.3 WR=0.30 EV=-0.100R
HL direct taker/taker d=0.3 WR=0.35 EV=+0.100R
HL direct taker/taker d=0.3 WR=0.40 EV=+0.300R
HL direct taker/taker d=0.5 WR=0.25 EV=-0.180R
HL direct taker/taker d=0.5 WR=0.30 EV=+0.020R
HL direct taker/taker d=0.5 WR=0.35 EV=+0.220R
HL direct taker/taker d=0.5 WR=0.40 EV=+0.420R
PerpX no-ref taker/taker d=0.3 WR=0.25 EV=-0.967R
PerpX no-ref taker/taker d=0.3 WR=0.30 EV=-0.767R
PerpX no-ref taker/taker d=0.3 WR=0.35 EV=-0.567R
PerpX no-ref taker/taker d=0.3 WR=0.40 EV=-0.367R
PerpX no-ref taker/taker d=0.5 WR=0.25 EV=-0.580R
PerpX no-ref taker/taker d=0.5 WR=0.30 EV=-0.380R
PerpX no-ref taker/taker d=0.5 WR=0.35 EV=-0.180R
PerpX no-ref taker/taker d=0.5 WR=0.40 EV=+0.020R


Interpretation:
- **HL direct, taker/taker: 0.09% RT = 1.8% of margin at full 20x; maker/maker 0.03% = 0.6%.** **PerpX: 0.29% RT = 5.8% of margin (no referral), 0.24% = 4.8% (referral).**
- Realistic exit is taker for SL (market trigger) and usually for TP; entry can be maker (ALO) but then fills are not guaranteed (adverse selection). Plan around the "maker entry + taker exit" row (HL 0.06%).
- To keep fees ≤25% of risk (R): SL ≥ 0.36% (taker/taker) or 0.24% (maker entry) on HL direct; on PerpX SL ≥ 1.04–1.16% — but then TP is 3.1–3.5% and the 60-min TP hit rate for a random entry is ~2–4% (see §3.1).
- Break-even win rate at SL 0.3%: **HL taker/taker 32.5%, HL maker+taker 30%, PerpX no-ref 49.2%, PerpX ref 45%.** The best realistic scalping edges rarely exceed mid-30s% at 3:1 on 1–5m BTC, so PerpX fees are very likely a structural loser.
- At 30 trades/day, 1% risk ($1) per trade on $100 equity:  daily fee drag at SL 0.3% (notional $333/trade, $10k volume/day) is **$6–9 (6–9% of equity) on HL direct vs $24–29 (24–29%) on PerpX** — per day, before any trading loss. Total daily volume of $10k is nowhere near the $5M/14d needed for the next fee tier.
- 20x leverage is not what drives risk: with risk-based sizing, a 0.3% SL at 1% risk implies ~3.3x effective leverage. 20x only caps max position (equity×20 = $2,000 notional on $100) and sets liquidation distance (~3.8%).

### 3.1 Is there any room? Volatility & zero-edge baseline

Data: Binance spot BTCUSDT 1m candles from the public data mirror (https://data-api.binance.vision/api/v3/klines), 30,000 candles (2026-11-15 → 2026-12-06, last close $45,038.69). This is a proxy for HL BTC-PERP (HL candles are limited to the latest 5000; the recorder in the plan will fix that). Script: `research/analysis.py` (run from `research/src/`); fee tables: `research/feemath.py`.

```
N candles 30000 from 2026-11-15 16:06:00 to 2026-12-06 12:05:00 last close 45038.69
1m range pct: median 0.082 mean 0.127 p25 0.050 p75 0.147 p90 0.264
5m range pct: median 0.211 mean 0.316 p25 0.138 p75 0.366 p90 0.644

Random-entry (no-edge) baseline, TP=3*SL, 60-min timeout, gross (before fees):
SL%  n  TPhit%  SLhit%  timeout%  avgGross%/trade  (avg gross in R)
0.10 8554  25.8  72.0   2.2  +0.0073  +0.073R
0.15 8554  22.4  69.7   8.0  +0.0060  +0.040R
0.20 8554  18.1  65.2  16.6  +0.0038  +0.019R
0.30 8554  12.1  54.5  33.4  +0.0040  +0.013R
0.50 8554   6.1  36.7  57.2  +0.0044  +0.009R
0.75 8554   3.0  23.6  73.5  +0.0015  +0.002R
1.00 8554   1.7  15.8  82.4  +0.0075  +0.007R
```
Reading: median 1m range is only ~0.08% (≈ the entire fee of a taker round trip on HL, 0.09%). A 0.1–0.15% SL is inside normal 1-minute noise. A random-entry baseline (no edge) lifts TP hit rate to ~26% only at SL 0.10%; at SL 0.3% it is ~12% in 60 min (the rest mostly stop out or time out). A signal needs to move the hit rate from ~12–18% to the 30%+ break-even band — a large ask on pure 1m technicals — and 30 trades/day on 1–5m is feasible volume-wise but must come from an edge, not from forcing entries. Honest expectation: most retail 1–5m scalpers at tier-0 fees do not beat fees; the dashboard and gating phases below exist to find out cheaply before real money.

## 4. Proposed architecture

```
 ┌────────────┐   candles/trades/L2 (WS)   ┌──────────────┐  signals   ┌──────────────┐
 │ HL WS/info │ ─────────────────────────▶ │ Data+Feature │ ─────────▶ │ Signal engine │ (N strategies, each emits
 └────────────┘                             │ (recorder)   │            └──────┬───────┘   side, entry, SL dist, score)
        ▲                                   └──────┬───────┘                   ▼
        │ orders/cancels (agent-signed)            │ SQLite/Postgres    ┌──────────────┐ approve/size/veto
 ┌──────┴──────┐  fills/orderUpdates (WS)          ▼                    │ Risk manager │◀── equity, positions, PnL,
 │  Executor   │◀────────────────────────── ┌──────────────┐            └──────┬───────┘     kill-switch state
 │ (SDK/own)   │ ── trade log, fills ─────▶ │    Store     │ ◀─────────────────┘
 └─────────────┘                            └──────┬───────┘
        ▲ scheduleCancel / kill                    ▼
        └────────────── Watchdog/alerts ──▶  Dashboard (FastAPI + simple UI or Grafana) + Telegram/alerts
```

Components
1. **Data recorder**: WS `candle` 1m/5m, `trades`, `l2Book`/`bbo` for BTC; persist raw (parquet/SQLite) from day 1 (needed for backtest because candleSnapshot ≤5000). Backfill history from Binance/other.
2. **Signal engine**: pluggable strategies, each returns `{side, entry_type, sl_pct, score}`; a combiner (vote/weighted/meta-labeler) decides; TP is always exactly 3×SL.
3. **Risk manager** (hard gate, no strategy may bypass; stateless rules + persisted state).
4. **Executor**: one atomic `order` action with `grouping: "normalTpsl"` (entry + reduce-only TP trigger + reduce-only SL trigger) so the position is never naked; verify via `orderUpdates`/`clearinghouseState` that both children are resting after the entry fills; if not, immediately send `positionTpsl` or flatten. Enter with aggressive IOC limit (bounded slippage) or ALO; SL as market trigger with explicit limit price for slippage bound (TP can be a limit trigger). Fill/ack reconciliation on every restart. One API wallet per bot process. Optional `scheduleCancel` heartbeat (dead-man switch) on Path B. Pre-trade: set leverage to 20x isolated for BTC (`updateLeverage`).
5. **Store**: Postgres or SQLite (WAL): signals (incl. rejected), orders, fills (with `fee`, builder fee, `closedPnl`), funding, equity snapshots, risk events, config version.
6. **Dashboard**: equity curve & drawdown, trades table (entry/exit, R multiple, fee, slippage vs intended, holding time, signal source), net PnL after fees/funding, win rate, avg win/loss, expectancy (R), profit factor, trades/day, fee % of gross, per-strategy attribution, rejected-signal reasons, live position/TP/SL/liq distance, kill-switch status & limits used, API latency/errors. Nightly reconcile with `userFillsByTime`/`userFunding`/`portfolio`.
7. **Watchdog**: heartbeat, stale-data detection (no candle for >10s → no new entries), clock-skew check (nonce/timestamp), API expiry check (alert 14 days before agent expiry), alerts to chat.

Hosting (24/7)
- Small VPS (1 vCPU/1–2 GB, ~$5/mo), systemd or Docker, process auto-restart, secrets via env/secret store (API wallet key only; never the master key), SSH key-only, firewall, time sync (chrony). Latency is not critical at 1–5m horizons.
- This Grok Bot box is fine for research, backtests and paper trading, but not for live: it may be replaced, and its egress IP was rate-limited (HTTP 429) by HL's API.
- **Location/eligibility:** choose a host in a jurisdiction where HL/PerpX access is permitted and where the account owner is permitted (HL ToS §1.6). Do not use IP-masking to get around geo restrictions (ToS §3.1.5). This is the gating item for Path B; with Path A the order IP seen by HL is PerpX's relay, but the account owner's eligibility under HL's terms still applies — Hamed must decide this himself; flag, don't engineer around.

## 5. Risk-management proposal (equity ≈ $100)

| Rule | Proposal | Why |
|---|---|---|
| Risk per trade | **0.5% equity ($0.50)** in phases 4a, max 1% ($1) after proof. Size = risk / SL distance, rounded down to 0.00001 BTC, notional ≥ $10 | At SL 0.3% → $167 notional (0.5%) / $333 (1%) |
| Leverage | Set 20x **isolated**, but cap notional ≤ 5× equity (≤ $500) regardless | 20x allowed, but sizing by risk keeps real leverage ~2–5x; isolated limits loss to margin |
| SL distance bounds | 0.25% ≤ SL ≤ 1.0%; TP = 3×SL exactly; reject if fee-adjusted RR < 2.5 | Below ~0.25% fees+noise dominate; above 1% the 3% TP rarely hits |
| Liquidation check | Reject unless liq distance ≥ 3× SL distance (20x iso long −3.8%, short +3.7% → SL ≤ ~1.2%). After fill, read `liquidationPx` from `clearinghouseState` and assert SL is inside it | Never let liquidation precede stop |
| Max concurrent positions | **1** (HL perps are net per asset; no hedged long+short; no averaging down/martingale) | Keeps R accounting clean |
| Daily kill-switch | Stop new entries for the UTC day at **−8R (−4% equity at 0.5% risk)**; flatten + cancel-all; resume next day | MC below: even a winning 35% WR strategy touches −6R on 19% of days, so a tighter limit just truncates good days |
| Cooldowns | After 6 consecutive losses: 30 min pause; after 10: stop for the day. After any SL, 1–3 candle cooldown | 7-loss streaks per day are normal at ~30% WR |
| Equity-based halts | Weekly −10%: stop & manual review; peak-to-trough −20% (equity < ~$80) or equity < $70: hard stop | Preserve capital; manual restart only |
| Market filters | Skip if spread > ~1.5 bps, L2 depth thin, stale data, funding extreme, minutes around scheduled macro events, latency > threshold, 1m range > p95 (news spikes) | Slippage/spread eat a 0.3% SL |
| Order integrity | Entry + TP + SL always in one action; verify children rest; reconcile every restart; unknown position ⇒ flatten; every order has cloid, `expiresAfter` set to a few seconds | No naked positions |
| API/safety | API wallet only (cannot withdraw); key in secret store; alert 14 days before agent expiry; rotate key (don't reuse addresses); daily withdraw is by Hamed only | Limits blast radius to trading losses |
| Fee guard | Pre-trade: expected fee in R must be ≤ 0.25R, else skip | Enforces the §3 minimum distances |
| Trade-count target | 30/day is a **target** reached through several signals, not a quota; never relax SL/score thresholds to hit it | Forced trades destroy edge |

Daily-loss Monte Carlo (30 trades/day, win +3R / loss −1R, fees ignored; 200k simulated days):
```
Monte Carlo of 30 trades/day, 3R win / -1R loss (fees already folded into R: net win +3R-f, loss -(1R+f) ignored here)
WR 25%: EV/day -0.0R | P(day touches -6R) 53% | P(touches -8R) 39% | P(touches -10R) 29% | P(day ends < 0) 51% | median worst intraday -6.0R
WR 30%: EV/day +6.0R | P(day touches -6R) 34% | P(touches -8R) 21% | P(touches -10R) 14% | P(day ends < 0) 28% | median worst intraday -3.0R
WR 35%: EV/day +12.0R | P(day touches -6R) 19% | P(touches -8R) 10% | P(touches -10R) 6% | P(day ends < 0) 12% | median worst intraday -2.0R
WR 40%: EV/day +18.0R | P(day touches -6R) 10% | P(touches -8R) 5% | P(touches -10R) 2% | P(day ends < 0) 4% | median worst intraday -1.0R
WR 30%: median longest losing streak/day 7, P(>=8 in a row) 40%, P(>=10) 20%
WR 35%: median longest losing streak/day 6, P(>=8 in a row) 26%, P(>=10) 11%
```

## 6. Candidate signal approaches for BTC 1m–5m

All emit side + SL distance (ATR-scaled, clipped to 0.25–1.0%), TP = 3×SL. Each must show positive net expectancy **after 0.06–0.09% fees** in walk-forward tests.
1. **Volatility-compression breakout** (Bollinger/Keltner squeeze or ATR-percentile low, then 1m/5m close outside range with volume spike). Natural fit for 3:1 (low win rate, large winners). 
2. **Order-flow / book imbalance momentum**: trade-flow imbalance (signed volume over last 10–60s), L2 depth imbalance, microprice drift from HL WS; trade the continuation for 1–5 min. Highest fit for many small trades, needs recorded L2 data and maker-ish execution.
3. **Mean reversion after exhaustion**: z-score of price vs VWAP/EMA with RSI(2/3) extreme + wick rejection, only in low-ADX regimes; SL beyond the wick.
4. **Liquidation/stop-run fade**: large 1m range (>p95) with long wick and volume climax, enter against the spike with SL beyond the extreme (3:1 is natural).
5. **Opening-range / session breakout** (Asia/EU/US opens, funding timestamps on the hour) with trend filter from 15m/1h EMA.
6. **Ensemble / meta-labeling**: gradient-boosted or logistic model trained with triple-barrier labels (TP 3d / SL d / timeout) on features from 1–4 above; signals only when predicted P(TP first) clears the fee-adjusted break-even (~32–35%). Strict walk-forward, purged CV.
Other sources Hamed mentioned ("signals from various places"): external signal feeds/Telegram/TradingView webhooks can be added as another strategy adapter, but must pass the same risk manager and be backtested/forward-tested before use.

## 7. Phased rollout

0. **Decisions & access (week 0):** eligibility/geo check by Hamed; ask PerpX about direct-HL use of the API wallet; choose Path A/B; referral code (only if staying on PerpX and before first trade); create API key (Hamed does it in the app; we never see the master key); store the private key in the box/VPS secret store only.
1. **Data + backtest (weeks 1–2):** recorder running (WS candles/trades/L2 from HL, continuous); backfill from Binance; event-driven backtester with realistic fee model (taker/maker per fill, 0.045/0.015% HL and a PerpX variant), slippage, ALO fill rules, mark-price triggers; triple-barrier evaluation; walk-forward. Gate: net expectancy > 0 after fees across ≥ 3 regimes, break-even-adjusted.
2. **Paper trade (2 weeks):** live HL data, simulated orders using the executor interface; compare fills/slippage to model; dashboard live.
3. **Testnet (plumbing):** verify `normalTpsl` behaviour (children placement, partial fills, cancel), reconcile/restart logic, kill-switch, dead-man switch. Needs testnet funds: faucet requires a prior mainnet deposit from the same address; if the PerpX passkey address is used we need a PerpX testnet deployment (none found), otherwise a separate throwaway test wallet with its own mainnet deposit. Alternative: tiny mainnet with $10 notional orders.
4. **Small live ($100):** risk 0.25–0.5% per trade ($0.25–0.5), one position, kill-switch armed, two weeks. Gate to continue: ≥300 trades, net PnL after all fees ≥ 0, realized slippage ≤ model +25%, zero naked positions/incidents, kill-switch tested. Then raise to 1% risk; scale capital only after ≥4 positive weeks.
5. **Iterate:** per-signal attribution; drop losers; add maker-entry logic; revisit fee tier/referral if volume ever justifies.

## 8. What we need from Hamed
1. Confirm eligibility/jurisdiction question for Hyperliquid/PerpX (ToS §1.6) and where the bot will run; decide if proceeding. (Blocking for live.)
2. Do you already have trades on the PerpX account? (Referral code can only be added before the first trade.) Which referral code, if any?
3. Account **master address** (public, 0x…; needed to read balance/fills) — never the master key.
4. Create a PerpX API key (Settings → API keys → Create); the private key is shown once → provide via secret store/env only on the host (not in chat if avoidable); also the `keyId`. Confirm scopes (`read`, `trade`) and key expiry date.
5. Approval to ask/check PerpX about direct-to-HL use of the API wallet (Path B), or to use native HL API with a separate account.
6. Confirm risk limits above (0.5% risk/trade, −8R daily stop, 1 position, SL 0.25–1%) and that 30 trades/day is a target not a hard quota.
7. Decide hosting (VPS) and alert channel (Telegram/Slack/email).

## 9. Sources
- Hyperliquid docs: fees https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees.md · exchange endpoint …/for-developers/api/exchange-endpoint.md · info endpoint …/for-developers/api/info-endpoint.md · rate limits …/for-developers/api/rate-limits-and-user-limits.md · nonces & API wallets …/for-developers/api/nonces-and-api-wallets.md · websocket …/for-developers/api/websocket/subscriptions.md · tick & lot …/for-developers/api/tick-and-lot-size.md · margining …/trading/margining.md · margin tiers …/trading/margin-tiers.md · liquidations …/trading/liquidations.md · TP/SL …/trading/take-profit-and-stop-loss-orders-tp-sl.md · builder codes …/trading/builder-codes.md · funding …/trading/funding.md · referrals …/referrals.md · testnet faucet …/onboarding/testnet-faucet.md
- Python SDK: https://github.com/hyperliquid-dex/hyperliquid-python-sdk (examples/basic_tpsl.py), PyPI 0.24.1
- PerpX/matriix: https://app.matriix.ir/meta , https://app.matriix.ir/meta/openapi.json , bundled docs in https://app.matriix.ir/assets/TestnetWatermark-Vu0xDoY4.js (Fees, Create an API key, Authenticate a request, Sign an action, Endpoints, Errors), https://docs.matriix.ir , https://matriix.ir
- Geo/ToS: https://app.hyperliquid.xyz/terms , https://restricted.cp0x.com/monitor/hyperliquid , https://cipher-intelligence.io/blog/hyperliquid-restricted-countries/ , https://nktkas.gitbook.io/hyperliquid/api-reference/info-methods/legalcheck
- Market data for volatility: https://data-api.binance.vision/api/v3/klines (BTCUSDT 1m)

## 10. Open items / uncertainty
- Mainnet `meta` could not be queried (HTTP 429 from the box IP); BTC specs rely on docs + testnet meta.
- PerpX `/v1` base host and ToS regarding direct-to-HL use with its API wallet are unverified; `IP_NOT_ALLOWED` semantics unknown.
- Volatility/baseline stats are from Binance spot, not HL perp; slippage and maker fill probability not measured. Fee numbers assume tier 0 and no HYPE staking/referral discount on HL.
- Whether PerpX's builder fee also applies to trigger (TP/SL) child fills is assumed yes ("every order carries the fee"); verify on first live fills (`fee` includes builder fee).
