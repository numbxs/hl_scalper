"""Fetch all available Nobitex OHLC history (public UDF endpoint) into data/nobitex/*.parquet.
Usage: python scripts/nobitex_fetch_history.py [SYMBOL ...]
Resolutions D, 60, 15, 1 (15 and 1 only cover ~7 days). Resumable: re-running continues below the oldest stored
bar and merges; 429/403 answers are waited out (never worked around)."""
import sys
import time

import pandas as pd

from hl_scalper.venues.nobitex.client import PublicClient
from hl_scalper.venues.nobitex.data import fetch_history, path, save

syms = sys.argv[1:] or ["BTCIRT", "BTCUSDT", "USDTIRT"]
c = PublicClient(min_interval=1.1)
for s in syms:
    for r in ("D", "60", "15", "1"):
        p = path(s, r)
        if not p.exists():
            save(fetch_history(c, s, r), s, r)
        else:  # top up the newest bars
            save(fetch_history(c, s, r, max_pages=3), s, r)
        for _ in range(20):  # continue below the oldest stored bar until nothing older exists
            old = pd.read_parquet(p)
            more = fetch_history(c, s, r, to=int(old.index.min().timestamp()) - 1)
            if more.empty or more.index.min() >= old.index.min():
                break
            save(more, s, r)
            time.sleep(5)
        df = pd.read_parquet(p)
        print(s, r, len(df), df.index.min(), df.index.max(), p, flush=True)
