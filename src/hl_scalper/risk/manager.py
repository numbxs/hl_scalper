"""Single source of truth for every risk rule, shared by the backtester and the paper/live trader.

Rules (RiskConfig defaults, see docs/trading-system.md §5):
- size so that a stop-out loses ``risk_per_trade`` (0.5 %) of equity  -> 1R
- notional <= min(leverage, max_notional_mult) x equity (20x isolated, 5x cap)
- stop distance within [sl_min, sl_max] (0.25 %..1 %)
- isolated liquidation distance >= liq_mult (3) x stop distance
- one position at a time (enforced by the caller: an open position blocks new signals)
- daily stop at -8R (UTC day), cooldown after a loss, pause after N straight losses,
  day stop after M straight losses, weekly stop -10 %, drawdown halt
- min order notional (HL $10), size step 0.00001 BTC

Time is passed in as integer epoch *minutes* so the same object works for 1m bar replay and
for wall-clock live trading. All state is JSON-serialisable (``to_state`` / ``from_state``)
so a restarted paper/live trader resumes with the same day/week counters and halts.
"""
from __future__ import annotations

import math
from collections import Counter
from dataclasses import asdict, dataclass, field

from ..backtest.config import RiskConfig

MIN_PER_DAY = 1440


def liq_distance(leverage: int, mmr: float, side: int) -> float:
    """Isolated-margin liquidation distance as a fraction of entry (HL formula, fees ignored)."""
    margin_avail = 1.0 / leverage - mmr
    return margin_avail / (1 - mmr * side)


def position_size(equity: float, ref_px: float, sl_pct: float, risk: RiskConfig,
                  size_step: float = 1e-5) -> tuple[float, bool]:
    """Fixed-fractional size (BTC) and whether the notional cap bound. Rounded *down* to the step."""
    risk_amt = equity * risk.risk_per_trade
    size = math.floor(risk_amt / (ref_px * sl_pct) / size_step + 1e-9) * size_step
    cap = min(risk.max_notional_mult, risk.leverage) * equity
    capped = False
    if size * ref_px > cap:
        size = math.floor(cap / ref_px / size_step + 1e-9) * size_step
        capped = True
    return size, capped


def day_of(minute: int) -> int:
    return minute // MIN_PER_DAY


def week_of(minute: int) -> int:
    return (day_of(minute) + 3) // 7  # ISO week, Monday start (1970-01-01 was a Thursday)


@dataclass
class Decision:
    ok: bool
    reason: str = "ok"
    size: float = 0.0
    notional: float = 0.0
    risk_usd: float = 0.0
    capped: bool = False


@dataclass
class RiskState:
    equity: float
    peak: float
    halted: bool = False
    halt_reason: str = ""
    day_r: dict = field(default_factory=dict)          # day -> realised R
    day_stopped: list = field(default_factory=list)
    week_start_eq: dict = field(default_factory=dict)  # week -> equity at first touch
    week_stopped: list = field(default_factory=list)
    consec: int = 0
    consec_day: int | None = None
    pause_until: int = -1        # epoch minute
    cooldown_until: int = -1     # epoch minute: first signal minute allowed after a loss


