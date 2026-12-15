"""Market-data feeds for the paper/live trader and a trade -> 1m bar builder.

Feeds yield normalised events:
  {"type": "trade", "t": ms, "px": float, "sz": float, "side": "B"|"A", "tid": int}
  {"type": "bbo",   "t": ms, "bid": float, "ask": float}

- ``HLWebSocketFeed``  direct Hyperliquid public websocket (use this on a VPS).
- ``RecorderTailFeed`` tails the files written by ``ws_recorder`` (use this on a host where the
  recorder already holds the only websocket connection, e.g. this box with its shared IP).

History bootstrap (``bootstrap_bars``): Hyperliquid ``candleSnapshot`` (REST, then websocket ``post``);
if Hyperliquid refuses (shared-IP rate limits), Binance USD-M public archive 1m klines for the
previous days + 1m bars rebuilt from the recorder's trade files for today.
"""
from __future__ import annotations

import asyncio
import gzip
import io
import json
import logging
import time
import zipfile
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger("hl_scalper.feeds")
HL_WS = "wss://api.hyperliquid.xyz/ws"
HL_INFO = "https://api.hyperliquid.xyz/info"


# --------------------------------------------------------------------------- normalisation
def normalise(msg: dict) -> list[dict]:
    ch, data = msg.get("channel"), msg.get("data")
    if ch == "trades" and isinstance(data, list):
        return [{"type": "trade", "t": int(x["time"]), "px": float(x["px"]), "sz": float(x["sz"]),
                 "side": x.get("side"), "tid": int(x.get("tid", 0))} for x in data]
    if ch == "bbo" and isinstance(data, dict):
        b, a = (data.get("bbo") or [None, None])[:2]
        if b and a:
            return [{"type": "bbo", "t": int(data.get("time", 0)), "bid": float(b["px"]), "ask": float(a["px"])}]
    return []


# --------------------------------------------------------------------------- bars
class BarBuilder:
    """Aggregates trades into closed 1m OHLCV bars. A minute is closed when a trade from a later
    minute arrives or the wall clock is ``grace_s`` past the minute end (empty minutes carry the close)."""

    def __init__(self, grace_s: float = 3.0, max_fill_gap_min: int = 5):
        self.grace_s = grace_s
        self.max_fill_gap = max_fill_gap_min
        self.cur_min: int | None = None
        self.o = self.h = self.l = self.c = None
        self.v = 0.0
        self.buy_v = 0.0
        self.last_close: float | None = None
        self.seen_tids: set[int] = set()

    def _emit(self) -> dict:
        bar = {"time": pd.Timestamp(self.cur_min * 60_000, unit="ms", tz="UTC"), "open": self.o, "high": self.h,
               "low": self.l, "close": self.c, "volume": self.v, "taker_buy_volume": self.buy_v}
        self.last_close = self.c
        return bar

    def _flat(self, minute: int) -> dict:
        px = self.last_close
        return {"time": pd.Timestamp(minute * 60_000, unit="ms", tz="UTC"), "open": px, "high": px, "low": px,
                "close": px, "volume": 0.0, "taker_buy_volume": 0.0}

    def on_trade(self, t_ms: int, px: float, sz: float, side: str | None = None, tid: int | None = None) -> list[dict]:
        if tid:
            if tid in self.seen_tids:
                return []
            self.seen_tids.add(tid)
            if len(self.seen_tids) > 200_000:
                self.seen_tids = set(list(self.seen_tids)[-100_000:])
        m = t_ms // 60_000
        out: list[dict] = []
        if self.cur_min is None:
            self.cur_min = m; self.o = self.h = self.l = self.c = px; self.v = 0.0; self.buy_v = 0.0
        elif m < self.cur_min:
            return []  # late trade for a closed minute: ignore
        elif m > self.cur_min:
            out.append(self._emit())
            gap = m - self.cur_min - 1
            if 0 < gap <= self.max_fill_gap:  # short quiet spell: flat bars; long gaps stay gaps
                out.extend(self._flat(self.cur_min + k) for k in range(1, gap + 1))
            self.cur_min = m; self.o = self.h = self.l = self.c = px; self.v = 0.0; self.buy_v = 0.0
        self.h = max(self.h, px); self.l = min(self.l, px); self.c = px
        self.v += sz
        if side == "B":
            self.buy_v += sz
        return out

    def on_clock(self, now_s: float) -> list[dict]:
        if self.cur_min is None:
            return []
        if now_s >= (self.cur_min + 1) * 60 + self.grace_s:
            bar = self._emit()
            self.cur_min += 1
            self.o = self.h = self.l = self.c = self.last_close; self.v = 0.0; self.buy_v = 0.0
            return [bar]
        return []


