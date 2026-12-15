"""Spread / depth statistics from public order-book snapshots."""
from __future__ import annotations


def book_metrics(book: dict, depth_quote: tuple[float, ...] = ()) -> dict:
    """Best bid/ask, spread in bp, depth within 10/25/50 bp of mid (quote units), and the average
    price impact (bp vs mid) of market orders of the given quote sizes on each side."""
    bids = [(float(p), float(q)) for p, q in book.get("bids", [])]
    asks = [(float(p), float(q)) for p, q in book.get("asks", [])]
    bids.sort(key=lambda x: -x[0]); asks.sort(key=lambda x: x[0])
    if not bids or not asks:
        return {}
    bb, ba = bids[0][0], asks[0][0]
    mid = (bb + ba) / 2
    out = {"bid": bb, "ask": ba, "mid": mid, "spread_bp": (ba - bb) / mid * 1e4,
           "levels_bid": len(bids), "levels_ask": len(asks)}
    for bp in (10, 25, 50):
        out[f"depth_bid_{bp}bp"] = sum(p * q for p, q in bids if p >= mid * (1 - bp / 1e4))
        out[f"depth_ask_{bp}bp"] = sum(p * q for p, q in asks if p <= mid * (1 + bp / 1e4))
    for size in depth_quote:
        for side, lv, sgn in (("buy", asks, 1), ("sell", bids, -1)):
            left, cost, qty = size, 0.0, 0.0
            for p, q in lv:
                take = min(left, p * q)
                cost += take; qty += take / p; left -= take
                if left <= 1e-12:
                    break
            out[f"impact_{side}_{size:g}"] = (sgn * ((cost / qty) / mid - 1) * 1e4) if left <= 1e-12 and qty else float("nan")
    return out
