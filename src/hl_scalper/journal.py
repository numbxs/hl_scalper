"""SQLite trade journal (Douglas: record every trade; Tharp: judge the system by its R-multiples).

One file per mode is typical (``data/journal_paper.sqlite``, ``data/journal_backtest.sqlite``).
Tables:
  trades   one row per position: setup, side, prices, size, 1R in $, exit reason, pnl, R, context JSON
  events   risk events, halts, rejections, connection issues, start/stop
  equity   equity snapshots (for the dashboard's equity curve)
  state    key/value JSON (risk manager state, open position) so a restart resumes exactly
"""
from __future__ import annotations

import json
import math
import sqlite3
import threading
import time
from pathlib import Path

import numpy as np

SCHEMA = """
CREATE TABLE IF NOT EXISTS trades (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  mode TEXT NOT NULL, system TEXT NOT NULL, setup TEXT, side INTEGER NOT NULL,
  signal_time TEXT, entry_time TEXT NOT NULL, entry REAL NOT NULL, sl_px REAL NOT NULL, tp_px REAL NOT NULL,
  size REAL NOT NULL, notional REAL NOT NULL, risk_usd REAL NOT NULL,
  exit_time TEXT, exit REAL, reason TEXT, pnl REAL, fee REAL, r REAL, equity_after REAL,
  status TEXT NOT NULL DEFAULT 'open', context TEXT
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT
);
CREATE TABLE IF NOT EXISTS equity (ts TEXT NOT NULL, equity REAL NOT NULL);
CREATE TABLE IF NOT EXISTS state (key TEXT PRIMARY KEY, value TEXT NOT NULL, updated TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS trades_status ON trades(status);
"""


def _now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _ts(x) -> str | None:
    if x is None:
        return None
    if hasattr(x, "isoformat"):
        return x.isoformat()
    return str(x)


class Journal:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self.db = sqlite3.connect(self.path, check_same_thread=False, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)

    # -- writes
    def open_trade(self, *, mode, system, setup, side, signal_time, entry_time, entry, sl_px, tp_px,
                   size, notional, risk_usd, context: dict | None = None) -> int:
        with self._lock:
            cur = self.db.execute(
                "INSERT INTO trades(mode,system,setup,side,signal_time,entry_time,entry,sl_px,tp_px,size,notional,"
                "risk_usd,status,context) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,'open',?)",
                (mode, system, setup, int(side), _ts(signal_time), _ts(entry_time), float(entry), float(sl_px),
                 float(tp_px), float(size), float(notional), float(risk_usd), json.dumps(context or {}, default=str)))
            return int(cur.lastrowid)

    def close_trade(self, trade_id: int, *, exit_time, exit, reason, pnl, fee, r, equity_after):
        with self._lock:
            self.db.execute(
                "UPDATE trades SET exit_time=?,exit=?,reason=?,pnl=?,fee=?,r=?,equity_after=?,status='closed' WHERE id=?",
                (_ts(exit_time), float(exit), reason, float(pnl), float(fee), float(r), float(equity_after), trade_id))

    def event(self, kind: str, detail=None, ts=None):
        with self._lock:
            self.db.execute("INSERT INTO events(ts,kind,detail) VALUES(?,?,?)",
                            (_ts(ts) or _now(), kind, detail if isinstance(detail, str) else json.dumps(detail, default=str)))

    def equity_point(self, equity: float, ts=None):
        with self._lock:
            self.db.execute("INSERT INTO equity(ts,equity) VALUES(?,?)", (_ts(ts) or _now(), float(equity)))

    def set_state(self, key: str, value):
        with self._lock:
            self.db.execute("INSERT INTO state(key,value,updated) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET "
                            "value=excluded.value, updated=excluded.updated", (key, json.dumps(value, default=str), _now()))

    def get_state(self, key: str, default=None):
        row = self.db.execute("SELECT value FROM state WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def write_backtest(self, trades, system: str, setup_col: str = "setup", mode: str = "backtest"):
        """Bulk-insert closed trades from a backtest DataFrame."""
        rows = []
        for t in trades.itertuples(index=False):
            d = t._asdict()
            rows.append((mode, system, str(d.get(setup_col, "")), int(d["side"]), _ts(d["signal_time"]), _ts(d["entry_time"]),
                         d["entry"], d["sl_px"], d["tp_px"], d["size"], d["notional"], abs(d["entry"] - d["sl_px"]) * d["size"],
                         _ts(d["exit_time"]), d["exit"], d["reason"], d["pnl"], d["fee"], d["r"], d["equity"], "closed", "{}"))
        with self._lock:
            self.db.executemany(
                "INSERT INTO trades(mode,system,setup,side,signal_time,entry_time,entry,sl_px,tp_px,size,notional,risk_usd,"
                "exit_time,exit,reason,pnl,fee,r,equity_after,status,context) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", rows)

    # -- reads
    def closed_trades(self, mode: str | None = None) -> list[dict]:
        q = "SELECT * FROM trades WHERE status='closed'" + (" AND mode=?" if mode else "") + " ORDER BY id"
        cur = self.db.execute(q, (mode,) if mode else ())
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]

    def open_trades(self) -> list[dict]:
        cur = self.db.execute("SELECT * FROM trades WHERE status='open' ORDER BY id")
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()]


def r_stats(rs) -> dict:
    """Tharp-style statistics of a list of R-multiples."""
    r = np.asarray([x for x in rs if x is not None and math.isfinite(x)], dtype=float)
    n = len(r)
    if n == 0:
        return {"n": 0, "expectancy_r": None, "std_r": None, "sqn": None, "sqn100": None, "win_rate": None,
                "total_r": 0.0, "avg_win_r": None, "avg_loss_r": None}
    sd = float(r.std(ddof=1)) if n > 1 else float("nan")
    mean = float(r.mean())
    sqn = mean / sd * math.sqrt(n) if n > 1 and sd > 0 else float("nan")
    return {"n": n, "expectancy_r": mean, "std_r": sd, "sqn": sqn,
            "sqn100": mean / sd * math.sqrt(min(n, 100)) if n > 1 and sd > 0 else float("nan"),
            "win_rate": float((r > 0).mean()), "total_r": float(r.sum()),
            "avg_win_r": float(r[r > 0].mean()) if (r > 0).any() else None,
            "avg_loss_r": float(r[r <= 0].mean()) if (r <= 0).any() else None}
