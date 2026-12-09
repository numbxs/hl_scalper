#!/usr/bin/env bash
# Start the paper trader (and dashboard) in the background unless already running.
# usage: deploy/run_paper.sh [recorder|ws|none]   (tick source; default recorder)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
DATA=${HL_SCALPER_DATA_DIR:-data}
TICKS=${1:-recorder}
PORT=${DASHBOARD_PORT:-8050}
mkdir -p "$DATA"
export OMP_NUM_THREADS=1
if ! pgrep -f "hl_scalper.live.paper" >/dev/null; then
  setsid nohup "$PY" -m hl_scalper.live.paper --data-dir "$DATA" --ticks "$TICKS" >> "$DATA/paper.log" 2>&1 < /dev/null &
  echo "paper trader started (pid $!)"
else
  echo "paper trader already running: $(pgrep -f hl_scalper.live.paper | tr '\n' ' ')"
fi
if ! pgrep -f "hl_scalper.dashboard" >/dev/null; then
  setsid nohup "$PY" -m hl_scalper.dashboard --data-dir "$DATA" --port "$PORT" >> "$DATA/dashboard.log" 2>&1 < /dev/null &
  echo "dashboard started on port $PORT (pid $!)"
else
  echo "dashboard already running"
fi
