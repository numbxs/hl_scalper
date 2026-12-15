#!/usr/bin/env bash
# Start the paper trader (under deploy/supervise.sh), the dashboard and the external watchdog in the
# background unless already running.
# usage: deploy/run_paper.sh [recorder|ws|none]   (tick source; default recorder)
#        deploy/run_paper.sh stop                 (stop paper trader + its supervisor; dashboard/watchdog stay)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
DATA=${HL_SCALPER_DATA_DIR:-data}
TICKS=${1:-recorder}
PORT=${DASHBOARD_PORT:-8050}
mkdir -p "$DATA"
export OMP_NUM_THREADS=1

# pgrep -f also matches the supervisor's command line and this script's caller; keep only the python processes
python_pids() { for p in $(pgrep -f "$1" || true); do
  [ "$p" = "$$" ] && continue
  case "$(readlink /proc/$p/exe 2>/dev/null)" in *python*) echo "$p";; esac
done; }

if [ "$TICKS" = "stop" ]; then
  pkill -TERM -f "deploy/supervise.sh paper" || true
  for p in $(python_pids "hl_scalper.live.paper"); do kill -TERM "$p" || true; done
  echo "paper trader stopped"
  exit 0
fi

if ! pgrep -f "deploy/supervise.sh paper" >/dev/null; then
  for p in $(python_pids "hl_scalper.live.paper"); do  # unsupervised instance from the old script: adopt it
    echo "stopping unsupervised paper trader pid $p (journal state is restored on start)"
    kill -TERM "$p" || true
  done
  for _ in $(seq 1 20); do [ -z "$(python_pids 'hl_scalper.live.paper')" ] && break; sleep 0.5; done
  for p in $(python_pids "hl_scalper.live.paper"); do kill -KILL "$p" || true; done
  setsid nohup deploy/supervise.sh paper "$PY" -m hl_scalper.live.paper --data-dir "$DATA" --ticks "$TICKS" >> "$DATA/paper.log" 2>&1 < /dev/null &
  echo "paper trader started under supervisor (supervisor pid $!)"
else
  echo "paper trader supervisor already running: $(pgrep -f 'deploy/supervise.sh paper' | tr '\n' ' ')"
fi
if ! pgrep -f "hl_scalper.dashboard" >/dev/null; then
  setsid nohup "$PY" -m hl_scalper.dashboard --data-dir "$DATA" --port "$PORT" >> "$DATA/dashboard.log" 2>&1 < /dev/null &
  echo "dashboard started on port $PORT (pid $!)"
else
  echo "dashboard already running"
fi
if ! pgrep -f "hl_scalper.watchdog" >/dev/null; then
  setsid nohup "$PY" -m hl_scalper.watchdog --data-dir "$DATA" --port "$PORT" >> "$DATA/watchdog.log" 2>&1 < /dev/null &
  echo "watchdog started (pid $!)"
else
  echo "watchdog already running"
fi
