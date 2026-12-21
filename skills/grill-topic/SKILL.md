---
name: grill-topic
description: Grill the owner on a plan, goal or idea - rounds of numbered questions with recommended answers a "yes" accepts, layered from CEO to roles, decisions saved as they are made. Use when the owner says "grill me", "grill-topic", "topic grill", "let's plan this", "think this through with me", or asks for a planning session. Use this instead of the third-party grill-me/grilling skills, which cannot be updated.
parents: [ceo]
---

# Grill topic

## Purpose
Owner, 2026-12-12: "We use it way too often to be unable to make edits as we learn." This is our own, editable version of the plugin `grilling` skill (design tree, frontier, rounds, recommended answers), with what our past grills taught. Every grill adds to it.

## Start
- Run once per grill, on the grill-start event: `python3 scripts/skill_usage_log.py pending grill-topic` (poll-ok: one-shot read on the grill-start event, not a loop or timer). It prints the grill_ids that loaded this skill and have no outcome record.
- For each pending grill_id: append an outcome with `python3 scripts/skill_usage_log.py append '{"grill_id":"<id>","skill":"grill-topic","event":"outcome","status":"skipped","added_lines":0,"dedup_of":null,"ts":"<ISO 8601 UTC>"}'`, tell the owner which grill has no update, and run step 16 on that grill's saved round file (step 9) if its lessons are still there. Never rewrite the log file.
- If `pending` exits non-zero, print `Skill update: log not written (<reason>)` and continue the grill.
- This reminder is advisory. It never gates this grill's lesson save or its outcome record.
- Then record this grill as loaded: `python3 scripts/skill_usage_log.py append '{"grill_id":"<this grill's id>","skill":"grill-topic","event":"loaded","status":"skipped","added_lines":0,"dedup_of":null,"ts":"<ISO 8601 UTC>"}'`.

## Steps

