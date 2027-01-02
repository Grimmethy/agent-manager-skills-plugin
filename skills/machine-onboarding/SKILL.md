---
name: machine-onboarding
description: Bring a new machine into Agent Manager - a rented cloud GPU (AMD Developer Cloud credit, hourly box), one of our own LAN machines (grimm), a VM on our machines (P40 VM) or someone else's machine - so it serves a model and becomes lanes in wok's lanes.json (default), or a full pull node when the owner asks. Covers access and keys, model servers sized to GPU memory, the tunnel or tailnet link, validating and dry-running the lanes, switching them on, checking the Workers tab, running a paid box by busy share, and teardown. Use when the owner says "onboard this machine", "add a machine", "set up the rented GPU", "we got cloud credits", "add grimm/the VM as a lane", "make X a node", or a new GPU or box appears.
---

# Machine onboarding

## Purpose
Owner, 2026-12-07: "We're going to need a skill for new machine onboarding." Every machine works the same way once it is in: it serves a model and its lanes claim
work like any other (node-network D1). The default end state is **lanes** (the machine serves a model, wok runs the workers); a **full pull node** only when the owner
asks. Long-lived machines join the tailnet; rented, short-lived ones use an SSH tunnel from wok. Design and decisions M1-M4: {WORK}/design-machine-onboarding-2026-12-07.md.
First run: the AMD Developer Cloud credit, {MODEL_CACHE}/amd-cloud-run/ (memory: project-amd-cloud-credit-run-2026-12).

## Steps

