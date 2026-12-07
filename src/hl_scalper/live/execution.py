"""Execution layer. The trader talks only to the ``Executor`` interface, so paper fills can be
swapped for real PerpX/matriix orders without touching strategy or risk code.

- ``PaperExecutor``  simulated fills: taker entry at the touch (bbo) + slippage, bracket TP/SL held
  locally and triggered by trade prints (or, if ticks are missing, by 1m candle ranges with SL first).
- ``MatriixExecutor`` STUB for live trading through PerpX's /v1 API (entry with attached ``tpSl``).
  Disabled unless ``--live`` *and* env ``HL_SCALPER_LIVE_TRADING=1`` *and* the API key is present in
  env. Request signing is intentionally not implemented yet; every order method raises.
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field

from ..backtest.engine import round_px
from ..backtest.fees import FeeScheme


@dataclass
class Position:
    side: int
    size: float
    entry: float
    sl_px: float
    tp_px: float
    entry_time: str
    entry_fee: float
    risk_usd: float
    trade_id: int | None = None
    setup: str = ""
    max_hold_min: int | None = 1440
    entry_minute: int = 0
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Fill:
    px: float
    fee: float
    liquidity: str
    reason: str = ""


class Executor:
    name = "base"

    def open(self, side: int, size: float, ref_px: float, sl_pct: float, rr: float, now_iso: str, now_min: int,
             bid: float | None = None, ask: float | None = None, **kw) -> Position:
        raise NotImplementedError

    def check_tick(self, pos: Position, px: float) -> Fill | None:
        raise NotImplementedError

    def check_bar(self, pos: Position, o: float, h: float, l: float, c: float) -> Fill | None:
        raise NotImplementedError

    def close_market(self, pos: Position, px: float, reason: str) -> Fill:
        raise NotImplementedError


class PaperExecutor(Executor):
    name = "paper"

    def __init__(self, fees: FeeScheme, slippage_bps: float = 0.5, sl_extra_bps: float = 1.0, sig_figs: int = 5):
        self.fees, self.slip, self.sl_slip = fees, slippage_bps / 1e4, (slippage_bps + sl_extra_bps) / 1e4
        self.sig = sig_figs

    def open(self, side, size, ref_px, sl_pct, rr, now_iso, now_min, bid=None, ask=None, **kw) -> Position:
        touch = (ask if side == 1 else bid) or ref_px
        entry = touch * (1 + side * self.slip)
        sl_px = round_px(entry * (1 - side * sl_pct), self.sig)
        tp_px = round_px(entry * (1 + side * rr * sl_pct), self.sig)
        fee = size * entry * self.fees.taker
        return Position(side=side, size=size, entry=entry, sl_px=sl_px, tp_px=tp_px, entry_time=now_iso,
                        entry_fee=fee, risk_usd=size * abs(entry - sl_px), entry_minute=now_min, **kw)

    def _sl(self, pos: Position, base: float) -> Fill:
        px = base * (1 - pos.side * self.sl_slip)
        return Fill(px, pos.size * px * self.fees.taker, "taker", "sl")

    def _tp(self, pos: Position) -> Fill:
        px = pos.tp_px * (1 - pos.side * self.slip)  # TP is a market trigger order on HL
        return Fill(px, pos.size * px * self.fees.taker, "taker", "tp")

    def check_tick(self, pos, px):
        if (pos.side == 1 and px <= pos.sl_px) or (pos.side == -1 and px >= pos.sl_px):
            worse = min(px, pos.sl_px) if pos.side == 1 else max(px, pos.sl_px)
            return self._sl(pos, worse)
        if (pos.side == 1 and px >= pos.tp_px) or (pos.side == -1 and px <= pos.tp_px):
            return self._tp(pos)
        return None

    def check_bar(self, pos, o, h, l, c):
        """Used when tick data was missing for a closed minute: conservative, SL first."""
        sl_hit = l <= pos.sl_px if pos.side == 1 else h >= pos.sl_px
        tp_hit = h >= pos.tp_px if pos.side == 1 else l <= pos.tp_px
        if sl_hit:
            base = min(pos.sl_px, o) if pos.side == 1 else max(pos.sl_px, o)
            return self._sl(pos, base)
        if tp_hit:
            return self._tp(pos)
        return None

    def close_market(self, pos, px, reason):
        p = px * (1 - pos.side * self.slip)
        return Fill(p, pos.size * p * self.fees.taker, "taker", reason)


class LiveTradingDisabled(RuntimeError):
    pass


class MatriixExecutor(Executor):
    """Live executor for PerpX (app.matriix.ir) — STUB.

    Order shape (POST /v1/orders, from app.matriix.ir/meta/openapi.json): a signed envelope
    ``{"intent": {...}, "nonce": ms, "signature": "0x…"}`` with
    ``intent = {"coin": "BTC", "isBuy": true, "size": "0.00123", "px": "<ref>", "orderType": "market",
    "slippage": 0.001, "tpSl": {"tpPrice": "...", "slPrice": "..."}}``; requests carry the API-key
    headers (apiKey/apiTimestamp/apiNonce/apiSignature) and actions go through /v1/actions/prepare + submit.
    Leverage/isolated mode via POST /v1/account/leverage. The builder fee must be read from GET /v1/meta.
    """
    name = "matriix"
    ENV_ENABLE = "HL_SCALPER_LIVE_TRADING"
    ENV_KEY_ID = "MATRIIX_API_KEY_ID"
    ENV_KEY_SECRET = "MATRIIX_API_WALLET_KEY"  # API-wallet private key (trade-only, cannot withdraw)

    def __init__(self, base_url: str = "https://app.matriix.ir", enabled_flag: bool = False):
        if not enabled_flag or os.environ.get(self.ENV_ENABLE) != "1":
            raise LiveTradingDisabled(f"live trading is OFF (needs --live and {self.ENV_ENABLE}=1)")
        if not os.environ.get(self.ENV_KEY_ID) or not os.environ.get(self.ENV_KEY_SECRET):
            raise LiveTradingDisabled(f"missing {self.ENV_KEY_ID} / {self.ENV_KEY_SECRET} in environment")
        self.base_url = base_url

    @staticmethod
    def build_intent(side: int, size: float, ref_px: float, sl_px: float, tp_px: float, slippage: float = 0.002) -> dict:
        return {"coin": "BTC", "isBuy": side == 1, "size": f"{size:.5f}", "px": f"{round_px(ref_px):g}",
                "orderType": "market", "slippage": slippage,
                "tpSl": {"tpPrice": f"{round_px(tp_px):g}", "slPrice": f"{round_px(sl_px):g}"}}

    def open(self, *a, **kw):
        raise NotImplementedError("live order signing/sending not implemented yet — paper trade first")

    def check_tick(self, pos, px):  # on-exchange TP/SL; would reconcile via /v1/account/fills
        raise NotImplementedError

    def check_bar(self, pos, o, h, l, c):
        raise NotImplementedError

    def close_market(self, pos, px, reason):
        raise NotImplementedError
