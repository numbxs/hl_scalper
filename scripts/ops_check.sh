#!/usr/bin/env bash
# Daily ops check: recorder + paper trader + dashboard health, restarts dead/hung services, prints paper stats.
# usage: scripts/ops_check.sh [--no-restart]
set -uo pipefail
cd "$(dirname "$0")/.."
export OMP_NUM_THREADS=1
exec .venv/bin/python -m hl_scalper.ops "$@"
