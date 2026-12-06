"""Fee schemes (rates are fractions of notional per fill).

Sources (see research/plan.md):
- Hyperliquid perps tier 0: taker 0.045%, maker 0.015%
  https://hyperliquid.gitbook.io/hyperliquid-docs/trading/fees
- PerpX (app.matriix.ir) all-in at starting tier: taker 0.145% / maker 0.115% (no referral),
  0.120% / 0.090% (with referral) — PerpX in-app Fees doc.
"""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class FeeScheme:
    name: str
    taker: float
    maker: float

    def rate(self, liquidity: str) -> float:
        return self.taker if liquidity == "taker" else self.maker


FEE_SCHEMES: dict[str, FeeScheme] = {
    "perpx": FeeScheme("perpx", taker=0.00145, maker=0.00115),
    "perpx_ref": FeeScheme("perpx_ref", taker=0.00120, maker=0.00090),
    "hl": FeeScheme("hl", taker=0.00045, maker=0.00015),
    "zero": FeeScheme("zero", taker=0.0, maker=0.0),
}
