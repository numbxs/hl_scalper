#!/usr/bin/env bash
# Start the recorder in the background (no systemd/docker), e.g. on the research box.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p data/hl_ws
if pgrep -f "hl_scalper.live.ws_recorder" > /dev/null; then echo "already running"; exit 0; fi
setsid nohup .venv/bin/python -m hl_scalper.live.ws_recorder >> data/hl_ws/recorder.log 2>&1 < /dev/null &
echo "started pid $!; check with: .venv/bin/python -m hl_scalper.live.health"
