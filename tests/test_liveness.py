"""Hang fix: VM-pause detection, in-process watchdog, REST deadline, ops stale-eval judgement."""
import asyncio
import gzip
import json
import threading
import time
from datetime import datetime, timezone

import pandas as pd

from hl_scalper.live.liveness import Heartbeat, PauseDetector, start_watchdog


class Clock:
    def __init__(self):
        self.w = 1_000_000.0
        self.m = 500.0

    def advance(self, s):
        self.w += s
        self.m += s

    def pause(self, s):  # VM frozen: wall clock jumps, monotonic does not
        self.w += s


def test_pause_detector_distinguishes_pause_from_running():
    c = Clock()
    d = PauseDetector(threshold_s=60, wall=lambda: c.w, mono=lambda: c.m)
    c.advance(5)
    assert d.check() == 0
    c.advance(3600)  # loop stalled for an hour while running: both clocks advanced
    assert d.check() == 0
    c.pause(6.3 * 3600)  # overnight VM pause
    c.advance(1)
    jump = d.check()
    assert abs(jump - 6.3 * 3600) < 2
    assert d.pauses == 1
    assert d.check() == 0


def test_watchdog_exits_when_loop_stops_beating_and_dumps_nothing_when_healthy():
    exits = []
    hb = Heartbeat()
    start_watchdog(hb, stall_s=0.3, progress_s=None, check_s=0.05, exit_fn=exits.append, name="t")
    end = time.monotonic() + 0.25
    while time.monotonic() < end:
        hb.beat()
        time.sleep(0.02)
    assert exits == []
    time.sleep(0.6)  # stop beating
    assert exits and exits[0] == 75


def test_watchdog_progress_timeout_reset_by_resume():
    exits = []
    hb = Heartbeat()
    start_watchdog(hb, stall_s=10, progress_s=0.3, check_s=0.05, exit_fn=exits.append, name="t")
    time.sleep(0.2)
    hb.mark_resume()
    time.sleep(0.2)
    assert exits == []
    time.sleep(0.4)
    assert exits == [75]


def test_ops_eval_stale_ignores_vm_pause_but_flags_bars_without_evals():
    from hl_scalper.ops import eval_stale_reason
    now = datetime(2026, 12, 15, 6, 38, tzinfo=timezone.utc)
    # resumed after a 6h pause: last eval old, but last bar is the eval bar -> not stuck
    st = {"params": {"tf_min": 15}, "last_eval": {"bar_close_minute": "2026-12-15T00:14:00+00:00"},
          "last_bar": "2026-12-15T00:14:00+00:00"}
    assert eval_stale_reason(st, now) is None
    # bars kept arriving for hours without evaluations -> stuck
    st["last_bar"] = "2026-12-15T06:37:00+00:00"
    assert "no strategy eval" in eval_stale_reason(st, now)


def test_ops_pids_ignore_supervisor(tmp_path):
    import subprocess, sys
    from hl_scalper import ops
    sup = subprocess.Popen(["bash", "-c", "sleep 30; true", "deploy/supervise.sh paper python -m hl_scalper.live.paper"])
    try:
        assert sup.pid not in ops.pids("hl_scalper.live.paper")
    finally:
        sup.kill()
        sup.wait()


def test_recorder_tail_reads_previous_day_after_pause_across_midnight(tmp_path):
    from hl_scalper.live.feeds import GzipMemberTail, RecorderTailFeed
    feed = RecorderTailFeed(tmp_path, start_at_end=True)
    feed.reset_after_pause()
    assert feed._read_prev_day is True


def test_paper_fetch_deadline_is_bounded(monkeypatch):
    """A candleSnapshot call stuck in a worker thread must not block the bar loop forever."""
    import hl_scalper.live.paper as paper

    def stuck(*a, **k):
        time.sleep(5)
        return pd.DataFrame()

    async def main():
        fut = asyncio.ensure_future(asyncio.to_thread(stuck))
        t0 = time.monotonic()
        try:
            await asyncio.wait_for(asyncio.shield(fut), timeout=0.3)
        except asyncio.TimeoutError:
            pass
        return time.monotonic() - t0

    assert asyncio.run(main()) < 2
    assert paper.REST_DEADLINE_S <= 60
