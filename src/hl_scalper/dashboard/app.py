"""Monitoring dashboard for the paper/live trader.

Shows equity curve, PnL, open position, trade history, R-multiple distribution, expectancy, SQN
(all trades and last 30), results in blocks of 20 trades (judge by samples, not single trades),
daily risk usage, halts, last strategy evaluation, feed health and recent events.

Reads only: ``<data>/journal_<mode>.sqlite`` and ``<data>/paper_status.json``. Binds 127.0.0.1 by
default; set ``DASHBOARD_TOKEN`` to require ``?token=...`` when exposing it (e.g. on a VPS behind TLS).
"""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse

from ..journal import r_stats

DATA = Path(os.environ.get("HL_SCALPER_DATA_DIR", Path(__file__).resolve().parents[3] / "data"))
MODE = os.environ.get("DASHBOARD_MODE", "paper")
app = FastAPI(title="hl_scalper dashboard")


def _auth(req: Request):
    tok = os.environ.get("DASHBOARD_TOKEN")
    if tok and req.query_params.get("token") != tok and req.headers.get("x-token") != tok:
        raise HTTPException(401, "token required")


def _db():
    p = DATA / f"journal_{MODE}.sqlite"
    if not p.exists():
        return None
    con = sqlite3.connect(f"file:{p}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def load() -> dict:
    status = {}
    sp = DATA / "paper_status.json"
    if sp.exists():
        try:
            status = json.loads(sp.read_text())
        except ValueError:
            status = {}
    con = _db()
    trades, events, eq = [], [], []
    if con:
        trades = [dict(r) for r in con.execute("SELECT * FROM trades ORDER BY id")]
        events = [dict(r) for r in con.execute("SELECT * FROM events WHERE kind!='eval' ORDER BY id DESC LIMIT 40")]
        eq = [dict(r) for r in con.execute("SELECT * FROM equity ORDER BY ts")]
        con.close()
    closed = [t for t in trades if t["status"] == "closed"]
    rs = [t["r"] for t in closed]
    blocks = []
    for i in range(0, len(rs), 20):
        b = r_stats(rs[i:i + 20]); blocks.append({"trades": f"{i + 1}-{i + len(rs[i:i + 20])}", **b})
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    return {"status": status, "trades": trades, "closed": closed, "events": events, "equity": eq,
            "stats_all": r_stats(rs), "stats_30": r_stats(rs[-30:]), "blocks": blocks,
            "pnl_total": sum(t["pnl"] for t in closed), "fees_total": sum(t["fee"] or 0 for t in closed),
            "pnl_today": sum(t["pnl"] for t in closed if (t["exit_time"] or "").startswith(today))}


@app.get("/api/status")
def api_status(request: Request):
    _auth(request)
    d = load()
    d.pop("trades"); d["recent_trades"] = d.pop("closed")[-50:]
    return JSONResponse(json.loads(json.dumps(d, default=str)))


# ------------------------------------------------------------------ rendering helpers
def svg_line(points: list[tuple[float, float]], w=720, h=220, color="#2b8a3e") -> str:
    if len(points) < 2:
        return f'<svg width="{w}" height="{h}"><text x="10" y="20" fill="#888">not enough data yet</text></svg>'
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    if y1 - y0 < 1e-9:
        y0, y1 = y0 - 1, y1 + 1
    sx = lambda x: 40 + (x - x0) / (x1 - x0 or 1) * (w - 50)  # noqa: E731
    sy = lambda y: 10 + (y1 - y) / (y1 - y0) * (h - 30)  # noqa: E731
    path = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in points)
    return (f'<svg width="{w}" height="{h}" style="background:#fafafa">'
            f'<text x="2" y="14" font-size="11">{y1:.2f}</text><text x="2" y="{h - 18}" font-size="11">{y0:.2f}</text>'
            f'<polyline fill="none" stroke="{color}" stroke-width="2" points="{path}"/></svg>')


