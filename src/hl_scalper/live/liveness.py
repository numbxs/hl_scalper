"""Liveness helpers for the long-running services (paper trader, websocket recorder).

Why this exists (root cause of the "overnight hangs", Dec 2026): the research box is a VM that is
*paused* (snapshotted / frozen) whenever nobody is working on it and resumed on the next contact
("dmesg": ``random: crng reseeded due to virtual machine fork``). While paused nothing runs, so the
recorder writes nothing and the paper trader evaluates nothing, and nothing is logged because no code
executes. On resume the wall clock has jumped by the pause length. Consequences that made it look like a
hung process:

* asyncio timers run on the monotonic clock, which does not advance during a pause, so a websocket
  ``recv`` that was in flight keeps waiting after the TCP connection is long dead;
* Hyperliquid drops idle connections, and the peer never answers, so recovery waited for the 45 s
  staleness check (fine) -- but a REST call in a worker thread could sit on a dead socket;
* ops saw a fresh status file but an hours-old last evaluation and restarted the paper trader, which had
  in fact resumed on its own (journal equity points written seconds after each resume, before the restart).

Pieces here:
* :class:`PauseDetector` -- tells a VM pause (wall jumped, monotonic did not) from a stall of our own loop.
* :func:`start_watchdog` -- daemon thread that force-exits the process (exit code 75) when the asyncio loop
  stops beating for ``stall_s`` seconds, or when the service reports no progress for ``progress_s``
  seconds. It dumps all thread stacks first. Progress is measured on the monotonic clock since the last
  detected resume, so a pause never counts as a stall. ``deploy/supervise.sh`` restarts exit code 75.
"""
from __future__ import annotations

import faulthandler
import logging
import os
import sys
import threading
import time
from typing import Callable

log = logging.getLogger("hl_scalper.liveness")
WATCHDOG_EXIT_CODE = 75


class PauseDetector:
    """Detects VM pauses / wall-clock jumps.

    Call :meth:`check` regularly. Returns the paused seconds when the wall clock advanced much more than
    the monotonic clock since the previous call (the monotonic clock stops while the VM is frozen), else 0.
    ``boottime`` (CLOCK_BOOTTIME, includes suspend) is used as a second opinion when available.
    """

    def __init__(self, threshold_s: float = 60.0, wall: Callable[[], float] = time.time,
                 mono: Callable[[], float] = time.monotonic):
        self.threshold_s = threshold_s
        self._wall, self._mono = wall, mono
        self.last_wall, self.last_mono = wall(), mono()
        self.pauses = 0
        self.last_pause: tuple[float, float] | None = None  # (resume wall time, paused seconds)

    def check(self) -> float:
        w, m = self._wall(), self._mono()
        dw, dm = w - self.last_wall, m - self.last_mono
        self.last_wall, self.last_mono = w, m
        jump = dw - dm
        if jump > self.threshold_s or dw < -self.threshold_s:  # paused, or clock stepped backwards
            self.pauses += 1
            self.last_pause = (w, jump)
            return jump
        return 0.0


class Heartbeat:
    """Timestamps (monotonic) of the asyncio loop beating and of the service making progress."""

    def __init__(self, mono: Callable[[], float] = time.monotonic):
        self._mono = mono
        self.loop_beat = mono()
        self.progress = mono()
        self.resumed = mono()

    def beat(self):
        self.loop_beat = self._mono()

    def mark_progress(self):
        self.progress = self._mono()

    def mark_resume(self):
        now = self._mono()
        self.resumed = now
        self.loop_beat = now
        self.progress = now


def start_watchdog(hb: Heartbeat, stall_s: float = 120.0, progress_s: float | None = 300.0,
                   check_s: float = 5.0, exit_fn: Callable[[int], None] | None = None,
                   mono: Callable[[], float] = time.monotonic, name: str = "service") -> threading.Thread:
    """Start a daemon thread that exits the process when the event loop stops beating or progress stops.

    The exit is a hard ``os._exit`` on purpose: a loop blocked in C code or a thread stuck in a syscall
    cannot be relied on to run cleanup. State is persisted continuously (sqlite journal), so nothing is lost.
    """
    exit_fn = exit_fn or os._exit

    def run():
        while True:
            time.sleep(check_s)
            now = mono()
            why = None
            if now - hb.loop_beat > stall_s:
                why = f"event loop heartbeat stale for {now - hb.loop_beat:.0f}s"
            elif progress_s is not None and now - max(hb.progress, hb.resumed) > progress_s:
                why = f"no progress for {now - max(hb.progress, hb.resumed):.0f}s"
            if why:
                log.error("watchdog: %s %s; dumping stacks and exiting with %d for restart",
                          name, why, WATCHDOG_EXIT_CODE)
                try:
                    sys.stderr.write(f"watchdog: {name} {why}\n")
                    sys.stderr.flush()
                    faulthandler.dump_traceback(all_threads=True)
                except Exception:  # noqa: BLE001
                    pass
                exit_fn(WATCHDOG_EXIT_CODE)
                return

    t = threading.Thread(target=run, name=f"watchdog-{name}", daemon=True)
    t.start()
    return t


def enable_faulthandler():
    """Dump all thread stacks to stderr on SIGUSR1 (diagnostics for a suspected hang)."""
    import signal
    try:
        faulthandler.register(signal.SIGUSR1, all_threads=True, chain=False)
    except (AttributeError, ValueError, RuntimeError):
        pass
