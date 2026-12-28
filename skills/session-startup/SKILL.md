---
name: session-startup
description: Bring the system back and pick up where the last session stopped - after a reboot, crash or power cut, or at the start of any operations session. Check what is up (dashboard, pipeline daemons, worker lanes, plugin servers, user services), start what is down in the documented order, recreate session-only things (the event watch), read the last hand-off and resume its items. Use when the owner says "we're back", "the system restarted", "start up", "bring it back up", "resume from the hand-off", or a session starts and the dashboard does not answer.
---

# Session startup

## Purpose
Owner, 2026-12-07 (after the owner-requested reboot): "It seems to me that we should be turning session startup into a skill for refinement via skill builder." After the 2026-12-07 reboot only the systemd --user units came back; the dashboard, every pipeline daemon and the plugin servers had to be started by hand, and the session-only check-in cron and background carries were gone. This skill is the hand-run startup; most of it is owned by the Feature Forge entry `automatic-crash-recovery-after-a-reboot-or-crash-the-system-brings-itself-back-and-says-what-it-did` (FF-1, pieces 1a-1h; filed 2026-11-19, not merged as of 2026-12-07). Before a planned restart, the ending session writes a "HAND-OFF before restart" section in `{WORK}/loop/STATE.md` (step 7).

## Steps
1. **Look first.** `bash scripts/startup_status.sh` (read-only). Every DOWN / 000 line is handled by the table in steps 2-4, in that order.
   [automated by: automatic-crash-recovery-... FF-1 1b (planRecovery observes the same facts)]

2. **Dashboard.** If :7420 does not answer: `bash ~/.claude/skills/feature-manager/scripts/dash.sh start`, then `dash.sh watch 8` (standing yes: feedback-dashboard-restart-and-ready-merges-no-asking).
   [automated by: automatic-crash-recovery-... FF-1 (dashboard as a Restart=always user service)]

3. **Pipeline daemons.** If the watchdog, apply loop, review-runner or lanes are DOWN: `cd {AM_REPO} && bash scripts/launch.sh` (idempotent; skips what runs). It also prints "dashboard starting" even when one answers; the extra process exits by itself (EADDRINUSE). Lane on/off switches survive: switched-off lanes log "switched off by the operator" and claim nothing. Check the cloud-lane count is 1-2 (feedback-cloud-lanes-max-two); the overseer may switch one on later.
   Only when the owner restarted or the machine crashed: if the owner had stopped the pipeline (scripts/stop.sh marker), do NOT launch; ask.
   [automated by: automatic-crash-recovery-... FF-1 1c (pipeline-intent.json) + crash-recover.js boot unit]

4. **Plugin servers.** Their tabs start them lazily; the GPU broker has no tab and the tuner lane and Forges wait on it. Start the down ones through the dashboard route the tabs use: `POST /api/plugins/<name>/ensure-started` for gpu-broker, featureforge, grillbot, agent-manager-outreach (the token is in agent-manager.env; never print it). To move a running plugin onto new code use `POST /api/plugins/<name>/restart` (Plugins tab Restart), never a kill. Re-run step 1.
   [automated by: automatic-crash-recovery-... FF-1 (gpu-broker ensure-started); the other plugins: stays manual until a tab opens them]

5. **Session-only things.** Start the event watch (`python3 -u ~/.claude/skills/feature-manager/scripts/event_watch.py` under a Monitor). No timed check-in cron (owner 2026-12-21: roles are woken by exceptions). Background agents and Monitors from the last session are gone; their worktrees and branches survive on disk.
   [stays manual: Monitors live in the Claude session, not on disk]

