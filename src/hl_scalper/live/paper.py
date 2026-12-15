"""Paper trader for the book system (signals/book.py) on live Hyperliquid BTC data.

Pipeline (identical decision code to the backtest):
  1m bars (HL candleSnapshot each minute; fallback: bars built from trade prints)
    -> book.latest_decision() on each closed entry-TF bar
    -> RiskManager.check_entry()  (all hard limits; no override path exists)
    -> Executor.open()            (PaperExecutor now; MatriixExecutor later, same interface)
    -> TP/SL monitored on trade prints (or candle range when prints are missing, SL first)
    -> RiskManager.on_close() + Journal (every trade, every risk event, equity)

Douglas rules in code: every valid signal is taken (no discretionary filter, no manual entry/exit
command), risk is fixed before entry, the result of a trade cannot change the next trade's size
except through the fixed-fractional formula, and evaluation happens over samples (dashboard: last 20/30).

Run:  python -m hl_scalper.live.paper --ticks recorder   (on this box)
      python -m hl_scalper.live.paper --ticks ws         (on a VPS)
"""
from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import signal
import time
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from ..backtest.config import RiskConfig
from ..backtest.fees import FEE_SCHEMES
from ..journal import Journal
from ..risk.manager import RiskManager
from ..signals.book import BookParams, latest_decision
from .execution import Executor, LiveTradingDisabled, MatriixExecutor, PaperExecutor, Position
from .feeds import BarBuilder, HLWebSocketFeed, RecorderTailFeed, bootstrap_bars, hl_candles
from .liveness import Heartbeat, PauseDetector, enable_faulthandler, start_watchdog

log = logging.getLogger("hl_scalper.paper")
SYSTEM = "book_v1"
KEEP_BARS = 6000
REST_DEADLINE_S = 45.0


def iso(ts: float | pd.Timestamp) -> str:
    if isinstance(ts, pd.Timestamp):
        return ts.isoformat()
    return datetime.fromtimestamp(ts, timezone.utc).isoformat()