def trades_to_bars(events) -> pd.DataFrame:
    bb = BarBuilder()
    bars = []
    for e in events:
        bars.extend(bb.on_trade(e["t"], e["px"], e["sz"], e.get("side"), e.get("tid")))
    return pd.DataFrame(bars).set_index("time") if bars else pd.DataFrame()


# --------------------------------------------------------------------------- gzip tail
class GzipMemberTail:
    """Incrementally reads a multi-member gzip file that another process appends whole members to."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.offset = 0

    def read_new(self) -> list[str]:
        if not self.path.exists():
            return []
        with open(self.path, "rb") as f:
            f.seek(self.offset)
            buf = f.read()
        lines: list[str] = []
        pos = 0
        while pos < len(buf):
            d = zlib.decompressobj(wbits=31)
            try:
                data = d.decompress(buf[pos:])
            except zlib.error:
                break
            if not d.eof:
                break  # member still being written
            consumed = len(buf) - pos - len(d.unused_data)
            pos += consumed
            lines.extend(x for x in data.decode().splitlines() if x)
        self.offset += pos
        return lines


class RecorderTailFeed:
    def __init__(self, root: Path, coin: str = "BTC", poll_s: float = 1.0, start_at_end: bool = True):
        self.root = Path(root) / coin
        self.poll_s = poll_s
        self.start_at_end = start_at_end
        self.tails: dict[tuple[str, str], GzipMemberTail] = {}
        self.last_event_wall = time.time()
        self._read_prev_day = False

    def reset_after_pause(self):
        """After a VM pause that crossed 00:00 UTC, also read the previous day's files once, so prints written
        before midnight (e.g. TP/SL touches) are not skipped. Offsets are kept, so nothing is replayed twice."""
        self._read_prev_day = True

    def _tail(self, day: str, ch: str) -> GzipMemberTail:
        key = (day, ch)
        if key not in self.tails:
            t = GzipMemberTail(self.root / day / f"{ch}.jsonl.gz")
            if self.start_at_end and not self.tails and t.path.exists():
                t.read_new()  # skip history on first open; bootstrap handles it
            self.tails[key] = t
        return self.tails[key]

    async def events(self):
        first = True
        while True:
            now = datetime.now(timezone.utc)
            days = [now.strftime("%Y-%m-%d")]
            if (now.hour == 0 and now.minute < 5) or self._read_prev_day:
                days.insert(0, (now - timedelta(days=1)).strftime("%Y-%m-%d"))
            self._read_prev_day = False
            batch = []
            for day in days:
                for ch in ("trades", "bbo"):
                    t = self.tails.get((day, ch))
                    if t is None:
                        t = GzipMemberTail(self.root / day / f"{ch}.jsonl.gz")
                        if self.start_at_end and (first or day != days[-1]):
                            t.read_new()  # never replay a previous day's history we were not tailing
                        self.tails[(day, ch)] = t
                    for line in t.read_new():
                        try:
                            batch.extend(normalise(json.loads(line)["m"]))
                        except (ValueError, KeyError):
                            continue
            first = False
            batch.sort(key=lambda e: e["t"])
            if batch:
                self.last_event_wall = time.time()
            for e in batch:
                yield e
            yield {"type": "clock", "t": int(time.time() * 1000)}
            await asyncio.sleep(self.poll_s)


class HLWebSocketFeed:
    def __init__(self, coin: str = "BTC", url: str = HL_WS, stale_s: float = 60.0, max_backoff: float = 120.0):
        self.coin, self.url, self.stale_s, self.max_backoff = coin, url, stale_s, max_backoff
        self.last_event_wall = time.time()

    async def events(self):
        import websockets
        backoff = 2.0
        while True:
            try:
                async with websockets.connect(self.url, open_timeout=20, ping_interval=None, max_size=2**22) as ws:
                    for s in ("trades", "bbo"):
                        await ws.send(json.dumps({"method": "subscribe", "subscription": {"type": s, "coin": self.coin}}))
                    last_data, last_ping = time.time(), time.time()
                    log.info("HL websocket connected")
                    while True:
                        try:
                            raw = await asyncio.wait_for(ws.recv(), timeout=5)
                        except asyncio.TimeoutError:
                            raw = None
                        now = time.time()
                        if now - last_ping > 20:
                            await ws.send(json.dumps({"method": "ping"})); last_ping = now
                        if raw:
                            evs = normalise(json.loads(raw))
                            if evs:
                                last_data = now; self.last_event_wall = now; backoff = 2.0
                            for e in evs:
                                yield e
                        yield {"type": "clock", "t": int(now * 1000)}
                        if now - last_data > self.stale_s:
                            raise TimeoutError(f"no market data for {self.stale_s}s")
            except Exception as e:  # noqa: BLE001
                log.warning("feed error: %s: %s", type(e).__name__, str(e)[:200])
                yield {"type": "feed_error", "t": int(time.time() * 1000), "error": f"{type(e).__name__}: {str(e)[:200]}"}
                await asyncio.sleep(backoff)
                backoff = min(self.max_backoff, backoff * 2)


# --------------------------------------------------------------------------- bootstrap
def hl_candles(coin: str = "BTC", minutes: int = 5000) -> pd.DataFrame:
    now = int(time.time() * 1000)
    body = {"type": "candleSnapshot", "req": {"coin": coin, "interval": "1m", "startTime": now - minutes * 60_000, "endTime": now}}
    r = requests.post(HL_INFO, json=body, timeout=20)
    r.raise_for_status()
    rows = r.json()
    df = pd.DataFrame({"time": pd.to_datetime([x["t"] for x in rows], unit="ms", utc=True),
                       "open": [float(x["o"]) for x in rows], "high": [float(x["h"]) for x in rows],
                       "low": [float(x["l"]) for x in rows], "close": [float(x["c"]) for x in rows],
                       "volume": [float(x["v"]) for x in rows]}).set_index("time")
    return df.iloc[:-1]  # last candle is still forming


def binance_archive_days(days: list[str], symbol: str = "BTCUSDT") -> pd.DataFrame:
    frames = []
    for d in days:
        url = f"https://data.binance.vision/data/futures/um/daily/klines/{symbol}/1m/{symbol}-1m-{d}.zip"
        r = requests.get(url, timeout=60)
        if r.status_code != 200:
            continue
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            raw = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if not str(raw.iloc[0, 0]).isdigit():
            raw = raw.iloc[1:]
        t = raw.iloc[:, 0].astype("int64")
        unit = "us" if t.iloc[0] > 10**14 else "ms"
        frames.append(pd.DataFrame({"open": raw.iloc[:, 1].astype(float).to_numpy(), "high": raw.iloc[:, 2].astype(float).to_numpy(),
                                    "low": raw.iloc[:, 3].astype(float).to_numpy(), "close": raw.iloc[:, 4].astype(float).to_numpy(),
                                    "volume": raw.iloc[:, 5].astype(float).to_numpy()},
                                   index=pd.DatetimeIndex(pd.to_datetime(t.to_numpy(), unit=unit, utc=True), name="time")))
    return pd.concat(frames).sort_index() if frames else pd.DataFrame()


def recorder_bars(root: Path, coin: str = "BTC", days: list[str] | None = None) -> pd.DataFrame:
    root = Path(root) / coin
    days = days or sorted(p.name for p in root.iterdir() if p.is_dir())[-3:]
    evs = []
    for d in days:
        f = root / d / "trades.jsonl.gz"
        if not f.exists():
            continue
        with gzip.open(f, "rt") as fh:
            for line in fh:
                try:
                    evs.extend(normalise(json.loads(line)["m"]))
                except (ValueError, KeyError, EOFError):
                    continue
    evs.sort(key=lambda e: e["t"])
    return trades_to_bars(evs)


def bootstrap_bars(recorder_root: Path | None, coin: str = "BTC", need_minutes: int = 5000) -> tuple[pd.DataFrame, str]:
    """Return (1m bars, source description)."""
    try:
        df = hl_candles(coin, need_minutes)
        if len(df) > need_minutes * 0.8:
            return df, "hyperliquid candleSnapshot"
    except Exception as e:  # noqa: BLE001
        log.warning("HL candleSnapshot failed (%s); falling back", e)
    today = datetime.now(timezone.utc).date()
    ndays = need_minutes // 1440 + 2
    days = [(today - timedelta(days=k)).isoformat() for k in range(ndays, 0, -1)]
    hist = binance_archive_days(days)
    src = f"binance um archive {days[0]}..{days[-1]}"
    if recorder_root is not None and (Path(recorder_root) / coin).exists():
        rec = recorder_bars(recorder_root, coin)
        if len(rec):
            hist = rec if hist.empty else pd.concat([hist[hist.index < rec.index[0]], rec])
            src += f" + HL recorder trades from {rec.index[0]:%Y-%m-%d %H:%M}Z"
    return hist.sort_index(), src
