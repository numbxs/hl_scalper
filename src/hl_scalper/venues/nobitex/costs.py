"""Nobitex cost model (facts in docs/nobitex-venue.md; sources and access dates there).

Spot/margin trading fee (same schedule for both, % of trade value; base tier = 30-day volume < 100M toman):
  IRT (toman) markets: maker 0.25 %, taker 0.25 %   USDT markets: maker 0.10 %, taker 0.13 %
  source: GET /v2/options -> nobitex.tradingFees, and https://nobitex.ir/pricing/ (accessed 2026-12-10)
Margin extras:
  * extension ("tamdid") fee on the delegated asset, charged per 8 h period while a margin order/position is
    open, only when the lending pool's free capacity is exhausted (free otherwise). Public
    /margin/markets/list reports positionFeeRate = 0.0005 (daily) for BTCIRT and BTCUSDT. We assume the
    worst case: always charged, 0.05 %/day of the delegated value, 1/3 of it per started 8 h period.
  * pool profit share: 0.5 % of the realised profit per extension day (none for the first day).
  * liquidation when the commitment ratio reaches 1.10 (leverage 1-5x) / 1.03 (5.5-20x).
"""
from __future__ import annotations

from dataclasses import dataclass, replace

FEE_TIERS = {  # 30-day volume floor in rials -> (IRT maker, IRT taker, USDT maker, USDT taker) in percent
    0: (0.25, 0.25, 0.10, 0.13),
    1_000_000_000: (0.17, 0.20, 0.095, 0.12),
    3_000_000_000: (0.15, 0.19, 0.09, 0.11),
    10_000_000_000: (0.125, 0.175, 0.08, 0.10),
    50_000_000_000: (0.10, 0.155, 0.07, 0.10),
    200_000_000_000: (0.09, 0.145, 0.065, 0.095),
    800_000_000_000: (0.08, 0.135, 0.06, 0.09),
}


TIER_NAMES = ("base", "VIP1", "VIP2", "VIP3", "VIP4", "VIP5", "VIP6")
TIER_FLOORS_RIALS = dict(zip(TIER_NAMES, sorted(FEE_TIERS)))


@dataclass(frozen=True)
class NobitexCosts:
    market: str                    # "BTCIRT" | "BTCUSDT"
    maker: float                   # fraction, e.g. 0.0025
    taker: float
    half_spread: float             # fraction of mid paid by every taker fill
    slippage: float                # extra impact on taker fills
    stop_slippage: float           # additional slippage on stop/forced exits
    margin_daily: float = 0.0005   # extension fee per day on delegated value (worst case: always charged)
    pool_share_per_day: float = 0.005
    liq_ratio: float = 1.10

    def stressed(self, k: float = 1.5) -> "NobitexCosts":
        return replace(self, maker=self.maker * k, taker=self.taker * k, half_spread=self.half_spread * k,
                       slippage=self.slippage * k, stop_slippage=self.stop_slippage * k, margin_daily=self.margin_daily * k)


def fee_rates(market: str, volume_30d_rials: float = 0.0) -> tuple[float, float]:
    """(maker, taker) as fractions for the tier of the given 30-day volume (rials)."""
    floor = max(v for v in FEE_TIERS if v <= volume_30d_rials)
    m_irt, t_irt, m_usdt, t_usdt = FEE_TIERS[floor]
    if market.upper().endswith("USDT"):
        return m_usdt / 100, t_usdt / 100
    return m_irt / 100, t_irt / 100


def tier_costs(market: str, half_spread_bp: float, tier: str = "base", slippage_bp: float = 2.0,
               stop_slippage_bp: float = 5.0) -> NobitexCosts:
    """Costs for a named fee tier ("base" ... "VIP6"); everything except the maker/taker fee is as ``default_costs``."""
    mk, tk = fee_rates(market, TIER_FLOORS_RIALS[tier])
    return NobitexCosts(market, mk, tk, half_spread_bp / 1e4, slippage_bp / 1e4, stop_slippage_bp / 1e4)


def default_costs(market: str, half_spread_bp: float, slippage_bp: float = 2.0, stop_slippage_bp: float = 5.0) -> NobitexCosts:
    mk, tk = fee_rates(market)
    return NobitexCosts(market, mk, tk, half_spread_bp / 1e4, slippage_bp / 1e4, stop_slippage_bp / 1e4)
