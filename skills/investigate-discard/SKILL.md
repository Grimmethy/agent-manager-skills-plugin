---
name: investigate-discard
description: Investigate WHY a branch ended up discarded or discard-bound in Agent Manager - trace it from the unmerged agent/* branch back to the task that made it, the stage that failed, and what happened to the work around it - then label a root cause and append a case to the grill-bot's case ledger. Use when the owner says "investigate this discard", "why did this get discarded", "look into the discards pool", or when walking the grill-bot review screen and a hold looks like a dead end. Read-only: it never discards, deletes, merges or edits a task record.
parents: [Developer]
---

# Investigate a discard

The owner holds the discards pool ON PURPOSE (2026-11-23): discards are evidence of how the system fails. This skill is the
first, manual version of a future loop. One run investigates ONE branch and ends with a labelled case that the grill-bot is
calibrated on, so the same failure is caught the first time next time.

## Hard rules
- Read-only. Never press the dashboard's Discard, never delete a branch, never edit or move a task record, never call a mutating route.
  (The dashboard Discard deletes the remote ref and archives the task; it is the owner's.)
- Every claim in the verdict must come from something you read in this run (a file, a git result, a record field). Say "unconfirmed" otherwise.
- One branch, one case. Do not write a root cause you could not support with a sentence of evidence.

## Steps
1. **Gather the dossier** (read-only, about 1 s):
   `python3 ~/.claude/skills/investigate-discard/scripts/gather_discard.py --project <label or repo root> --branch <agent/...>`
   Add `--json` for the full object. It prints: ahead/behind and tip date, commits and files, whether a test is touched, whether a commit
   message claims a test the diff lacks, added symbols that no other file uses (inert candidates), same-problem sibling branches, the task
   chain (the branch's task or hub record, its history tail, its pieces and their phases, any archive/retire reason), originals this task
   replaced, the Needs-Work ledger tail and the judge fact pack.
2. **Read the code that matters** (the diff of the 1-3 files that carry the change; `git -C <repo> show origin/<branch>:<file>`), and check what
   calls it on the branch and on main. The dossier's unused-symbol list is a lead, not a conclusion.
3. **Trace the chain in this order:** where the task came from (`raisedFrom`, `source`, audit or brain dump) -> why a branch exists (a built piece,
   a redo) -> which stage stopped (blocked piece, apply failure, retired hub, failing check) -> what the system did next (archived siblings, a
   discard verdict on an original because a replacement existed) -> whether the fix exists anywhere now (siblings, main, the replaced original).
4. **Pick ONE root-cause class** from `scripts/append_case.py` ROOT_CAUSES (redo-hub-retired-partial, inert-addition, failed-check-stale,
   duplicate-of-sibling, rival-conflict, claimed-test-missing, superseded-by-merged, partial-multi-site-policy, other). Add the signal names that were true
   (for example `unused-added-symbol`, `hub-retired`, `claimed-test-missing`, `sibling-same-problem`, `stale-evidence`).
5. **Write the verdict to the owner** in this shape: what the branch is; how it came to exist; why it is a dead end; whether the underlying
   problem still exists; the root-cause class; what the grill-bot should have known up front (the fact, and where it was stored).
6. **Append the case:**
   `python3 ~/.claude/skills/investigate-discard/scripts/append_case.py --project <label> --branch <b> --sha <40 hex> --root-cause <class> --signal ... --owner-decision <discard|merge|other> --bot-verdict <merge|discard|none> --evidence "<one sentence a reader can check>"`
   The default ledger is `features/grill-bot-auto-grill-that-answers-as-the-owner/discard-cases.jsonl` in the feature-forge repo (`--dry-run` shows the row).
7. **Offer, do not do:** a replacement task for the real fix, or a friction task for the process gap. Ask first.

## Becoming a loop (later)
The steps are the loop's stages: gather (script) -> read (model) -> classify (closed list) -> append (script). Keep the closed list small; a new class is
added in `ROOT_CAUSES` first. Cases feed the grill-bot: each class that can be detected before the owner sees a hold becomes a dossier field and a
hard check in the bot (see the Feature Forge entries for the dossier and the hard checks).

## Worked examples (2026-11-23)
- pf-admin-ui `redo-ac-6/7/16` and agent-manager HUB0698 re-roll: class `redo-hub-retired-partial`. A scan made overlapping tasks, each marked needs-work for no test,
  each replaced by a Redo hub (helper / test / wire-in); a later piece blocked, the hub was retired after 2 automatic attempts, the early helper piece stayed on a
  branch with no callers, and the original (which had the wiring) was given a discard verdict because a replacement existed.
