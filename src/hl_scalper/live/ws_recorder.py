"""Long-running Hyperliquid websocket recorder (public market data only, no keys).

Subscribes to BTC ``l2Book``, ``trades``, ``bbo`` and ``activeAssetCtx`` on one connection and
appends every message, stamped with local receive time, to daily-rotated gzip JSONL files:

    <data_dir>/hl_ws/<COIN>/<YYYY-MM-DD>/<channel>.jsonl.gz

Writes are buffered and flushed as a new gzip member every ``flush_s`` seconds, so a crash loses
at most that much data and files stay readable (multi-member gzip). A status file
``<data_dir>/hl_ws/status.json`` is refreshed every few seconds for the health check.

Robustness: ping heartbeat (server drops idle sockets after 60 s), reconnect with exponential
backoff + jitter, a watchdog that reconnects if no message arrives for ``stale_s``. Only one
connection is used (HL limits connections per IP).
"""
from __future__ import annotations

import argparse
import asyncio
import gzip
import json
import logging
import os
import random
import signal
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import websockets

from .liveness import Heartbeat, PauseDetector, enable_faulthandler, start_watchdog

URL = "wss://api.hyperliquid.xyz/ws"
DEFAULT_SUBS = ("l2Book", "trades", "bbo", "activeAssetCtx")
log = logging.getLogger("hl_ws_recorder")


def _day(ts: float) -> str:
    return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%d")


class DailyGzipSink:
    def __init__(self, root: Path):
        self.root = root
        self.buf: dict[tuple[str, str], list[str]] = defaultdict(list)
        self.bytes_written = 0

    def add(self, channel: str, line: str, ts: float):
        self.buf[(_day(ts), channel)].append(line)

    def flush(self):
        for (day, ch), lines in list(self.buf.items()):
            if not lines:
                continue
            d = self.root / day
            d.mkdir(parents=True, exist_ok=True)
            data = ("\n".join(lines) + "\n").encode()
            with open(d / f"{ch}.jsonl.gz", "ab") as f:
                f.write(gzip.compress(data, compresslevel=6))
            self.bytes_written += len(data)
        self.buf.clear()


def next_backoff(prev: float, session_had_data: bool, max_backoff: float = 300.0) -> float:
    """Reconnect delay. A session that delivered data and then stalled (the usual failure on a shared IP)
    reconnects after ~3 s; repeated failures to get any data (e.g. the 15-connection cap) back off
    exponentially 5, 10, 20 ... up to ``max_backoff``."""
    if session_had_data:
        return 3.0
    return min(max_backoff, max(5.0, prev * 2))