class RiskManager:
    def __init__(self, risk: RiskConfig = RiskConfig(), equity: float | None = None,
                 size_step: float = 1e-5, min_notional: float = 10.0):
        self.cfg = risk
        self.size_step, self.min_notional = size_step, min_notional
        eq = risk.initial_equity if equity is None else equity
        self.s = RiskState(equity=eq, peak=eq)
        self.rejections: Counter = Counter()

    # ------------------------------------------------------------------ entry
    def check_entry(self, signal_min: int, entry_min: int, side: int, ref_px: float,
                    sl_pct: float) -> Decision:
        """Decide whether a new position may be opened and how large. Call with no position open."""
        s, cfg = self.s, self.cfg
        d, w = day_of(entry_min), week_of(entry_min)
        s.week_start_eq.setdefault(w, s.equity)
        if s.consec_day is not None and d != s.consec_day:
            s.consec = 0  # consecutive-loss counter restarts each UTC day
        if s.halted:
            return self._rej("halted")
        if d in s.day_stopped:
            return self._rej("daily_stop")
        if w in s.week_stopped:
            return self._rej("weekly_stop")
        if entry_min < s.pause_until:
            return self._rej("pause")
        if signal_min < s.cooldown_until:
            return self._rej("cooldown")
        if not math.isfinite(sl_pct) or not (cfg.sl_min - 1e-12 <= sl_pct <= cfg.sl_max + 1e-12):
            return self._rej("sl_out_of_range")
        if liq_distance(cfg.leverage, cfg.maint_margin_rate, side) < cfg.liq_mult * sl_pct:
            return self._rej("liq_too_close")
        size, capped = position_size(s.equity, ref_px, sl_pct, cfg, self.size_step)
        if capped:
            self.rejections["capped_notional"] += 1  # informational, trade still taken
        notional = size * ref_px
        if notional < self.min_notional:
            return self._rej("below_min_notional")
        return Decision(True, "ok", size, notional, size * ref_px * sl_pct, capped)

    def _rej(self, why: str) -> Decision:
        self.rejections[why] += 1
        return Decision(False, why)

    # ------------------------------------------------------------------ exit
    def on_close(self, exit_min: int, pnl: float, r_mult: float) -> list[str]:
        """Book a closed trade. Returns the list of risk events it triggered (for the journal)."""
        s, cfg = self.s, self.cfg
        events: list[str] = []
        s.equity += pnl
        s.peak = max(s.peak, s.equity)
        xd = day_of(exit_min)
        s.day_r[xd] = s.day_r.get(xd, 0.0) + r_mult
        if s.day_r[xd] <= cfg.daily_stop_r and xd not in s.day_stopped:
            s.day_stopped.append(xd); events.append(f"daily_stop {s.day_r[xd]:.2f}R")
        if pnl < 0:
            s.consec = s.consec + 1 if s.consec_day == xd else 1
            s.consec_day = xd
            if s.consec >= cfg.stop_day_after_consec_losses:
                if xd not in s.day_stopped:
                    s.day_stopped.append(xd)
                events.append(f"day_stop_after_{s.consec}_losses")
            elif cfg.pause_after_consec_losses and s.consec % cfg.pause_after_consec_losses == 0:
                s.pause_until = exit_min + cfg.pause_minutes
                events.append(f"pause_{cfg.pause_minutes}m_after_{s.consec}_losses")
            s.cooldown_until = exit_min + cfg.cooldown_bars_after_loss
        else:
            s.consec = 0
            s.cooldown_until = exit_min
        wk = week_of(exit_min)
        if cfg.weekly_stop_pct is not None:
            ws = s.week_start_eq.setdefault(wk, s.equity - pnl)
            if (s.equity - ws) / ws <= cfg.weekly_stop_pct and wk not in s.week_stopped:
                s.week_stopped.append(wk); events.append("weekly_stop")
        if cfg.max_dd_halt is not None and s.equity <= s.peak * (1 - cfg.max_dd_halt):
            s.halted, s.halt_reason = True, f"drawdown >= {cfg.max_dd_halt:.0%}"
            events.append("drawdown_halt")
        if s.equity <= 0:
            s.halted, s.halt_reason = True, "equity <= 0"
            events.append("equity_zero_halt")
        return events

    # ------------------------------------------------------------------ status
    @property
    def equity(self) -> float:
        return self.s.equity

    def status(self, now_min: int) -> dict:
        s, d, w = self.s, day_of(now_min), week_of(now_min)
        ws = s.week_start_eq.get(w, s.equity)
        return {
            "equity": s.equity, "peak": s.peak, "drawdown_pct": (s.equity / s.peak - 1) * 100 if s.peak else 0.0,
            "day_r": s.day_r.get(d, 0.0), "daily_stop_r": self.cfg.daily_stop_r,
            "day_risk_used_pct": min(100.0, max(0.0, -s.day_r.get(d, 0.0) / -self.cfg.daily_stop_r * 100)),
            "day_stopped": d in s.day_stopped, "week_ret_pct": (s.equity / ws - 1) * 100 if ws else 0.0,
            "week_stopped": w in s.week_stopped, "consec_losses": s.consec if s.consec_day == d else 0,
            "paused_until_min": s.pause_until if now_min < s.pause_until else None,
            "cooldown_until_min": s.cooldown_until if now_min < s.cooldown_until else None,
            "halted": s.halted, "halt_reason": s.halt_reason,
        }

    def to_state(self) -> dict:
        return asdict(self.s)

    @classmethod
    def from_state(cls, state: dict, risk: RiskConfig = RiskConfig(), **kw) -> "RiskManager":
        rm = cls(risk, **kw)
        st = dict(state)
        # JSON turns int keys into strings
        st["day_r"] = {int(k): v for k, v in st.get("day_r", {}).items()}
        st["week_start_eq"] = {int(k): v for k, v in st.get("week_start_eq", {}).items()}
        rm.s = RiskState(**st)
        return rm
