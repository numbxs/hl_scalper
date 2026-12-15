"""Record Nobitex public websocket channels (no token) to data/nobitex/ws/<channel>.jsonl.
Centrifugo JSON protocol, no fossil delta. Usage: python scripts/nobitex_ws_record.py [seconds]
Each line: {"rx": local receive time (s), "ch": channel, "data": publication data}."""
import asyncio
import json
import sys
import time
from pathlib import Path

import websockets

URL = "wss://ws.nobitex.ir/connection/websocket"
CHANNELS = ["public:orderbook-BTCUSDT-5-100ms", "public:orderbook-BTCIRT-5-100ms",
            "public:trades-BTCUSDT", "public:trades-BTCIRT", "public:orderbook-USDTIRT-5-1000ms"]
OUT = Path("data/nobitex/ws")


async def run(seconds: float):
    OUT.mkdir(parents=True, exist_ok=True)
    files = {c: (OUT / f"{c.replace(':', '_')}.jsonl").open("a") for c in CHANNELS}
    end = time.time() + seconds
    while time.time() < end:
        try:
            async with websockets.connect(URL, open_timeout=20, ping_interval=None, max_size=2**22,
                                          user_agent_header="TraderBot/hl_scalper-research-0.1") as ws:
                await ws.send(json.dumps({"connect": {}, "id": 1}))
                for i, c in enumerate(CHANNELS, start=2):
                    await ws.send(json.dumps({"subscribe": {"channel": c}, "id": i}))
                while time.time() < end:
                    raw = await asyncio.wait_for(ws.recv(), timeout=60)
                    rx = time.time()
                    for line in str(raw).splitlines():
                        if line.strip() in ("{}", ""):
                            await ws.send("{}")  # pong
                            continue
                        m = json.loads(line)
                        push = m.get("push")
                        if push and "pub" in push and push.get("channel") in files:
                            f = files[push["channel"]]; f.write(json.dumps({"rx": rx, "ch": push["channel"], "data": push["pub"].get("data")}) + "\n"); f.flush()
                        elif "error" in m:
                            print("error", m, flush=True)
        except Exception as e:  # reconnect
            print(time.strftime("%H:%M:%S"), "reconnect after", repr(e)[:200], flush=True)
            await asyncio.sleep(3)
    for f in files.values():
        f.close()


if __name__ == "__main__":
    asyncio.run(run(float(sys.argv[1]) if len(sys.argv) > 1 else 3600))
