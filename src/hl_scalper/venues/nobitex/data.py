"""Download Nobitex OHLC history (public UDF endpoint) into data/nobitex/ (gitignored)."""
from __future__ import annotations

import time
from pathlib import Path

import pandas as pd

from .client import NobitexError, PublicClient

DATA_DIR = Path("data/nobitex")


def udf_to_frame(j: dict) -> pd.DataFrame:
    if j.get("s") != "ok" or not j.get("t"):
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    df = pd.DataFrame({"open": j["o"], "high": j["h"], "low": j["l"], "close": j["c"], "volume": j["v"]},
                      index=pd.to_datetime(j["t"], unit="s", utc=True), dtype=float)
    df.index.name = "ts"
    return df


def fetch_history(client: PublicClient, symbol: str, resolution: str, to: int | None = None,
                  max_pages: int = 10_000, log=print) -> pd.DataFrame:
    """Walk `page` = 1, 2, ... (newest batch first) until the endpoint returns no new data."""
    to = int(to or time.time())
    parts, oldest = [], None
    for page in range(1, max_pages + 1):
        try:
            df = udf_to_frame(client.udf_history(symbol, resolution, to=to, frm=0, page=page))
        except NobitexError as e:  # keep what we have; the caller can resume from the oldest bar
            log(f"{symbol} {resolution} stopped at page {page}: {e}")
            break
        if df.empty or (oldest is not None and df.index.min() >= oldest):
            break
        parts.append(df)
        oldest = df.index.min()
        if page % 20 == 0:
            log(f"{symbol} {resolution} page {page} oldest {oldest}")
    if not parts:
        return udf_to_frame({})
    out = pd.concat(parts).sort_index()
    return out[~out.index.duplicated(keep="last")]


def path(symbol: str, resolution: str) -> Path:
    return DATA_DIR / f"{symbol}_{resolution}.parquet"


def save(df: pd.DataFrame, symbol: str, resolution: str) -> Path:
    p = path(symbol, resolution)
    p.parent.mkdir(parents=True, exist_ok=True)
    if p.exists():  # merge with what we already have (1m/15m only exist for 7 days, so keep accumulating)
        df = pd.concat([pd.read_parquet(p), df]).sort_index()
        df = df[~df.index.duplicated(keep="last")]
    df.to_parquet(p)
    return p


def load(symbol: str, resolution: str) -> pd.DataFrame:
    return pd.read_parquet(path(symbol, resolution))
