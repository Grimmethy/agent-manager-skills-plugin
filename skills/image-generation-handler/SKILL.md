---
name: image-generation-handler
description: Run a queued picture batch from start to report - preflight (what is queued, time, which card can render), test pictures first, the render run, watching, release, labelling and contact sheets. Use when the owner says "run the queue", "batch process", "render the pictures", "run the image batch", or asks how a render is going.
parents: [ceo]
---

# Image generation handler

## Purpose
Owner, 2026-12-14: "We need an Image Generation Handler skill for running these batches and I'd like it filed and built before you batch process." One way to run whatever is waiting in PromptForge's job queue without surprising anyone: the owner says when, sees test pictures first, and gets a report. Entry: image-generation-handler-one-skill-that-runs-a-queued-picture-batch-safely-from-start-to-report. Filling the queue belongs to the skill that knows the subject (character-forge).

## Steps
Run the script as `python3 scripts/batch_run.py <command>` from this skill's folder.

1. **Preflight** (`preflight`, or `preflight --card <id>` when the owner named a card). It prints what is queued, the estimate, free disk and every reason a run cannot start. If it says a card cannot host, tell the owner that and stop: do not render on another card without asking. [stays manual: the choice of card is the owner's]
2. **Mark the test pictures urgent** (one per new subject; POST /api/jobs/<id>/edit {"priority":"urgent"}), then `preview`: everything else is held. [stays manual: judgement of what needs a test]
3. **Ask for the yes.** A run takes the graphics card: the local lanes and local chat replies pause until it ends. Never run without the owner's words for this run. [stays manual: the owner decides when]
4. **Run** with `start --hours <H> --owner-yes "<the owner's words>"`. Only PromptForge renders; never call ComfyUI. [automated by: image-generation-handler-one-skill-that-runs-a-queued-picture-batch-safely-from-start-to-report]
5. **Watch** with `status`; `stop` ends it after the picture in hand. [automated by: image-generation-handler-one-skill-that-runs-a-queued-picture-batch-safely-from-start-to-report]
6. **Show the test pictures** and wait. On a yes: `release`, then steps 3-5 for the rest. On a change: edit the held jobs, never delete a picture. [stays manual: the owner judges the art]
7. **After the run**: `status` shows Forge mode off and the pipeline back (if not, say so); `report` gives counts and failures; for character entries run the character-forge `label <slug>` and make contact sheets for the owner. [automated by: image-generation-handler-one-skill-that-runs-a-queued-picture-batch-safely-from-start-to-report]
8. **Rendering on a second card** (for example the P40) is refused by the broker today. [automated by: render-picture-batches-on-a-second-card-the-forge-session-can-run-on-the-p40-vm]

## Scripts
- `scripts/batch_run.py preflight|preview|start|status|stop|release|report`. PROMPTFORGE_URL and AGENT_MANAGER_URL override the local defaults. The ids held by `preview` are kept in ~/.local/state/image-generation-handler/held.json so `release` puts back only those.

## Learned
- 2026-12-14: created from the owner's request. Jobs carry their own destination, so pictures link to their entry as they are made; a render run is PromptForge's "Run queue" (Forge mode pauses the pipeline and unloads the local model).
- 2026-12-14: every render run records setup, teardown, model and LoRA swaps and each picture (PromptForge `python3 -m scripts.jobs times`, once the change merges): give the owner those numbers in step 7's report.
- 2026-12-14: review and merge use a local model on the main card, so build and merge anything the run depends on BEFORE starting it. POST /api/jobs/window only records a booking; nothing else honours it.
- 2026-12-14: the served PromptForge can be a hand branch behind master; check `readlink /proc/<server pid>/cwd`. Forge mode is refused while disk pressure (io some avg10) is 50% or more, and the pipeline's own loops can hold it there: the refusal changes nothing; wait for a calm moment, never kill pipeline processes.
- 2026-12-14: never start ComfyUI outside a render session while the pipeline runs: a lane reclaims the card and kills it the moment it answers. A cold ComfyUI start on a busy drive can exceed the 300 s limit (Forge mode then rolls back); the next attempt has the files cached. Start the supervisor directly (`python3 -m scripts.jobs.window_run --hours H` from the up-to-date promptforge checkout) only when the served PromptForge is behind.
- 2026-12-14: first real run: cold ComfyUI start ~18 min and first model load ~16 min on a busy HDD, then 8.1 s a picture (SDXL 896x1152, 8 steps, 3090); the queue estimate (41 min for 814) was less than half the truth. Test pictures were worth it: the trees came out as animals. When Forge mode's 50% disk gate cannot be met, the CLI runner `python -m scripts.jobs run` takes the GPU session itself (no pipeline pause); use it only under the owner's 80% limit and say so.
- 2026-12-14: owner settings: SDXL at 30 steps, LoRA weights 0.5-0.8. Blotches: read the PNG's embedded workflow before blaming a setting (that day: no LoRA, 8 steps). Job fields like steps cannot be edited: remove and re-add. A test round goes to a copy-dir destination so it does not take character slots. The owner likes the sticker border and ornate frames; frames are to be their own series.
- 2026-12-14: a cold ComfyUI start on a busy HDD took 23 min: `/api/gpu/acquire` answers 503 after 300 s but ComfyUI keeps loading; poll :8188/system_stats and acquire again the moment it answers (ComfyUI with no session is killed for the pipeline). Check disk pressure again after that wait, it had risen past the limit. When the owner says run later: release the session, stop any waiter, hold the queued jobs.
- 2026-12-26 (session 269144034009): `start` can time out after 60 s with the run NOT started. Do not send it again: read GET /api/jobs/run (an old `started_at` means no new run), the GPU status, the ComfyUI process and /proc/pressure/io first. Here disk pressure went from 16% at preflight to 95% during the cold start, and ComfyUI was gone afterwards. `status` prints the LAST run, so compare its started_at with now before reading "done".
- 2026-12-26: 814 jobs from 2026-12-14 are still held on purpose: never release or remove them for another batch.
- 2026-12-26 (session 269144034009): a start refused with 409 exactly 300 s after ComfyUI was launched is PromptForge's own copy of the start code (server/core/comfy_proc.py), which counts from the launch; the GPU broker's copy counts from the last log growth. ComfyUI keeps loading without a session, so a background job that waits for :8188 to answer AND io some avg10 under 45, then runs `start` once, recovers the run. Read the PromptForge plugin log for the POST /api/jobs/run line: it is written only when the request ends.
- 2026-12-26 (session 269144034009): taking the render session early (acquire within 2 s of :8188 answering, then heartbeats) does keep a lane from stopping ComfyUI, but it does not calm the disk: with the session held 15 minutes, io some avg10 stayed at 98% and nothing rendered. Holding the card only idles the local model. Before a second attempt measure the disk (system-optimization) and look for a one-off reader; do not hold the session for longer than a few minutes waiting for calm.
- 2026-12-26 (session 269144034009): the switch that worked with the owner's yes to pause: tell the local terminals (SendMessage), POST /api/pause/node with a ttl, then `AGENT_MANAGER_STOP_GRACE_SEC=1500 scripts/stop.sh --keep-dashboard --keep-plugins` (the default 90 s force-kills a merge or push), acquire once io avg10 and avg60 are under 45, `python -m scripts.jobs run --requester <name>`, release. Never gate the stop on "no merge process": another terminal's wait loop matches for ever. Restart with POST /api/pipeline/start using path, includeApply and skipPush saved from /api/pipeline/status before the stop, then /api/resume/node; the lanes come up only after the local model has loaded. PromptForge's Start is the owner's one button for all of this: fix it, do not propose another.
- 2026-12-26: look at the first eight pictures while the runner is going: it re-reads the queue before each job, so urgent test jobs run next and waiting jobs can be edited in place (positive, negative, purpose, priority). 72 pictures took 20 minutes at 12 s each (30 steps, 3090).

## Automated
(none yet)
