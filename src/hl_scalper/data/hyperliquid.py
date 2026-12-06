"""Hyperliquid public candles via the info endpoint (``candleSnapshot``).

Only the most recent 5000 candles per interval are served (official docs), so long history
must be recorded locally over time (see ``recorder``). No keys are needed for this endpoint.
The endpoint may answer HTTP 429 from shared/cloud IPs; callers should treat that as
"unavailable" rather than fatal.
"""
from __future__ import annotations

import time

import pandas as pd
import requests

MAINNET = "https://api.hyperliquid.xyz/info"
TESTNET = "https://api.hyperliquid-testnet.xyz/info"


class HyperliquidUnavailable(RuntimeError):
    pass


def candle_snapshot(coin: str = "BTC", interval: str = "1m", start_ms: int | None = None,
                    end_ms: int | None = None, url: str = MAINNET, retries: int = 3) -> pd.DataFrame:
    now = int(time.time() * 1000)
    end_ms = end_ms or now
    start_ms = start_ms or end_ms - 5000 * 60_000
    body = {"type": "candleSnapshot", "req": {"coin": coin, "interval": interval,
                                               "startTime": start_ms, "endTime": end_ms}}
    last = None
    for attempt in range(retries):
        r = requests.post(url, json=body, timeout=30)
        last = r.status_code
        if r.status_code == 200 and r.text not in ("null", ""):
            data = r.json()
            break
        time.sleep(2 ** attempt)
    else:
        raise HyperliquidUnavailable(f"candleSnapshot failed: HTTP {last}")
    if not data:
        return pd.DataFrame()
    df = pd.DataFrame(data)
    out = pd.DataFrame({
        "open": df["o"].astype(float), "high": df["h"].astype(float),
        "low": df["l"].astype(float), "close": df["c"].astype(float),
        "volume": df["v"].astype(float), "trades": df["n"].astype(float),
    })
    out.index = pd.DatetimeIndex(pd.to_datetime(df["t"], unit="ms", utc=True), name="time")
    return out
