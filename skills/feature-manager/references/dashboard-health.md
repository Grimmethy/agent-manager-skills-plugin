# Dashboard health

The dashboard (:7420) is where verdicts are recorded and branches are merged. When it is slow, merges stop and every worker that
asks it something waits. Check it first, every time: `scripts/dash.sh health`.

## Reading `dash.sh health`

| You see | Meaning | Do |
|---|---|---|
| three `200` lines, lists under 5 s, load under 30 | healthy | carry on |
| status page `200`, a branch list `000`, dashboard started less than 10 minutes ago | it is still building its first list | `dash.sh watch`. Do NOT restart again. |
| status page `200`, a branch list `000` for more than 15 minutes, load under 30 | list builds are not finishing | read the last 40 lines of `~/.local/state/agent-manager/dashboard.log` for `[branches]` lines and errors; then one `dash.sh restart` and `dash.sh watch` |
| load over 60, many `git` processes | builds are piling up | go to "High load" below, now |
| status page `000`, dashboard processes 0 | it is not running | `dash.sh start`, then `dash.sh watch` |
| `dashboard processes` is not 0 or 2 | a half-dead dashboard | `dash.sh restart`, then `dash.sh watch` |

## After EVERY start or restart

```
bash scripts/dash.sh watch
```
It prints a line every 28 seconds for about 7 minutes and **stops the dashboard by itself if the load passes 90**.
Normal after a start: load under 30, conflict checkouts 0 to 3, the core list answers within a minute or two and then in well under a second.
If it stops the dashboard: do not start it again the same way. Go to "High load".

## High load (the 2026-11-30 incident)

What happened: after a dashboard restart the load average went from 20 to 300 in minutes, twice. Up to 679 `git worktree add` processes ran at once.
Why: building a project's branch list runs one git checkout per branch (352 on the core repo). Several requests each built their own copy at the same time.
Under that load checkouts timed out; a timed-out check is not remembered, so every build tried all of them again.

What fixed it (both merged 2026-11-30, both on by default):
- **Build gate** (`python/dashboard/branch_build_gate.py`): only one build of a project's list at a time; other requests wait and share it.
- **Saved conflict answers** (`~/.local/state/agent-manager/branch-conflict-carry.json`): a restart loads them instead of re-checking every branch.

If the load passes 60 with many git processes again:
1. `bash scripts/dash.sh stop`. Wait until `cut -d' ' -f1 /proc/loadavg` is under 30 (a few minutes). Leftover git processes end by themselves.
2. Check both fixes are in the live checkout:
   `grep -c branch_build_gate.run {AM_REPO}/python/dashboard/app.py` (must be 1) and
   `ls -l ~/.local/state/agent-manager/branch-conflict-carry.json` (must exist and be recent).
3. `bash scripts/dash.sh start` then `bash scripts/dash.sh watch`.
4. If the watch stops it again: start it once with `AGENT_MANAGER_HUB_NAME_CACHE=false` (this makes list builds slow, which keeps them apart;
   it held the machine steady during the incident), watch, and **tell the owner**. Do not try other settings on your own.
   Do NOT shorten the checkout timeout (`AGENT_MANAGER_WORKTREE_ADD_TIMEOUT`): that was tried and made it worse, because nothing got remembered.

Settings given to `dash.sh start` last only for that process. A plain `dash.sh restart` brings everything back on.

## Things that make it worse (all done by mistake on 2026-11-29/30)

- Re-sending a merge or verdict request that timed out. It is still running inside the dashboard. Each resend stacks another build.
- Running two merge scripts at once.
- Calling the branch list with `&kick=1`, or a trigger, in a loop every few seconds.
- Restarting again while the first list is still building.

## What a restart does and does not touch

A dashboard restart does not stop lanes, reviewers, the apply loop, workers or plugins (none is its child).
While it is down: nothing merges, workers that record verdicts wait, and every dashboard route (premium, pin, answer, requeue) fails. Do those steps after it is back.
Keep it short and say in the report that you restarted it and why.

## Profiling when it is slow and you do not know why

You cannot attach a profiler to the live process (the system blocks it). Do this instead, read-only, in a separate process:
import `app` from `python/dashboard` with `agent-manager.env` loaded and time the function you suspect under `cProfile`
(for example `app._label_for_branch` and `app.get_hub_data_provider().hub_for_branch` over the project's branches).
Never call a function that writes (anything that records, stores or applies) from such a process.
This is how the 13-second hub scan was found. If you are a small model and this is beyond you: report what `dash.sh health` shows and ask.

## Leftovers to know about

- `/tmp/hub-merge-conflict-*` folders are scratch checkouts from conflict checks. The dashboard removes them when a check ends; an
  interrupted check leaves one. About 1,090 were left on 2026-11-30. Removing them needs `git worktree prune` in each repo as well:
  ask the owner before a mass cleanup.