1. **Look up the facts before round 1**: what exists in code, what is actually running (built is not running), filed entries and open queue tasks. State them. Never ask the owner for a fact you can find. While a lookup runs, ask the questions that do not depend on it. [stays manual: judgement about what matters] [claude-only: Agent; fallback: look the facts up between rounds]
2. **Say what already exists**: search Feature Forge and the open queues, name what matched. [automated by: before-a-new-feature-is-created-feature-forge-shows-the-existing-features-and-open-tasks-that-look-like-it-and-search-finds-entries-by-any-of-the-words]
3. **Ask in rounds** of 3 to 8 numbered questions in plain words, each with a recommended answer worded so "yes" accepts it. Ask only questions that no open answer depends on. Format per question: title, question, "➡️" recommendation. [stays manual: the questions are the work]
4. **Recommend the fullest coherent answer**, not a narrowed or temporary one. At goal level ask nothing about phasing or implementation; break down afterwards. [stays manual: judgement]
5. **Invent no numbers**: no cap, limit, expiry, threshold or duration in a recommendation unless the owner or the code gave it. If one seems needed, ask it as a question. [stays manual: judgement]
6. **Default recommendations**: a trigger on the event that changes state, not a scheduled check; a new automatic behaviour off until it has run dry cleanly 3 times; reversible, never delete; local model first, escalate and then fix why it failed; premium when it blocks work; reuse or unify before adding a system. [stays manual: the owner may change any of them]
7. **Cover in every plan**: failure states and who responds; where the owner sees it, at 375 px; what the end user sees; privacy and who may command it; how it is stopped; how merged code goes live; which repo; what "stage 1 done" means and how it is proven. [automated by: grill-agent-a-feature-s-grill-runs-as-five-focused-stages-on-opus-and-learns-from-the-owner-s-answers]
8. **Answer pushback**: when the owner answers with a question or their own design, answer it, restate the decision, confirm, and record their version and short words. [stays manual: conversation]
9. **Save every round at once** to `{WORK}/design-<topic>-<date>.md`, with a "resume here" line, owner answers marked apart from session ones. [automated by: grill-agent-a-feature-s-grill-runs-as-five-focused-stages-on-opus-and-learns-from-the-owner-s-answers]
10. **Layer a big plan**: the CEO round first, then one round per role with that role's standing questions, then a round that compares the role briefs and takes conflicts back up. A role may send a question up. Method and questions: the `ceo` skill's `layered-grill.md`. [automated by: skills-tab-on-the-dashboard-skills-nested-under-parents-each-step-marked-by-its-automation-state-dense-and-collapsible FF-10]
11. **In role rounds bring the owner only** doubts and money, outward-facing, delete or product choices; answer the rest from past decisions and principles and label it. [automated by: grill-bot-auto-grill-that-answers-as-the-owner]
12. **Plan the whole problem, then mark the stages** (principle P-23). Keep each filed request small enough that it never needs splitting mid-build. [stays manual: judgement]
13. **End with a one-page summary and get a yes** before anything is filed. Filing is a separate step: one entry per repo, linked, with the phone layout and failure states stated. [stays manual: the owner confirms]
14. **Do not start a grill unasked**, and do not press a feature's Grill button: filing records the request and stops. [stays manual: owner rule 2026-12-07]
15. **Come back after real runs**: the first run exposes questions no plan asked. [automated by: after-a-managed-piece-merges-check-it-is-wired-and-works-on-real-records-and-report-what-still-needs-a-switch]
16. **Skill update** (the last action of every grill, after the lessons are settled). The candidates are the lessons this grill taught, each one sentence in the Learned format. Then:
   a. **Dedup**: compare each candidate with the `## Learned` lines of this same skill. Normalise both by trimming, collapsing runs of whitespace to one space, lower-casing, and dropping the leading date and any `(session ...)` tag. A candidate that matches is `duplicate`, with `dedup_of` set to the full text of the matched Learned line. A match in another skill does not count.
   b. **Append** each remaining candidate under `## Learned` as `- <today's date>: <lesson>`. If none remain, add nothing and the status is `no-new-lessons`. `added_lines` is the number of lines appended.
   c. **Save** (only when lines were added): `python3 scripts/skill_commit.py grill-topic -m "<what changed>"`. A zero exit is `updated`. A non-zero exit is `refused:<reason>`, where the reason is its first error line. The edit stays in the working tree; do not revert it.
   d. **Log** one outcome record with `python3 scripts/skill_usage_log.py append '<json>'`, holding `grill_id` (this grill's id), `skill` `grill-topic`, `event` `outcome`, `status`, `added_lines`, `dedup_of` (or null) and `ts` (ISO 8601 UTC). The script writes one line and never rewrites the file. If it exits non-zero, do not create the file and do not retry.
   e. **Final message**: end with exactly one of these lines, using this precedence: a refused commit gives `Skill update: refused (<reason>)`; a failed log write gives `Skill update: log not written (<reason>)`; no new lessons (or only duplicates) gives `Skill update: no new lessons`; otherwise `Skill update: <what was added>`.
   [automated by: grill-topic-a-managed-skill-for-grilling-the-owner-edited-as-we-learn-and-distilled-from-the-past-grills FF-3]

## Automated
- Skill update (step 16): runs as the last action of every grill. The pending reminder in ## Start is the automated check that catches a grill whose update was skipped.

## Scripts
None.

## Learned
- 2026-12-14 (session 448952a0): written from `{WORK}/grill-patterns-2026-12-14.md` (23 design documents and 15 hand grill records). About 9 in 10 marked recommendations were accepted; the changes mostly widened scope, rejected cautious or temporary options and removed invented limits. Questions most often added later: failure states, visibility and privacy, what the end user sees.
- 2026-12-14: a hand grill usually ran 3 to 5 rounds; the built-in panel grill mostly ran one, and failed on grounding (wrong repo, contradicting recorded decisions, invented caps).
- 2026-12-14: steps 2, 7 and 9 point at entries that may already be merged; none is verified live for session grills, so no step is trimmed yet.
- 2026-12-14 (session 94ddf622): name no internal part (a bot, a queue, a background job) without one sentence on what it does; the owner asked what options and parts meant before answering. When offering two options, explain both first.
- 2026-12-14 (session 94ddf622): when the owner worries about scale, measure it from the records (merges, hand touches, run time) and show the estimate with its assumption. Say so when a new fact or answer overturns an earlier recommendation.
- 2026-12-14 (session 94ddf622): owner asked whether a grilled topic waits in limbo until they look again. End every grill by saying where it goes, what moves it next and who is told when; a design note alone moves nothing.
- 2026-12-14 (session 94ddf622): before recommending that the owner switch on a bot or feature, read its real hit rate from its records. The question answerer was recommended as letting work resume; in trial it had answered 6 of 75.
- 2026-12-14 (session 94ddf622): grilling a concern that came from a newsletter: the step 1 lookup (mail history, memory, repos) showed the shop existed and a tool for it was already built, which changed every question; re-read the source mail for any deadline before repeating it.
- 2026-12-20: before asking about a term the owner used (here 'background workers'), say which running thing you take it to mean; a round was built on queued tasks when the owner meant the helper agents a terminal starts. The owner's own design usually replaces a recommendation about their own role (their input is an interjection; the default goes up the chain so nothing waits on a person).

## Automated
Skill update
- 2026-12-15 (session 42bb24e0): a full layered grill of a CEO concern took six role rounds and a return round; before round 1 compute the rates you will need (here hub splits per day and an estimate of tasks entering) because the owner asks for them mid-grill and a missing denominator becomes its own task. Put the cost of an owner's earlier answer in the next round when it changes a gate (the gate would go live after one more clean run); the owner accepted the lower bar on purpose ('it's better than the standard'). Role rounds that do not apply (CustomerService, Shopkeeper) are skipped with one sentence; Accountant joins when a cloud model costs money.
- 2026-12-16: a self-answered orientation grill (the session asks, then answers from the repo, the running process, stored data, the open queue and a boxed test run) found more than asking would: a stale README, red tests on main and tests that hit a live service. Run the unit tests boxed and read the failure reasons, and count the project's open queue by state, before writing the weak-point list.
- 2026-12-16: a grill that changes how the professions work ends in concerns, not Feature Forge entries: one concern per profession (each says how that profession handles the change and files its own entries; the CEO concern holds what belongs to no other profession), filed through the Profession Concerns tab and handed to each role. Do not file entries from the grill itself.
- 2026-12-16: ground a "what must reach parity" question in measured use: count tool names in the owner's recent terminal transcripts (named project folder, last 7 days) and set them against what the app offers; the owner then asked to also investigate tools never used.
- 2026-12-16: when the owner's answer adds a whole new branch (sharing chats with friends), ask one more round on that branch before the summary; when an owner skips a question, re-ask it in the next round with the same recommendation instead of assuming yes.
- 2026-12-18 (session 446f4d77): `scripts/skill_usage_log.py` does not exist in the skill folder, so the Start and step 16 log writes fail with 'No such file': say `Skill update: log not written (script missing)` and continue (friction candidate). For a sensitive-people topic (hardship, trauma) the owner's pattern: keep their own tone for names, make the system flag and the OWNER decide each invite before any automatic action, no material help promised until it exists, and add the safety protocol and local-model-only privacy as standing questions.
- 2026-12-19 (workers-tab terminal): when the owner says something was already removed or moved, check the running processes before designing on it, and say plainly when it is not so. Put the whole design summary under the last round of questions, so one 'yes' covers both. When an answer changes a safety-like setting (who may mark critical), update the skills that tell sessions to do the old thing.
- 2026-12-19: before round 1 check whether the thing to be measured or tracked exists yet; here nothing stored a profession's links, which made 'build storage and tracking together' the plan.
- 2026-12-19: when the owner wants to study old course material and fill gaps, check the source repos for worked-answer branches and read the licence before naming other people's copies.
- 2026-12-19: for a 'how deep should it go' question, count the real items first (repos, files, biggest folder); the counts turn a preferred number into a testable rule and expose the next question (page size).
- 2026-12-20 (session 94ddf622): when the owner describes a big idea in chat and says it must be grilled, run this session grill (not the Feature Forge Grill button): write the request and the looked-up facts to a design document first, then round 1 as 8 numbered questions with recommended answers. A request to bypass another app's protection (screenshot blocking, screenshot detection) is a product choice with a third-party privacy side: put it to the owner as its own question with a recommendation, never accept it inside a bundled 'yes'.
- 2026-12-21 (session 94ddf622): a grill about changing a model setup (placement, size, tuning) anchors its quality gate on the system's own first-try pass rate and starts with a baseline: run the unchanged model twice on the same replayed cases to get the run-to-run variance a real loss must exceed; measure time lost as well as how often a miss happens. Look up first what is resident on each card and what a measuring session pauses, because it needs the owner's go per window.
- 2026-12-21: when a web check shows an earlier statement of mine was too strong, correct it in the design record and in the public channel where it was posted before continuing the grill.
