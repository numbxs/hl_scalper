"""Minimal public REST client for Nobitex (no auth, no private endpoints).

Endpoints (https://apidocs.nobitex.ir/openapi/market_data.yaml, accessed 2026-12-10):
  GET /v3/orderbook/{symbol}      300 req/min
  GET /v2/depth/{symbol}          300 req/min
  GET /v2/trades/{symbol}         60 req/min (last 20 trades)
  GET /market/stats               20 req/min
  GET /market/udf/history         60 req/min, <=500 candles/request, `page` for older batches;
                                  1/5/15/30-minute candles only for the last 7 days
  GET /margin/markets/list        30 req/min (public; personalised when authenticated)
  GET /v2/options                 system options (fee tiers, precisions, min orders)
The docs ask bots to send `User-Agent: TraderBot/<name-version>` and state that requests should come
from an Iranian IP (https://apidocs.nobitex.ir/faq).
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request

BASE_URL = "https://apiv2.nobitex.ir"
USER_AGENT = "TraderBot/hl_scalper-research-0.1"
RESOLUTIONS = ("1", "5", "15", "30", "60", "180", "240", "360", "720", "D", "1D", "2D", "3D")


class NobitexError(RuntimeError):
    pass


class PublicClient:
    """Public endpoints only. `min_interval` spaces calls; 429 responses honour `backOff`."""

    def __init__(self, base_url: str = BASE_URL, timeout: float = 30.0, min_interval: float = 1.1,
                 retries: int = 4, opener=None, sleep=time.sleep):
        self.base_url, self.timeout, self.min_interval, self.retries = base_url.rstrip("/"), timeout, min_interval, retries
        self._open = opener or urllib.request.urlopen
        self._sleep, self._last = sleep, 0.0

    def get(self, path: str, params: dict | None = None) -> dict:
        url = self.base_url + path + ("?" + urllib.parse.urlencode(params) if params else "")
        err: Exception | None = None
        for attempt in range(self.retries + 1):
            wait = self._last + self.min_interval - time.monotonic()
            if wait > 0:
                self._sleep(wait)
            self._last = time.monotonic()
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            try:
                with self._open(req, timeout=self.timeout) as r:
                    return json.loads(r.read().decode())
            except urllib.error.HTTPError as e:
                err = e
                if e.code == 429:
                    try:
                        back = float(json.loads(e.read().decode()).get("backOff", 15))
                    except Exception:
                        back = 15.0
                    self._sleep(back + 1)
                    continue
                if e.code >= 500 or e.code == 403:  # 403 seen transiently (WAF): slow down, never work around
                    self._sleep(30 * (attempt + 1) if e.code == 403 else 2 ** attempt)
                    continue
                raise NobitexError(f"{e.code} {url}") from e
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:  # flaky route: retry
                err = e
                self._sleep(2 ** attempt)
        raise NobitexError(f"giving up on {url}: {err}")

    # --- market data -------------------------------------------------------------------------
    def orderbook(self, symbol: str) -> dict:
        return self.get(f"/v3/orderbook/{symbol}")

    def trades(self, symbol: str) -> dict:
        return self.get(f"/v2/trades/{symbol}")

    def stats(self, src: str | None = None, dst: str | None = None) -> dict:
        p = {k: v for k, v in (("srcCurrency", src), ("dstCurrency", dst)) if v}
        return self.get("/market/stats", p or None)

    def margin_markets(self) -> dict:
        return self.get("/margin/markets/list")

    def options(self) -> dict:
        return self.get("/v2/options")

    def udf_history(self, symbol: str, resolution: str, to: int, frm: int = 0, page: int = 1) -> dict:
        if resolution not in RESOLUTIONS:
            raise ValueError(resolution)
        return self.get("/market/udf/history", {"symbol": symbol, "resolution": resolution, "from": frm, "to": to, "page": page})
