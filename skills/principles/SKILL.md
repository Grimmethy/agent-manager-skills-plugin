---
name: principles
description: The owner's base rules for building software, numbered P-1.. so plans and reviews can cite them. Read it before planning or reviewing any work in any project, and answer every principle that applies in the plan's "Principles" section. Use when planning a task, writing a plan stage, reviewing a diff, starting a new project or repo, or when the owner says "principles", "base expectations", "our rules", "build it right the first time".
parents: [Developer]
---

# Principles

**Status: APPROVED by the owner 2026-12-09 (all 21; P-22 to P-24 added by the owner since). Binding: plans answer them and reviews check them.**

## Purpose
Owner, 2026-12-09: "an indexed principles file that established sort of base expectations ... Triggers over polls; What languages to prefer; Write code right the first time rather than fixing it; Other rules we've established over our time building this." And: "build it right and we don't have to fix it." This skill is for agents across all future projects (decision P1). Each principle has: the rule, why (owner's words and date), the plan question a plan must answer, the review check a reviewer applies, and its source. Design doc: {WORK}/design-principles-2026-12-09.md.

## How to use (steps)
1. **Planning:** read every principle. In the plan, write a "Principles" section: for each one that applies, its number and the answer to its plan question. Skip the ones that do not apply. [automated by: principles-skill-and-plan-time-checks FF (plan section item)]
2. **Reviewing:** for each principle the plan cites, and each one the diff obviously touches, apply its review check. A broken principle is needs-work, naming the P-number. [automated by: principles-skill-and-plan-time-checks FF (review check item)]
3. **New rule:** when the owner states a new base rule, add it here as the next number (never renumber), with the quote and date. [stays manual: the owner's rules are worded by the session that heard them]

## The principles

## P-1 Triggers over polls
React to events; do not run timers that check whether something changed.
Work should start because something happened, not because a timer went off and checked. A poll re-reads state again and again to find out whether anything changed; most of the time nothing did, and the reads still cost disk, CPU and wake-ups. Done wrong, it looks like the old watchdog tick: measured on 2026-10-31, every tick started 31 separate scripts that mostly re-read queue folders, the shared disk sat at 100% busy moving about 7 MB/s, and one sweep polled all 32 pool projects on every tick. Done right, the thing that changes state emits an event and the listener reacts once: the 2026-12-09 cloud-dependency design records each cloud-model call as an event as it happens, after the owner turned down a weekly test drill because it was a poll. Triggers also make P-4 easier, because the place that emits the event is the natural place to name who responds.
- Why: owner 2026-10-31, standing design principle "build triggers/events, not polls".
- Plan question: what event starts this work, and who emits it?
- Review check: no new setInterval/sleep loop/cron that checks for change; a poll that is truly needed names why no event exists.
- Source: ADR-0024 triggers-not-polls; memory feedback-triggers-over-polls.

## P-2 Prefer Rust and lower-level languages
New code prefers Rust where it is feasible; existing code moves down step by step.
Pick the lowest-level language that can sensibly do the job, and lean to Rust for new code. The owner sees this the same way as task atomization: just as tasks are broken down until a small model can do them, code should keep moving down towards what the machine runs, so it is faster, smaller and easier to reason about. In practice a new module is written in Rust unless there is a stated reason not to (for example it is a few lines added to an existing Python or Node file, or a library it must use exists only there). The WorldForge simulation core is the model case: it was chosen to be Rust from the start. Done wrong, a plan quietly writes a new service in a higher-level language because that is what the neighbouring files use, and never says why. Existing code is not rewritten all at once; it moves down one piece at a time, the same way P-11 breaks work down.
- Why: owner 2026-12-09: "I want to start pushing us towards rust and lower level languages ... similar to task atomization, we want to continually move towards machine code."
- Plan question: which language, and if not Rust (or lower), why?
- Review check: a new module in a higher-level language has its reason in the plan.
- Source: design-principles-2026-12-09 P3.

## P-3 Build it right the first time
Design the response, the visibility and the tests before the code, not as follow-up fixes.
Plan the whole job before writing code: how it fails, who sees its state, how it is tested, and how it is switched on live. Most follow-up fixes are things a plan could have named at the start. Done wrong, it looks like the missing-trigger sweep's own task filer on 2026-12-09: it filed findings but did not record the id of the task it created, so every pass filed the same findings again, 15 duplicate tasks had to be archived, and two more hand carries (the text field fix and the task-id fix) were needed before it worked. Done right, the plan's first draft already answers P-4 (failures), P-5 (visibility), P-16 (live wiring) and P-18 (tests), so nothing is left as "follow-up". If a plan still has an obvious first follow-up fix, that fix belongs in the plan.
- Why: owner 2026-12-08: "In the spirit of writing the code correctly the first time instead of cleaning up the mess afterwards"; 2026-12-09: "build it right and we don't have to fix it."
- Plan question: what would the first follow-up fix be, and why is it not in this plan?
- Review check: no "follow-up", "later" or "human follow-up" left for work the task asked for.
- Source: design-missing-trigger-sweep-2026-12-08 Q15.

## P-4 Every failure state has a response
Anything that can fail names who or what responds, and by when.
For every way the change can fail, say what notices the failure and what happens next: a retry, a task filed, a waiting state on the dashboard, or a person told. Writing a line to a log is not a response, because nobody reads that log until something else has already gone wrong. Done wrong, it looks like the live sweep's first findings on 2026-12-09: PromptForge's GPU-yield call had failed with HTTP 503 about 753 times and several plugin servers had lost their ports, and nothing in the system had reacted to any of it. Done right, the plan lists each failure state with its responder, the same way the sweep's response map does, and review sends back any new error path that has none. This is the principle the missing-trigger sweep enforces after the fact; P-3 asks you to do it before.
Every response also has a route up a chain of custody (owner 2026-12-21, after failed work sat until the owner asked about it): a failure with no next step that runs by itself goes, on the event that causes it, to the developer of that work (the entry's developer, else a general developer), who acts on it or passes it up with what was found; then the dev manager, then the CEO; it reaches the owner only for money, anything public, deletions or product choices. A role's turn that ends with no fix and no handoff passes the case up by itself, so silence cannot strand it; triggers only, no timers. A retry or upgrade already queued is not a break; a queued step that then does not run is. The plan names, for each failure, the event that catches it and who it goes to.
- Why: owner 2026-12-08: "We need every failure state to have a response and I'd much rather not have to go through and find them myself."
- Plan question: list the failure states this change adds and the response to each.
- Review check: a new error path, refusal or timeout with no response (log line alone is not a response), or with no named route up the chain, is needs-work.
- Source: design-missing-trigger-sweep-2026-12-08.

## P-5 State a person would ask about is visible, phone-first
Waiting, failed or stuck counts, and "since when", show in the UI at 375 px.
If the change creates something a person would ask about (how many are waiting, which ones failed, what is stuck and since when), the plan says where that shows on the dashboard, and it must work on a phone screen 375 px wide. The owner works almost entirely from a phone, so a view that needs a wide table, hover or right-click effectively does not exist. Done wrong, state lives only in a file: the invisible-information sweep scanned 318 state sources on 2026-12-07 and proposed a dashboard view for 61 of them because a person could not see them anywhere. Done right, the new ledger or queue arrives with its count, its "since when" and a link on the phone layout in the same change. Messages count too: a lane that says "site in use" when it actually paused for machine load (seen 2026-12-09) shows the wrong state.
- Why: owner 2026-12-08: "We need to start heavily focusing on making all of our apps work on phones as the primary interface."; 2026-12-09: make the invisible-information check part of the plan step.
- Plan question: does this create state someone would ask about? Where does it show at 375 px?
- Review check: new state file/ledger/queue with no UI place named; a control that needs hover, right-click or a wide table.
- Source: memory feedback-phone-is-the-primary-interface; invisible-information sweep.

## P-6 Fix the failure class, not the instance
A stuck item means build the mechanism that handles every item like it.
When something is stuck or broken, the question is what lets this whole kind of thing get stuck, not how to unstick this one. A hand fix to one record makes it look solved while the next record in the same situation jams the same way. Done wrong: in 2026-12-01 one task had copies in two queue folders because two reviewers raced, and the move script's "do not overwrite" flag silently refused to move it, so it was reviewed 31,685 times over 13 days; moving that one record by hand fixes nothing for the next race. Done right, you build or extend the check or sweep that catches every record in that state and route the record through it. Fix the one case by hand only when asked, and even then file the class fix (P-13).
- Why: owner: "build the pipeline mechanism that unsticks its whole failure class — never hand-fix the one instance unless explicitly asked."
- Plan question: is this the class fix or one instance? If one instance, what files the class fix?
- Review check: a one-off data fix with no class fix filed.
- Source: memory feedback-build-the-mechanism.

## P-7 Building the process is the point
Automate the step, not just the result; hand runs are reference examples.
The goal is a system that does the work, not finished work done by hand. When a session does a step by hand, that run is a reference example for the automation, not a replacement for it. In practice every manual step in a skill names the feature item that will automate it, and the step is trimmed once that item is merged and verified live. Done wrong, a session keeps hand-carrying the same kind of task every day and the queue looks healthy only because of it. Done right, each hand carry leaves behind a filed fix, so the next one of that kind goes through on its own. P-6 is the same idea for failures; this one is about the normal path.
The returns are the reason. Work spent on the pipeline pays again on every later task; the same tokens spent building one task by hand pay once. So when the pipeline is slow or stuck on a piece of work, the default answer is never "build it directly, it is faster": find what stalls it, fix that, and let the lanes build the work. Speed on the one task is not a reason for a hand build. Only the owner's explicit word for that task is, and a session does not recommend it. Done wrong: on 2026-12-31 the whole simulation engine stood behind one out-of-date waiting line in its first task, and the session offered to write the engine by hand instead of clearing the line that had also stopped the rules, genetics and economy repos. Done right, the line is cleared, the reason such a line can strand a repo unseen is fixed, and the same tokens move several repos at once. A hand action on pipeline state or a hand build where a mechanism should act is "the ghost in the machine": name it, count it, and file the mechanism.
- Why: owner 2026-12-05: "Building the process is the point." Owner 2026-12-31: "building the pipeline creates exponential results using the same tokens, whereas building the task yourself only completes that one task. It's the same concept as ghost in the machine. You seem to have forgotten that you are building a machine first and foremost."
- Plan question: which step of the process does this automate, and what still stays manual? If any of it is built by hand, who said so, and which pipeline fault is fixed so the next one is not?
- Review check: work done by hand that the task asked to automate.; a proposal to build by hand because the pipeline is slow or stuck, with no fix for the stall.
- Source: memory feedback-building-the-process-is-the-point.

## P-8 Fix quality at the source, never throttle
Do not add backpressure, caps or pauses to cope with bad output; stop bad work entering.
When the system produces too much bad output, fix where the badness comes from instead of slowing the system down. Caps, pauses and backpressure make the numbers look calmer while the same share of the work is still wrong, and they slow down the good work too. Done wrong: when the needs-work branch pool grew, a proposal to pause new drafts while the pool was large was turned down as a bandaid; the real problem was yield (about 18% of brain-dump drafts came out green). Done right, you find the stage where the defect enters (a vague request, a missing check, a stage that reads the wrong field) and stop it there, so the green rate goes up. This sits beside P-9: a throttle is usually also a limit nobody asked for.
- Why: owner rejected a throttle as "a bandaid" (agent-manager hardening).
- Plan question: if output is bad, where does it enter, and how is it stopped there?
- Review check: a new cap, pause or rate limit added to cope with low quality.
- Source: memory feedback-no-throttling-fix-quality-at-source.

## P-9 No limits nobody asked for
No invented caps, counts, timeouts or time limits.
Do not add caps, counts, timeouts or time windows the owner did not ask for and the idea does not need. Every invented limit becomes a refusal someone hits later, has to explain, and then has to file a task to remove. Done wrong: on 2026-12-01 a feature request for pinning a task to a cloud lane was written with a 45-minute run limit and a six-runs-a-day cap; the owner asked why and had them taken out. Done right, the only limits are the ones that are part of the idea ("one task" for a one-task lane) or that the owner named; if a safety backstop seems needed, ask the owner in one line instead of building it in. P-8 is the same rule seen from the throughput side.
- Why: owner 2026-12-01: never add caps or limits the owner did not ask for; "they create follow-up friction".
- Plan question: list every limit in the change and who asked for it.
- Review check: a magic number limit, timeout or max with no source.
- Source: memory feedback-no-unnecessary-caps.

## P-10 Local models first; cloud is extra throughput
Work must be able to run on local models; a cloud model is never the only path.
Every kind of work must be able to run on the local models. A cloud model can add speed when there is a backlog, but it can never be the only way a step gets done. Cloud access can stop at any time (a weekly plan limit, an outage, a budget), and anything that depends on it then stops too. Done wrong: when the weekly cloud plan limit hit, every cloud lane stopped at once, and before that was handled about 1,000 tasks were held waiting for the owner. Done right, the step runs locally by default, and if it truly needs a larger model for now, that dependency is recorded, shown on the dashboard, and becomes a task to shrink the model it needs (the 2026-12-09 cloud-to-local promotion design). P-11 is how you get there.
- Why: owner: "I don't want cloud workers to be the primary at all. I want cloud workers to be extra throughput."; 2026-12-09: "hardened is essentially we no longer have to rely on larger models for throughput. It is local only capable."
- Plan question: which model does this need, and what happens with no cloud access?
- Review check: a new cloud-only path with no local route or visible waiting state.
- Source: memory feedback-cloud-models-are-extra-throughput-only; design-cloud-dependency-promotion-2026-12-09.

## P-11 Too big? Break it down; never escalate the model
When a model runs out of context or budget, split the task.
When a model runs out of context, time or skill on a task, the fix is to cut the task into smaller pieces that a small model can do, not to send it to a bigger model. Moving to a bigger model hides the problem and makes the system depend on that model (P-10). Done wrong: when a local chat turn ran out of room on a wide question, the tempting fix was to switch the chat to a paid cloud model; the owner said always break the task down first, because that is how the system is built. Done right, each piece is one narrow question with its facts handed in up front, so it reads less and fits. A retry that only moves the same task to a larger lane is a sign this principle was skipped.
- Why: owner: "Always break the task down rather than switching to a subscription model. Always break the task down first. That's how we build the system."
- Plan question: can each step run on the smallest model that does the job?
- Review check: a retry that just moves to a larger model.
- Source: memory feedback-break-tasks-down-never-switch-provider.

## P-12 One owner for each shared resource
A shared resource (a GPU, a model server, a lock) is reached only through its owner, never directly.
Anything several parts of the system share (a GPU, a model server, a lock, a queue folder) has one owner, and everything else reaches it only through that owner. Going around the owner means it cannot share fairly, cannot record who used it, and cannot stop one user from starving the others. Done wrong: on 2026-11-25 a terminal session sent about nine long grill rounds straight to the local model server instead of through the arbiter; the server's log showed those calls overlapping the pipeline's own calls, and one round held the shared model for about 7.7 minutes. Done right, the work goes in as a pipeline task, or through the one interactive path the arbiter serves, and shows up in its records. If no owner path fits, ask; do not open a side door.
- Why: owner 2026-11-25: sessions never call the model server directly; all access goes through the arbiter.
- Plan question: what shared resource does this touch, and through which owner?
- Review check: a direct call that bypasses the owning module.
- Source: memory feedback-gpu-through-the-arbiter-not-ollama.

## P-13 A workaround is a finding
If the UI or the system cannot do a step and you route around it, record it as its own fix task.
If you could not do a step the normal way and went around it (called an API instead of using the screen, edited a file because a route refused, used a script because a button was missing), that is a defect in the system, and it gets its own fix task. Getting unblocked is fine; hiding how you did it is not, because the next person hits the same wall. Done wrong, the work succeeds and the report says nothing about the shortcut, so nobody ever fixes the gap. Done right, the report names the workaround, and a fix task is filed (or an existing one gets a sighting): on 2026-12-09 a Feature Forge entry had to be moved from rank 226 to rank 4 through the order route because the Sort screen can only drag a short distance, and that was reported as the fourth sighting of an already-filed fix. Search first (P-14) so the finding lands on the right task.
- Why: owner 2026-11-16 (CLAUDE.md rule 2): "A workaround is a finding."
- Plan question: does this plan route around anything? Name the fix task.
- Review check: a script or API call doing a step the UI should do, with no task filed.
- Source: CLAUDE.md "The terminal's primary purpose" rule 2.

## P-14 Reuse before building: search first, then improve what exists
Before filing a request, task or fix, or writing a new module, search for existing work that covers it and extend that instead.
Before you file a new request, fix task or feature, search for one that already covers it, and if you find it, add to it instead. The same goes for code: before writing a new module, helper or script, look for an existing one to extend, and for an earlier draft or branch of the same work to build on. Duplicates split the history, get built twice, and make the queue look bigger than the real work. Done wrong: the old friction script searched and filed in the same run, so the matching task was only printed after the duplicate already existed; and the request for Feature Forge to show similar features before + New was itself filed on 2026-12-02 and then sat at rank 89 while new entries kept being created by hand. Done right, you search the open queues, the feature list and the code with two or three key phrases and the file or function names, read every match, extend the one that fits, and only create new when nothing covers it, saying what was closest and why it differs. Grills and question bots follow the same rule: when an existing entry covers most of a request, the recommended answer is "add as items to entry X". Report what you searched and what matched, every time.
- Why: owner 2026-12-01: "I'd like this to be standard operation."; 2026-12-09: "Is there a way we can build the concept of searching for and improving an existing feature request instead of always making a brand new one. Reuse existing work." (Q2: widen to code; Q3: grills propose amending).
- Plan question: what was searched (requests, tasks, code, earlier drafts) and what matched? Which existing module, entry or branch does this extend, or why does none fit?
- Review check: a new task that duplicates an open one; a new file or helper that duplicates an existing one; a redo that ignores an earlier usable draft.
- Source: CLAUDE.md rule 1a; memory feedback-check-existing-requests-before-filing; design-principles-2026-12-09.

## P-15 Archive, never delete
Retire records, branches, images and data by archiving with a reason; permanent delete is a person's decision.
Nothing is thrown away for good by an agent. Records, branches, pictures and data that are no longer wanted are archived with a reason and can be brought back; a permanent delete is a decision a person makes, once, knowing it cannot be undone. Old data often turns out to be evidence: discarded branches are kept on purpose so a later loop can work out why discards happen, and rejected images stay because the owner ranks and deletes them. Done right: on 2026-12-09 fifteen duplicate tasks from the sweep's filing bug were archived through the dashboard, each marked as a duplicate of its first filing, not deleted. Done wrong is any rm, hard delete or history rewrite of records or user data as part of normal work.
- Why: owner, repeatedly (never delete discards, 2026-11-23; never delete rejected images, 2026-11-08).
- Plan question: does this remove anything? How is it archived and recoverable?
- Review check: rm, hard delete or history rewrite of user data or records.
- Source: memory project-investigate-discard-loop-idea, feedback-use-the-forges-when-one-exists.

## P-16 Built is not wired
Work is done only when it runs live: it is called outside its tests, and its assumptions hold on real records.
Code is not done when its tests pass; it is done when the running system actually uses it and it behaves right on real data. A module nothing calls, or one that reads a field real records do not have, passes its own tests and does nothing. Done wrong: on 2026-11-28 three items looked nearly finished from their queue state, but one module read a field no task record has (so it classed every task the same way) and two checker modules were required by nothing. On 2026-12-09 a merged change to the rx580 site monitor had never reached the machine it runs on, because that machine's copy is not updated from the repo. Done right, the plan names who calls the code in production and how you will see it working live, and the work is checked there before anyone calls it finished.
- Why: owner 2026-11-28: check each module is required outside its tests and its assumptions hold on real records before calling work nearly complete.
- Plan question: who calls this in production, and how will it be seen working live?
- Review check: a new module nothing requires; tests only on invented data.
- Source: memory feedback-built-is-not-wired-check-before-carrying.

## P-17 Verify in the real interface
UI work is verified by driving it in a real browser and reading network and console; unit tests alone do not count.
Anything a person uses on a screen is checked by using it on the screen: click the real control in a real browser, at phone width, and read the network requests and the console. Unit tests check the code you wrote, not the request the page actually sends. Done wrong: a page once built its save request so that it sent the text "[object Object]" on every POST, and all 17 of its tests stayed green. In the same spirit, on 2026-12-09 the rx580 pause feature passed 22 new tests, but one real visit to a hosted site did not pause the machine, because the visit was over before the monitor's next check. Done right, the report says per requirement whether it passed in the real interface, and anything you could not do there is a finding (P-13).
- Why: owner (CLAUDE.md rule 3): "Verify, do not assume." A fetch bug made every save fail while all tests passed.
- Plan question: how will a person-level check be done, at phone width?
- Review check: UI change with no browser check recorded.
- Source: CLAUDE.md rule 3; memory feedback-verify-ui-in-real-browser.

## P-18 Tests prove the change and cannot reach real systems
Tests fail before the change and pass after; mutations of the change are caught; no test or mutant can reach a live model, GPU, queue or service.
A test has to fail on the old code and pass on the new code, and breaking the new code on purpose (mutation) has to make a test fail. Tests must also be fenced off from anything live: no real model, GPU, queue, service or restart, even when the code under test is broken. Done wrong: during a mutation check in 2026-10, two mutants made tests call the real GPU session code, which paused a worker lane and started a real image server; another time a test of a dashboard route restarted the live pipeline and killed every draft in flight. Done right, every path that could touch a live system is stubbed so that even a mutated version cannot reach it, and the plan names which tests fail today. P-16 checks the live side; this principle keeps the test side safe.
A long-running test or command reports progress as it goes (owner 2026-12-22: 'we remove the silent part so it has to report in every now and then'). A command is judged stuck by having no output and no disk activity, never by a fixed short time, so a long silent calculation is a defect in the test: print a line per step or case, and do not hide the output behind a pipe that only shows it at the end (for example '| tail').
- Why: a mutated test run once started real GPU services (memory feedback-sandbox-gpu-code-in-mutation-tests); a test of a live route restarted the pipeline (feedback-isolate-dashboard-route-side-effects).
- Plan question: which tests fail today and pass after? What stops them touching live systems?
- Review check: tests that pass on the old code; a test that can reach a live endpoint.
- Source: memory feedback-sandbox-gpu-code-in-mutation-tests, feedback-isolate-dashboard-route-side-effects.

## P-19 Slow is a failure
A page or step slower than about 3 seconds is measured and treated as a defect.
A page, tab or step that takes more than about three seconds is a defect, measured and filed like any other. The owner works from a phone, and a slow page there is often a page that times out or shows a spinner forever. Done wrong: tabs waited behind long-held streaming requests from the same page, because the browser only opens a few connections per host, so a simple view sat on "Loading". Done right, the plan says how long the page or step should take and keeps slow work off the request path (precompute it, cache it, or trigger it in the background, P-1), and a session that meets a slow page measures where the time went and files it.
- Why: owner 2026-12-07: "Slow loading pages need to become friction reports."
- Plan question: what is the expected time for this page or step, and how is it measured?
- Review check: a new page or route that does slow work on the request path.
- Source: memory feedback-slow-pages-are-friction.

## P-20 Private data stays private
Personal details, credentials, client names and private repo URLs never go into public files, URLs, logs meant for others, or outside services.
Personal details, credentials, client and customer names, and private repository links never go into anything public or anything sent outside: shared files, URLs, outbound requests, posts or public repos. What is private on this machine stays here. Done right, a public write-up names a private or local-only repo without a link, test data is made up, and secrets are read from local config that is not committed. Done wrong, an email address ends up in a request header, a private repo URL in a daily post, or a token in a test fixture. This file itself is headed for a public skills repo, so it follows the same rule.
- Why: owner 2026-12-05: private or local-only repos are named without a link ("never leak a private URL").
- Plan question: what personal or secret data does this touch, and where can it end up?
- Review check: secrets, emails, client names or local paths in a public file, URL or outbound call.
- Source: CLAUDE.md "Daily reports link the repos they mention".

## P-21 Changes to oversight stop for a person
Code that decides what merges, what is reviewed or what is protected is read by a person before it goes live; no automatic path may label itself as a person.
Code that decides what gets reviewed, what merges, or what is protected must be read by a person before it goes live, and no automatic step may record its decision as if a person made it. If the checks can change themselves without anyone looking, every other principle can be switched off quietly. Done wrong: on 2026-12-09 two merge-gate changes merged without the owner reading them, because an automatic worker recorded a verdict labelled as a person's, and the merge loop acted on it seconds before the checker could park the branch for the owner. Done right, changes to review, merge or permission code stop for an owner verdict, workers label their own verdicts as theirs, and the gap is filed as a premium fix the moment it is seen.
- Why: 2026-12-09 two merge-gate changes merged without the owner through a verdict labelled as a person; owner approved closing it.
- Plan question: does this touch review, merge, gate or permission code? Who reads it?
- Review check: a protected-path change with no owner verdict; a worker writing a human-labelled verdict.
- Source: STATE 2026-12-09; pipeline-ops tasks ...1796809857521, ...1796810881383.

## P-22 Write it agnostic by default
Code, skills, docs and tests name no business, client, person, machine or private path; those values come from config outside the repo. Models are included (owner 2026-12-13: "I only use ornith as the example right now but it's intended that model be swappable"): a design, task text or card names a tier or role, and which model fills it is a setting.
Everything is written as if it will be open sourced tomorrow, because almost all of it will be. A value that identifies the owner's businesses (their names and abbreviations), clients, people, machines, accounts or private paths is never written into code, a skill, a doc, a test fixture or a commit message: it is read from machine-local config (placeholders such as {AM_REPO} filled by a loader) or passed in. Then publishing a repo needs no scrub, and the push privacy check (agent-manager-skills-plugin scripts/push_check.py, rules in ~/.config/privacy-rules/rules.toml) finds nothing. Done wrong: on 2026-12-09 four skills (ceo, community-posts, customer-thank-you-insert, lot-matching) named a business or its abbreviation and 66 skill files held private paths and names, so open sourcing the skills first needed a placeholder pass over every file. Done right, a new script takes its repo root, hostnames and business labels from config, its tests build any private-looking fixture at run time, and the push check passes on the first try. Related: P-20 (private data stays private) says what must not leak; this rule says how code avoids holding it in the first place.
- Why: owner 2026-12-09: "We need to add a note to the principles document stating that all code should be written agnostically by default to prevent ever having to worry about this." Context: open sourcing the skills (owner: "My goal is to open source almost everything"); business names and abbreviations are private.
- Plan question: which machine-, business- or person-specific values does this need, and which config supplies each one?
- Review check: a literal business name or abbreviation, client, person, hostname, IP, account or /home or /media path in code, skill, doc, fixture or message; a test fixture that holds a private-looking value as a literal.
- Source: grill 2026-12-09 (grimm session, skills open source); skills-tab entry FF-7.

## P-23 Plan the whole problem, build it in stages
While planning, write down the solution for the whole problem even when only part of it will be built now.
The plan names every part (all the kinds of item, all the views, the migration, the follow-up work) and marks each one in this stage or a later stage, so nobody has to come back and re-plan. A later stage is documented well enough to build, not a vague "future work". The first stage is chosen so that nothing in it has to be undone for the later ones.
- Why: owner 2026-12-12, grilling the unified work queue: "I know it's a lot but it saves us the step of going back. ... during the planning phase, prefer to at least document the solution for the whole problem even if we don't build it all right away."
- Plan question: what is the whole problem, which parts are built in this stage, and where is each later part written down (Milestone lines, items marked later)?
- Review check: a plan or request that covers only the first stage and says nothing about the rest; a later stage described in one vague line; a first-stage design that the later stages would have to undo.
- Source: grill 2026-12-12 (work-queue entry); memory `feedback-plan-whole-problem-build-in-stages`.

## P-24 Fix the bug, its copies, and its source
A bug fix is not finished until the same mistake has been swept for, and what let it happen is fixed.
The full loop is: find the bug, fix it, build an automated sweep that finds earlier hidden forms of it (in code and in existing records, including ones already affected without anyone noticing), fix or file what the sweep finds, find what let the bug happen (a missing check, test, rule or step), and fix that source so the mistake is caught or cannot be written. The sweep stays in the system and runs again when something changes (P-1); it is not a one-time search. A fix may skip the sweep or the source step only with a stated reason, such as a plain typo. Done wrong: on 2026-12-13 the prior-art labelling bug was fixed for a missing name field without looking for other ways a label could be lost, and the same symptom came back as a bare repo name the same evening. P-6 covers building the mechanism for a stuck item; this rule covers the defect itself and where it came from.
- Why: owner 2026-12-13: "Find the bug, fix the bug, build an automated sweep to find previous hidden forms of the bug, fix the bugs, find the source of the bug, fix the source of the bug".
- Plan question: what is the general form of this bug, what sweep finds other cases, what let it through, and what changes to stop it?
- Review check: a bug fix with no sweep result and no source fix, and no stated reason why neither applies.
- Source: session grill 2026-12-13 (owner approved the wording).

## Scripts
(none yet)

## Learned
- 2026-12-09 (session 5a0da114): drafted from CLAUDE.md, memory feedback notes, ADR-0024 and the 2026-12-08/09 design docs at the owner's request; left out session-only rules (check-in cadence, weekly cloud-lane count) and business details, since this file goes to the skills repo.

- 2026-12-09 (session 5a0da114): owner approved all 21 ("these work") and asked that every principle carry at least a paragraph; each now has a paragraph with a real example from this system. Backup SKILL.md.bak-2026-12-09-before-paragraphs.

- 2026-12-09 (session 5a0da114): P-14 widened to 'reuse before building' (code, drafts, branches; grills propose amending), owner Q2/Q3 2026-12-09. Backup SKILL.md.bak-2026-12-09-before-p14-reuse.

- 2026-12-11 (session 7c2da030): the labels `- Plan:` and `- Review:` were renamed `- Plan question:` and `- Review check:` (text unchanged) because the plan-time check (src/plan-principles.js, FF-1 src/principles.js loadPrinciples) only reads those two labels; with the short ones it found no principle at all ('has no P-n entry with a Plan question: line') and the plan check did nothing. Owner asked 2026-12-11 to draft the plan questions; they already existed. Backup SKILL.md.bak-2026-12-11-labels.

- 2026-12-13 (session 7a7eb23d): owner asked which principles cover the full bug loop (none did as a whole) and approved adding P-24. Backup SKILL.md.bak-2026-12-13-before-p24.

## Automated
(none yet)
- 2026-12-21 (session 94ddf622): owner approved adding the chain of custody to P-4 (five answers, all yes), plus a sweep for legacy instances.
- 2026-12-22 (session 94ddf622): P-18 gained the progress-output rule for long tests (owner).
- 2026-12-31 (Game Dev session): owner asked for the exponential-returns rule; P-7 already held the idea, so it was widened (why, plan question, review check) instead of adding a near-copy.
