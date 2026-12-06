"""Health check for the websocket recorder: status, message ages, today's file sizes.

Exit code 0 = healthy (connected, every channel seen within --max-age seconds), 1 otherwise.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path


def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", default=os.environ.get("HL_SCALPER_DATA_DIR",
                                                        str(Path(__file__).resolve().parents[3] / "data")))
    p.add_argument("--coin", default="BTC")
    p.add_argument("--max-age", type=float, default=120.0)
    a = p.parse_args(argv)
    root = Path(a.data_dir) / "hl_ws"
    st_path = root / "status.json"
    if not st_path.exists():
        print(f"UNHEALTHY: no status file at {st_path} (recorder never started?)")
        return 1
    st = json.loads(st_path.read_text())
    upd = datetime.fromisoformat(st["updated"]).timestamp()
    status_age = time.time() - upd
    pid_alive = False
    try:
        os.kill(int(st.get("pid", 0)), 0); pid_alive = True
    except (OSError, ValueError):
        pass
    print(f"state={st['state']} pid={st.get('pid')} alive={pid_alive} status_age={status_age:.0f}s "
          f"uptime={st.get('uptime_s')}s connects={st.get('connects')}")
    print(f"last_error={st.get('last_error')}")
    for ch, age in sorted(st.get("last_msg_age_s", {}).items()):
        print(f"  {ch:16s} last msg {age + status_age:8.1f}s ago   msgs={st['messages'].get(ch)}")
    day_dir = root / a.coin / datetime.now(timezone.utc).strftime("%Y-%m-%d")
    total = 0
    if day_dir.exists():
        for f in sorted(day_dir.iterdir()):
            total += f.stat().st_size
            print(f"  {f.name:28s} {f.stat().st_size / 1e6:8.2f} MB")
    all_days = sum(f.stat().st_size for f in (root / a.coin).rglob("*.gz")) if (root / a.coin).exists() else 0
    print(f"today {total / 1e6:.2f} MB, all days {all_days / 1e6:.2f} MB in {root / a.coin}")
    ages = [v + status_age for v in st.get("last_msg_age_s", {}).values()]
    ok = pid_alive and st["state"] == "connected" and ages and max(ages) < a.max_age and status_age < 60
    print("HEALTHY" if ok else "UNHEALTHY")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
