"""Bar-by-bar (online) replica of the H9 backtest execution, for forward paper trading.

H9 = book_1h_4h_weekdays: book_signals(BookParams(htf_min=240, tf_min=60)) with
session_filter(weekdays only), exec overrides max_hold_bars=4320, maker_ttl_bars=60
(scripts/run_h9.py). The research engine (backtest.engine.run_backtest) walks each trade forward
over the whole array at once; a live trader only sees one closed 1m bar at a time. Sim
re-implements the same rules incrementally, one closed 1m bar per call, with the same RiskManager:

* signal on 1m bar t (the minute that closes a 1h bar) -> order acts from bar t+1;
* maker (hl_maker, primary): post-only limit at close[t] (rounded to 5 sig figs), filled only when a
  bar trades strictly through it within maker_ttl_bars bars; maker TP filled only on trade-through;
  on the fill bar only the SL can trigger;
* taker (hl_taker, shadow): entry at open[t+1] +- slippage; TP is a market trigger;
* SL first when SL and TP are both inside one bar; a bar opening beyond the SL fills at that open;
  SL slippage = slippage + extra; time stop after max_hold_bars bars at the bar close (taker);
* one position at a time; while a maker order rests (and after it expires unfilled) signals are ignored
  exactly as the backtest's next_free does; the risk manager decides size and rejects entries.

tests/test_h9_paper.py checks trade-for-trade equality with run_backtest on the H9 sample.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from ..backtest.config import ExecConfig, RiskConfig
from ..backtest.engine import round_px
from ..backtest.fees import FEE_SCHEMES, FeeScheme
from ..risk.manager import RiskManager, liq_distance
from ..signals import phase1 as P
from ..signals.book import BookParams, SETUP_NAMES, book_signals

H9_PARAMS = BookParams(htf_min=240, tf_min=60)
H9_MAX_HOLD = 4320
H9_MAKER_TTL = 60
KEEP_1M = 8 * 1440  # rolling 1m window kept for execution / catch-up (HL serves ~3.5 days of 1m)


def h9_exec(mode: str) -> ExecConfig:
    if mode == "maker":
        return ExecConfig(max_hold_bars=H9_MAX_HOLD, maker_ttl_bars=H9_MAKER_TTL, entry_mode="maker", tp_mode="maker")
    if mode == "taker":
        return ExecConfig(max_hold_bars=H9_MAX_HOLD, maker_ttl_bars=H9_MAKER_TTL, entry_mode="taker", tp_mode="taker")
    raise ValueError(mode)


def minute_of(ts) -> int:
    return int(pd.Timestamp(ts).value // 60_000_000_000)


def expand_hours(h1: pd.DataFrame) -> pd.DataFrame:
    """1h bars -> a 1m frame that resamples back to exactly these 1h bars (and to the same 4h bars).

    Lets the unchanged book_signals run on HL's native 1h candles (5000 of them reach ~7 months back;
    1m candles only reach ~3.5 days, too short for the 4h EMA50)."""
    if h1.empty:
        return pd.DataFrame(columns=["open", "high", "low", "close", "volume"])
    rep = h1[["open", "high", "low", "close", "volume"]].astype("float64").loc[h1.index.repeat(60)].copy()
    rep.index = rep.index + pd.to_timedelta(np.tile(np.arange(60), len(h1)), unit="min")
    rep["volume"] = rep["volume"] / 60.0
    rep.index.name = "time"
    return rep


def h9_signals_from_1m(df1m: pd.DataFrame) -> pd.DataFrame:
    """Exactly the H9 variant: book 1h/4h signals, Monday-Friday (UTC) only."""
    return P.session_filter(book_signals(df1m, H9_PARAMS), None, True)


@dataclass
class Sim:
    mode: str                      # "maker" | "taker"
    fees: FeeScheme = field(default_factory=lambda: FEE_SCHEMES["hl"])
    risk_cfg: RiskConfig = field(default_factory=lambda: RiskConfig(max_dd_halt=None))  # as H9 research runs
    ec: ExecConfig | None = None
    rm: RiskManager | None = None
    state: str = "flat"            # flat | pending (maker order resting / taker entry due) | open
    next_free: int = -1            # minute; a signal minute < next_free is ignored (backtest next_free index)
    order: dict | None = None
    pos: dict | None = None
    trades: list = field(default_factory=list)
    missed: int = 0
    last_minute: int | None = None

    def __post_init__(self):
        self.ec = self.ec or h9_exec(self.mode)
        self.rm = self.rm or RiskManager(self.risk_cfg, size_step=self.ec.size_step, min_notional=self.ec.min_notional)

    # ------------------------------------------------------------------ persistence
    def to_state(self) -> dict:
        return {"mode": self.mode, "state": self.state, "next_free": self.next_free, "order": self.order,
                "pos": self.pos, "missed": self.missed, "last_minute": self.last_minute, "risk": self.rm.to_state()}

    @classmethod
    def from_state(cls, st: dict, fees: FeeScheme | None = None, risk_cfg: RiskConfig | None = None) -> "Sim":
        s = cls(st["mode"], fees or FEE_SCHEMES["hl"], risk_cfg or RiskConfig(max_dd_halt=None))
        s.state, s.next_free, s.order, s.pos = st["state"], st["next_free"], st["order"], st["pos"]
        s.missed, s.last_minute = st.get("missed", 0), st.get("last_minute")
        s.rm = RiskManager.from_state(st["risk"], s.risk_cfg, size_step=s.ec.size_step, min_notional=s.ec.min_notional)
        return s

    # ------------------------------------------------------------------ signals
    def on_signal(self, t: int, side: int, sl_pct: float, ref: float, setup: str = "") -> dict | None:
        """Signal evaluated on the close of 1m bar with minute t. Returns an event dict or None."""
        if self.rm.s.halted:
            return {"kind": "signal_skipped", "why": "halted"}
        if self.state != "flat":
            # position open or order resting: the backtest's next_free is only known once that trade ends,
            # but it is always > t while the trade is still running, so the signal is ignored
            return {"kind": "signal_skipped", "why": "busy", "state": self.state}
        if t < self.next_free:
            return {"kind": "signal_skipped", "why": "busy", "state": self.state}
        j = t + 1
        dec = self.rm.check_entry(t, j, side, ref, sl_pct)
        if not dec.ok:
            return {"kind": "risk_reject", "reason": dec.reason}
        o = {"t": t, "j": j, "side": side, "sl_pct": sl_pct, "ref": ref, "size": dec.size, "setup": setup}
        if self.mode == "maker":
            o["limit"] = round_px(ref, self.ec.price_sig_figs)
            o["last"] = j + self.ec.maker_ttl_bars - 1
        self.order = o
        self.state = "pending"
        return {"kind": "order_placed", **o}

    # ------------------------------------------------------------------ bars
    def on_bar(self, m: int, o: float, h: float, l: float, c: float) -> list[dict]:
        """Process closed 1m bar starting at minute m. Returns events (fill, missed, close...)."""
        ev: list[dict] = []
        self.last_minute = m
        if self.state == "pending":
            od = self.order
            if self.mode == "taker":
                if m >= od["j"]:
                    self._enter(m, o * (1 + od["side"] * self._slip), "taker", False)
                    ev.append({"kind": "fill", "minute": m, "entry": self.pos["entry"]})
                    ev += self._manage(m, o, h, l, c)
            elif m >= od["j"]:
                side, limit = od["side"], od["limit"]
                if (side == 1 and l < limit) or (side == -1 and h > limit):
                    self._enter(m, limit, "maker", True)
                    ev.append({"kind": "fill", "minute": m, "entry": limit})
                    ev += self._manage(m, o, h, l, c)
                elif m >= od["last"]:
                    self.missed += 1
                    self.rm.rejections["maker_not_filled"] += 1
                    self.next_free = od["last"]
                    self.state, self.order = "flat", None
                    ev.append({"kind": "maker_not_filled", "minute": m, **od})
        elif self.state == "open":
            ev += self._manage(m, o, h, l, c)
        return ev

    @property
    def _slip(self) -> float:
        return self.ec.slippage_bps / 1e4

    def _enter(self, k0: int, entry: float, liq: str, fill_bar_maker: bool):
        od = self.order
        side, sl = od["side"], od["sl_pct"]
        self.pos = {**od, "k0": k0, "entry": entry, "entry_liq": liq, "fill_bar_maker": fill_bar_maker,
                    "sl_px": round_px(entry * (1 - side * sl), self.ec.price_sig_figs),
                    "tp_px": round_px(entry * (1 + side * self.ec.rr * sl), self.ec.price_sig_figs),
                    "liq_px": entry * (1 - side * liq_distance(self.rm.cfg.leverage, self.rm.cfg.maint_margin_rate, side)),
                    "last": k0 + self.ec.max_hold_bars - 1 if self.ec.max_hold_bars is not None else None}
        self.state, self.order = "open", None

    def _manage(self, k: int, o: float, h: float, l: float, c: float) -> list[dict]:
        p = self.pos
        side, sl_px, tp_px = p["side"], p["sl_px"], p["tp_px"]
        slip = self._slip
        sl_slip = slip + self.ec.sl_extra_slippage_bps / 1e4
        if side == 1:
            sl_hit = l <= sl_px
            tp_hit = h > tp_px if self.ec.tp_mode == "maker" else h >= tp_px
        else:
            sl_hit = h >= sl_px
            tp_hit = l < tp_px if self.ec.tp_mode == "maker" else l <= tp_px
        if p["fill_bar_maker"] and k == p["k0"]:
            tp_hit = False
        exit_px, reason, exit_liq = None, "", ""
        if sl_hit or tp_hit:
            if sl_hit:
                if k == p["k0"]:
                    base = sl_px
                else:
                    base = min(sl_px, o) if side == 1 else max(sl_px, o)
                exit_px, reason, exit_liq = base * (1 - side * sl_slip), "sl", "taker"
            else:
                if self.ec.tp_mode == "maker":
                    exit_px, exit_liq = tp_px, "maker"
                else:
                    exit_px, exit_liq = tp_px * (1 - side * slip), "taker"
                reason = "tp"
        elif p["last"] is not None and k >= p["last"]:
            exit_px, reason, exit_liq = c * (1 - side * slip), "timeout", "taker"
        if exit_px is None:
            return []
        size, entry = p["size"], p["entry"]
        gross = side * size * (exit_px - entry)
        fee = size * entry * self.fees.rate(p["entry_liq"]) + size * exit_px * self.fees.rate(exit_liq)
        if (side == 1 and exit_px <= p["liq_px"]) or (side == -1 and exit_px >= p["liq_px"]):
            gross, reason = -(size * entry) / self.rm.cfg.leverage, "liquidation"
        pnl = gross - fee
        risk_actual = size * abs(entry - sl_px)
        r = pnl / risk_actual if risk_actual > 0 else 0.0
        risk_events = self.rm.on_close(k, pnl, r)
        tr = {"signal_minute": p["t"], "entry_minute": p["k0"], "exit_minute": k, "side": side, "entry": entry,
              "exit": exit_px, "sl_px": sl_px, "tp_px": tp_px, "sl_pct": p["sl_pct"], "size": size,
              "notional": size * entry, "risk_usd": risk_actual, "reason": reason, "entry_liq": p["entry_liq"],
              "exit_liq": exit_liq, "gross": gross, "fee": fee, "pnl": pnl, "r": r, "setup": p.get("setup", ""),
              "equity": self.rm.equity}
        self.trades.append(tr)
        self.next_free = k
        self.state, self.pos = "flat", None
        return [{"kind": "close", **tr, "risk_events": risk_events}]


def replay(df1m: pd.DataFrame, sig: pd.DataFrame, mode: str, fees: FeeScheme | None = None,
           risk_cfg: RiskConfig | None = None) -> Sim:
    """Offline: feed every bar (signals applied at bar close, after the bar's execution) -> Sim."""
    s = Sim(mode, fees or FEE_SCHEMES["hl"], risk_cfg or RiskConfig(max_dd_halt=None))
    mins = df1m.index.as_unit("ns").asi8 // 60_000_000_000
    o, h, l, c = (df1m[k].to_numpy() for k in ("open", "high", "low", "close"))
    sg, sl = sig["signal"].to_numpy(), sig["sl_pct"].to_numpy()
    setup = sig["setup"].to_numpy() if "setup" in sig.columns else np.zeros(len(sig))
    n = len(df1m)
    for i in range(n):
        s.on_bar(int(mins[i]), o[i], h[i], l[i], c[i])
        if sg[i] != 0 and i + 1 < n:
            s.on_signal(int(mins[i]), int(np.sign(sg[i])), float(sl[i]), float(c[i]), SETUP_NAMES.get(int(setup[i]), ""))
    return s
