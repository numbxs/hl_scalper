"""Daily/adhoc operations check: recorder, paper trader, dashboard + paper statistics.

    python -m hl_scalper.ops [--no-restart] [--data-dir data]
    scripts/ops_check.sh                       # same, from cron/automation

Restart policy (conservative, because the shared box IP allows ~15 Hyperliquid websockets):
- recorder: restart if the process is gone, or its status file is not updated for > 3 min (hung), or
  it has had no market data for > 30 min (stuck); a short data stall is left to its own reconnect logic.
- paper trader: restart if gone or its status file is older than 3 min.
- dashboard: restart if gone or HTTP check fails.
Exit code 0 = healthy (possibly after restarts), 1 = something still unhealthy.
"""
from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TEHRAN = timezone(timedelta(hours=3, minutes=30))


def pids(pattern: str) -> list[int]:
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    out = []
    for x in r.stdout.split():
        pid = int(x)
        if pid == os.getpid():
            continue
        try:  # deploy/supervise.sh <name> python -m <module> also matches the pattern; keep python processes only
            if "python" not in os.path.realpath(f"/proc/{pid}/exe"):
                continue
        except OSError:
            pass
        out.append(pid)
    return out


def age(path: Path) -> float | None:
    return time.time() - path.stat().st_mtime if path.exists() else None


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    try:  # a zombie is not alive
        return Path(f"/proc/{pid}/stat").read_text().split(") ")[-1][:1] != "Z"
    except OSError:
        return True


def _kill(ps: list[int], grace: float = 10.0, poll: float = 0.5) -> list[int]:
    """SIGTERM, wait up to grace seconds, then SIGKILL whatever is still alive (a hung asyncio loop can ignore
    SIGTERM, which made the old 3 s TERM-only kill + 'already running' restart a no-op). Returns pids that survived."""
    for p in ps:
        try:
            os.kill(p, 15)
        except ProcessLookupError:
            pass
    end = time.time() + grace
    while time.time() < end and any(_alive(p) for p in ps):
        time.sleep(poll)
    left = [p for p in ps if _alive(p)]
    for p in left:
        try:
            os.kill(p, 9)
        except ProcessLookupError:
            pass
    if left:
        time.sleep(1)
    return [p for p in ps if _alive(p)]


def _run(script: str, *args) -> str:
    r = subprocess.run([str(ROOT / "deploy" / script), *args], capture_output=True, text=True, cwd=ROOT)
    return (r.stdout + r.stderr).strip().replace("\n", "; ")


def check_recorder(data: Path, restart: bool) -> tuple[bool, str]:
    ps = pids("hl_scalper.live.ws_recorder")
    st_path = data / "hl_ws" / "status.json"
    st = json.loads(st_path.read_text()) if st_path.exists() else {}
    sage = age(st_path)
    last = min(st.get("last_msg_age_s", {}).values(), default=None)
    data_age = None if last is None else last + (sage or 0)
    why = None
    if not ps:
        why = "not running"
    elif sage is None or sage > 180:
        why = f"status stale ({sage and round(sage)}s)"
    elif data_age is not None and data_age > 1800:
        why = f"no market data for {data_age / 60:.0f} min"
    act = ""
    if why and restart:
        _kill(ps)
        act = " -> restarted: " + _run("run_recorder.sh")
    ok = why is None or (restart and bool(pids("hl_scalper.live.ws_recorder")))
    da = "n/a" if data_age is None else f"{data_age:.0f}s"
    return ok, (f"recorder  {'OK ' if not why else 'BAD'} pid={ps or '-'} state={st.get('state')} "
                                                       f"data_age={da} connects={st.get('connects')}" + (f" [{why}]" if why else "") + act)


def eval_stale_reason(st: dict, now: datetime | None = None, max_bars: float = 3.0) -> str | None:
    """The status file can stay fresh while the strategy loop is stuck (seen 2026-12-10: bars kept arriving,
    no eval for ~11 h). Flag when the last signal evaluation is older than max_bars signal bars."""
    ev = (st.get("last_eval") or {}).get("bar_close_minute")
    tf = (st.get("params") or {}).get("tf_min")
    if not ev or not tf:
        return None
    now = now or datetime.now(timezone.utc)
    lag = (now - datetime.fromisoformat(ev)).total_seconds() / 60
    if lag <= max_bars * tf + 2:
        return None
    # The research box VM is paused while idle; after a pause of hours the last eval is old although the
    # trader resumed on its own and is only waiting for the next 15m boundary (the REST re-sync moves
    # last_bar to the present). The trader records detected pauses in status["liveness"]; if it resumed
    # recently, judge the eval lag from the resume instead of from the last eval. If pauses cannot be
    # detected (clocks jump together), allow max_bars signal bars since the process started.
    lv = st.get("liveness") or {}
    resumed = lv.get("last_resume_wall")
    if resumed and (now.timestamp() - float(resumed)) / 60 <= max_bars * tf + 2:
        return None
    up = st.get("uptime_s")
    if up is not None and up / 60 <= max_bars * tf + 2:
        return None
    lb = st.get("last_bar")
    if lb:
        behind = (datetime.fromisoformat(lb) - datetime.fromisoformat(ev)).total_seconds() / 60
        if behind <= max_bars * tf + 2:
            return None
    return f"no strategy eval for {lag:.0f} min" + (f" (process up {up / 60:.0f} min)" if up is not None else "")


