from hl_scalper.journal import Journal
from hl_scalper.live.ws_recorder import next_backoff
from hl_scalper.ops import paper_stats


def test_backoff_fast_after_stall_exponential_on_failures():
    assert next_backoff(300, True) == 3.0            # data then stall -> reconnect quickly
    b = 0.0
    seq = []
    for _ in range(8):
        b = next_backoff(b, False, 120)
        seq.append(b)
    assert seq[:4] == [5, 10, 20, 40] and seq[-1] == 120


def test_paper_stats_line(tmp_path):
    j = Journal(tmp_path / "journal_paper.sqlite")
    eq = 100.0
    for r in (-1.3, 2.7, -1.3):
        tid = j.open_trade(mode="paper", system="t", setup="pullback", side=1, signal_time=None, entry_time="x",
                           entry=1, sl_px=0.99, tp_px=1.03, size=1, notional=1, risk_usd=0.5)
        eq += r * 0.5
        j.close_trade(tid, exit_time="y", exit=1, reason="sl", pnl=r * 0.5, fee=0.1, r=r, equity_after=eq)
    line = paper_stats(tmp_path, {"risk": {"equity": eq, "day_r": 0.1}})
    assert "trades=3" in line and "netR=0.10" in line and "win=33%" in line and "maxDD=-0.7%" in line


def test_kill_escalates_to_sigkill_when_term_ignored():
    import subprocess, sys
    from hl_scalper import ops
    pr = subprocess.Popen([sys.executable, "-c",
                           "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); print('r', flush=True); time.sleep(60)"],
                          stdout=subprocess.PIPE)
    pr.stdout.readline()
    left = ops._kill([pr.pid], grace=1.0, poll=0.1)
    pr.wait(timeout=5)
    assert left == [] and pr.returncode == -9


def test_eval_stale_reason():
    from datetime import datetime, timezone
    from hl_scalper.ops import eval_stale_reason
    st = {"params": {"tf_min": 15}, "last_eval": {"bar_close_minute": "2026-12-09T19:59:00+00:00"}}
    assert eval_stale_reason(st, datetime(2026, 12, 9, 20, 30, tzinfo=timezone.utc)) is None
    assert "no strategy eval" in eval_stale_reason(st, datetime(2026, 12, 10, 6, 40, tzinfo=timezone.utc))
    assert eval_stale_reason({}) is None