class Recorder:
    def __init__(self, data_dir: Path, coin: str = "BTC", subs=DEFAULT_SUBS, url: str = URL,
                 flush_s: float = 5.0, stale_s: float = 45.0, ping_s: float = 20.0, max_backoff: float = 300.0):
        self.root = Path(data_dir) / "hl_ws"
        self.sink = DailyGzipSink(self.root / coin)
        self.coin, self.subs, self.url = coin, subs, url
        self.flush_s, self.stale_s, self.ping_s, self.max_backoff = flush_s, stale_s, ping_s, max_backoff
        self.last_msg: dict[str, float] = {}
        self.counts: dict[str, int] = defaultdict(int)
        self.state = "starting"
        self.last_error = None
        self.connects = 0
        self.connected_since = None
        self.started = time.time()
        self._stop = asyncio.Event()
        self._session_msgs = 0
        self.pause = PauseDetector()
        self.hb = Heartbeat()
        self.pauses = 0
        self.last_pause_s = 0.0
        self._ws = None

    # ---- status -------------------------------------------------------------
    def write_status(self):
        now = time.time()
        st = {
            "updated": datetime.fromtimestamp(now, timezone.utc).isoformat(),
            "state": self.state, "coin": self.coin, "url": self.url, "pid": os.getpid(),
            "uptime_s": round(now - self.started), "connects": self.connects,
            "connected_for_s": round(now - self.connected_since) if self.connected_since else None,
            "last_error": self.last_error,
            "last_msg_age_s": {k: round(now - v, 1) for k, v in self.last_msg.items()},
            "messages": dict(self.counts), "bytes_written_uncompressed": self.sink.bytes_written,
            "vm_pauses_detected": self.pauses, "last_vm_pause_s": round(self.last_pause_s),
        }
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.root / "status.json.tmp"
        tmp.write_text(json.dumps(st, indent=1))
        tmp.replace(self.root / "status.json")

    # ---- loops --------------------------------------------------------------
    async def _flusher(self):
        while not self._stop.is_set():
            await asyncio.sleep(self.flush_s)
            self.hb.beat()
            paused = self.pause.check()
            if paused:
                self.pauses += 1
                self.last_pause_s = paused
                log.warning("VM pause/clock jump detected: wall clock advanced %.0fs more than monotonic; "
                            "dropping websocket to reconnect", paused)
                ws = self._ws
                if ws is not None:
                    try:  # the old TCP connection is dead after a pause; do not wait for the staleness timer
                        ws.transport.abort() if getattr(ws, "transport", None) else None
                    except Exception:  # noqa: BLE001
                        pass
            self.sink.flush()
            self.write_status()

    async def _session(self):
        async with websockets.connect(self.url, open_timeout=20, ping_interval=20, ping_timeout=20,
                                      max_size=2**22, close_timeout=5) as ws:
            self._ws = ws
            for s in self.subs:
                await ws.send(json.dumps({"method": "subscribe", "subscription": {"type": s, "coin": self.coin}}))
            self.state, self.connected_since = "connected", time.time()
            self.connects += 1
            log.info("connected; subscribed %s", self.subs)
            last_rx = time.time()  # last *data* message (not pong)

            async def pinger():
                while True:
                    await asyncio.sleep(self.ping_s)
                    await ws.send(json.dumps({"method": "ping"}))
                    if time.time() - last_rx > self.stale_s:
                        raise TimeoutError(f"no message for {self.stale_s}s")

            ping_task = asyncio.create_task(pinger())
            try:
                while not self._stop.is_set():
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=self.stale_s)
                    except asyncio.TimeoutError:
                        raise TimeoutError(f"no message for {self.stale_s}s")
                    now = time.time()
                    if ping_task.done() and ping_task.exception():
                        raise ping_task.exception()
                    try:
                        ch = json.loads(raw).get("channel", "unknown")
                    except ValueError:
                        ch = "unparsed"
                    if ch in ("pong", "subscriptionResponse"):
                        self.counts[ch] += 1
                        continue  # pongs do NOT count as data: the server may keep ponging while the feed stalls
                    last_rx = now
                    self.hb.mark_progress()
                    self._session_msgs += 1
                    if ch == "error":
                        log.warning("server error: %s", raw[:300])
                    self.counts[ch] += 1
                    self.last_msg[ch] = now
                    self.sink.add(ch, f'{{"rx":{now:.3f},"m":{raw}}}', now)
            finally:
                self._ws = None
                ping_task.cancel()

    async def run(self):
        enable_faulthandler()
        # loop must beat (flusher every flush_s); market data progress: exit if none for 10 min while running
        start_watchdog(self.hb, stall_s=120.0, progress_s=600.0, name="recorder")
        flusher = asyncio.create_task(self._flusher())
        backoff = 0.0
        while not self._stop.is_set():
            self._session_msgs = 0
            try:
                self.state = "connecting"
                await self._session()
            except Exception as e:  # noqa: BLE001 — keep the recorder alive no matter what
                self.last_error = f"{datetime.now(timezone.utc).isoformat()} {type(e).__name__}: {str(e)[:200]}"
                log.warning("session ended: %s", self.last_error)
            self.state, self.connected_since = "backoff", None
            backoff = next_backoff(backoff, self._session_msgs > 0, self.max_backoff)
            wait = backoff * (0.8 + 0.4 * random.random())
            self.write_status()
            try:
                await asyncio.wait_for(self._stop.wait(), timeout=wait)
            except asyncio.TimeoutError:
                pass
        self.sink.flush()
        self.state = "stopped"
        self.write_status()
        flusher.cancel()

    def _healthy_recently(self) -> bool:
        return bool(self.last_msg) and time.time() - max(self.last_msg.values()) < 360

    def stop(self, *_):
        self._stop.set()


def main(argv=None):
    p = argparse.ArgumentParser(description="Hyperliquid public websocket recorder")
    p.add_argument("--data-dir", default=os.environ.get("HL_SCALPER_DATA_DIR",
                                                        str(Path(__file__).resolve().parents[3] / "data")))
    p.add_argument("--coin", default="BTC")
    p.add_argument("--subs", default=",".join(DEFAULT_SUBS))
    p.add_argument("--url", default=URL)
    p.add_argument("--max-backoff", type=float, default=300.0)
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    rec = Recorder(Path(a.data_dir), a.coin, tuple(a.subs.split(",")), a.url, max_backoff=a.max_backoff)
    loop = asyncio.new_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, rec.stop)
    try:
        loop.run_until_complete(rec.run())
    except SystemExit:
        raise


if __name__ == "__main__":
    main()
