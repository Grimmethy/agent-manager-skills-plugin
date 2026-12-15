---
name: worker-tuning
description: Make a new or changed worker's model answers right before trusting them - write the question and the answers down, check what the model is shown, keep real cases with agreed answers, judge five at a time and show the owner, log each fault by kind, fix one cause, rerun the same cases. Use when a worker or lane that asks a model to judge something is new, gives odd or one-sided answers, has its prompt, answer list or evidence changed, or the owner says "tune the worker", "lane tuning", "why is it answering that", "check its answers".
parents: [am-loop-builder]
---

# Worker tuning

## Purpose
Owner, 2026-12-14: "It seems like every time we try to tune a new worker type there's always a huge slew of issues that come up. Are we tracking that properly?" They were not: no skill covered it, no worker ledger said whether a decision was right, and faults were found one at a time after long runs. This skill is the hand-run way to tune a worker and to keep the record. `am-loop-builder` builds and wires the worker; this one makes its answers right.

## Steps
1. **Write the judgement down.** The one question, every answer with a definition (include the answer for "this should not have come up" and "not enough evidence"), what counts as proof, what the model is shown, and what it may never decide or do. Include the harmless answers (hold, not a question): with only the two action answers the model picks one of them. An answer the model has no place for will be forced into another one. [stays manual: the judgement is what is being decided]
2. **Read five evidence packs before any model call.** Is what each answer needs really in there? Is there anything written after the event being judged (later decisions, later edits, the current state of a record)? Would a person reach the answer from this text alone? Every fact the checker uses must be in what the model sees. Something that could not be looked up is shown as unknown, never as none or zero. Lists are labelled and say when they are cut. [stays manual: a person checking what the model will see]
3. **Check the plumbing before judging quality.** A run finishes; one real call succeeds (green tests with a stand-in model prove nothing about the model name, the address or the real record fields); the rules file named in the settings is the one actually loaded; the context size matches the other callers so the model is not reloaded; the temperature is 0, or one answer per case means little; a cold start or a long wait for the GPU does not end it, and a call that never ran is retried or counted apart, never stored as an answer; records are read once; the trigger's heartbeat moves; the off switch stops it mid-run; a changed prompt really asks again (stored replies and stored verdicts). [stays manual: per am-loop-builder section 3]
4. **Keep real cases with agreed answers.** About 20 real records, more than one per answer where they exist, each with the right answer and the line that proves it. Propose answers; the owner agrees them five at a time. They check our own changes: they are not a comparison between models and not a pass mark for going live. Where a right answer is a matter of wording, keep a check instead of an answer (a required or forbidden pattern, a figure that must come from the data). Cases used to write the prompt or rules are marked as such: passing them proves little. [automated by: yield-loop-find-why-tasks-fail-on-the-first-build-fix-the-source-check-it-worked FF-9]
5. **Judge five, stop, show.** A run asks five new records and holds. Read each record yourself (when an answer is wrong, read what the model was given before blaming it). Look at how the answers are spread: one answer almost every time is a fault until shown otherwise. Then show the owner: the case, the answer, the quoted line, and whether you agree and why. Go on only when told. (The yield worker does this with `YIELD_BATCH=5`; a new worker gets the same kind of setting.) [stays manual: the owner reads the batch, instruction 2026-12-14]
6. **Sort each fault by kind, then fix one cause.** Evidence (missing, or from later), question (unclear or undefined), answers (one is missing or two overlap), checker (accepts a non-proof, rejects a real one), plumbing, model (the local model still fails with all of the above right: escalate that case, then find out why it failed). Prefer a code check to another line in the prompt: compare quotes, figures, ids and names in code, and use a stricter proof for an answer that cannot be undone. The model's own confidence or citations do not show it is right. Fix the cause in code; carry it. Log it. A check that refuses a right answer is a fault too. [stays manual: diagnosis]
7. **Rerun the same cases after every fix,** plus five new ones. Record right, rejected and wrong, before and after. A fix that breaks an earlier case is not done. [automated by: yield-loop-find-why-tasks-fail-on-the-first-build-fix-the-source-check-it-worked FF-9]
8. **Stop, then dry run.** Stop tuning when a batch shows no fault you can name a fix for, and write down what is still wrong. Then the worker's dry run as am-loop-builder says (3 clean runs). A clean run means no errors, not right answers: that is what steps 4 to 7 are for. [stays manual: the judgement to stop is the owner's and the session's]
9. **Keep watching after it is live.** A decision that was undone or found wrong goes in the log and joins the cases. [automated by: yield-loop-find-why-tasks-fail-on-the-first-build-fix-the-source-check-it-worked FF-10]

## Where the lessons come from
The grill bot and Ask Cletus, read on 2026-12-14; details in `logs/grill-bot.md` and `logs/cletus.md`. Reuse before building: Cletus' scenario file and check engine (the chat plugin's `cletus_adversarial/`), and the grill bot's answer parser, outcome labelling, per-check off/advisory/enforce switch and review screen.

## The log
One file per worker: `logs/<worker>.md`. One line per fault: date, kind (from step 6), what was seen, the fix (commit), the result on the same cases. Read the logs of earlier workers before tuning a new one: most faults repeat. Save with the skill (`skill_commit.py worker-tuning`). No private data: record ids and counts, not task text from clients.

## Scripts
None yet: the case runner is filed (step 4).

## Learned
- 2026-12-14 (session 42bb24e0): created after tuning the first-build yield worker; its log is `logs/yield.md`. Most of its faults were visible in five records, and were found instead after runs that took hours.
- 2026-12-14 (session cb40d18d): owner: this skill applies to any worker tuning a job needs, not only when asked by name. A model-asking step needs steps 1 and 2 BEFORE it is merged: the hub cause step shipped on made-up test records, and its first five real packs showed it could not be judged (`logs/hub-splits.md`).
- 2026-12-14 (session 448952a0, Cletus in Discord): a chat bot recites background notes that read like the answer (third person, finished prose), even with a 'your own words' line in its voice file. Write notes in the voice the reply should have (we/you), and check every leftover 'the owner' before the rerun. Keep a copy of each prompt file before editing it (.history/). Ask the owner which style points are faults: they like bulleted lists.
- 2026-12-14 (session 448952a0): rerunning the same questions in a live chat does not test a fix to what the model is shown: its own earlier answers are in the history and it repeats them word for word. Rerun cases with the history left out, then check once live.

## Automated
(none yet)
