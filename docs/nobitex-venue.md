# Nobitex venue facts (Phase A, collected 2026-12-10)

All facts below were read on **2026-12-10 (Asia/Tehran)** from the sources given. "unverified" = not confirmed
from an official source or not checkable without an account. Raw copies (docs HTML/OpenAPI, JSON responses) are
kept under `data/nobitex/docs/` and `data/nobitex/raw/` (gitignored). Nothing here used a key, a login or a
private endpoint; no order was placed.

Sources:
- [S1] Official API docs, https://apidocs.nobitex.ir/ and OpenAPI files https://apidocs.nobitex.ir/openapi/{market_data,spot_trade,margin_trade,websocket,options}.yaml
- [S2] Live public endpoint `GET https://apiv2.nobitex.ir/v2/options` (field `nobitex.tradingFees`, `minOrders`, `amountPrecisions`, `pricePrecisions`)
- [S3] Live public endpoint `GET https://apiv2.nobitex.ir/margin/markets/list`
- [S4] Fee page https://nobitex.ir/pricing/
- [S5] Help: margin fees & pool share https://nobitex.ir/help/discover/position/how-are-fees-and-pool-share-of-commitment-position-profits-calculated/ (last updated 1404/09/04)
- [S6] Help: liquidation https://nobitex.ir/help/discover/position/what-is-liquidation-in-commitment-trading-and-when-does-it-happen/ (last updated 1405/08/26)
- [S7] Help: leverage https://nobitex.ir/help/discover/position/how-much-leverage-can-i-get-against-margin/ (last updated 1405/08/25)
- [S8] Help: extension length https://nobitex.ir/help/discover/position/how-long-can-i-extend-my-commitment-position/ (last updated 1405/08/25)
- [S9] API FAQ https://apidocs.nobitex.ir/faq and general notes https://apidocs.nobitex.ir/general_notes
- [S10] Live public order books `GET https://apiv2.nobitex.ir/v3/orderbook/{BTCIRT,BTCUSDT,USDTIRT}` sampled every 30 s (data/nobitex/books.jsonl) and the public websocket (data/nobitex/ws/)
- [S11] Live `GET https://apiv2.nobitex.ir/market/stats?srcCurrency=btc,usdt`

## 1. Fees, margin rules, instrument specs

| Item | Value | Source |
|---|---|---|
| Spot fee, IRT (toman) markets, base tier (30-day volume < 100M toman) | maker 0.25 %, taker 0.25 % | S2, S4 |
| Spot fee, USDT markets, base tier | maker 0.10 %, taker 0.13 % | S2, S4 |
| Volume tiers (30-day, toman): VIP1 100M–300M · VIP2 300M–1B · VIP3 1–5B · VIP4 5–20B · VIP5 20–80B · VIP6 > 80B | IRT maker/taker 0.17/0.20 · 0.15/0.19 · 0.125/0.175 · 0.10/0.155 · 0.09/0.145 · 0.08/0.135 %; USDT 0.095/0.12 · 0.09/0.11 · 0.08/0.10 · 0.07/0.10 · 0.065/0.095 · 0.06/0.09 % | S2, S4 |
| Tier recomputed | daily, 03:00–04:00 Tehran, on the trailing 30 days | S4 |
| Margin trade fee | same schedule as spot (charged on the open and the close trade) | S5 |
| Margin extension fee | charged per **8 h** period on the delegated (borrowed) value, **only when the lending pool's free capacity is exhausted** (otherwise free); rate floats with supply/demand. Public `positionFeeRate` = **0.0005** (0.05 %/day) for BTCIRT and BTCUSDT; side-specific rates only for logged-in users | S3, S4, S5 |
| Pool profit share | 0.5 % of the realised profit per extension day (none for the first day); only if the position is profitable | S4, S5 |
| Max extension | 60 days, then auto-closed at market | S4, S8 |
| Leverage | public maxLeverage **5** for BTCIRT and BTCUSDT; help says 1–20× exist, **level-1 users up to 2×**, higher levels up to 20×, per coin/pool | S3, S7 |
| Shorting BTC | yes, `sellEnabled: true` on BTCIRT and BTCUSDT (also `buyEnabled`) | S3 |
| Margin markets | BTCIRT **and** BTCUSDT (USDTIRT is not a margin market) | S3 |
| Liquidation | commitment ratio 1.10 for 1–5×, 1.03 for 5.5–20×; uses a "mark price" = weighted average of several global exchanges' spot prices and Nobitex (lower weight) | S6, other-tips help page |
| Liquidation warning | ratio 1.15 (1–5×), 1.04 (5.5–20×) | other-tips help page |
| Min order | `minOrders`: rls 500,000 (= 50,000 toman), usdt 0.5 — unit interpretation of the USDT figure **unverified** | S2 |
| Max order | `maxOrders`: rls 50,000,000,000, usdt 200,000 | S2 |
| Amount step (BTC) | 0.000001 BTC (BTCIRT and BTCUSDT) | S2 |
| Tick size | BTCIRT 10 rials (= 1 toman); BTCUSDT 0.01 USDT; USDTIRT 10 rials | S2 |
| Price units | REST/WS prices on IRT markets are in **rials**; the UDF history returns IRT prices in **toman** (observed: 1.43e10 vs 1.43e11 in the order book) | S1, S10, observation |

## 2. API

