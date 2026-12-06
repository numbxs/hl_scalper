"""Order-flow proxies from the Binance USD-M public archive (data.binance.vision).

Per UTC day we download and immediately aggregate (raw files are deleted):
- ``aggTrades`` -> 1-minute flow bars: OHLC, buy/sell taker volume, trade counts, large-trade
  volume, "sweep" volume (one aggressive order filling many resting orders), max 1-second
  buy/sell bursts, VWAP.
- ``bookDepth`` -> cumulative depth/notional at +-0.2..5% from mid (snapshots ~ every 30 s),
  taken as the last snapshot inside each minute.
- ``metrics`` -> 5-minute open interest, top-trader and taker long/short ratios.
``bookTicker`` (spread) is not published for recent dates (404), so spread is not available.
"""
from __future__ import annotations

import io
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import requests

BASE = "https://data.binance.vision/data/futures/um/daily"
LARGE_USD = (100_000, 500_000)
SWEEP_FILLS = 10


def _zip_csv(kind: str, symbol: str, day: str, session: requests.Session) -> pd.DataFrame | None:
    url = f"{BASE}/{kind}/{symbol}/{symbol}-{kind}-{day}.zip"
    for attempt in range(4):
        r = session.get(url, timeout=300)
        if r.status_code == 404:
            return None
        if r.status_code == 200:
            with zipfile.ZipFile(io.BytesIO(r.content)) as z:
                with z.open(z.namelist()[0]) as f:
                    head = f.read(200).decode(errors="ignore")
                has_header = not head[:1].isdigit()
                return pd.read_csv(z.open(z.namelist()[0]), header=0 if has_header else None, engine="pyarrow")
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"download failed {url}: {r.status_code}")


def agg_trades_to_1m(raw: pd.DataFrame) -> pd.DataFrame:
    cols = ["agg_trade_id", "price", "quantity", "first_trade_id", "last_trade_id", "transact_time", "is_buyer_maker"]
    raw = raw.iloc[:, :7]; raw.columns = cols
    px = raw["price"].to_numpy(float); q = raw["quantity"].to_numpy(float)
    t = raw["transact_time"].to_numpy(np.int64)
    sell = raw["is_buyer_maker"].astype(str).str.lower().isin(["true", "1"]).to_numpy()
    fills = (raw["last_trade_id"] - raw["first_trade_id"] + 1).to_numpy()
    notional = px * q
    minute = t // 60_000
    sec = t // 1000
    df = pd.DataFrame({"minute": minute, "sec": sec, "px": px, "q": q, "n": notional, "sell": sell, "fills": fills})
    df["buy_q"] = np.where(~sell, q, 0.0); df["sell_q"] = np.where(sell, q, 0.0)
    df["buy_n"] = np.where(~sell, notional, 0.0); df["sell_n"] = np.where(sell, notional, 0.0)
    for thr in LARGE_USD:
        big = notional >= thr
        df[f"lg{thr // 1000}k_buy"] = np.where(big & ~sell, notional, 0.0)
        df[f"lg{thr // 1000}k_sell"] = np.where(big & sell, notional, 0.0)
    sw = fills >= SWEEP_FILLS
    df["sweep_buy"] = np.where(sw & ~sell, notional, 0.0); df["sweep_sell"] = np.where(sw & sell, notional, 0.0)
    g = df.groupby("minute", sort=True)
    out = pd.DataFrame({
        "open": g["px"].first(), "high": g["px"].max(), "low": g["px"].min(), "close": g["px"].last(),
        "volume": g["q"].sum(), "taker_buy_volume": g["buy_q"].sum(),
        "buy_notional": g["buy_n"].sum(), "sell_notional": g["sell_n"].sum(),
        "n_agg": g["q"].size(), "n_buy_agg": g["sell"].apply(lambda s: (~s).sum()),
        "max_trade_notional": g["n"].max(), "vwap": g["n"].sum() / g["q"].sum(),
    })
    for c in [c for c in df.columns if c.startswith(("lg", "sweep_"))]:
        out[c] = g[c].sum()
    s = df.groupby(["minute", "sec"])[["buy_n", "sell_n"]].sum().groupby(level=0).max()
    out["max1s_buy"] = s["buy_n"]; out["max1s_sell"] = s["sell_n"]
    out.index = pd.DatetimeIndex(pd.to_datetime(out.index * 60_000, unit="ms", utc=True), name="time")
    return out


def book_depth_to_1m(raw: pd.DataFrame) -> pd.DataFrame:
    raw = raw.iloc[:, :4]; raw.columns = ["timestamp", "percentage", "depth", "notional"]
    ts = pd.to_datetime(raw["timestamp"], utc=True)
    raw = raw.assign(minute=ts.dt.floor("1min"), ts=ts)
    last = raw.sort_values("ts").groupby(["minute", "percentage"])["notional"].last().unstack()
    last.columns = [f"depth_{'b' if p < 0 else 'a'}{abs(p):g}" for p in last.columns]
    last.index.name = "time"
    return last


def metrics_to_frame(raw: pd.DataFrame) -> pd.DataFrame:
    raw = raw.copy()
    raw["time"] = pd.to_datetime(raw["create_time"], utc=True)
    keep = ["sum_open_interest_value", "count_toptrader_long_short_ratio", "sum_toptrader_long_short_ratio",
            "count_long_short_ratio", "sum_taker_long_short_vol_ratio"]
    return raw.set_index("time")[[c for c in keep if c in raw.columns]].astype(float)


def process_day(day: str, symbol: str, out_dir: Path) -> str:
    out = out_dir / f"{day}.parquet"
    if out.exists():
        return f"{day} cached"
    with requests.Session() as s:
        at = _zip_csv("aggTrades", symbol, day, s)
        if at is None:
            return f"{day} no aggTrades"
        flow = agg_trades_to_1m(at); del at
        bd = _zip_csv("bookDepth", symbol, day, s)
        mt = _zip_csv("metrics", symbol, day, s)
    flow.index = flow.index.as_unit("ns")
    if bd is not None:
        b = book_depth_to_1m(bd); b.index = b.index.as_unit("ns")
        flow = flow.join(b, how="left")
    if mt is not None:
        m = metrics_to_frame(mt)
        m.index = m.index.as_unit("ns"); flow.index = flow.index.as_unit("ns")
        # metrics are stamped at period end; only use a value once its stamp has passed
        flow = pd.merge_asof(flow.sort_index(), m.sort_index(), left_index=True, right_index=True,
                             direction="backward")
    out_dir.mkdir(parents=True, exist_ok=True)
    flow.to_parquet(out)
    return f"{day} {len(flow)} min"


def fetch_range(start: str, end: str, symbol: str = "BTCUSDT", out_dir: Path | None = None,
                workers: int = 3, log=print) -> pd.DataFrame:
    from .store import default_data_dir
    out_dir = Path(out_dir or default_data_dir() / f"binance_flow_{symbol}")
    days = [d.strftime("%Y-%m-%d") for d in pd.date_range(start, end, freq="D")]
    with ThreadPoolExecutor(workers) as ex:
        for msg in ex.map(lambda d: process_day(d, symbol, out_dir), days):
            log(msg)
    return load_flow(out_dir)


def load_flow(out_dir: Path) -> pd.DataFrame:
    files = sorted(Path(out_dir).glob("*.parquet"))
    return pd.concat([pd.read_parquet(f) for f in files]).sort_index() if files else pd.DataFrame()