6. **Read the hand-off** (`sed -n '/HAND-OFF before restart/,$p' {WORK}/loop/STATE.md`) and resume each item from its on-disk state: a carry's worktree (`git status`, last commit), a task record's queue folder (`ls queue/*/*<id>*`), a branch on origin. One heavy job at a time; check /proc/pressure/io first (hold line 80% avg60).
   [stays manual: the hand-off is the last session's judgement]

7. **Before the NEXT restart** (when the owner asks to restart): stop background agents, write the HAND-OFF section (what dies, where each item stands, what survives), `sync`, then restart.
   [stays manual: owner-initiated]

8. **Report and learn.** Say what was down, what you started and how, workarounds used (routes instead of UI), friction filed (dedupe first, friction-report skill); add lessons below.
   [stays manual: the session report]

## Scripts
- `scripts/startup_status.sh` - read-only status: dashboard, daemons, watchdog heartbeat age, lanes claiming (logs written in the last 10 min), plugin ports, user units, the daily-draft timer.

## Learned
- 2026-12-07 (session 5a0da114): after the owner-requested reboot, the systemd --user units came back but not the dashboard, the daemons or the plugin servers. The order that worked: dash.sh start, launch.sh, ensure-started per plugin. Sighting belongs to the crash-recovery FF entry, not a new task.
- 2026-12-07: the outreach server binds 0.0.0.0:7447 and loses the port to the tailnet gateway ({PRIMARY_HOST}:7447) when the gateway starts first: "Address already in use" in plugin-agent-manager-outreach.log. Fix filed premium: agent-manager-outreach …-1796643054889. Until merged, outreach stays down after a reboot.
- 2026-12-07: the watchdog's first tick after boot runs long sweeps (coordinator 489 records), so its heartbeat looks stale (~6 min) while it works; read queue-watchdog.log before calling it dead.
- 2026-12-07: never `find /` for a file on this machine: it ran for minutes on the shared HDD under 80% IO pressure. The pipeline-ops state lives under ~/.local/state and the plugin repo; search those.
- 2026-12-07 (power cut, both machines): grimm booted before the router and came up with IPv6 only (no IPv4 lease), so it said 'not connected to the internet' on a wired link while the tailnet (over IPv6) and the rx580 lane still worked. Check: `ip -4 neigh | grep -i 40:16:7e:71:93:42` on wok (grimm's MAC) shows no IPv4 entry. Fix on grimm: replug the cable or toggle Wired off/on (the owner did). Then check with `ssh grimm` (the ~/.ssh/config alias: user grimmethy, key grimm_ed25519); `ssh <ip>` alone is refused with publickey, which is NOT a network fault.
- 2026-12-28 (Student terminal, logs read by critical monitor): the second node came up with IPv6 only again, and this time the likely cause is a start-up race, not the router. netconsole forces the wired port up early on every boot; on some boots NetworkManager then logs `connection-assumed, sys-iface-state: external` and never starts the saved wired profile. Check: `nmcli -f NAME,DEVICE con show` shows the saved profile with no device and a made-up connection named after the port. Repair: `nmcli con up "<saved profile>"` on that machine. Lasting fix: load netconsole after NetworkManager has the port. Both are network changes: ask the owner first.
- 2026-12-07 (Cletus napping): after a reboot the chat plugin (:7442) stayed down for ~6.5 h, and so did Property Forager's Ask Cletus, because the chat plugin is the Cletus gateway (grimm -> {PRIMARY_HOST}:7442). Its pid file held a pre-reboot pid that had become a Brave thread id, so ensure-started answered alreadyRunning/healthy while nothing listened. On startup: `curl -s 127.0.0.1:7442/healthz`; if it fails, move `~/.local/state/agent-manager/pids/plugin-agent-manager-chat-plugin.pid` aside and POST `/api/plugins/agent-manager-chat-plugin/ensure-started`. [automated by: pending task adhoc-plugin-tab-says-could-not-start-...-1796681347035 + HUB0550-03; trim when both are merged and live]
- 2026-12-28: the second node came up again with IPv6 only. Cause read in its log: netconsole forces the wired port up before NetworkManager starts, and on some boots NetworkManager then logs `connection-assumed ... external` and never starts the saved profile (a good boot logs `reason 'managed'` and a dhcp4 lease). Check with `ip -4 -br a` and `nmcli -t -f NAME,DEVICE,STATE c show --active` over ssh. `nmcli con up` over ssh is refused (`Not authorized to control networking`): it has to be done at that machine, by switching Wired off and on.

## Automated
(none yet)
- 2026-12-18 (session 94ddf622): after the owner's reboot the P40 VM (`virsh list --all`: p40-passthrough) was SHUT OFF, so worker-p40 logged 'model endpoint ... not answering ... claiming nothing' for 40 minutes before anyone looked. Add to step 1: `virsh list --all` and the worker-p40 log tail; start it with `virsh start p40-passthrough` (no prompt), then the VM's model server `/api/tags` answers 200 within about 90 s. Also after a reboot: worker-3090 lane may need switching back on (`POST /api/instances/worker-3090/enabled {"enabled":true}`) if it was switched off for a GPU fault, and the session crons survive a wok reboot when the Claude session itself does.
- 2026-12-23 (session 73162fd0): restart after a performance crash: journal showed no OOM or disk error, so the cause stayed unproven. Right after launching, run `scripts/load_sample.sh <folder>` in the background (load, memory, pressure, top processes each minute) so the next crash has evidence. Tell other sessions you have the startup, so two do not launch at once.
- 2026-12-23 (session d770a02d): after a full lock, read the last lines of plugin-gpu-broker.log before starting anything: it names the biggest processes with free memory and swap (here a test at 4.3 GB, swap 0). Then ask whether the restart will start the same thing again (which branch the checker had, does it have a hold). A reboot clears the session scratchpad: keep helper scripts in {WORK}. While the checker has no memory limit, run a Monitor that names any test process over 1.5 GB.
- 2026-12-23 (session d770a02d): after an unplanned reset the disk stayed about 90% busy for 25+ minutes and the lanes paused ('host RAM pressure', real reason `io stall full`): about a dozen drains re-read the same 23,000 queue records with an empty page cache. No drive errors in `journalctl -k -b`. Tried: idle_drains.sh, then `{WORK}/tools-critical/warm_queue.py 900` (reads every record once in disk order, read-only; about 40 records a second while the drains run). Untested idea: run it BEFORE launch.sh, when nothing competes for the disk. An apply that times out on `git fetch` in this window keeps its diff; wait for the disk, then requeue.
- 2026-12-25 (session 25fb4dcf): the owner asks to "spin off a different terminal": `setsid gnome-terminal --title=<Name> --working-directory=<trusted folder> -- bash -lc 'claude --remote-control <Name> --name <Name> --chrome "$(cat <prompt file>)"; exec bash' &` with DISPLAY=:0. Start it in a folder already trusted (hasTrustDialogAccepted in ~/.claude.json), not the home folder: there it stops at the trust question, which only the owner answers. Proof it runs: ~/.claude/sessions/<pid>.json exists and its transcript grows. Put the owner's exact words and the limits (read only, nothing posted) in the prompt.
