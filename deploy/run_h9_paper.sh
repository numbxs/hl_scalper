#!/usr/bin/env bash
# Start the H9 forward paper trader (separate instance: data/journal_h9.sqlite, data/h9_status.json) under
# deploy/supervise.sh in the background unless already running. Paper only: public HL candles, no keys, no orders.
# usage: deploy/run_h9_paper.sh          (start)
#        deploy/run_h9_paper.sh stop     (stop the H9 trader + its supervisor; journals are kept)
set -euo pipefail
cd "$(dirname "$0")/.."
PY=${PY:-.venv/bin/python}
DATA=${HL_SCALPER_DATA_DIR:-data}
mkdir -p "$DATA"
export OMP_NUM_THREADS=1

python_pids() { for p in $(pgrep -f "$1" || true); do
  [ "$p" = "$$" ] && continue
  case "$(readlink /proc/$p/exe 2>/dev/null)" in *python*) echo "$p";; esac
done; }

if [ "${1:-}" = "stop" ]; then
  pkill -TERM -f "deploy/supervise.sh h9_paper" || true
  for p in $(python_pids "hl_scalper.live.h9_paper"); do kill -TERM "$p" || true; done
  echo "H9 forward paper trader stopped"
  exit 0
fi

if ! pgrep -f "deploy/supervise.sh h9_paper" >/dev/null; then
  for p in $(python_pids "hl_scalper.live.h9_paper"); do
    echo "stopping unsupervised H9 paper trader pid $p (journal state is restored on start)"
    kill -TERM "$p" || true
  done
  for _ in $(seq 1 20); do [ -z "$(python_pids 'hl_scalper.live.h9_paper')" ] && break; sleep 0.5; done
  setsid nohup deploy/supervise.sh h9_paper "$PY" -m hl_scalper.live.h9_paper --data-dir "$DATA" >> "$DATA/h9_paper.log" 2>&1 < /dev/null &
  echo "H9 forward paper trader started under supervisor (supervisor pid $!)"
else
  echo "H9 paper trader supervisor already running: $(pgrep -f 'deploy/supervise.sh h9_paper' | tr '\n' ' ')"
fi