def svg_hist(rs: list[float], w=720, h=200) -> str:
    if not rs:
        return f'<svg width="{w}" height="{h}"><text x="10" y="20" fill="#888">no closed trades yet</text></svg>'
    edges = [-2.0 + 0.5 * k for k in range(13)]  # -2R .. +4R
    counts = [0] * (len(edges) + 1)
    for r in rs:
        k = sum(1 for e in edges if r >= e)
        counts[k] += 1
    labels = ["<-2"] + [f"{e:+.1f}" for e in edges]
    mx = max(counts) or 1
    bw = (w - 20) / len(counts)
    bars = []
    for i, c in enumerate(counts):
        bh = c / mx * (h - 40)
        x = 10 + i * bw
        col = "#c92a2a" if i <= 4 else "#2b8a3e"
        bars.append(f'<rect x="{x:.1f}" y="{h - 25 - bh:.1f}" width="{bw - 3:.1f}" height="{bh:.1f}" fill="{col}"/>'
                    f'<text x="{x:.1f}" y="{h - 10}" font-size="9">{labels[i]}</text>'
                    f'<text x="{x + 2:.1f}" y="{h - 28 - bh:.1f}" font-size="10">{c or ""}</text>')
    return f'<svg width="{w}" height="{h}" style="background:#fafafa">{"".join(bars)}</svg>'


