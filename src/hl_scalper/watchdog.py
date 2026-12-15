"""External watchdog for the recorder, paper trader and dashboard (hosts without systemd).

    python -m hl_scalper.watchdog            # loop forever, checking every 60 s
    python -m hl_scalper.watchdog --once     # one check

Every check applies the ops restart policy (hl_scalper.ops): restart a service that is gone, whose status
file is stale, or (paper trader) whose strategy evaluation is older than 3 signal bars. Because the check
runs every minute, a stuck service is restarted within ~5 minutes.

The research box is a VM that is paused while idle. After a pause every status file is hours old in wall
time although the services resume on their own, so the first check after a detected pause
(wall clock jumped vs monotonic clock) is observe-only: it gives the services one interval to resume and
log the pause, and only restarts what is still stale on the next check.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .live.liveness import PauseDetector
from .ops import check_dashboard, check_h9, check_paper, check_recorder

ROOT = Path(__file__).resolve().parents[2]
TEHRAN = timezone(timedelta(hours=3, minutes=30))


def check_once(data: Path, port: int, observe_only: bool = False) -> list[str]:
    _, l1 = check_recorder(data, restart=not observe_only)
    _, l2, _ = check_paper(data, restart=not observe_only)
    _, l3 = check_dashboard(port, restart=not observe_only)
    lines = [l1, l2, l3]
    if (data / "h9_status.json").exists():  # H9 forward paper trader, once it has been started
        lines.append(check_h9(data, restart=not observe_only)[1])
    tag = " (observe-only after VM pause)" if observe_only else ""
    stamp = f"{datetime.now(TEHRAN):%Y-%m-%d %H:%M:%S} Tehran"
    return [f"{stamp} watchdog{tag}: {line}" for line in lines]


def ensure_supervised(data: Path) -> None:
    """Start supervisor loops that are not running (e.g. services started by the old scripts)."""
    import subprocess
    for pattern, script in (("deploy/supervise.sh paper", "run_paper.sh"),
                            ("deploy/supervise.sh recorder", "run_recorder.sh")) + (
                           (("deploy/supervise.sh h9_paper", "run_h9_paper.sh"),) if (data / "h9_status.json").exists() else ()):
        r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
        if not r.stdout.strip():
            subprocess.run([str(ROOT / "deploy" / script)], cwd=ROOT, capture_output=True)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.environ.get("HL_SCALPER_DATA_DIR", str(ROOT / "data")))
    ap.add_argument("--port", type=int, default=int(os.environ.get("DASHBOARD_PORT", 8050)))
    ap.add_argument("--interval", type=float, default=60.0)
    ap.add_argument("--once", action="store_true")
    a = ap.parse_args(argv)
    data = Path(a.data_dir)
    pause = PauseDetector(threshold_s=max(60.0, a.interval))
    # services may be (re)starting right now: give them one interval before judging
    if not a.once:
        time.sleep(a.interval)
    logf = data / "watchdog.log"
    while True:
        paused = pause.check()
        try:
            if not paused:
                ensure_supervised(data)
            lines = check_once(data, a.port, observe_only=bool(paused))
            if paused:
                lines.insert(0, f"{datetime.now(TEHRAN):%Y-%m-%d %H:%M:%S} Tehran watchdog: VM pause of ~{paused:.0f}s detected")
        except Exception as e:  # noqa: BLE001 — the watchdog must never die
            lines = [f"{datetime.now(TEHRAN):%Y-%m-%d %H:%M:%S} Tehran watchdog error: {type(e).__name__}: {e}"]
        interesting = paused or any(("BAD" in l or "restarted" in l or "error" in l) for l in lines)
        with open(logf, "a") as f:
            if interesting:
                f.write("\n".join(lines) + "\n")
        if a.once:
            print("\n".join(lines))
            return 0
        time.sleep(a.interval)


if __name__ == "__main__":
    sys.exit(main())
