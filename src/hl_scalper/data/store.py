"""Local candle store: one parquet file per (source, symbol, interval).

Canonical frame: UTC DatetimeIndex named ``time`` (bar open time) and float columns
``open, high, low, close, volume, taker_buy_volume, trades`` (``taker_buy_volume`` /
``trades`` may be NaN for sources that do not provide them).
"""
from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

COLUMNS = ["open", "high", "low", "close", "volume", "taker_buy_volume", "trades"]


def default_data_dir() -> Path:
    return Path(os.environ.get("HL_SCALPER_DATA_DIR", Path(__file__).resolve().parents[3] / "data"))


def store_path(source: str, symbol: str, interval: str = "1m", data_dir: Path | None = None) -> Path:
    d = Path(data_dir) if data_dir else default_data_dir()
    return d / f"{source}_{symbol}_{interval}.parquet"


def normalize(df: pd.DataFrame) -> pd.DataFrame:
    """Coerce to the canonical schema, sort, and drop duplicate bars (last wins)."""
    out = df.copy()
    for c in COLUMNS:
        if c not in out.columns:
            out[c] = float("nan")
    out = out[COLUMNS].astype("float64")
    if out.index.tz is None:
        out.index = out.index.tz_localize("UTC")
    out.index.name = "time"
    out = out[~out.index.duplicated(keep="last")].sort_index()
    return out


def save(df: pd.DataFrame, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp.parquet")
    normalize(df).to_parquet(tmp)
    tmp.replace(path)
    return path


def load(path: Path, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    if not Path(path).exists():
        return normalize(pd.DataFrame(columns=COLUMNS, index=pd.DatetimeIndex([], tz="UTC")))
    df = pd.read_parquet(path)
    df = normalize(df)
    if start:
        df = df[df.index >= pd.Timestamp(start, tz="UTC")]
    if end:
        df = df[df.index < pd.Timestamp(end, tz="UTC")]
    return df


def merge_into(path: Path, new: pd.DataFrame) -> pd.DataFrame:
    """Merge new bars into the stored file (new bars overwrite overlapping ones)."""
    old = load(path)
    merged = normalize(pd.concat([old, normalize(new)])) if len(old) else normalize(new)
    save(merged, path)
    return merged


def gap_report(df: pd.DataFrame, freq: str = "1min") -> dict:
    """Count missing bars between first and last bar."""
    if df.empty:
        return {"bars": 0, "missing": 0}
    full = pd.date_range(df.index[0], df.index[-1], freq=freq)
    missing = full.difference(df.index)
    return {
        "bars": int(len(df)),
        "start": str(df.index[0]),
        "end": str(df.index[-1]),
        "expected": int(len(full)),
        "missing": int(len(missing)),
    }
