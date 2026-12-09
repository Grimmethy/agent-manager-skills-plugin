# Moving this skill to another machine (e.g. Grimm)

Packaged 2026-12-03. Unpack into `~/.claude/skills/feature-manager/` on the other machine.

## The lane feeder: configurable, no code changes

`scripts/lane_feeder.py` reads every machine-specific value from its settings file (`FEEDER_ENV`):
1. `mkdir -p ~/.config/feature-manager`
2. `cp config/feeder.env.example ~/.config/feature-manager/feeder.env` and set:
   - `FEEDER_GH_ROOT` - the folder that holds the repos and their `*-pipeline` folders
   - `FEEDER_AM_ROOT` - the agent-manager checkout (has `projects.json` and `instances/`)
   - `FEEDER_FF_DIR` - Feature Forge's `features/` folder
   - `FEEDER_DASH` - the dashboard URL (here `http://localhost:7420`)
   - `FEEDER_SKIP_LANES` - cloud lanes with no gateway (here `worker-cloud`); or list the lanes to use in `FEEDER_LANES`
   - `FEEDER_MANAGED` / `FEEDER_EXTRA` - the lists (copy `config/managed-features.txt.example`)
3. `FEEDER_ENV=~/.config/feature-manager/feeder.env python3 scripts/lane_feeder.py --dry-run` must print the lanes and candidates
   before you run it for real. It needs: python3, grep, an agent-manager dashboard with the routes `/api/pin-task` and
   `/api/instances/<lane>/assign-task`, heartbeat files `instances/worker-cloud*.json`, and Feature Forge checklists.

## The other scripts: paths written into the code

These were written for this machine (repos under `{REPOS}`, dashboard on `localhost:7420`, Feature Forge on
`localhost:7466`, work files under `{WORK}`). If the other machine uses the same layout they work as they are;
otherwise change these lines (or make them read the same settings file):

| Script | Line(s) | Value |
|---|---|---|
| `scripts/dash.sh` | 20, 24, 32, 48 | agent-manager path; dashboard URL |
| `scripts/feature_status.py` | 22-23, 188 | Feature Forge features folder; `projects.json`; Feature Forge URL in a message |
| `scripts/merge_ready.sh` | 22, 56 | test temp folder `{REPOS}/_work/tmp-tests`; dashboard URL |
| `scripts/merge_carry.sh` | 13, 18 | dashboard URL |
| `scripts/carry.sh` | 24, 54 | agent-manager path; dashboard URL |
| `scripts/fill_record.py` | 20 | agent-manager path |
| `scripts/file_friction.py` | 2, 31, 39, 47, 55 | agent-manager path; features folder; `{WORK}/friction`; dashboard URL |
| `scripts/checkoff_candidates.py` | 3 | repos root; features folder |
| `scripts/wake_status.py` | 13, 16, 29, 73, 104 | agent-manager path; carry-work folder; dashboard URL; repos root |

`references/facts.md` and `references/handoff-2026-12-01.md` describe THIS machine (paths, ports, ledgers, owner decisions):
read them as history, check each fact on the other machine before relying on it.

## Owner rules that travel with the skill

Cloud lanes only work on pinned tasks from the owner's managed features; never let lanes pick freely (budget). The owner chooses
the managed features. Merges go through the dashboard (`merge_ready.sh`), one request at a time, never resent after a timeout.
Never call the local model directly. Describe a new proposal before filing it.
