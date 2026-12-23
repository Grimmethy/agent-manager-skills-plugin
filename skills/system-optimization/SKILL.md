---
name: system-optimization
description: Investigate and streamline system load - CPU, disk IO, memory - on wok and every machine in the node registry (grimm, rented GPU boxes, the P40 VM). Measure pressure, name the disk and the processes behind it, apply reversible relief (idle IO class / nice for background drains, restart a runaway daemon by exact pid), file one fix task per cause (premium when it blocks work), and propose SSD moves with measured numbers for the owner to approve. Use when the owner says "the system is slow", "IO is pegged", "CPU load", "get a handle on the load", "optimize the system", "why is everything timing out", or when /proc/pressure/io or cpu avg60 is over 80%, or shell commands and local curls time out.
---

# System optimization

## Purpose
Owner, 2026-12-07: "start working on a system optimization skill that handles investigating and streamlining system issues like cpu or i/o loads. We need to get a handle on this." Decisions S1-S4 and the first measurement: `{WORK}/design-system-optimization-2026-12-07.md`. Authority (S1): measure, file and apply reversible tuning without asking; code changes go through the pipeline; system settings (IO scheduler, sysctl, units, mounts) and SSD moves (S2) need the owner's yes each time. Covers every machine in the node registry (S3). Run on demand now; a watchdog-triggered worker takes it over later (S4).

## Steps
1. **Measure, don't guess.** `python3 scripts/io_snap.py 10` on wok; on another machine `ssh <host> python3 - 10 < scripts/io_snap.py` (grimm: `ssh grimm`; the machine list is the node registry, am-node-registry on :7471, and `ssh` aliases in ~/.ssh/config). Read PSI, the DISK lines and the VERDICT. Under heavy IO, run every command with `timeout` and expect even `ls` of a big HDD folder to take 30 s+.
   [automated by: system-pressure worker (Feature Forge item to file: "a watchdog-triggered worker that runs io_snap when pressure crosses 80% and records the verdict")]

2. **Name the kind of load** from the VERDICT:
   - SEEK-BOUND (HDD ~100% busy at under 20 MB/s, ~150-200 ops/s): many small random reads. Culprits are in TOP SCAN (syscall counts) and TOP IO; count the files in the hot folders (`timeout 60 find <dir> -name '*.json' | wc -l`).
   - THROUGHPUT-BOUND: TOP IO names the big reader/writer (a model load, a copy, a test run).
   - CPU-BOUND: TOP CPU; a drain using more than 1 CPU-second per second is a hot loop.
   - MEMORY PRESSURE: `free -g`, then the largest RSS (`ps -eo pid,rss,args --sort=-rss | head`); a model server loaded while a GPU job runs is the usual cause.
   [stays manual: naming the cause is judgement until the worker exists; the verdict rules are in io_snap.py]

