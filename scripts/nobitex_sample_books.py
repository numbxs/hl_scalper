"""Sample public Nobitex order books every N seconds; append JSON lines to data/nobitex/books.jsonl.
Usage: python scripts/nobitex_sample_books.py [n_samples] [interval_s]"""
import json
import sys
import time
from pathlib import Path

from hl_scalper.venues.nobitex.client import PublicClient
from hl_scalper.venues.nobitex.liquidity import book_metrics

SYMS = ("BTCIRT", "BTCUSDT", "USDTIRT")
SIZES = {"BTCIRT": (1e8, 1e9, 1e10), "BTCUSDT": (100, 1000, 10000), "USDTIRT": (1e8, 1e9, 1e10)}  # IRT in rials

n, every = int(sys.argv[1]) if len(sys.argv) > 1 else 40, float(sys.argv[2]) if len(sys.argv) > 2 else 30
out = Path("data/nobitex/books.jsonl"); out.parent.mkdir(parents=True, exist_ok=True)
c = PublicClient(min_interval=0.5)
for i in range(n):
    t0 = time.time()
    for s in SYMS:
        try:
            b = c.orderbook(s)
            row = {"ts": int(t0), "symbol": s, "last_update": b.get("lastUpdate"), **book_metrics(b, SIZES[s])}
        except Exception as e:  # keep sampling; record the failure
            row = {"ts": int(t0), "symbol": s, "error": str(e)[:200]}
        with out.open("a") as f:
            f.write(json.dumps(row) + "\n")
    time.sleep(max(0, every - (time.time() - t0)))
