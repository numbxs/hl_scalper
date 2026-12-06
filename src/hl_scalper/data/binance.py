"""Binance 1m klines as a BTC price proxy.

Bulk history comes from the public archive https://data.binance.vision (monthly + daily zip
files, no key needed). The REST mirror https://data-api.binance.vision (spot only) fills the
most recent hours. USD-M futures (``um``) BTCUSDT is the closest proxy for a BTC perp.
"""
from __future__ import annotations

import io
import time
import zipfile
from datetime import date, datetime, timedelta, timezone

import pandas as pd
import requests

ARCHIVE = "https://data.binance.vision/data"
REST_SPOT = "https://data-api.binance.vision/api/v3/klines"
KLINE_COLS = [
    "open_time", "open", "high", "low", "close", "volume", "close_time", "quote_volume",
    "trades", "taker_buy_volume", "taker_buy_quote_volume", "ignore",
]
UA = {"User-Agent": "hl-scalper-research/0.1"}


def _parse_klines(raw: pd.DataFrame) -> pd.DataFrame:
    raw = raw.iloc[:, :12].copy()
    raw.columns = KLINE_COLS
    # Header rows exist in newer files; drop non-numeric.
    raw = raw[pd.to_numeric(raw["open_time"], errors="coerce").notna()]
    t = pd.to_numeric(raw["open_time"]).astype("int64")
    unit = "us" if t.iloc[0] > 10**14 else "ms"  # spot archive switched to microseconds in 2025
    idx = pd.to_datetime(t, unit=unit, utc=True)
    out = pd.DataFrame(
        {c: pd.to_numeric(raw[c]) for c in ["open", "high", "low", "close", "volume", "taker_buy_volume", "trades"]}
    )
    out.index = pd.DatetimeIndex(idx, name="time")
    return out


def _archive_url(market: str, symbol: str, interval: str, period: str, stamp: str) -> str:
    base = f"{ARCHIVE}/futures/um" if market == "um" else f"{ARCHIVE}/spot"
    return f"{base}/{period}/klines/{symbol}/{interval}/{symbol}-{interval}-{stamp}.zip"


def _get_zip(url: str, session: requests.Session, retries: int = 3) -> pd.DataFrame | None:
    for attempt in range(retries):
        r = session.get(url, headers=UA, timeout=60)
        if r.status_code == 404:
            return None
        if r.status_code == 200:
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                name = z.namelist()[0]
                raw = pd.read_csv(z.open(name), header=None)
            return _parse_klines(raw)
        time.sleep(2 * (attempt + 1))
    raise RuntimeError(f"failed to download {url}: HTTP {r.status_code}")


def _month_starts(start: date, end: date):
    d = date(start.year, start.month, 1)
    while d <= end:
        yield d
        d = date(d.year + (d.month == 12), d.month % 12 + 1, 1)


def fetch_archive(symbol: str = "BTCUSDT", start: str = "2025-01-01", end: str | None = None,
                  market: str = "um", interval: str = "1m", log=print) -> pd.DataFrame:
    """Download [start, end) from monthly archives, falling back to daily files for months
    whose monthly file is not published yet (current month)."""
    s = pd.Timestamp(start).date()
    e = pd.Timestamp(end).date() if end else datetime.now(timezone.utc).date()
    frames = []
    with requests.Session() as sess:
        for m in _month_starts(s, e):
            stamp = m.strftime("%Y-%m")
            df = _get_zip(_archive_url(market, symbol, interval, "monthly", stamp), sess)
            if df is not None:
                log(f"monthly {stamp}: {len(df)} bars")
                frames.append(df)
                continue
            # monthly not available -> daily files
            d = m
            while d.month == m.month and d <= e:
                ds = d.strftime("%Y-%m-%d")
                dd = _get_zip(_archive_url(market, symbol, interval, "daily", ds), sess)
                if dd is not None:
                    frames.append(dd)
                    log(f"daily {ds}: {len(dd)} bars")
                d += timedelta(days=1)
    if not frames:
        return pd.DataFrame()
    df = pd.concat(frames).sort_index()
    df = df[~df.index.duplicated(keep="last")]
    return df[(df.index >= pd.Timestamp(s, tz="UTC")) & (df.index < pd.Timestamp(e, tz="UTC") + pd.Timedelta(days=1))]


def fetch_recent_spot(symbol: str = "BTCUSDT", minutes: int = 1000) -> pd.DataFrame:
    """Most recent spot 1m bars via the public REST mirror (paginates backwards)."""
    rows: list = []
    end = None
    with requests.Session() as sess:
        while len(rows) < minutes:
            params = {"symbol": symbol, "interval": "1m", "limit": min(1000, minutes - len(rows))}
            if end:
                params["endTime"] = end
            r = sess.get(REST_SPOT, params=params, headers=UA, timeout=30)
            r.raise_for_status()
            d = r.json()
            if not d:
                break
            rows = d + rows
            end = d[0][0] - 1
    if not rows:
        return pd.DataFrame()
    return _parse_klines(pd.DataFrame(rows))