def fmt(x, nd=3):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "–"
    return f"{x:.{nd}f}" if isinstance(x, float) else html.escape(str(x))


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    _auth(request)
    d = load()
    st, risk = d["status"], d["status"].get("risk", {}) or {}
    eq0 = 100.0
    eq_pts = [(0, eq0)] + [(i + 1, t["equity_after"]) for i, t in enumerate(d["closed"])]
    pos = st.get("position")
    sa, s30 = d["stats_all"], d["stats_30"]
    halts = [k for k in ("day_stopped", "week_stopped", "halted") if risk.get(k)]
    if risk.get("paused_until_min"):
        halts.append("paused")
    used = risk.get("day_risk_used_pct", 0) or 0
    rows = "".join(
        f"<tr><td>{t['id']}</td><td>{fmt(t['entry_time'])[:19]}</td><td>{t['setup']}</td><td>{'LONG' if t['side'] == 1 else 'SHORT'}</td>"
        f"<td>{t['entry']:.1f}</td><td>{t['sl_px']:.1f}</td><td>{t['tp_px']:.1f}</td><td>{t['size']:.5f}</td>"
        f"<td>{fmt(t['exit'], 1)}</td><td>{fmt(t['reason'])}</td><td>{fmt(t['pnl'], 3)}</td><td><b>{fmt(t['r'], 2)}</b></td>"
        f"<td>{fmt(t['exit_time'])[:19] if t['exit_time'] else 'open'}</td></tr>" for t in reversed(d["trades"][-50:]))
    blocks = "".join(f"<tr><td>{b['trades']}</td><td>{b['n']}</td><td>{fmt(b['expectancy_r'], 2)}</td><td>{fmt(b['win_rate'], 2)}</td>"
                     f"<td>{fmt(b['total_r'], 1)}</td><td>{fmt(b['sqn'], 2)}</td></tr>" for b in d["blocks"])
    events = "".join(f"<tr><td>{e['ts'][:19]}</td><td>{html.escape(e['kind'])}</td><td><small>{html.escape((e['detail'] or '')[:180])}</small></td></tr>"
                     for e in d["events"][:25])
    ev = st.get("last_eval") or {}
    pos_html = ("<i>flat</i>" if not pos else
                f"<b>{'LONG' if pos['side'] == 1 else 'SHORT'}</b> {pos['size']:.5f} BTC @ {pos['entry']:.1f} &nbsp; "
                f"SL {pos['sl_px']:.1f} / TP {pos['tp_px']:.1f} &nbsp; setup {pos['setup']} &nbsp; 1R = ${pos['risk_usd']:.2f} &nbsp; "
                f"uPnL ${st.get('unrealized_pnl', 0):.3f} &nbsp; since {pos['entry_time'][:19]}")
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="15">
<title>hl_scalper · {html.escape(st.get('mode', MODE))}</title>
<style>body{{font-family:system-ui,sans-serif;margin:18px;color:#222}} .grid{{display:flex;flex-wrap:wrap;gap:12px}}
.card{{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:150px}} .k{{color:#666;font-size:12px}} .v{{font-size:20px;font-weight:600}}
table{{border-collapse:collapse;font-size:12px}} td,th{{border-bottom:1px solid #eee;padding:3px 6px;text-align:right}}
.bar{{background:#eee;width:220px;height:12px;border-radius:6px}} .fill{{height:12px;border-radius:6px;background:{'#c92a2a' if used >= 75 else '#e67700' if used >= 40 else '#2b8a3e'}}}
.halt{{color:#c92a2a;font-weight:700}}</style></head><body>
<p><a href="/h9">H9 forward paper test (1h/4h weekdays, HL fees) →</a></p>
<h2>BTC book system — {html.escape(st.get('mode', MODE)).upper()} ({html.escape(st.get('executor', '?'))}) <small style="color:#888">updated {st.get('updated', '–')[:19]}Z</small></h2>
<div class="grid">
<div class="card"><div class="k">Equity</div><div class="v">${risk.get('equity', eq0):.2f}</div><div class="k">DD {fmt(risk.get('drawdown_pct'), 1)}%</div></div>
<div class="card"><div class="k">PnL total / today</div><div class="v">${d['pnl_total']:.2f}</div><div class="k">today ${d['pnl_today']:.2f} · fees ${d['fees_total']:.2f}</div></div>
<div class="card"><div class="k">Trades (closed)</div><div class="v">{sa['n']}</div><div class="k">win {fmt(sa['win_rate'], 2)}</div></div>
<div class="card"><div class="k">Expectancy (R) all / last 30</div><div class="v">{fmt(sa['expectancy_r'], 2)} / {fmt(s30['expectancy_r'], 2)}</div><div class="k">total {fmt(sa['total_r'], 1)}R</div></div>
<div class="card"><div class="k">SQN all / last 30</div><div class="v">{fmt(sa['sqn'], 2)} / {fmt(s30['sqn'], 2)}</div><div class="k">judge after ≥ 20–30 trades</div></div>
<div class="card"><div class="k">Daily risk used ({fmt(risk.get('day_r'), 2)}R of {risk.get('daily_stop_r', -8)}R)</div>
<div class="bar"><div class="fill" style="width:{used:.0f}%"></div></div><div class="k">consec losses {risk.get('consec_losses', 0)} · week {fmt(risk.get('week_ret_pct'), 1)}%</div></div>
<div class="card"><div class="k">Halts</div><div class="v {'halt' if halts else ''}">{', '.join(halts) or 'none'}</div><div class="k">{html.escape(risk.get('halt_reason', '') or '')}</div></div>
<div class="card"><div class="k">Market / feed</div><div class="v">{fmt(st.get('last_px'), 1)}</div><div class="k">last bar {str(st.get('last_bar', '–'))[11:16]}Z · ticks {fmt(st.get('tick_age_s'), 0)}s ago<br>{html.escape(st.get('bar_source', ''))}</div></div>
</div>
<h3>Open position</h3><p>{pos_html}</p>
<h3>Last evaluation (every closed 15m bar)</h3><p><small>{html.escape(json.dumps({k: ev.get(k) for k in ('bar_close_minute', 'trend', 'signal', 'setup', 'sl_pct', 'close', 'ema', 'rsi', 'data_ok', 'data_note')}, default=str))}</small></p>
<div class="grid"><div><h3>Equity curve (per closed trade)</h3>{svg_line(eq_pts)}</div><div><h3>R-multiple distribution</h3>{svg_hist([t['r'] for t in d['closed']])}</div></div>
<h3>Results by blocks of 20 trades</h3><table><tr><th>trades</th><th>n</th><th>exp R</th><th>win</th><th>total R</th><th>SQN</th></tr>{blocks or '<tr><td colspan=6>none yet</td></tr>'}</table>
<h3>Trade history (last 50)</h3><table><tr><th>#</th><th>entry (UTC)</th><th>setup</th><th>side</th><th>entry</th><th>SL</th><th>TP</th><th>size</th><th>exit</th><th>reason</th><th>PnL $</th><th>R</th><th>exit (UTC)</th></tr>{rows or '<tr><td colspan=13>no trades yet</td></tr>'}</table>
<h3>Risk rejections</h3><p><small>{html.escape(json.dumps(st.get('rejections', {})))}</small></p>
<h3>Recent events</h3><table>{events}</table>
<p style="color:#888;font-size:11px">Rules: 0.5% risk/trade · TP 3R / SL 1R on every position · 20x isolated, notional ≤ 5× equity · SL 0.25–1% · liq ≥ 3× SL · one position · daily stop −8R · weekly −10% · DD halt −20%. No manual overrides.</p>
</body></html>"""
    return HTMLResponse(page)


# ------------------------------------------------------------------ H9 forward paper test (separate instance)
def _ro(path: Path):
    if not path.exists():
        return None
    con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def load_h9() -> dict:
    st = {}
    sp = DATA / "h9_status.json"
    if sp.exists():
        try:
            st = json.loads(sp.read_text())
        except ValueError:
            st = {}
    out = {"status": st}
    for key, name in (("maker", "journal_h9.sqlite"), ("taker", "journal_h9_taker_shadow.sqlite")):
        con = _ro(DATA / name)
        trades, events, pauses = [], [], []
        n_eval = n_late = 0
        if con:
            trades = [dict(r) for r in con.execute("SELECT * FROM trades ORDER BY id")]
            events = [dict(r) for r in con.execute("SELECT * FROM events WHERE kind != 'eval' ORDER BY id DESC LIMIT 30")]
            pauses = [dict(r) for r in con.execute("SELECT ts, detail FROM events WHERE kind='vm_pause' ORDER BY id")]
            n_eval = con.execute("SELECT count(*) FROM events WHERE kind='eval'").fetchone()[0]
            n_late = con.execute("SELECT count(*) FROM events WHERE kind='eval' AND detail LIKE '%\"late\": true%'").fetchone()[0]
            con.close()
        closed = [t for t in trades if t["status"] == "closed"]
        out[key] = {"trades": trades, "closed": closed, "events": events, "stats": r_stats([t["r"] for t in closed])}
        if key == "maker":
            out["pauses"], out["n_eval"], out["n_late"] = pauses, n_eval, n_late
    return out


def _h9_pause_seconds(pauses: list[dict]) -> float:
    tot = 0.0
    for p in pauses:
        try:
            tot += float(json.loads(p["detail"]).get("paused_s", 0))
        except (ValueError, TypeError, AttributeError):
            pass
    return tot


@app.get("/api/h9")
def api_h9(request: Request):
    _auth(request)
    return JSONResponse(json.loads(json.dumps(load_h9(), default=str)))


@app.get("/h9", response_class=HTMLResponse)
def h9_page(request: Request):
    _auth(request)
    d = load_h9()
    st = d["status"]
    cov = st.get("coverage") or {}
    pre = st.get("prereg") or {}
    crit = pre.get("criteria") or {}

    def block(key, title):
        b = d[key]
        s = b["stats"]
        rows = "".join(
            f"<tr><td>{t['id']}</td><td>{fmt(t['signal_time'])[:16]}</td><td>{fmt(t['entry_time'])[:16]}</td>"
            f"<td>{'LONG' if t['side'] == 1 else 'SHORT'}</td><td>{t['entry']:.1f}</td><td>{t['sl_px']:.1f}</td>"
            f"<td>{t['tp_px']:.1f}</td><td>{fmt(t['exit'], 1)}</td><td>{fmt(t['reason'])}</td><td>{fmt(t['fee'], 3)}</td>"
            f"<td><b>{fmt(t['r'], 2)}</b></td><td>{fmt(t['exit_time'])[:16] if t['exit_time'] else 'open'}</td></tr>"
            for t in reversed(b["trades"][-50:]))
        sim = st.get(key) or {}
        state = sim.get("state", "?")
        pos = sim.get("position") or sim.get("order")
        pos_s = html.escape(json.dumps({k: pos.get(k) for k in ("side", "entry", "limit", "sl_px", "tp_px", "sl_pct", "size")},
                                       default=str)) if pos else "–"
        eq_pts = [(0, 100.0)] + [(i + 1, t["equity_after"]) for i, t in enumerate(b["closed"])]
        eq_s = sim.get('equity') or 100.0
        return f"""<h3>{title}</h3>
<div class="grid">
<div class="card"><div class="k">Closed trades</div><div class="v">{s['n']}</div><div class="k">win {fmt(s['win_rate'], 2)}</div></div>
<div class="card"><div class="k">Expectancy (R)</div><div class="v">{fmt(s['expectancy_r'], 2)}</div><div class="k">total {fmt(s['total_r'], 1)}R · SQN {fmt(s['sqn'], 2)}</div></div>
<div class="card"><div class="k">Equity</div><div class="v">${eq_s:.2f}</div><div class="k">missed maker fills {sim.get('missed_fills', 0)}</div></div>
<div class="card"><div class="k">State</div><div class="v">{html.escape(str(state))}</div><div class="k">{pos_s}</div></div>
</div>
{svg_line(eq_pts, color='#1c64b4' if key == 'maker' else '#888')}
<table><tr><th>#</th><th>signal (UTC)</th><th>entry (UTC)</th><th>side</th><th>entry</th><th>SL</th><th>TP</th><th>exit</th><th>reason</th><th>fee $</th><th>R</th><th>exit (UTC)</th></tr>{rows or '<tr><td colspan=12>no trades yet</td></tr>'}</table>"""

    paused_h = _h9_pause_seconds(d.get("pauses", [])) / 3600
    events = "".join(f"<tr><td>{e['ts'][:19]}</td><td>{html.escape(e['kind'])}</td><td><small>{html.escape((e['detail'] or '')[:200])}</small></td></tr>"
                     for e in d["maker"]["events"][:25])
    n = d["maker"]["stats"]["n"]
    min_tr = crit.get("min_closed_trades", 30)
    page = f"""<!doctype html><html><head><meta charset="utf-8"><meta http-equiv="refresh" content="30">
<title>hl_scalper · H9 forward paper</title>
<style>body{{font-family:system-ui,sans-serif;margin:18px;color:#222}} .grid{{display:flex;flex-wrap:wrap;gap:12px}}
.card{{border:1px solid #ddd;border-radius:8px;padding:10px 14px;min-width:150px}} .k{{color:#666;font-size:12px}} .v{{font-size:20px;font-weight:600}}
table{{border-collapse:collapse;font-size:12px;margin-top:6px}} td,th{{border-bottom:1px solid #eee;padding:3px 6px;text-align:right}}</style></head><body>
<p><a href="/">← book 15m/1h paper trader (ops test)</a></p>
<h2>H9 forward paper test — weekdays-only book 1h/4h, BTC perp, Hyperliquid-direct fees
<small style="color:#888">updated {str(st.get('updated', '–'))[:19]}Z</small></h2>
<p><small>Paper only (no keys, no orders). Pre-registered out-of-sample test for H9: start {html.escape(str(pre.get('start_utc', st.get('start', '–'))))},
rule hash {html.escape(str(st.get('rule_hash', '–'))[:16])}. Judge only after ≥ {min_tr} closed primary trades and ≥ {crit.get('min_days', 28)} days
(progress: {n}/{min_tr} trades). Primary = hl_maker (maker 0.015 %, taker 0.045 %); shadow = hl_taker.</small></p>
<div class="grid">
<div class="card"><div class="k">Forward start (UTC)</div><div class="v" style="font-size:15px">{html.escape(str(st.get('start', '–'))[:16])}</div></div>
<div class="card"><div class="k">Signal-hour evaluation coverage</div><div class="v">{fmt(cov.get('eval_coverage_pct'), 1)}%</div>
<div class="k">{cov.get('signal_hours_evaluated', 0)} / {cov.get('signal_hours_expected', 0)} hours · late evals {d.get('n_late', 0)}</div></div>
<div class="card"><div class="k">VM pauses logged</div><div class="v">{len(d.get('pauses', []))}</div><div class="k">≈ {paused_h:.1f} h paused (bars replayed on resume)</div></div>
<div class="card"><div class="k">Last processed 1m bar</div><div class="v" style="font-size:15px">{html.escape(str(st.get('last_bar', '–'))[:16])}</div><div class="k">data gaps {len(cov.get('data_gaps') or [])}</div></div>
</div>
{block('maker', 'Primary: hl_maker execution')}
{block('taker', 'Shadow: hl_taker execution (same signals)')}
<h3>Recent events (primary journal)</h3><table>{events}</table>
</body></html>"""
    return HTMLResponse(page)


def main(argv=None):
    global DATA, MODE
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default=str(DATA))
    ap.add_argument("--host", default=os.environ.get("DASHBOARD_HOST", "127.0.0.1"))
    ap.add_argument("--port", type=int, default=int(os.environ.get("DASHBOARD_PORT", 8050)))
    ap.add_argument("--mode", default=MODE)
    a = ap.parse_args(argv)
    DATA, MODE = Path(a.data_dir), a.mode
    import uvicorn
    uvicorn.run(app, host=a.host, port=a.port, log_level="warning")
