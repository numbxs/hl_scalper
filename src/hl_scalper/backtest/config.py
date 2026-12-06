"""Backtest configuration: execution model and the risk manager rules from plan.md §5."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ExecConfig:
    #: "taker": market/IOC entry at next bar open; "maker": post-only limit at the signal
    #: bar close, filled only if a later bar trades *through* it within ``maker_ttl_bars``.
    entry_mode: str = "taker"
    maker_ttl_bars: int = 3
    #: TP fill model: "taker" (market trigger, pays taker + slippage) or "maker" (limit TP,
    #: filled only on trade-through, pays maker, no slippage).
    tp_mode: str = "taker"
    #: adverse slippage on every taker fill, in basis points of price
    slippage_bps: float = 0.5
    #: extra adverse slippage on stop-loss fills (stops trigger into momentum)
    sl_extra_slippage_bps: float = 1.0
    #: time stop (bars); None disables. Position is closed at bar close as taker.
    max_hold_bars: int | None = 240
    #: reward:risk of the attached take-profit
    rr: float = 3.0
    size_step: float = 1e-5        # BTC szDecimals = 5
    min_notional: float = 10.0     # HL minimum order value
    price_sig_figs: int = 5        # HL price rule: <= 5 significant figures


@dataclass(frozen=True)
class RiskConfig:
    initial_equity: float = 100.0
    risk_per_trade: float = 0.005          # 0.5% of equity at the stop
    leverage: int = 20                     # isolated
    max_notional_mult: float = 5.0         # notional <= 5x equity regardless of leverage
    sl_min: float = 0.0025
    sl_max: float = 0.010
    liq_mult: float = 3.0                  # liquidation distance >= 3x SL distance
    maint_margin_rate: float = 0.0125      # BTC: half of 1/40
    daily_stop_r: float = -8.0             # stop new entries for the UTC day
    cooldown_bars_after_loss: int = 2
    pause_after_consec_losses: int = 6
    pause_minutes: int = 30
    stop_day_after_consec_losses: int = 10
    weekly_stop_pct: float | None = -0.10  # stop for the rest of the ISO week
    max_dd_halt: float | None = 0.20       # hard stop (None = research mode, never halt)
