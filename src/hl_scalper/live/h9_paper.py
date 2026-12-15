"""Forward paper trader for candidate H9 (weekdays-only book 1h/4h trend on the BTC perp).

Paper only: public Hyperliquid market data (candleSnapshot), no keys, no orders, no signing.

Rule and execution are exactly H9 as pre-registered (scripts/run_h9.py, docs/research-backlog.md):
signals = book 1h/4h, Monday-Friday (UTC) only; primary = hl_maker execution (post-only entry at the
signal close, 60-bar TTL, maker TP, taker SL, 72 h time stop); shadow = hl_taker execution on the same
signals, logged alongside. Both are driven by live.h9_engine.Sim, which reproduces run_backtest
trade for trade.

Data: HL native 1h candles (5000 bars ~ 7 months, enough for the 4h EMA50) for signals, merged into a
persisted archive data/h9_forward/hl_btc_1h.parquet; HL 1m candles for execution. Every closed 1m bar is
processed in order, also the ones that closed while the box VM was paused or the process was down
(catch-up from the persisted cursor), so the forward record does not depend on the process being awake.
A signal hour whose 1m bars are incomplete is logged as a gap and not traded.

Separate from the existing paper trader: journal data/journal_h9.sqlite, status data/h9_status.json.

Run: python -m hl_scalper.live.h9_paper --data-dir data      (deploy/run_h9_paper.sh, under deploy/supervise.sh)
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import logging
import os
import signal
import time
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import requests

from ..backtest.fees import FEE_SCHEMES
from ..journal import Journal
from ..signals.book import SETUP_NAMES
from .h9_engine import KEEP_1M, Sim, expand_hours, h9_signals_from_1m, minute_of
from .liveness import Heartbeat, PauseDetector, enable_faulthandler, start_watchdog

log = logging.getLogger("hl_scalper.h9_paper")
HL_INFO = "https://api.hyperliquid.xyz/info"
SYSTEM = "h9_book_1h_4h_weekdays"
JOURNAL = "journal_h9.sqlite"
STATUS = "h9_status.json"
MODES = ("maker", "taker")
PREREG = Path(__file__).resolve().parents[3] / "docs" / "h9_forward_prereg.json"
RULE_FILES = ("signals/book.py", "signals/phase1.py", "backtest/engine.py", "backtest/config.py", "backtest/fees.py",
              "risk/manager.py", "live/h9_engine.py", "live/h9_paper.py")
REST_DEADLINE_S = 45.0


def iso(ts: float | None = None) -> str:
    return datetime.fromtimestamp(time.time() if ts is None else ts, timezone.utc).isoformat()


def ts_of_minute(m: int) -> str:
    return pd.Timestamp(int(m) * 60, unit="s", tz="UTC").isoformat()


def rule_hash() -> tuple[str, dict]:
    base = Path(__file__).resolve().parents[1]
    per = {f: hashlib.sha256((base / f).read_bytes()).hexdigest() for f in RULE_FILES}
    return hashlib.sha256("".join(per[f] for f in RULE_FILES).encode()).hexdigest(), per


# ------------------------------------------------------------------------------ data
def hl_candles_iv(interval: str, start_ms: int, coin: str = "BTC") -> pd.DataFrame:
    now = int(time.time() * 1000)
    body = {"type": "candleSnapshot", "req": {"coin": coin, "interval": interval, "startTime": int(start_ms), "endTime": now}}
    r = requests.post(HL_INFO, json=body, timeout=20)
    r.raise_for_status()
    rows = [x for x in r.json() if int(x["T"]) < now]  # closed candles only
    df = pd.DataFrame({"open": [float(x["o"]) for x in rows], "high": [float(x["h"]) for x in rows],
                       "low": [float(x["l"]) for x in rows], "close": [float(x["c"]) for x in rows],
                       "volume": [float(x["v"]) for x in rows]},
                      index=pd.DatetimeIndex(pd.to_datetime([x["t"] for x in rows], unit="ms", utc=True), name="time"))
    return df[~df.index.duplicated(keep="last")].sort_index()


class H9Forward:
    def __init__(self, data_dir: Path, equity: float = 100.0, prereg: dict | None = None):
        self.data = Path(data_dir)
        self.dir = self.data / "h9_forward"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.j = {m: Journal(self.data / (JOURNAL if m == "maker" else "journal_h9_taker_shadow.sqlite")) for m in MODES}
        self.sims: dict[str, Sim] = {}
        self.open_ids: dict[str, int | None] = {m: None for m in MODES}
        self.bars1m = pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        self.h1 = pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
        self.sig: pd.DataFrame | None = None
        self.cursor: int | None = None          # last processed 1m minute
        self.start_minute: int | None = None    # first forward 1m minute (signal minutes >= this are forward)
        self.evaluated: set[int] = set()        # signal hours (start minute) evaluated
        self.gaps: list = []
        self.prereg = prereg
        self.equity0 = equity
        self.started = time.time()
        self.last_eval: dict | None = None
        self.pauses = 0
        self.last_resume_wall: float | None = None
        self.rh, self.rh_files = rule_hash()
        self._load()

    # ------------------------------------------------------------------ persistence
    @property
    def h1_path(self) -> Path:
        return self.dir / "hl_btc_1h.parquet"

    def _load(self):
        if self.h1_path.exists():
            self.h1 = pd.read_parquet(self.h1_path)
        for m in MODES:
            st = self.j[m].get_state("sim")
            self.sims[m] = Sim.from_state(st) if st else Sim(m, FEE_SCHEMES["hl"])
            self.open_ids[m] = self.j[m].get_state("open_trade_id")
        meta = self.j["maker"].get_state("h9_meta")
        if meta:
            self.cursor, self.start_minute = meta["cursor"], meta["start_minute"]
            self.evaluated = set(meta.get("evaluated", []))
            self.gaps = meta.get("gaps", [])
            self.pauses = meta.get("pauses", 0)
        p1m = self.dir / "hl_btc_1m.parquet"
        if p1m.exists():
            self.bars1m = pd.read_parquet(p1m)

    def persist(self):
        for m in MODES:
            self.j[m].set_state("sim", self.sims[m].to_state())
            self.j[m].set_state("open_trade_id", self.open_ids[m])
        self.j["maker"].set_state("h9_meta", {"cursor": self.cursor, "start_minute": self.start_minute,
                                             "evaluated": sorted(self.evaluated)[-5000:], "gaps": self.gaps[-200:],
                                             "pauses": self.pauses})
        if len(self.bars1m):
            self.bars1m.iloc[-KEEP_1M:].to_parquet(self.dir / "hl_btc_1m.parquet")
        if len(self.h1):
            self.h1.to_parquet(self.h1_path)

    def event_all(self, kind: str, detail):
        for m in MODES:
            self.j[m].event(kind, detail)

    # ------------------------------------------------------------------ bootstrap
    def bootstrap(self, h1: pd.DataFrame, m1: pd.DataFrame, now: float | None = None):
        now = now or time.time()
        self.merge_h1(h1)
        if self.start_minute is None:
            # forward start: the first 1m bar that has not closed yet is irrelevant; signals from the next
            # 1h close onwards count. cursor = last closed minute now.
            last_closed = int(now // 60) - 1
            self.start_minute = last_closed + 1
            self.cursor = last_closed
            self.event_all("forward_start", {"start_minute": ts_of_minute(self.start_minute), "rule_hash": self.rh,
                                             "prereg": self.prereg})
        self.merge_1m(m1)
        self.recompute_signals()
        self.process(now)
        self.persist()

    def merge_h1(self, h1: pd.DataFrame):
        if h1 is None or h1.empty:
            return
        h1 = h1[["open", "high", "low", "close", "volume"]].astype("float64")
        self.h1 = h1 if self.h1.empty else pd.concat([h1, self.h1[~self.h1.index.isin(h1.index)]]).sort_index()

    def merge_1m(self, m1: pd.DataFrame):
        if m1 is None or m1.empty:
            return
        m1 = m1[["open", "high", "low", "close", "volume"]].astype("float64")
        self.bars1m = m1 if self.bars1m.empty else pd.concat([m1, self.bars1m[~self.bars1m.index.isin(m1.index)]]).sort_index()
        self.bars1m = self.bars1m.iloc[-KEEP_1M:]

    def recompute_signals(self):
        if self.h1.empty:
            return
        s = h9_signals_from_1m(expand_hours(self.h1))
        s = s[s.index.minute == 59]
        self.sig = s

    # ------------------------------------------------------------------ processing
    def _signal_at(self, m: int) -> dict | None:
        if self.sig is None:
            return None
        ts = pd.Timestamp(m * 60, unit="s", tz="UTC")
        if ts not in self.sig.index:
            return None
        row = self.sig.loc[ts]
        return {"signal": int(row.signal), "sl_pct": float(row.sl_pct), "setup": SETUP_NAMES.get(int(row.setup), ""),
                "close": float(self.h1.loc[ts - pd.Timedelta(minutes=59), "close"]) if (ts - pd.Timedelta(minutes=59)) in self.h1.index else None,
                "weekday": int(ts.day_of_week)}

    def _hour_complete(self, hour_start_minute: int) -> bool:
        idx = self.bars1m.index.as_unit("ns").asi8 // 60_000_000_000
        lo = int(idx.searchsorted(hour_start_minute)); hi = int(idx.searchsorted(hour_start_minute + 60))
        return hi - lo >= 60

    def process(self, now: float | None = None) -> int:
        """Process every closed 1m bar after the cursor, in order. Stops before a signal hour whose 1h
        candle is not yet available (retried next step). Returns bars processed."""
        now = now or time.time()
        if self.cursor is None or self.bars1m.empty:
            return 0
        last_closed = int(now // 60) - 1
        idx = self.bars1m.index.as_unit("ns").asi8 // 60_000_000_000
        n = 0
        avail = set(int(x) for x in idx)
        first_avail = int(idx[0])
        m = self.cursor + 1
        while m <= last_closed:
            is_sig_minute = (m % 60) == 59
            if m not in avail:
                if m < first_avail:
                    # older than HL's 1m window: cannot reconstruct execution -> record gap, skip
                    self.gaps.append({"from": ts_of_minute(m), "to": ts_of_minute(first_avail - 1)})
                    self.event_all("data_gap", self.gaps[-1])
                    m = first_avail
                    continue
                later = idx[idx > m]
                if len(later) and now - (m + 1) * 60 > 600:
                    # HL skipped this minute (no trades) and delivered later ones: flat bar at the previous close
                    prev = self.bars1m[self.bars1m.index < pd.Timestamp(m * 60, unit="s", tz="UTC")]
                    if len(prev):
                        px = float(prev.close.iloc[-1])
                        ts = pd.Timestamp(m * 60, unit="s", tz="UTC")
                        self.bars1m.loc[ts, ["open", "high", "low", "close", "volume"]] = [px, px, px, px, 0.0]
                        self.bars1m = self.bars1m.sort_index()
                        idx = self.bars1m.index.as_unit("ns").asi8 // 60_000_000_000
                        avail.add(m)
                        self.event_all("minute_filled", {"minute": ts_of_minute(m), "px": px})
                        continue
                break  # not yet delivered by HL; wait
            b = self.bars1m.iloc[int(idx.searchsorted(m))]
            if is_sig_minute and m >= self.start_minute:
                hour_start = m - 59
                if self.h1.empty or pd.Timestamp(hour_start * 60, unit="s", tz="UTC") not in self.h1.index:
                    break  # 1h candle not fetched yet
            o, h, l, c = float(b.open), float(b.high), float(b.low), float(b.close)
            for mode in MODES:
                for ev in self.sims[mode].on_bar(m, o, h, l, c):
                    self._exec_event(mode, ev, m)
            if is_sig_minute and m >= self.start_minute:
                self._evaluate(m)
            self.cursor = m
            n += 1
            m += 1
        if n:
            self.persist()
        return n

    def _evaluate(self, m: int):
        hour_start = m - 59
        if hour_start in self.evaluated:
            return
        self.evaluated.add(hour_start)
        d = self._signal_at(m) or {"signal": 0, "sl_pct": None, "setup": "", "close": None,
                                   "weekday": int(pd.Timestamp(m * 60, unit="s", tz="UTC").dayofweek)}
        complete = self._hour_complete(hour_start)
        lag_min = (time.time() / 60) - (m + 1)
        rec = {"bar_close_minute": ts_of_minute(m), "hour_start": ts_of_minute(hour_start), **d,
               "hour_1m_complete": complete, "eval_lag_min": round(lag_min, 1), "late": lag_min > 5}
        self.last_eval = rec
        for mode in MODES:
            self.j[mode].event("eval", rec)
        if d["signal"] == 0:
            return
        if not complete:
            for mode in MODES:
                self.j[mode].event("signal_skipped", {"why": "incomplete 1m data for the signal hour", **rec})
            return
        ref = d["close"]
        for mode in MODES:
            ev = self.sims[mode].on_signal(m, d["signal"], d["sl_pct"], ref, d["setup"])
            if ev:
                self.j[mode].event(ev["kind"], {**{k: v for k, v in ev.items() if k != "kind"}, **rec})

    def _exec_event(self, mode: str, ev: dict, m: int):
        j, sim = self.j[mode], self.sims[mode]
        if ev["kind"] == "fill":
            p = sim.pos
            side = p["side"]
            tid = j.open_trade(mode="paper_h9" if mode == "maker" else "paper_h9_taker_shadow", system=SYSTEM,
                               setup=p.get("setup", ""), side=side, signal_time=ts_of_minute(p["t"]),
                               entry_time=ts_of_minute(p["k0"]), entry=p["entry"], sl_px=p["sl_px"], tp_px=p["tp_px"],
                               size=p["size"], notional=p["size"] * p["entry"], risk_usd=p["size"] * abs(p["entry"] - p["sl_px"]),
                               context={"execution": "hl_maker" if mode == "maker" else "hl_taker", "limit": p.get("limit"),
                                        "equity_before": sim.rm.equity, "rule_hash": self.rh})
            self.open_ids[mode] = tid
            j.event("open", {"trade_id": tid, "side": side, "entry": p["entry"], "sl": p["sl_px"], "tp": p["tp_px"],
                             "size": p["size"], "entry_minute": ts_of_minute(p["k0"])})
        elif ev["kind"] == "close":
            tid = self.open_ids[mode]
            if tid is not None:
                j.close_trade(tid, exit_time=ts_of_minute(ev["exit_minute"] + 1), exit=ev["exit"], reason=ev["reason"],
                              pnl=ev["pnl"], fee=ev["fee"], r=ev["r"], equity_after=ev["equity"])
            self.open_ids[mode] = None
            j.event("close", {"trade_id": tid, "reason": ev["reason"], "exit": ev["exit"], "pnl": round(ev["pnl"], 4),
                              "r": round(ev["r"], 3), "exit_minute": ts_of_minute(ev["exit_minute"])})
            for e in ev.get("risk_events", []):
                j.event("risk", e)
            j.equity_point(ev["equity"], ts_of_minute(ev["exit_minute"] + 1))
        elif ev["kind"] == "maker_not_filled":
            j.event("maker_not_filled", {k: v for k, v in ev.items() if k != "kind"})

    # ------------------------------------------------------------------ coverage / status
    def coverage(self, now: float | None = None) -> dict:
        now = now or time.time()
        if self.start_minute is None:
            return {}
        last_closed = int(now // 60) - 1
        # signal hours whose close minute (hour_start+59) is <= last_closed and >= start
        first_hour = -(-self.start_minute // 60) * 60
        expected = [hs for hs in range(first_hour, last_closed - 58, 60)]
        done = [hs for hs in expected if hs in self.evaluated]
        late = 0
        try:
            late = self.j["maker"].db.execute(
                "SELECT count(*) FROM events WHERE kind='eval' AND detail LIKE '%\"late\": true%'").fetchone()[0]
        except Exception:  # noqa: BLE001
            pass
        return {"signal_hours_expected": len(expected), "signal_hours_evaluated": len(done),
                "eval_coverage_pct": round(100.0 * len(done) / len(expected), 2) if expected else 100.0,
                "minutes_expected": max(0, last_closed - self.start_minute + 1),
                "minutes_processed": max(0, (self.cursor or 0) - self.start_minute + 1),
                "cursor": ts_of_minute(self.cursor) if self.cursor is not None else None,
                "minute_coverage_pct": round(100.0 * max(0, (self.cursor or 0) - self.start_minute + 1)
                                             / max(1, last_closed - self.start_minute + 1), 2),
                "data_gaps": self.gaps, "vm_pauses_detected": self.pauses, "late_evals": late}

    def status(self, now: float | None = None) -> dict:
        now = now or time.time()
        out = {"updated": iso(now), "pid": os.getpid(), "uptime_s": round(now - self.started), "system": SYSTEM,
               "mode": "paper_h9", "executor": "paper (hl_maker primary, hl_taker shadow)", "rule_hash": self.rh,
               "start": ts_of_minute(self.start_minute) if self.start_minute is not None else None,
               "last_bar": ts_of_minute(self.cursor) if self.cursor is not None else None,
               "last_px": float(self.bars1m.close.iloc[-1]) if len(self.bars1m) else None,
               "last_eval": self.last_eval, "params": {"tf_min": 60, "htf_min": 240, "weekdays_only": True,
                                                         "max_hold_bars": 4320, "maker_ttl_bars": 60},
               "coverage": self.coverage(now), "prereg": self.prereg}
        for mode in MODES:
            s = self.sims[mode]
            out[mode] = {"state": s.state, "order": s.order, "position": s.pos, "equity": s.rm.equity,
                         "missed_fills": s.missed, "rejections": dict(s.rm.rejections)}
        out["liveness"] = {"loop_beat": iso(now), "vm_pauses_detected": self.pauses, "last_resume_wall": self.last_resume_wall}
        return out


# ------------------------------------------------------------------------------ async runner
async def run(args):
    data = Path(args.data_dir)
    prereg = json.loads(PREREG.read_text()) if PREREG.exists() else None
    fw = H9Forward(data, prereg=prereg)
    if prereg and prereg.get("rule_hash") and prereg["rule_hash"] != fw.rh:
        fw.event_all("rule_hash_mismatch", {"prereg": prereg["rule_hash"], "running": fw.rh, "files": fw.rh_files})
        log.warning("rule hash differs from pre-registration: %s vs %s", fw.rh, prereg["rule_hash"])
    stop = asyncio.Event()
    enable_faulthandler()
    loop = asyncio.get_running_loop()
    for s in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(s, stop.set)
    hb = Heartbeat()
    pause = PauseDetector()
    inflight: dict = {}

    async def fetch(key, fn, *a):
        fut = inflight.get(key)
        if fut is None or fut.done():
            fut = asyncio.ensure_future(asyncio.to_thread(fn, *a))
            inflight[key] = fut
        try:
            return await asyncio.wait_for(asyncio.shield(fut), timeout=REST_DEADLINE_S)
        except asyncio.TimeoutError:
            raise TimeoutError(f"{key} did not return within {REST_DEADLINE_S:.0f}s") from None

    async def fetch_h1():
        start = int(time.time() * 1000) - 5000 * 3600_000
        if len(fw.h1):
            start = max(start, int(fw.h1.index[-1].value // 10**6) - 48 * 3600_000)
        return await fetch("h1", hl_candles_iv, "1h", start)

    async def fetch_1m():
        return await fetch("1m", hl_candles_iv, "1m", int(time.time() * 1000) - 5000 * 60_000)

    fw.event_all("start", {"pid": os.getpid(), "rule_hash": fw.rh, "restored_cursor": fw.cursor})
    for attempt in range(20):
        try:
            h1, m1 = await fetch_h1(), await fetch_1m()
            fw.bootstrap(h1, m1)
            break
        except Exception as e:  # noqa: BLE001
            log.warning("bootstrap failed: %s", e)
            fw.event_all("error", f"bootstrap: {type(e).__name__}: {e}")
            await asyncio.sleep(15)
    state = {"done_min": -1, "last_h1_hour": -1, "last_hb_log": 0.0}
    status_path = data / STATUS

    async def step():
        now = time.time()
        hb.beat()
        paused = pause.check()
        if paused:
            fw.pauses += 1
            fw.last_resume_wall = now
            hb.mark_resume()
            fw.event_all("vm_pause", {"paused_s": round(paused), "resume": iso(now),
                                      "note": "box was frozen; bars closed meanwhile are replayed in order on resume"})
            log.warning("VM pause detected (~%.0fs); catching up", paused)
            for k in list(inflight):
                if not inflight[k].done():
                    inflight.pop(k)
        cur = int(now // 60)
        if cur - 1 > state["done_min"] and now % 60 >= 4:
            try:
                fw.merge_1m(await fetch_1m())
                hour = cur // 60
                if hour != state["last_h1_hour"] or fw.sig is None:
                    fw.merge_h1(await fetch_h1())
                    fw.recompute_signals()
                    state["last_h1_hour"] = hour
                fw.process(now)
                state["done_min"] = cur - 1
            except Exception as e:  # noqa: BLE001
                fw.event_all("bars_rest_error", f"{type(e).__name__}: {str(e)[:150]}")
                log.warning("fetch failed: %s", e)
        if fw.cursor is not None and now - (fw.cursor + 1) * 60 < 600:
            hb.mark_progress()
        st = fw.status(now)
        tmp = status_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, default=str, indent=1))
        tmp.replace(status_path)
        if now - state["last_hb_log"] >= 900:
            state["last_hb_log"] = now
            log.info("heartbeat cursor=%s maker=%s taker=%s pauses=%d", st["last_bar"], fw.sims["maker"].state,
                     fw.sims["taker"].state, fw.pauses)

    # In-process watchdog: loop heartbeat stale > 2 min, or no fresh bars for 10 min while running -> exit 75.
    start_watchdog(hb, stall_s=120.0, progress_s=600.0, name="h9_paper")
    while not stop.is_set():
        try:
            await step()
        except Exception as e:  # noqa: BLE001
            log.exception("step error")
            fw.event_all("error", f"step: {type(e).__name__}: {str(e)[:300]}")
        try:
            await asyncio.wait_for(stop.wait(), timeout=1.0)
        except asyncio.TimeoutError:
            pass
    fw.persist()
    fw.event_all("stop", {"pid": os.getpid()})


def main(argv=None):
    ap = argparse.ArgumentParser(description="H9 forward paper trader (Hyperliquid BTC, paper only)")
    ap.add_argument("--data-dir", default=os.environ.get("HL_SCALPER_DATA_DIR", str(Path(__file__).resolve().parents[3] / "data")))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(run(a))


if __name__ == "__main__":
    main()