1. **Decide the machine (owner).** Kind (rented / own LAN / VM / someone else's), GPU and memory, how long it lives, and whether repo code may go to it (a rented box is a
   third party's computer). Someone else's machine: stop here and follow the low-trust node path (step 10). For a paid box, note when billing starts (AMD credit: the
   30 days start at the activation link; machines bill while they exist, running or not) and do all of steps 3-5 prep before the owner starts the clock.
   [stays manual: which machine, its cost and sending code to it are the owner's decisions]

2. **Access.** Rented: make a key for this machine only, `ssh-keygen -q -t ed25519 -N "" -C "wok-<name>" -f ~/.ssh/id_ed25519_<name>`; the owner creates the machine in the
   provider's console (account, billing and verification codes are theirs) and pastes the `.pub`. Own LAN machine or VM: it joins the tailnet (`tailscale up` is run by the
   owner; never make a tailnet auth key for a throwaway box, M3). Read the GPU and memory over SSH before sizing.
   [stays manual: accounts, billing, sign-ins and auth keys belong to the owner]

3. **Model servers.** Copy and run `scripts/ollama-servers.sh N MODEL BASE BIND` on the machine. N = about one server per 22 GB of GPU memory for ornith:35b at
   num_ctx 49152 (one copy each: the arbiter serializes calls per endpoint URL, so separate servers are what makes lanes run in parallel). ornith:35b is an Ollama library
   model: the machine pulls it at datacenter speed, nothing is uploaded from home. BIND 127.0.0.1 for rented (tunnel), the machine's tailnet IP for tailnet machines.
   Expect `N/N servers ready`. Do NOT call the servers for generation by hand: the first real call is the dry run (CLAUDE.md, Ollama only through the pipeline).
   [automated by: grimm-as-a-node FF-9]

4. **Link to wok.** Rented: `scripts/tunnel.sh root@IP N LOCAL_BASE 11435 ~/.ssh/id_ed25519_<name>` in the background; pick free local ports first
   (`ss -ltn "( sport = :PORT )"`); check `curl -s 127.0.0.1:LOCAL_BASE/api/version`. Tailnet: nothing to run; check the same URL on the tailnet IP from wok.
   [stays manual: owner M3, one tunnel per short-lived box; revisit if rented boxes become routine]

5. **Lanes, validated and dry-run.** `scripts/machine-lanes.py check --prefix <name> --n N --host <127.0.0.1|tailnet IP> --base <port>` (runs agent-manager's own parser,
   lanes.json unchanged). Then `export <run dir>/lanes-dryrun.json` and one dry run on a copied real task:
   `cd {AM_REPO} && AGENT_MANAGER_LANES_PATH=<run dir>/lanes-dryrun.json node src/dry-run.js <task.json> --lane worker-<name>1`
   Compare its time with the same task on the 3090. A clean dry run = the draft completes with a plan and diff, no infra error.
   [automated by: machine-lanes-go-live-without-a-restart-new-lanes-start-by-themselves-and-the-workers-tab-adds-a-machine-s-lanes FF-2]

6. **Switch on.** `machine-lanes.py on ...` (backs up lanes.json), then restart the pipeline. **Standing yes (owner M4, 2026-12-07): once step 5's dry run is clean on
   THIS machine, switch on and restart without asking.** Anything else about the restart (a dirty checkout, a running merge) still follows the usual rules.
   [automated by: machine-lanes-go-live-without-a-restart-new-lanes-start-by-themselves-and-the-workers-tab-adds-a-machine-s-lanes FF-1 (the standing yes retires when it merges)]

7. **Verify in the UI.** Phone layout (375x812) through the dashboard main port (CLAUDE.md rule 0): Workers tab shows worker-<name>1..N and reviewer-<name>1..N, each
   claims a task within a few minutes; read network and console. Anything a person cannot see or do there is a finding: file it (premium if it blocks).
   [stays manual: UI verification by a session is the owner's standing rule]

8. **Run.** Owned machines: always on. Rented: fixed cost, judged by busy share (node-network D4). Watch review / apply / merge behind the new lanes: if they pile up the
   paid hours are wasted; lower N (`off`, change, `on`) rather than run idle.
   [automated by: idle-meter-busy-hours-and-idle-reasons-per-lane-and-a-node-s-cost-per-busy-hour]

9. **Teardown (rented).** `machine-lanes.py off`, restart (or stop the worker/reviewer pids), stop the tunnel, the owner destroys the machine in the console, `machine-lanes.py
   remove`, record results (tasks per lane, tok/s, busy share) in the run's memory note and in **Learned**.
   [automated by: a-worker-lane-can-be-switched-on-for-a-set-number-of-hours-and-switches-itself-off]

10. **Full node or someone else's machine (only when asked).** Own machine as a pull node: follow grimm-as-a-node (provision-node.sh, token, first heartbeat; memory
    project-grimm-as-a-node-2026-11-14). Someone else's machine: low-trust node only (holds no wok secrets), approval inbox for outside requests.
    Own machine: [automated by: grimm-as-a-node FF-10 (Amend FF-9: register on wok, token file, real heartbeat, lanes and units)]
    Someone else's: [automated by: node-network-phase-3-other-people-s-computers-as-low-trust-nodes-and-an-approval-inbox-for-outside-requests]

## Scripts
- `scripts/ollama-servers.sh [N] [MODEL] [BASE] [BIND]` - on the machine: install Ollama, pull once, N servers, readiness check.
- `scripts/tunnel.sh <user@host> <N> <local-base> [remote-base] [key]` - on wok, rented machines: one reconnecting SSH link with N port forwards.
- `scripts/machine-lanes.py check|export|on|off|remove|status --prefix ...` - the machine's lanes in lanes.json, validated by agent-manager's own parser, backup before every change.

## Learned
- 2026-12-07 (session 4fb6dd9b): created from the AMD credit prep. Remote non-cloud lanes already work with no code change (grimm rx580 lane on a tailnet URL).
- 2026-12-07: Forge leases are scoped to the local Ollama by default (gpu-broker comfy_proc.lease_endpoints, FORGE_LEASE_ENDPOINTS unset), so Forge sessions do not pause
  remote lanes unless that is set to `all`.
- 2026-12-07: `reviewer: true` on each new lane gives it its own review daemon, so reviews scale with drafting; a lane's worker and reviewer take turns on its endpoint.
- 2026-12-07: validate lanes without touching the live file: AGENT_MANAGER_LANES_PATH=<copy> for both getLanes and src/dry-run.js.
- 2026-12-07: AMD Developer Cloud: credit form asks for a planned-use text and one public profile; approval email "within 3 business days" (high demand: write
  the AMD Developer Cloud request address on AMD's site after 5). The thank-you page's "Activate" button and the emailed link start the 30 days: hold both until prep is done.

- 2026-12-07 (session 4fb6dd9b): grimm node setup audit: provision-node.sh (FF-9 redo, 5c67981ad) registers on the node not wok, prints the token without saving it, and its heartbeat wait cannot fail; until grimm-as-a-node FF-10 merges, register on wok by hand (src/node-registry.js register) and check wok's registry lastSeen yourself. Details: memory project-grimm-as-a-node-2026-11-14 (2026-12-07 block).
- 2026-12-09 (session 7c2da030): skills on a new node: clone the skills repo into {REPOS}, set its git identity in the repo (`git config user.name`/`user.email`, the noreply address the other nodes use: a node with no identity makes skill_commit.py stop at the commit), copy the privacy rules file from the primary to ~/.config/privacy-rules/rules.toml, run `scripts/install_push_check.sh .` and `python3 scripts/skill_config.py install`, fill ~/.config/agent-manager-skills/config.toml with this machine's values, move any old skill folders to ~/.claude/skills-backup/<date>/ and run `scripts/move_skills.py link`. Until the node pull exists (skills-tab entry FF-8), run `git pull --ff-only` in the skills checkout after another node saves.
- 2026-12-10 (session 7c2da030): on a node that already runs, never re-run provision-node.sh (it rewrites node.env); write a new unit by hand from its template. The node pull's AGENT_MANAGER_NODE_MAX_TASKS (node-pull.env) must be at least the registry's concurrencyCap, and old copies leased to the node in its own queue count as held and stop the pull: move them aside after checking wok holds no live lease for them. Worker units must read the same lanes file as the heartbeat's lane feed (grimm: AGENT_MANAGER_LANES_PATH=~/.config/agent-manager/feeder-lanes.json). A plan-limit.json left in a gateway's ledger dir after its reset blocked every carry until it was moved aside.

- 2026-12-11 (session 7c2da030): a lane defined by env vars (the legacy P40 lane: AGENT_MANAGER_P40_OLLAMA_URL/_MODEL in agent-manager.env) exists only for processes STARTED with those vars. The watchdog (started 12-07; P40 enabled 12-09) never knew worker-p40, skipped its planned-restart marker silently and left the lane down 1.5 h after a Workers-tab Restart. Check `tr '\0' '\n' < /proc/<watchdog pid>/environ | grep -c P40` after editing the env file; restart the watchdog with its old environment plus the new vars (friction agent-manager ...-1796980013766, premium). Manual lane start that mirrors launch.sh without its side effects (it also clears the ComfyUI lease and asks PromptForge to yield the GPU): source agent-manager.env, `node src/lanes.js --env <lane>` for the lane env, export MODEL_URL (default model.example) and HOME_LOGS, then setsid nohup env <lane env> bash scripts/local-worker.sh <lane>, pidfile in ~/.local/state/agent-manager/pids. Guard a duplicate with an anchored pgrep (`^bash .../local-worker.sh worker-p40( |$)`): an unanchored pgrep matched the ssh shell's own command line.
- 2026-12-11: grimm's claude-subscription gateways kill any call at 100 s (CLOUD_SUBSCRIPTION_TIMEOUT_MS default), so long Sonnet turns fail with 'claude did not answer within 100000 ms' and a carry loops. Drop-in ~/.config/systemd/user/am-cloud-gateway<N>.service.d/timeout.conf sets 900000 (friction cloud-providers ...-1796963391741). Restart a gateway only when its lane has nothing in drafting.
- 2026-12-11: grimm's node-send can strand finished drafts: HTTP 409 'no original record for this task' when wok already moved the task on (friction agent-manager ...-1796980519224). Look in ~/.local/state/agent-manager/pipeline/queue/node-outbox for fresh records before assuming an escalation produced nothing.

- 2026-12-11 (session 7c2da030): grimm on all repos is a registry setting, not a code list: AGENT_MANAGER_NODE_PIPELINE_DIRS may hold `all` (every projects.json project, re-read on every claim) and AGENT_MANAGER_NODE_PIPELINE_DENY names projects that stay on wok (agent-manager src/node-pipeline-dirs.js; the overseer reads the same resolver). Go-live is a drop-in `~/.config/systemd/user/am-node-registry.service.d/pipelines-all.conf` plus the same two lines in ~/.config/pipeline-ops/overseer.env, then ONE registry restart. Before go-live run `AGENT_MANAGER_NODE_PIPELINE_DIRS=all node src/node-pipeline-dirs.js` on wok: it lists per project whether a node can clone it (a github https origin); a project whose origin is a local bare repo or missing must be on the deny list, then `git ls-remote` each remote from the node to prove its credentials.
- 2026-12-11: a merged pipeline-ops overseer change is NOT live until its long-running drain restarts: the overseer drain (bin/overseer-drain.js under flock, started days earlier) keeps old code and old env in memory, and the merge answers restartNeeded: []. After merging overseer or carry code, SIGTERM that one node pid (the trigger relaunches it) and check its start time; the first symptom of forgetting was the overseer still refusing a project the registry already served.

- 2026-12-11: ~/.config/pipeline-ops/overseer.env (and the other EnvironmentFile-style files) does NOT strip inline comments: `KEY=value   # note` keeps the note in the value. A trailing `# ALLREPOS` turned the list's last entry `all` into the literal text `all   # ALLREPOS...` and the overseer silently kept the old six-directory list for three hours. Put comments on their own line, then verify the RUNNING process (`tr '\0' '\n' < /proc/<pid>/environ`) and call the resolver with that environment before saying a setting is live. Also: nodeCarry checks the node's availability (paused, plan limit) BEFORE the pipeline-list check, so a 'plan limit' skip does not prove the list is right.
- 2026-12-29 (AMD rental terminal): Ollama serves ONE request at a time for the qwen35 / qwen35moe / qwen3next families whatever OLLAMA_NUM_PARALLEL says (server/sched.go, "not safe with num_parallel > 1"). Several small copies on several ports are fine; one LARGE model on a big card must run on vLLM, or most of the paid card sits idle.
- 2026-12-29: size a big model by its real file and its cache per token, both from the model's Hugging Face page (API `?blobs=true`, config.json): full-attention layers x key/value heads x head_dim x 2 x bytes. Ornith-1.5-122B: 133 GB at 8 bits and about 25 KB a token, so about 4 GB for a 160,000 token task.
- 2026-12-29: agent-manager src/llama-supervisor-server.js already turns Ollama calls into /v1/chat/completions calls; give it a stand-in supervisor that always says "loaded" and it fronts any OpenAI-style server, so lanes need no new protocol.
- 2026-12-29: a one-shot escalation lane borrows the address of a RUNNING gateway unit whose /api/tags lists the model (src/one-shot-lane.js gatewayUrl). A user unit named am-cloud-gateway<N>.service with an `Environment=CLOUD_PROVIDERS_PORT=<port>` line and a cloud lane entry on that port is found like any other. Model names there may hold only letters, digits and . _ : - (no slash).

## Automated
(none yet)
- 2026-12-29 (AMD rental terminal): before starting a paid machine measure the work it would get, not only its speed: escalations were 12 a day (about 2 lane hours), so a rented card would have stood idle, while 1,346 parked tasks passed the existing carry filter (`candidates` in pipeline-ops src/overseer-backlog-carry.js; read-only, seconds). Also check CPU here: tests and git of remote lanes run on this machine.
- 2027-01-01 (session a92df099): giving a second machine more projects for the merge checks. Its checker looks for a folder named like the primary's folder (not like the GitHub name) under `merge-check/repos/`, and uses a copy from the moment it is there. So clone into `merge-check/repos-off/` first (`git clone --reference-if-able <local copy> --dissociate`, seconds each), list which imports of the tests the machine lacks, and only then `mv` it into `repos/`. Packages go into that copy's own `.venv` (`python3 -m venv --system-site-packages`), because checks run with an empty home; add `.venv/` to `.git/info/exclude` when the repo does not ignore it.
- 2027-01-01 (session a92df099): do not switch on a repo that uses pytest and also has Node tests while pytest is missing there: a Python run that cannot start is ignored without a word and the check can pass (repair asked for). To try a new copy, send a real UNMERGED branch through `node.sh` on stdin and allow about five minutes; a merged commit answers `alreadyMerged` and runs no test.
- 2027-01-01 (session a92df099): a scan of import lines is not enough to say a copy is ready: it missed one package. LOAD every test file in a sealed box (`bwrap`, no network, `unittest.TestLoader().loadTestsFromName`, run nothing) and switch the copy on only at 0 load errors. A file that cannot load fails on the base too, so the merge check calls it "already failing" and a real fault in it would pass.
