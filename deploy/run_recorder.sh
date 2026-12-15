#!/usr/bin/env bash
# Start the recorder under deploy/supervise.sh in the background (no systemd/docker), e.g. on the research box.
# usage: deploy/run_recorder.sh [stop]
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/hl_ws
python_pids() { for p in $(pgrep -f "$1" || true); do
  [ "$p" = "$$" ] && continue
  case "$(readlink /proc/$p/exe 2>/dev/null)" in *python*) echo "$p";; esac
done; }
if [ "${1:-}" = "stop" ]; then
  pkill -TERM -f "deploy/supervise.sh recorder" || true
  for p in $(python_pids "hl_scalper.live.ws_recorder"); do kill -TERM "$p" || true; done
  echo "recorder stopped"; exit 0
fi
if pgrep -f "deploy/supervise.sh recorder" > /dev/null; then echo "already running (supervised)"; exit 0; fi
for p in $(python_pids "hl_scalper.live.ws_recorder"); do
  echo "stopping unsupervised recorder pid $p"
  kill -TERM "$p" || true
done
for _ in $(seq 1 20); do [ -z "$(python_pids 'hl_scalper.live.ws_recorder')" ] && break; sleep 0.5; done
for p in $(python_pids "hl_scalper.live.ws_recorder"); do kill -KILL "$p" || true; done
setsid nohup deploy/supervise.sh recorder .venv/bin/python -m hl_scalper.live.ws_recorder >> data/hl_ws/recorder.log 2>&1 < /dev/null &
echo "started under supervisor (supervisor pid $!); check with: .venv/bin/python -m hl_scalper.live.health"
