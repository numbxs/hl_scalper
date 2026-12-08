"""Derivatives context data: funding, premium (basis) and open interest.

Sources (public, no keys):
- Hyperliquid ``fundingHistory`` (hourly funding) via /info, when the IP is not rate limited.
- Binance USD-M archive (data.binance.vision) as a proxy with full history:
    fundingRate (8h), premiumIndexKlines 1h (basis), metrics (5m open interest + long/short ratios).
Saved under ``data/derivs/``.
"""
from __future__ import annotations

import io
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import requests

from .store import default_data_dir

BASE = "https://data.binance.vision/data/futures/um"


def _zip(url: str) -> pd.DataFrame | None:
    for k in range(3):
        r = requests.get(url, timeout=60)
        if r.status_code == 404:
            return None
        if r.status_code == 200:
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                return pd.read_csv(z.open(z.namelist()[0]))
        time.sleep(3 * (k + 1))
    return None


def _months(start: str, end: str) -> list[str]:
    s, e = pd.Timestamp(start), pd.Timestamp(end)
    return [d.strftime("%Y-%m") for d in pd.date_range(s.replace(day=1), e, freq="MS")]


def binance_funding(start="2025-01-01", end="2026-12-01", symbol="BTCUSDT") -> pd.Series:
    frames = [_zip(f"{BASE}/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{m}.zip") for m in _months(start, end)]
    df = pd.concat([f for f in frames if f is not None])
    t = pd.to_datetime(df["calc_time"], unit="ms", utc=True).dt.floor("min")
    return pd.Series(df["last_funding_rate"].astype(float).to_numpy(), index=t, name="funding").sort_index()


def binance_premium_1h(start="2025-01-01", end="2026-12-01", symbol="BTCUSDT") -> pd.Series:
    frames = [_zip(f"{BASE}/monthly/premiumIndexKlines/{symbol}/1h/{symbol}-1h-{m}.zip") for m in _months(start, end)]
    df = pd.concat([f for f in frames if f is not None])
    t = pd.to_datetime(df.iloc[:, 0].astype("int64"), unit="ms", utc=True)
    return pd.Series(df.iloc[:, 4].astype(float).to_numpy(), index=t, name="premium").sort_index()  # close of premium index


def binance_metrics(start="2025-01-01", end="2026-12-05", symbol="BTCUSDT", workers: int = 4) -> pd.DataFrame:
    days = [(date.fromisoformat(start) + timedelta(d)).isoformat()
            for d in range((date.fromisoformat(end) - date.fromisoformat(start)).days + 1)]
    with ThreadPoolExecutor(workers) as ex:
        frames = list(ex.map(lambda d: _zip(f"{BASE}/daily/metrics/{symbol}/{symbol}-metrics-{d}.zip"), days))
    df = pd.concat([f for f in frames if f is not None])
    df.index = pd.to_datetime(df["create_time"], utc=True)
    return df[["sum_open_interest", "sum_open_interest_value", "count_long_short_ratio",
               "sum_taker_long_short_vol_ratio"]].astype(float).sort_index()


def hl_funding(start="2025-01-01", coin="BTC") -> pd.Series | None:
    """Hyperliquid hourly funding (paged). Returns None if refused (429 on shared IPs)."""
    t = int(pd.Timestamp(start, tz="UTC").value // 1_000_000)
    out = []
    while True:
        r = requests.post("https://api.hyperliquid.xyz/info", json={"type": "fundingHistory", "coin": coin, "startTime": t}, timeout=30)
        if r.status_code != 200:
            return None if not out else pd.concat(out)
        rows = r.json()
        if not rows:
            break
        out.append(pd.Series([float(x["fundingRate"]) for x in rows],
                             index=pd.to_datetime([x["time"] for x in rows], unit="ms", utc=True), name="funding"))
        t = rows[-1]["time"] + 1
        if len(rows) < 500:
            break
        time.sleep(0.5)
    return pd.concat(out).sort_index() if out else None


def fetch_all(out_dir: Path | None = None):
    out = Path(out_dir or default_data_dir() / "derivs"); out.mkdir(parents=True, exist_ok=True)
    binance_funding().to_frame().to_parquet(out / "binance_funding.parquet")
    binance_premium_1h().to_frame().to_parquet(out / "binance_premium_1h.parquet")
    binance_metrics().to_parquet(out / "binance_metrics.parquet")
    hl = hl_funding()
    if hl is not None:
        hl.to_frame().to_parquet(out / "hl_funding.parquet")
    return out


def load(name: str, out_dir: Path | None = None) -> pd.DataFrame:
    return pd.read_parquet(Path(out_dir or default_data_dir() / "derivs") / f"{name}.parquet")