3. **Relieve now (reversible, no asking).**
   - Background drains to idle IO class and nice 10: `bash scripts/idle_drains.sh` (`--dry` first). It only changes IO priority on a disk whose scheduler is bfq; io_snap's VERDICT says when it is not. Nice always works.
   - A runaway daemon (hot loop, leaked memory): restart it by exact pid through its own launcher (dash.sh, launch.sh, the drain's trigger), never `pkill -f`, never stop the pipeline.
   - Never kill a lane mid-draft, a merge, an apply or a git operation; never call Ollama (arbiter rule).
   [stays manual: live relief is a session call until the worker can do it safely]

4. **Ask for system settings.** The HDD scheduler, sysctls (vm.dirty_*, vfs_cache_pressure), unit limits (IOWeight, CPUWeight) and mounts are the owner's. Ask with the measured reason and the exact command, for example `echo bfq | pkexec tee /sys/block/sda/queue/scheduler` (lasts until reboot; persisting it is a udev rule, a second yes). The owner runs pkexec commands with `! <command>`.
   [stays manual: system settings need the owner's yes each time]

5. **File one fix per cause** with the friction-report skill (dedupe first; premium when it makes UI steps or stages time out). Typical fixes: a drain that re-reads everything each pass gets an index or change trigger; a folder of tens of thousands of done records gets archived; launch.sh sets idle IO class and nice on every drain; a hot loop gets a wait. Name the measurement (numbers from io_snap) in the task text.
   [automated by: system-pressure worker (same item as step 1: file the cause it names)]

6. **Propose placement moves with numbers.** Standing owner rules first: the queue and its cache do NOT go on the SSD (frequent rewrites, owner 2026-10-29); hot small reads go to a RAM cache in /dev/shm instead (the approved "shared RAM cache" pattern, /dev/shm/agent-manager-queue-cache); the SSD takes only things with a measured, large win (so far: the hot Ollama model blob in /var/lib/ollama-ssd via symlink); scratch/temp churn is meant for a second HDD the owner plans to add. For anything else (a state file, git metadata, a model blob): copy a sample, time the same read pattern on both, and ask with before/after and the footprint (feedback-ssd-keep-clean, system-disk-layout). Move only on a yes.
   [stays manual: placement moves need the owner's yes per move (S2)]

7. **Re-measure and report.** Run io_snap again after relief and after each merged fix; report per machine: pressure before/after, the cause, what was changed live, what was filed (premium yes/no), what waits on the owner. Add lessons below.
   [stays manual: the session report]

## Known causes and how they were fixed (check these first)
| When | Symptom | Cause | Fix (where) |
|---|---|---|---|
| 2026-09-29 | dashboard stutters, wrong tab painted, `/api/summary` 28 s | every 5 s poll json-parsed ~2,400 done records on the HDD; no in-flight guard | mtime-keyed cache + 3 s TTL + single-flight (PR #505), refresh guard (PR #506). Pattern: cache by mtime, one request in flight |
| 2026-10-29 | P40 lane "down", load ~10, HDD IO 90%+ | 21 GB model could not finish loading from the HDD inside the client's ~150 s window; each retry re-read it (load livelock); also pending/ (3,576 files) scanned up to 3x per tick, 43.8 s cold | model blob to SSD via symlink (/var/lib/ollama-ssd); OLLAMA_LOAD_TIMEOUT=30m, KEEP_ALIVE=-1; queue RAM cache in /dev/shm, one scan per tick. Check `journalctl -u ollama` for "aborting load" loops |
| 2026-10-31 | HDD 89% | 31 node scripts per watchdog tick each re-reading done/ (1,830 files, 74 MB); lanes.json read 2,446x per claim scan | triggers over polls (feedback-triggers-over-polls): producers announce, consumers register, one clock, slow reconcile; poll-detector + poll workers (project-poll-workers-plan) |
| 2026-11-02 / 11-10 / 11-12 | workers claim nothing, GPUs idle for hours | memory-pressure marker stuck on swap-full while RAM was fine | gpu-broker mem_pressure.py exit rules, agent-manager-common.sh yields only on real stalls; broker restart after merges |
| 2026-12-01 | half of Needs-Work judge runs fail "No space left on device" | /dev/shm out of inodes (121k leaked test dirs; judge ran tests with TMPDIR=/dev/shm) | owner-approved sweep of entries older than a day; judge to disk + per-run TMPDIR; daily cleaner on the schedule registry. Check `df -i /dev/shm` |
| 2026-12-01 | 31,685 re-reviews in 13 days | one id in two queue folders; `mv -n` silently refused | src/review-move.js rewrite. Duplicate records multiply load: count ids across folders |
| 2026-12-07 | HDD seek-bound at 3-10 MB/s, local curls time out | merger drain re-indexes ~2,000 branches per pass; watchdog sweeps; 28k queue records | filed (merger index, launch.sh idle class); owner switched sda to bfq: `ls` of agent-manager 30 s+ -> 3 ms, local curl timeout -> 6 ms, disk still 100% busy but ops 226 -> 375/s |
| 2026-12-14 | HDD seek-bound all day (2-3 MB/s, 160-190 ops/s, io some 88-97%), checks and the dedupe gate time out | ~9 pipeline drains/sweeps each walk every pool project's queue/done; 83k leaked folders in _work/tmp-tests + 23k in /tmp (tmpfiles cleaner walks them); carry agents' `find` over the repos folder (1.6 h); parallel test runs | filed: shared record index (pipeline-ops), test temp leak (agent-manager); stopped the finds by pid |

Recurring lessons: the HDD is the shared bottleneck (repos, queues, models, /tmp all on sda); the fix is almost always fewer reads (cache by mtime, triggers instead of polls, one scan per tick, archive old records), not more hardware; a retry loop that re-reads a big file is the worst case (look for repeated "aborting/failed/retry" lines); and duplicate or leaked files quietly multiply the work.

## Scripts
- `scripts/io_snap.py [seconds]` - read-only, stdlib only: PSI, per-disk busy/MB/s/ops/scheduler/mounts, VERDICT, TOP IO (bytes), TOP SCAN (syscalls), TOP CPU. Runs remotely over ssh with `python3 - <secs> < io_snap.py`.
- `scripts/idle_drains.sh [--dry]` - every process with `--drain` in its command line to ionice idle + nice 10; prints what changed. Reversible (`ionice -c2 -n4 -p <pid>; renice 0 -p <pid>`); lasts until the process exits.

## Learned
- 2026-12-07 (session 5a0da114): first run, 8-25 min after a reboot. wok's HDD (the repos disk and /tmp) was 100% busy at 3-10 MB/s and 150-200 ops/s: SEEK-BOUND. CPU pressure ~0, memory pressure rose to 40%. agent-manager/queue holds 28,001 JSON records; 101 pipeline queue folders and 182 git repos share the disk. `ls` of agent-manager took >30 s and a curl to the local node registry timed out.
- 2026-12-07: the HDD's scheduler is mq-deadline, which ignores ionice classes: the drains that already run idle (hub, atomizer, shepherd) and the 21 set idle by hand got no IO priority from it. bfq is available as a module (CONFIG_IOSCHED_BFQ=m); switching needs the owner (step 4).
- 2026-12-07: merger-tick.js --drain made 281k syscalls and used 10.6 CPU-s in an 8 s window, re-indexing all 2,003 branch keys per pass; the watchdog's branch-defect-readmit-sweep read 65 MB in the same window. These two are the first culprits to file.
- 2026-12-07: strace -p on a drain is refused (ptrace_scope); use /proc/<pid>/io deltas (io_snap) instead.
- 2026-12-07 (session 5a0da114): after the owner ran `echo bfq | pkexec tee /sys/block/sda/queue/scheduler`, with the drains already in idle class: interactive reads went from 30 s+ to 3-6 ms while the disk stayed 100% busy (it now serves the dashboard and shells first; background drains get the leftovers). bfq on the seek-bound HDD plus idle-class drains is the first relief to reach for. Made permanent the same day (owner yes): the udev rule (`/etc/udev/rules.d/60-iosched.rules`: ACTION=="add|change", KERNEL=="sd[a-z]", ATTR{queue/rotational}=="1", ATTR{queue/scheduler}="bfq"), installed. After the next reboot check `cat /sys/block/sda/queue/scheduler` shows [bfq] (the module is loaded on demand).
- 2026-12-07: grimm (3 disks, all mq-deadline) was idle: PSI 0/0/0.
- 2026-12-07 (session 5a0da114): /proc/<pid>/io of a parent INCLUDES the counts of children it has reaped, so io_snap's TOP SCAN can blame a bash loop (a lane's local-worker.sh) for its short-lived children. When a shell process tops TOP SCAN while sitting in do_wait, sample its children (`pgrep -P <pid>` a few times a second) and measure the child's own /proc io. Found this way: task-sources.js (37 s+ per run, 5 s dedupe window) overlapping across lanes.
- 2026-12-07: merger drain idle pass measured 2.7 M syscalls / 140 CPU-s / 115 s (per-key 11 MB ledger parse + per-key /proc scan); fixed version 7.7 k / 0.85 CPU-s / 1.8 s (pipeline-ops ...-1796679418489, branch head 15b7c40). Switching the invisible drain off plus bfq took io some avg60 82% -> 33%.
- 2026-12-14 (session 94ddf622): never grep the whole repos folder on the HDD: it ran past 3 minutes and pushed other commands past their timeouts. Name the repos and use `git grep`.
- 2026-12-14 (session 448952a0): ComfyUI cold start from the HDD took 18-23 min while drains and another session's tests ran (io some 70-94%); idle_drains changed 16 processes and was not enough. A model or app load off sda needs a quiet slot or an SSD move (owner's yes, with measured numbers).
- 2026-12-14 (session 7a7eb23d): when background agents are running, look for their `find`/`grep` over the repos folder first (`bfs -S dfs ... findutils-default` is Claude's find): two ran 1 h 37 min unnoticed. Brief every agent: use `git grep` / `git ls-files` in a named repo, never a find from {REPOS}.
- 2026-12-14: sample processes in D state for 60 s and then their open files under {REPOS} for 30 s; together they name the folder being walked when per-process byte counts look tiny.
- 2026-12-14: with idle_drains changing 0 processes and bfq already on, there is no reversible relief left; only fewer reads help.
- 2026-12-14: 'MB read' from process counters includes page-cache hits; it is not disk traffic. Before naming a reader as the cause of a seek-bound disk, check what it actually pulls from the disk (read_bytes in /proc/<pid>/io). The record re-reading drains cost CPU and syscalls (0.2 MB from disk in 300 s); the index built for them cut per-call reads about 99% but the disk gain is unproven.
- 2026-12-14: a cleaner that is merged and registered may still never run: check something executes the schedule and there is a run ledger. The scratch cleaner sat unrun for 12 days. Since 7f4dcd046 agent-manager src/scheduler.js runs schedule.json and the cleaner covers /dev/shm, /tmp and the _work/tmp-tests folder.
- 2026-12-14: before deleting temp folders by age, keep every directory any repo lists as a worktree (.git/worktrees/*/gitdir; 332 of them lived among the test folders) and anything open in /proc. A first pass over ~100k entries takes over 30 minutes on the hard disk: run it in the background.
- 2026-12-14: git 'gc.log: too many unreachable loose objects' keeps auto gc off (trial merges leave unreachable trees younger than the prune age). agent-manager src/repo-upkeep.js runs a plain git gc on such repos, switched on by ~/.local/state/agent-manager/repo-upkeep/enabled.

## Automated
(none yet)
- 2026-12-07 (session 5a0da114): CPU-bound drain with no new log lines: sample /proc/<pid>/stat utime+stime over 5 s and syscr in /proc/<pid>/io; a drain that repeats the same parked decision (overseer: ANSWER-OR-REQUEUE + parked no-free-lane, ~85% CPU, 22k syscalls/s) needs a wait-on-event fix (filed premium pipeline-ops overseer CPU task); relief = renice 10 + ionice -c3 by exact pid.
- 2026-12-07 (session 5a0da114): CPU-bound evening (cpu some avg60 68%, io 8%): Feature Forge manager drain (server.core.manager --drain) ~50% CPU, 103 MB/s rchar because watch_paths() includes every target repo queue/done, so any finished task wakes a 50-tick drain (filed premium feature-forge ...-1796712310233); dashboard ~50%; overseer ~62%. Relief = renice 10 + ionice -c3 by exact pid.
- 2026-12-14 (session cb40d18d): a trigger-driven worker that does not start: compare the times of `~/.local/state/pipeline-ops/*-trigger.beat`. All stuck at one time means one long serial watchdog tick (sweeps under IO load), not a dead watchdog; `ps --ppid <watchdog pid>` shows the running sweep. Filed: agent-manager ...-no-trigger-ran-for-40-minutes-1797287774643.
- 2026-12-15 (session 94ddf622): never run `find /` (or any whole-disk search) on a machine with io pressure: it ran past the 120 s limit and added load. Search the two or three likely folders; if a file cannot be found there, look at where the program is configured to save, or ask the owner. A command that went to the background is stopped by its task id.

- 2026-12-15 (session 7a7eb23d): io some avg60 99% for over an hour (sda 100% busy, 2 MB/s, 199 ops/s, bfq already on). Cause named by TOP IO + /proc cwd: a background agent's `ugrep -rln ... .` from {REPOS} (70 min) plus three `unittest discover` runs in D state (another session's, in a carry worktree, started under a user-systemd parent). Relief: stopped the grep by exact pid and told the agent to use `git grep`; the D-state runs cannot be killed and were not mine. Check `readlink /proc/<pid>/cwd` of the top reader first.
- 2026-12-15 (session 94ddf622): io some avg300 95% for hours, then 8% within minutes once a one-off whole-repos `ugrep` from another session ended and my own hand-run checker ticks (900 s each, hung) were stopped. Sample before acting: top reader's cwd and age (`readlink /proc/<pid>/cwd`, `ps -o etime`); a 23-second-old search needs no kill. My own looped helper commands add load under IO pressure: stop them by pid file, not `pkill -f`. CPU stayed ~62% from task-sources.js and the Feature Forge manager drain (already filed).
- 2026-12-23 (session d770a02d): 'worker paused, pass ram' with 12 GB available is not a wrong guard. The broker's marker (/dev/shm/agent-manager-mem-pressure.json, field reason) said 'memory stall full 18%': programs waiting to read their pages back from the seek-bound disk (io some 85%, 18 programs in D state). Read the marker before mem-guard.js; the relief is fewer readers, not more memory. All lanes stand still while it is critical, so it comes before any other repair.
- 2026-12-23: the node registry grows (1.9 GB after three days; its settle pass reads every record of every pipeline, task ...1797738684500). Relief: systemctl --user restart am-node-registry.service.
- 2026-12-23 (session d770a02d): the grill worker (tools.grillbot.auto) had leaked 2 GB in 25 h with no log line for 13 h; SIGTERM to its exact pid, its trigger started a fresh one within a minute. Full memory stall fell from 25% to 2%, but the lanes stay held while the light stall (mem some) is above 5%: check the lanes, not only the big number, before saying it is solved.