class Trader:
    def __init__(self, journal: Journal, executor: Executor, risk: RiskManager, params: BookParams = BookParams(),
                 rr: float = 3.0, max_hold_min: int | None = 1440, mode: str = "paper",
                 max_missing_bars: int = 5, bbo_stale_s: float = 15.0):
        self.j, self.ex, self.rm, self.p = journal, executor, risk, params
        self.rr, self.max_hold, self.mode = rr, max_hold_min, mode
        self.max_missing, self.bbo_stale_s = max_missing_bars, bbo_stale_s
        self.bars = pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        self.pos: Position | None = None
        self.bid = self.ask = None
        self.bbo_wall = 0.0
        self.last_px = None
        self.last_tick_wall = 0.0
        self.tick_minutes: set[int] = set()
        self.tick_bars = BarBuilder()
        self.pending_tick_bars: list[dict] = []  # closed bars built from prints (fallback when REST candles fail)
        self.last_eval: dict | None = None
        self.bar_source = ""
        self.started = time.time()
        self._last_eq_hour = None

    # ---------------------------------------------------------------- persistence
    def restore(self):
        st = self.j.get_state("risk")
        if st:
            self.rm = RiskManager.from_state(st, self.rm.cfg, size_step=self.rm.size_step, min_notional=self.rm.min_notional)
        pos = self.j.get_state("position")
        if pos:
            self.pos = Position(**pos)
            self.j.event("restore", {"position": pos})

    def persist(self):
        self.j.set_state("risk", self.rm.to_state())
        self.j.set_state("position", self.pos.to_dict() if self.pos else None)

    def status(self, now: float | None = None) -> dict:
        now = now or time.time()
        last_bar = self.bars.index[-1] if len(self.bars) else None
        return {
            "updated": iso(now), "mode": self.mode, "executor": self.ex.name, "system": SYSTEM, "pid": os.getpid(),
            "uptime_s": round(now - self.started), "params": self.p.to_dict(), "rr": self.rr,
            "last_bar": last_bar.isoformat() if last_bar is not None else None, "bar_source": self.bar_source,
            "last_px": self.last_px, "bid": self.bid, "ask": self.ask,
            "tick_age_s": round(now - self.last_tick_wall, 1) if self.last_tick_wall else None,
            "bbo_age_s": round(now - self.bbo_wall, 1) if self.bbo_wall else None,
            "position": self.pos.to_dict() if self.pos else None,
            "unrealized_pnl": (self.pos.side * self.pos.size * (self.last_px - self.pos.entry)) if self.pos and self.last_px else 0.0,
            "risk": self.rm.status(int(now // 60)), "last_eval": self.last_eval,
            "rejections": dict(self.rm.rejections),
        }

    # ---------------------------------------------------------------- market events
    def on_bbo(self, bid: float, ask: float):
        self.bid, self.ask, self.bbo_wall = bid, ask, time.time()

    def on_trade(self, t_ms: int, px: float, sz: float, side=None, tid=None, wall: float | None = None):
        self.last_px, self.last_tick_wall = px, wall or time.time()
        self.pending_tick_bars.extend(self.tick_bars.on_trade(t_ms, px, sz, side, tid))
        del self.pending_tick_bars[:-120]
        m = t_ms // 60_000
        self.tick_minutes.add(m)
        if len(self.tick_minutes) > 5000:
            self.tick_minutes = set(sorted(self.tick_minutes)[-2000:])
        if self.pos and m >= self.pos.entry_minute:
            f = self.ex.check_tick(self.pos, px)
            if f:
                self._close(f, iso(t_ms / 1000), m)

    def on_bars(self, new: pd.DataFrame, now: float | None = None):
        """Feed newly *closed* 1m bars (index = bar start, UTC)."""
        now = now or time.time()
        new = new[~new.index.isin(self.bars.index)] if len(self.bars) else new
        if new.empty:
            return
        add = new[["open", "high", "low", "close", "volume"]].astype("float64")
        self.bars = (add if self.bars.empty else pd.concat([self.bars, add])).sort_index().iloc[-KEEP_BARS:]
        for ts, b in new.iterrows():
            m = int(ts.value // 60_000_000_000)
            if self.pos and m > self.pos.entry_minute:
                if m not in self.tick_minutes:  # no prints seen for this minute: resolve on the candle
                    f = self.ex.check_bar(self.pos, b.open, b.high, b.low, b.close)
                    if f:
                        self._close(f, iso(ts + pd.Timedelta(minutes=1)), m, note="resolved_on_candle")
                if self.pos and self.max_hold and m + 1 - self.pos.entry_minute >= self.max_hold:
                    self._close(self.ex.close_market(self.pos, float(b.close), "timeout"), iso(ts + pd.Timedelta(minutes=1)), m + 1)
        if now - self.last_tick_wall > 60:  # no live prints: mark price = last closed bar
            self.last_px = float(self.bars["close"].iloc[-1])
        self._maybe_enter(now)
        hour = int(now // 3600)
        if hour != self._last_eq_hour:
            self._last_eq_hour = hour
            self.j.equity_point(self.rm.equity + (self.status(now)["unrealized_pnl"] or 0.0))
        self.persist()

    def merge_history(self, hist: pd.DataFrame):
        """Fill holes with authoritative exchange candles for minutes already in the past (no decisions)."""
        if hist.empty or self.bars.empty:
            return
        h = hist[["open", "high", "low", "close", "volume"]].astype("float64")
        h = h[h.index <= self.bars.index[-1]]
        self.bars = h.combine_first(self.bars).sort_index().iloc[-KEEP_BARS:]

    # ---------------------------------------------------------------- decisions
    def data_health(self, now: float) -> tuple[bool, str]:
        if len(self.bars) < 3500:
            return False, f"warming up ({len(self.bars)} bars)"
        last = self.bars.index[-1]
        if now - (last.value / 1e9 + 60) > 150:
            return False, "last bar stale"
        recent = self.bars.index[-120:]
        missing = int((recent[-1] - recent[0]).total_seconds() // 60 + 1 - len(recent))
        if missing > self.max_missing:
            return False, f"{missing} missing minutes in last 2h"
        return True, "ok"

    def _maybe_enter(self, now: float):
        d = latest_decision(self.bars, self.p)
        if d is None:
            return
        healthy, why = self.data_health(now)
        d["data_ok"], d["data_note"] = healthy, why
        self.last_eval = {k: (v.isoformat() if isinstance(v, pd.Timestamp) else v) for k, v in d.items()}
        self.j.event("eval", self.last_eval)
        if d["signal"] == 0 or self.pos is not None:
            if d["signal"] != 0:
                self.j.event("signal_skipped", {"why": "position_open", **self.last_eval})
            return
        if not healthy:
            self.j.event("signal_skipped", {"why": f"data: {why}", **self.last_eval})
            return
        bar_close_min = int(d["bar_close_minute"].value // 60_000_000_000)
        now_min = int(now // 60)
        dec = self.rm.check_entry(bar_close_min, max(now_min, bar_close_min + 1), d["signal"], d["close"], d["sl_pct"])
        if not dec.ok:
            self.j.event("risk_reject", {"reason": dec.reason, **self.last_eval})
            return
        fresh = now - self.bbo_wall <= self.bbo_stale_s
        pos = self.ex.open(d["signal"], dec.size, self.last_px or d["close"], d["sl_pct"], self.rr, iso(now), now_min,
                           bid=self.bid if fresh else None, ask=self.ask if fresh else None,
                           setup=d["setup"], max_hold_min=self.max_hold)
        pos.trade_id = self.j.open_trade(
            mode=self.mode, system=SYSTEM, setup=d["setup"], side=pos.side, signal_time=self.last_eval["bar_close_minute"],
            entry_time=pos.entry_time, entry=pos.entry, sl_px=pos.sl_px, tp_px=pos.tp_px, size=pos.size,
            notional=pos.size * pos.entry, risk_usd=pos.risk_usd,
            context={"decision": self.last_eval, "bbo_fresh": fresh, "equity_before": self.rm.equity,
                     "risk": {"risk_per_trade": self.rm.cfg.risk_per_trade, "leverage": self.rm.cfg.leverage}})
        self.pos = pos
        self.j.event("open", {"trade_id": pos.trade_id, "side": pos.side, "entry": pos.entry, "sl": pos.sl_px,
                              "tp": pos.tp_px, "size": pos.size, "setup": pos.setup})
        self.persist()

    def _close(self, f, when_iso: str, minute: int, note: str = ""):
        p = self.pos
        gross = p.side * p.size * (f.px - p.entry)
        fee = p.entry_fee + f.fee
        pnl = gross - fee
        r = pnl / p.risk_usd if p.risk_usd > 0 else 0.0
        events = self.rm.on_close(minute, pnl, r)
        self.j.close_trade(p.trade_id, exit_time=when_iso, exit=f.px, reason=f.reason + (f" ({note})" if note else ""),
                           pnl=pnl, fee=fee, r=r, equity_after=self.rm.equity)
        self.j.event("close", {"trade_id": p.trade_id, "reason": f.reason, "exit": f.px, "pnl": round(pnl, 4), "r": round(r, 3)})
        for e in events:
            self.j.event("risk", e)
        self.j.equity_point(self.rm.equity, when_iso)
        self.pos = None
        self.persist()


# -------------------------------------------------------------------- async runner
async def run(args):
    data_dir = Path(args.data_dir)
    j = Journal(data_dir / f"journal_{args.mode}.sqlite")
    fees = FEE_SCHEMES[args.fee]
    if args.live:
        try:
            ex: Executor = MatriixExecutor(enabled_flag=True)
        except LiveTradingDisabled as e:
            j.event("live_refused", str(e)); raise SystemExit(f"refusing to start live: {e}")
    else:
        ex = PaperExecutor(fees)
    risk_cfg = replace(RiskConfig(), initial_equity=args.equity)
    tr = Trader(j, ex, RiskManager(risk_cfg), BookParams(), rr=3.0, max_hold_min=args.max_hold, mode=args.mode)
    tr.restore()
    rec_root = data_dir / "hl_ws"
    bars, src = await asyncio.to_thread(bootstrap_bars, rec_root if args.ticks == "recorder" else None)
    tr.bar_source = src
    tr.on_bars(bars.iloc[:-1] if len(bars) else bars)
    j.event("start", {"bootstrap": src, "bars": len(bars), "executor": ex.name, "fee": fees.name, "pid": os.getpid()})
    log.info("bootstrapped %d bars from %s", len(bars), src)
    feed = RecorderTailFeed(rec_root) if args.ticks == "recorder" else HLWebSocketFeed() if args.ticks == "ws" else None
    stop = asyncio.Event()
    enable_faulthandler()
    loop = asyncio.get_running_loop()
    for s in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(s, stop.set)
    status_path = data_dir / "paper_status.json"

    async def ticks():
        if feed is None:
            return
        async for e in feed.events():
            if stop.is_set():
                return
            if e["type"] == "trade":
                tr.on_trade(e["t"], e["px"], e["sz"], e.get("side"), e.get("tid"))
            elif e["type"] == "bbo":
                tr.on_bbo(e["bid"], e["ask"])
            elif e["type"] == "feed_error":
                j.event("feed_error", e["error"])

    async def bars_loop():
        while not stop.is_set():
            try:
                await bar_step()
            except Exception as e:  # noqa: BLE001 — never let the bar loop die silently
                log.exception("bar loop error")
                j.event("error", f"bar loop: {type(e).__name__}: {str(e)[:300]}")
                await asyncio.sleep(5)
            try:
                await asyncio.wait_for(stop.wait(), timeout=1.0)
            except asyncio.TimeoutError:
                pass

    state = {"done_min": int(time.time() // 60) - 1, "rest_fail": 0}
    pause = PauseDetector()
    hb = Heartbeat()
    stats = {"pauses": 0, "last_pause_s": 0.0, "rest_timeouts": 0, "last_resume_wall": None}
    inflight: dict = {"fut": None}

    async def fetch_candles(n: int) -> pd.DataFrame:
        """hl_candles in a worker thread with a hard deadline.

        After a VM pause the pooled HTTPS connection can be dead; requests' timeout does not cover every
        phase, so never await the thread for longer than REST_DEADLINE_S. A still-running previous call is
        reused instead of stacking new threads."""
        fut = inflight["fut"]
        if fut is None or fut.done():
            fut = asyncio.ensure_future(asyncio.to_thread(hl_candles, "BTC", n))
            inflight["fut"] = fut
        try:
            return await asyncio.wait_for(asyncio.shield(fut), timeout=REST_DEADLINE_S)
        except asyncio.TimeoutError:
            stats["rest_timeouts"] += 1
            raise TimeoutError(f"candleSnapshot did not return within {REST_DEADLINE_S:.0f}s") from None

    async def bar_step():
        done_min, rest_fail = state["done_min"], state["rest_fail"]
        now = time.time()
        hb.beat()
        paused = pause.check()
        if paused:
            stats["pauses"] += 1
            stats["last_pause_s"] = paused
            hb.mark_resume()
            stats["last_resume_wall"] = now
            log.warning("VM pause/clock jump detected: wall clock advanced %.0fs more than monotonic; "
                        "re-syncing bars", paused)
            j.event("vm_pause", {"paused_s": round(paused), "note": "box was frozen; resumed and re-syncing"})
            state["last_full"] = 0  # force a full candle re-sync
            state.pop("retry_at", None)
            if inflight["fut"] is not None and not inflight["fut"].done():
                inflight["fut"] = None  # abandon a request that was in flight across the pause
            if isinstance(feed, RecorderTailFeed):
                feed.reset_after_pause()
        cur = int(now // 60)
        if cur - 1 > done_min and now % 60 >= 4 and now >= state.get("retry_at", 0):
            new = pd.DataFrame()
            got = False
            try:
                gap = int((now - tr.bars.index[-1].value / 1e9) // 60) if len(tr.bars) else 5000
                full = now - state.get("last_full", 0) > 3600  # hourly: re-sync the whole window from HL
                df = await fetch_candles(5000 if full else min(5000, max(30, gap + 10)))
                if full:
                    tr.merge_history(df)
                    state["last_full"] = now
                new = df[df.index > (tr.bars.index[-1] if len(tr.bars) else df.index[0] - pd.Timedelta(minutes=1))]
                tr.bar_source = "hyperliquid candleSnapshot"
                rest_fail = 0
                got = True
            except Exception as e:  # noqa: BLE001
                rest_fail += 1
                tb = tr.pending_tick_bars + tr.tick_bars.on_clock(now)
                tr.pending_tick_bars = []
                if tb:
                    new = pd.DataFrame(tb).set_index("time")
                    tr.bar_source = "built from HL trade prints"
                    got = True
                if rest_fail in (1, 10) or rest_fail % 60 == 0:
                    j.event("bars_rest_error", f"{type(e).__name__}: {str(e)[:150]} (x{rest_fail})")
            if len(new):
                new = new[new.index < pd.Timestamp(cur * 60, unit="s", tz="UTC")]  # closed bars only
                tr.on_bars(new, now)
            if got or now % 60 >= 50:   # REST refused and no prints: retry every 10 s within the minute
                done_min = cur - 1
            else:
                state["retry_at"] = now + 10
        state["done_min"], state["rest_fail"] = done_min, rest_fail
        # progress = newest closed bar is recent (bars are the strategy's input)
        if len(tr.bars) and now - (tr.bars.index[-1].value / 1e9 + 60) < 300:
            hb.mark_progress()
        st = tr.status(now)
        st["liveness"] = {"loop_beat": iso(now), "vm_pauses_detected": stats["pauses"],
                          "last_vm_pause_s": round(stats["last_pause_s"]), "rest_timeouts": stats["rest_timeouts"],
                          "last_resume_wall": stats["last_resume_wall"]}
        tmp = status_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, default=str, indent=1))
        tmp.replace(status_path)
        if now - stats.get("last_hb_log", 0) >= 900:
            stats["last_hb_log"] = now
            log.info("heartbeat last_bar=%s source=%s vm_pauses=%d", st["last_bar"], tr.bar_source, stats["pauses"])

    async def ticks_forever():
        while not stop.is_set():
            try:
                await ticks()
                return
            except Exception as e:  # noqa: BLE001
                log.exception("tick feed error")
                j.event("error", f"tick feed: {type(e).__name__}: {str(e)[:300]}")
                await asyncio.sleep(5)

    # In-process watchdog: loop heartbeat stale > 2 min, or no fresh bars for 15 min while running -> dump + exit 75.
    start_watchdog(hb, stall_s=120.0, progress_s=600.0, name="paper")
    tasks = [asyncio.create_task(bars_loop()), asyncio.create_task(ticks_forever())]
    await stop.wait()
    for t in tasks:
        t.cancel()
    tr.persist()
    j.event("stop", {"pid": os.getpid()})


def main(argv=None):
    ap = argparse.ArgumentParser(description="book-system paper trader (Hyperliquid BTC)")
    ap.add_argument("--data-dir", default=os.environ.get("HL_SCALPER_DATA_DIR", str(Path(__file__).resolve().parents[3] / "data")))
    ap.add_argument("--ticks", choices=["recorder", "ws", "none"], default="recorder",
                    help="trade/bbo source: tail the ws_recorder files (shared-IP box), own websocket (VPS), or none")
    ap.add_argument("--fee", default="perpx", choices=list(FEE_SCHEMES))
    ap.add_argument("--equity", type=float, default=100.0)
    ap.add_argument("--max-hold", type=int, default=1440, help="time stop in minutes")
    ap.add_argument("--mode", default="paper")
    ap.add_argument("--live", action="store_true", help="use the matriix executor (also needs HL_SCALPER_LIVE_TRADING=1)")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(run(a))


if __name__ == "__main__":
    main()