| Item | Fact | Source |
|---|---|---|
| Base URL | `https://apiv2.nobitex.ir` (testnet `https://testnetapiv2.nobitex.ir`) | S1 |
| Public market data | `GET /v3/orderbook/{symbol}` (300/min), `/v2/depth/{symbol}` (300/min), `/v2/trades/{symbol}` (last 20 trades, 60/min), `/market/stats` (20/min), `/market/udf/history` OHLC (60/min, ≤ 500 candles per call, `page` for older data; resolutions 1, 5, 15, 30, 60, 180, 240, 360, 720 min, D/2D/3D; **1–30 min candles only for the last 7 days**) | S1 |
| History actually available (UDF) | BTCIRT 60 min from 2018-03, BTCUSDT 60 min from 2018-10 (see Phase B); **volume = 0 for every bar before 2025-07-01**, a 13-day gap 2025-06-18 → 2025-07-01 | observation |
| Auth | API key: Ed25519 signature over `timestamp + method + path + body`, headers `Nobitex-Key`, `Nobitex-Signature`, `Nobitex-Timestamp`; or session token `Authorization: Token …`. Keys have READ / TRADE (/ withdraw) permissions, optional IP whitelist and expiry | S1 (getting-started, spot_trade.yaml securitySchemes) |
| Spot orders | `POST /market/orders/add`, `/market/orders/status`, `/market/orders/list`, `/market/orders/update-status` (cancel), `/market/orders/replace`, `/market/orders/cancel-old`, `/market/trades/list`, `/market/orders/edit-exit-orders` | S1 |
| Margin | `GET /margin/markets/list`, `/liquidity-pools/list`, `POST /wallets/transfer` (spot ↔ margin wallet), `/margin/v2/delegation-limit`, `POST /margin/orders/add`, `/positions/list`, `/positions/{id}/status`, `/positions/{id}/close`, `/positions/{id}/edit-collateral`, `/margin/orders/edit-exit-orders` | S1 |
| Order types (spot and margin) | limit, market, stop_market, stop_limit, **OCO** (limit + stop-limit, one cancels the other) | S1 |
| Server-side TP/SL | `exitOrders` on a **limit** parent order places TP (limit) + SL (stop-limit) automatically after the fill — spot and margin — but documented as **beta, "available to some users"**; otherwise use OCO after the fill | S1 |
| Order rate limit | **300 order requests / 10 min, shared between spot and margin**; 429 carries `backOff` seconds; repeated violations → token blocked 2 min; > 100 bad-token calls / 30 min → IP blocked | S9 |
| Bot identification | send `User-Agent: TraderBot/<name-version>` | S9 |
| **IP requirement** | "requests must be sent from an Iranian IP" (FAQ). From this research box the public REST/WS endpoints answered (intermittent timeouts and a few HTTP 403 on deep history paging, waited out); private endpoints were not tried | S9, observation |
| Websocket | `wss://ws.nobitex.ir/connection/websocket` (Centrifugo). Public channels without token: `public:orderbook-{SYM}`, `public:orderbook-{SYM}-{5|24}-{100|1000}ms`, `public:trades-{SYM}`, `public:candle-{SYM}-{RES}`, market stats; private orders/trades channels with a token from `/auth/ws/token/`. Ping `{}` must be answered within 20 s | S1 |

## 3. Liquidity (live sample)

Public order book `/v3/orderbook` sampled every 30 s [S10] (`scripts/nobitex_sample_books.py`, summary by
`scripts/nobitex_liquidity_summary.py`). Depth is in quote units; IRT figures converted rial → toman. The impact is the
average fill vs mid for a market order of that size (spread included). This is one ~30-minute weekday sample, so
it is **not** a time-of-day profile.

173 snapshots (1 failed requests), 2026-12-10 13:46 → 2026-12-10 14:17 Asia/Tehran

| market | n | spread bp median | p10–p90 | depth ±10 bp (bid/ask) | depth ±50 bp (bid/ask) | impact bp, small / mid / large order (buy, sell) |
|---|---|---|---|---|---|---|
| BTCIRT | 57 | 3.07 | 0.00–17.68 | 853,584,079 / 76,184,327 IRT (toman) | 2,436,523,287 / 2,278,235,621 IRT (toman) | 10,000,000 IRT (toman): 2.3/1.7; 100,000,000 IRT (toman): 7.7/2.3; 1,000,000,000 IRT (toman): 21.9/5.5 |
| BTCUSDT | 58 | 5.01 | 0.60–10.31 | 458 / 3,360 USDT | 11,456 / 16,305 USDT | 100 USDT: 2.8/3.8; 1,000 USDT: 3.5/8.3; 10,000 USDT: 13.6/13.8 |
| USDTIRT | 58 | 13.02 | 1.39–19.63 | 100,807,351 / 1,815,176,784 IRT (toman) | 3,876,362,715 / 6,201,924,246 IRT (toman) | 10,000,000 IRT (toman): 6.5/6.7; 100,000,000 IRT (toman): 6.7/9.2; 1,000,000,000 IRT (toman): 8.1/16.5 |

Websocket top-of-book over ~40 min (13:48–14:27 Tehran): median spread BTCUSDT 5.5 bp, BTCIRT 3.3 bp [S10].

24 h volume (`/market/stats`, 2026-12-10 14:28 Tehran) [S11]: **BTCIRT 52.5 BTC** (≈ 775 billion toman);
**BTCUSDT 103.3 BTC** (≈ 5.13 M USDT); USDTIRT 2.06 M USDT. Last prices: BTCIRT 14,291,000,004 toman, BTCUSDT 47,912 USDT,
USDTIRT 298,738 toman.

For a ~$100 account (≈ 30M toman), every order fits inside the best level or two. The realistic taker cost is then
about **half the spread (≈ 2–3 bp) + fees**. Slippage is not the problem; fees are (0.25 % per side on IRT).
