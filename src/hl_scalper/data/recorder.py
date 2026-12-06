"""Bootstrap and incremental update of the local candle stores."""
from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

from . import binance, hyperliquid, store


def bootstrap_binance(start: str = "2025-01-01", end: str | None = None, symbol: str = "BTCUSDT",
                      market: str = "um", data_dir: Path | None = None, log=print) -> pd.DataFrame:
    path = store.store_path(f"binance_{market}", symbol, "1m", data_dir)
    df = binance.fetch_archive(symbol, start, end, market=market, log=log)
    merged = store.merge_into(path, df)
    log(f"saved {len(merged)} bars -> {path}")
    return merged


def update_binance(symbol: str = "BTCUSDT", market: str = "um", data_dir: Path | None = None,
                   log=print) -> pd.DataFrame:
    """Append bars since the last stored day (archive files are published with ~1 day lag)."""
    path = store.store_path(f"binance_{market}", symbol, "1m", data_dir)
    cur = store.load(path)
    start = (cur.index[-1] - pd.Timedelta(days=1)).strftime("%Y-%m-%d") if len(cur) else "2025-01-01"
    new = binance.fetch_archive(symbol, start, None, market=market, log=log)
    return store.merge_into(path, new) if len(new) else cur


def update_hyperliquid(coin: str = "BTC", data_dir: Path | None = None, log=print) -> pd.DataFrame | None:
    path = store.store_path("hyperliquid", coin, "1m", data_dir)
    try:
        new = hyperliquid.candle_snapshot(coin, "1m")
    except hyperliquid.HyperliquidUnavailable as e:  # e.g. HTTP 429 from shared IPs
        log(f"hyperliquid unavailable: {e}")
        return None
    merged = store.merge_into(path, new)
    log(f"hyperliquid: +{len(new)} bars, total {len(merged)} -> {path}")
    return merged


def record_forever(interval_s: int = 3600, coin: str = "BTC", data_dir: Path | None = None, log=print):
    """Poll HL candleSnapshot (5000-bar window = ~3.5 days) so local HL history keeps growing."""
    while True:
        update_hyperliquid(coin, data_dir, log)
        time.sleep(interval_s)
