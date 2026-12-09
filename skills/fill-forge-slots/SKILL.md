---
name: fill-forge-slots
description: Fill the image slots of every entry in the library forges (CharacterForge now; ObjectForge and SettingForge after they get linking) with generated pictures, breadth first, through PromptForge, linked as they come out for the owner to rank and delete. Use when the owner says "fill the slots", "run the image batch", "generate the library images", or asks to monitor, resume or report on such a run. v1 is the operator's manual for the current scripts; it becomes an Agent Manager loop later (see "Becoming a loop").
---

# Fill forge slots

Owner decisions (2026-11-12, grill-me): the owner ranks and deletes; **this process never rejects, flags, holds back or deletes a picture**. Every picture is linked to its entry the moment it is generated, verdict `needs-work`, for the owner to rank. There is no safety look and no hold step in the process: the owner is the review. Models are used only to propose new variations (and only after the owner approves them), never to judge pictures. Generation text keeps the standard no-nudity negatives as a default setting (`NEG_EXTRA` in the script; the owner can edit it).

## What it does
For round r = 1..10, for every renderable entry (Hooble and Lucky first, then alphabetical), for each of the 8 roles (neutral-reference, pose, action, expression, outfit, cameo-variant, storyboard-still, other) whose slot count is below r: one picture through PromptForge `/api/generate`, then linked through CharacterForge `POST /api/characters/<slug>/images`. Breadth first, so stopping at any moment leaves every entry balanced. Resumable: slot counts come from the forge itself. Default target 10 per role (CharacterForge's cap); an entry may carry a lower target.

## Where things are (v1)
- Characters: `{MODEL_CACHE}/forge-batches/fill_character_slots.py` (run with the PromptForge venv python; needs Pillow). Variation banks are inside it (10 per role, rotated per entry by a hash of the slug); they move to `data/slot-banks/<forge>.json` in the PromptForge repo when the engine task lands.
- Objects: `{REPOS}/objectforge/scripts/batch_generate.py` with the wanted lists in `{REPOS}/objectforge/lists/*.md` and `lists/priority.txt` (generate first). ObjectForge has no entries or linking yet, so images stay in the PromptForge gallery with a manifest.
- State: `~/.local/share/forge-batches/characters.jsonl` (one row per picture), `characters.log`, `characters.pid`; objects use `~/.local/share/objectforge/manifest.jsonl`.
- Forge rule: generate only through PromptForge (:7430), link only through the forge's own API (CharacterForge :7433). Never call ComfyUI directly.

## Before a run (the owner triggers every run; there is no schedule)
1. The GPU is shared: Forge family and the pipeline's local models never run together. Check `headroom status` (heavy profile). A run uses about 9 GB of RAM on top of the machine's resting use: the P40 VM (`virsh -c qemu:///system domstate p40-passthrough`) must be shut off and the pipeline's 3090 lane yielded. Until "Forge mode" exists (task filed), do it by hand: stop the pipeline (dashboard stop route), stop the drains, `ollama stop` every resident model, shut the P40 VM down gracefully. Say what you stopped; the owner decides.
2. Take the GPU session: `POST :7430/api/gpu/acquire {"owner":"fill-forge-slots"}`; it evicts Ollama models and starts ComfyUI. It lasts up to 4 hours; the script re-acquires on an error.
3. Dry run first: `... fill_character_slots.py --round-from 1 --round-to 1 --dry-run` prints what it would make.

## Run
`nohup ionice -c2 -n7 nice -n 5 <pf venv python> -I fill_character_slots.py >> characters.log 2>&1 & echo $! > characters.pid`. Options: `--slugs a,b`, `--round-from/--round-to`, `--limit N`. About 6 to 9 seconds a picture on the 3090 (about 7 a minute).

## Monitor
Arm a Monitor (30 minutes max, re-arm on expiry) that prints every 10 minutes: rows, errors, MemAvailable, io pressure, last log line, and `BATCH STOPPED` when the pid is gone. Read the pid from `characters.pid` at start, so after a restart arm a new monitor (the old one reports the old pid as stopped: that is not a real stop). Every few rounds build a contact sheet of the newest pictures for the owner's audit. **Never `pkill -f <pattern>`**: the pattern matches the shell running the command and kills it (it did, twice). Kill by pid from the pidfile.

## Rules learned (do not relearn)
- CharacterForge's list endpoint has no `keywords`: fetch each entry's detail before deciding it is renderable.
- `default_outfit` can have 5 entries; accept 4 or more (only the first four select the outfit). Entries whose canon text names no clothing rely on it; also add a plain "fully clothed" backstop for human-form entries with no clothing words and no outfit.
- Use PromptForge `source: custom` with the entry's own keywords for pose/action/expression/outfit/storyboard/other (preset `expression: ""` adds "neutral expression, calm face" which kills the expression slot: use `expression: "none"`); for the outfit role strip the canon clothing tags first, for the expression role strip the canon face tags.
- Weight the role words, for example `(waving:1.3)`, or the canon text drowns them.
- Do not put "skirt" or any garment in a generic backstop: it changes every character's canon outfit.
- Linked images count rejected ones too (cap 10 per role including any flagged), and a replace keeps the slot.
- 3 failures in a row stop the run (nothing piles up); the light headroom gate (`headroom check --profile light`) is checked before every picture.

## Storage and pruning (decided 2026-11-12)
- Removing a picture in a library forge deletes its library copy into `.trash`, purged after 1 day (replaced pictures too). The owner removes; this process never does.
- The PromptForge gallery is a working area: every picture in it is swept 7 days after creation with no hold, except pictures saved to the PromptForge Library tab and pictures another forge's record references (those are moved into the Library automatically). The sweep stays OFF until the owner has reviewed a dry-run list and switched it on. Disk numbers: about 1.5 MB per picture; characters are stored twice (gallery plus linked copy).

## Report at the end of a run
Rows made, errors, seconds per picture, slots still open per forge, disk used, contact sheets of each entry's new pictures. Then release the GPU session (`POST :7430/api/gpu/release`), and tell the owner what is stopped so they can restart it (pipeline, drains, P40 VM). Do not restart anything the owner has not asked you to.

## Becoming a loop (later, not now)
Build it with `am-loop-builder` after the engine lives in the PromptForge repo (task filed): scope = one picture per tick; closed outcomes LINKED, SKIP-FULL, RETRY; a model only to propose new bank variations (phase A, before the GPU session; image generation, phase B, uses no model); the owner triggers runs; the loop writes a per-run summary and a Workers-tab heartbeat; it is controlled by the pipeline's stop and the central watchdog like every other loop (see the Forge mode and drain-stop tasks).
