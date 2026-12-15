#!/usr/bin/env bash
# Supervisor loop for the paper trader / recorder on hosts without systemd (the research box).
# Restarts the child when it exits for any reason, including the in-process watchdog's exit code 75
# (event loop stalled or no progress while the process was running). Backoff 2 s .. 60 s.
# usage: deploy/supervise.sh <name> <command...>
# stop:  kill the supervisor pid (deploy/run_paper.sh stop / run_recorder.sh stop), which stops the child too.
set -u
name=$1; shift
child=""
stop=0
on_term() { stop=1; [ -n "$child" ] && kill -TERM "$child" 2>/dev/null; }
trap on_term TERM INT
backoff=2
while [ "$stop" -eq 0 ]; do
  start=$(date +%s)
  "$@" &
  child=$!
  wait "$child"; rc=$?
  # wait returns >128 when interrupted by the trap; keep waiting for the child to finish
  while kill -0 "$child" 2>/dev/null && [ "$stop" -eq 1 ]; do wait "$child"; rc=$?; done
  child=""
  [ "$stop" -eq 1 ] && break
  echo "$(date '+%F %T') supervise[$name]: child exited rc=$rc; restarting in ${backoff}s" >&2
  sleep "$backoff" & wait $!
  if [ $(( $(date +%s) - start )) -gt 600 ]; then backoff=2; else backoff=$(( backoff * 2 )); [ $backoff -gt 60 ] && backoff=60; fi
done
echo "$(date '+%F %T') supervise[$name]: stopped" >&2
