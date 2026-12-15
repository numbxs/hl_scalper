# "Overnight hangs" of the paper trader and recorder — root cause and fix (2026-12-15)

## Root cause: the research box VM is paused while idle

The repeated multi-hour gaps (Dec 10, 11 ~11 h, 13 ~5.5 h, 15 ~6.4 h from 03:45 Tehran, plus many shorter
daytime gaps) are **not a deadlock or a stuck socket**. The box is a VM that is frozen/snapshotted when
nobody is using it and resumed on the next contact. Evidence:

* `dmesg` has 50 lines `random: crng reseeded due to virtual machine fork` (snapshot restore / resume).
* Every paper-trader eval gap coincides with a recorder data gap (recorder bbo receive times):
  e.g. evals stop 2026-12-15 00:15Z, recorder writes stop 00:21:50Z, both resume 06:38Z; recorder gap
  06:54:28Z → 08:17:57Z (83 min) while evals 06:45Z → next boundary after resume.
* Inside a gap nothing is logged by either process, not even the recorder's 45 s staleness timeout, which
  would have fired and reconnected within a minute had the process been running. The timeout is logged
  at the moment of resume (recorder.log 11:47:53 Tehran: `no message for 45.0s` right after the 83-min gap).
* On resume the services continue **on their own**: the journal has equity points written seconds after
  each resume and *before* the daily ops restart (Dec 11 06:32:28Z, Dec 13 06:40:13Z, Dec 15 06:38:34Z),
  and on Dec 14 (no restart that day) the trader resumed at 05:52Z and evaluated at 06:00Z.
* The daily ops check then restarted the paper trader because its last evaluation was hours old — which
  made the pause look like a hang that a restart "fixed".

Consequences that cannot be fixed from inside the VM: while paused no code runs, so signals on 15m bars
that close during a pause are not evaluated, and TP/SL touches during a pause are only resolved on the
candle after resume. Running the services on an always-on host (VPS, systemd units in `deploy/`) removes
the gaps.

## Hardening added anyway

* `live/liveness.py`: `PauseDetector` (wall clock jumped but monotonic clock did not), `Heartbeat`, and an
  in-process watchdog thread that dumps all thread stacks and exits with code 75 if the event loop stops
  beating for 2 min, or the service makes no progress (paper: no fresh bars for 10 min; recorder: no market
  data for 10 min). Progress is measured on the monotonic clock, so a pause is not mistaken for a stall.
  SIGUSR1 dumps all thread stacks (faulthandler).
* Paper trader: candleSnapshot fetched with a 45 s deadline (a request stuck across a pause no longer
  blocks the bar loop); on a detected resume it logs a `vm_pause` journal event, forces a full bar re-sync
  and lets the recorder tail read the previous UTC day once (pause across midnight). Status gets a
  `liveness` block; heartbeat logged every 15 min.
* Recorder: on a detected resume the websocket transport is aborted so it reconnects immediately instead
  of waiting for the staleness timer; protocol ping/pong enabled (ping_interval=20, ping_timeout=20).
* `deploy/supervise.sh`: restart loop (used by `run_paper.sh` / `run_recorder.sh`), so a watchdog exit or crash
  is restarted within seconds.
* `hl_scalper.watchdog`: external watchdog, checks every 60 s with the ops restart policy (restart within
  ~5 min of a stale status / stale evaluation / dead dashboard). The first check after a detected VM pause
  is observe-only, and a status file left by a previous instance is ignored.
* `ops.eval_stale_reason`: no longer flags a trader that resumed after a pause and is waiting for the next
  15m boundary (recent resume or process started < 3 signal bars ago); `ops.pids` ignores supervisor shells.