def check_paper(data: Path, restart: bool) -> tuple[bool, str, dict]:
    ps = pids("hl_scalper.live.paper")
    sp = data / "paper_status.json"
    sage = age(sp)
    st = {}
    if sp.exists():
        try:
            st = json.loads(sp.read_text())
        except ValueError:
            pass
    why = "not running" if not ps else (f"status stale ({sage and round(sage)}s)" if sage is None or sage > 180 else None)
    if why is None and st.get("pid") in ps:  # ignore a status left behind by a previous instance
        why = eval_stale_reason(st)
    act = ""
    if why and restart:
        _kill(ps)
        act = " -> restarted: " + _run("run_paper.sh", "recorder")
    line = (f"paper     {'OK ' if not why else 'BAD'} pid={ps or '-'} last_bar={str(st.get('last_bar'))[11:16]}Z "
            f"src={st.get('bar_source', '?')[:28]} tick_age={st.get('tick_age_s')}s" + (f" [{why}]" if why else "") + act)
    return why is None or bool(act), line, st


def check_h9(data: Path, restart: bool) -> tuple[bool, str]:
    """H9 forward paper trader (separate instance, data/h9_status.json). Same policy as the paper trader:
    restart if gone or its status file is older than 3 min; a stale strategy loop is judged on the 1h signal
    bars (3 bars), with the same VM-pause allowance (ops.eval_stale_reason)."""
    ps = pids("hl_scalper.live.h9_paper")
    sp = data / "h9_status.json"
    sage = age(sp)
    st = {}
    if sp.exists():
        try:
            st = json.loads(sp.read_text())
        except ValueError:
            pass
    why = "not running" if not ps else (f"status stale ({sage and round(sage)}s)" if sage is None or sage > 180 else None)
    if why is None and st.get("pid") in ps:
        why = eval_stale_reason(st)
    act = ""
    if why and restart:
        if pids_supervisor("deploy/supervise.sh h9_paper"):
            _kill(ps)  # the supervisor restarts the child
            act = " -> killed for supervisor restart"
        else:
            _kill(ps)
            act = " -> restarted: " + _run("run_h9_paper.sh")
    line = (f"h9 paper  {'OK ' if not why else 'BAD'} pid={ps or '-'} last_bar={str(st.get('last_bar'))[11:16]}Z "
            f"maker={(st.get('maker') or {}).get('state', '?')}" + (f" [{why}]" if why else "") + act)
    return why is None or bool(act), line


def pids_supervisor(pattern: str) -> list[int]:
    r = subprocess.run(["pgrep", "-f", pattern], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split() if int(x) != os.getpid()]


def check_dashboard(port: int, restart: bool) -> tuple[bool, str]:
    ok = False
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/status", timeout=10) as r:
            ok = r.status == 200
    except Exception:  # noqa: BLE001
        ok = False
    act = ""
    if not ok and restart:
        _kill(pids("hl_scalper.dashboard"))
        act = " -> restarted: " + _run("run_paper.sh", "recorder")
    return ok or bool(act), f"dashboard {'OK ' if ok else 'BAD'} http://127.0.0.1:{port} pid={pids('hl_scalper.dashboard') or '-'}" + act


def paper_stats(data: Path, st: dict) -> str:
    from .journal import r_stats
    db = data / "journal_paper.sqlite"
    if not db.exists():
        return "stats     no paper journal yet"
    con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    rows = con.execute("SELECT r, pnl, fee, equity_after FROM trades WHERE status='closed' ORDER BY id").fetchall()
    n_open = con.execute("SELECT count(*) FROM trades WHERE status='open'").fetchone()[0]
    skipped = con.execute("SELECT count(*) FROM events WHERE kind='signal_skipped'").fetchone()[0]
    rej = con.execute("SELECT count(*) FROM events WHERE kind='risk_reject'").fetchone()[0]
    con.close()
    s = r_stats([r[0] for r in rows])
    eqs = [100.0] + [r[3] for r in rows]
    peak, dd = eqs[0], 0.0
    for e in eqs:
        peak = max(peak, e); dd = min(dd, e / peak - 1)
    risk = st.get("risk", {}) or {}
    halts = [k for k in ("day_stopped", "week_stopped", "halted") if risk.get(k)]
    f = lambda x, n=2: "–" if x is None or x != x else f"{x:.{n}f}"  # noqa: E731
    return (f"stats     trades={s['n']} open={n_open} win={f(s['win_rate'] and s['win_rate'] * 100, 0)}% netR={f(s['total_r'])} "
            f"exp={f(s['expectancy_r'])}R sqn={f(s['sqn'])} equity=${f(risk.get('equity', eqs[-1]))} maxDD={dd * 100:.1f}% "
            f"dayR={f(risk.get('day_r'))} fees=${sum(r[2] or 0 for r in rows):.2f} skipped={skipped} rejected={rej} "
            f"halts={','.join(halts) or 'none'}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=os.environ.get("HL_SCALPER_DATA_DIR", str(ROOT / "data")))
    ap.add_argument("--port", type=int, default=int(os.environ.get("DASHBOARD_PORT", 8050)))
    ap.add_argument("--no-restart", action="store_true")
    a = ap.parse_args(argv)
    data, restart = Path(a.data_dir), not a.no_restart
    print(f"hl_scalper ops check {datetime.now(TEHRAN):%Y-%m-%d %H:%M} Asia/Tehran")
    ok1, l1 = check_recorder(data, restart)
    ok2, l2, st = check_paper(data, restart)
    ok3, l3 = check_dashboard(a.port, restart)
    ok4, l4 = check_h9(data, restart) if (data / "h9_status.json").exists() else (True, "h9 paper  not configured")
    for line in (l1, l2, l3, l4, paper_stats(data, st)):
        print(line)
    ok = ok1 and ok2 and ok3 and ok4
    print("overall   " + ("OK" if ok else "ATTENTION"))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
