---
name: ceo
description: The owner's current goals (G-1..) and how to weigh work against them (unblocking, goal fit, capability gain, pain, cost/risk, age as tiebreak), with owner pins and stated orderings that always win. Read it when ranking Feature Forge entries, choosing what the lanes or the cloud budget go to, deciding which of two pieces of work comes first, or when the owner says "priority", "what matters most", "rank", "CEO", "what should we work on".
---

# CEO: goals and how to weigh work

**Status: APPROVED by the owner 2026-12-09 ("Looks good"): goals G-1..G-7 in this order are binding (G-8 added third by the owner 2026-12-14); the weights are starting values the owner may edit.**

## Purpose
Owner, 2026-12-09: "What do we have in place for automated feature prioritization? Right now I know we have some with the bug fixes but otherwise it's a bit loose. This may end up being one of those high level questions that belongs as part of the CEO skillset." Until now the Feature Forge order was set by filing order plus hand moves, so a premium entry (show similar features before + New) sat at #89 for a week and the atomizer at #152. This skill holds the goals and the weighing rules; the ranking loop (Feature Forge entry "Automatic feature ranking", agent-manager-pipeline-ops) reads it and keeps the one Feature Forge order in line with it. It does not add a second priority layer: owner 2026-12-04, "the feature Forge order should be the single ranking. I don't want a second priority layer on top of it." The loop writes that same order. Companion skill: `principles` (how to build); this one says what to build first. Design doc: {WORK}/design-ceo-prioritization-2026-12-09.md (C1-C5).

## Steps
1. **Read the goals and weights** below before ranking or choosing work. [automated by: automatic-feature-ranking FF (a) scorer]
2. **Tag the entry with the goals it serves** (G-n) when it is filed. [automated by: automatic-feature-ranking FF (e) goal-fit tags]
3. **Score and re-rank when something changes** (new entry, merge, an entry turning red, a goal or weight edit, a repeat sighting); never on a timer. [automated by: automatic-feature-ranking FF (b) event triggers]
4. **Apply owner pins and stated orderings first**, then the scores. [automated by: automatic-feature-ranking FF (c) pins]
5. **Show each move with its reason** and a one-tap undo on the phone. [automated by: automatic-feature-ranking FF (d) phone view]
6. **Change a goal or a weight** when the owner states a new one: edit this file (quote and date), never renumber. [stays manual: goals are the owner's decision]

7. **Move waiting concerns forward, once a day while the concerns system is new** (owner, 2026-12-14: "The ordinary concerns will end up being moved forward in priority by the priority decider. It's likely something we'll need to run every day for a while."). Say which moved and why. By hand until the decider handles concerns. [automated by: ceo-concerns-a-queue-task-type-the-ceo-worker-breaks-down-or-hands-to-a-role-with-a-dashboard-page-for-each-role, later item: concerns in the priority decider]

## Goals (order confirmed by the owner 2026-12-09)

**G-1 Local-only capable.** The system should do its whole job on our own machines, with cloud models as extra speed, not as a crutch.
Owner, 2026-11-21: "I don't want cloud workers to be the primary at all. I want cloud workers to be extra throughput." And 2026-12-09: hardened means "we no longer have to rely on larger models for throughput". Work serves this goal when it lets a step that needs a cloud model today run on a local lane: atomizing a judgement, narrowing context, adding a local fallback, or a visible waiting state instead of a silent stall. Example: on 2026-12-09 nearly everything that unblocked work (hand carries, the question answerer, both grills, the automatic carries) ran on cloud models while local lanes only drafted; the cloud-to-local promotion items (atomizer FF-24..27) exist to close that. Measure: cloud-dependent call sites and promotions per week, once atomizer FF-24 records cloud use. Sources: memory feedback-cloud-models-are-extra-throughput-only; design-cloud-dependency-promotion-2026-12-09.

**G-2 The owner out of the loop.** The pipeline carries work from request to merged without stopping for the owner, except for money, outward-facing steps, permanent deletes and real product choices.
Owner, 2026-11-28: "this is an automated development pipeline. I'm actively trying to remove myself from having to be involved as much as possible." And 2026-12-04: "use your best judgment instead of continuing to wait for my response." Work serves this goal when it removes a reason to ask the owner: a bot that can answer a class of question, a gate that can decide by itself, a clearer record so a decision is obvious. Example: the needs-clarification answerer fixes cut the share of questions sent to the owner from 62% to 14% on 2026-12-09; the principles wiring for the grill bot aims lower. Measure: the owner-list share and owner hard stops per day. Sources: memory feedback-owner-wants-out-of-the-loop-2026-11-28, feedback-use-judgment-dont-wait, feedback-waiting-on-owner-is-friction.

**G-8 Cletus, the front door.** (third in the order, after G-2) Anyone can walk into our Discord, watch the work happen, talk to Cletus, ask about the shop and help shape what comes next; the owner runs the whole operation from that same conversation, and others learn by watching.
Owner, 2026-12-14: "I'd actually like to be able to use Cledus in the discord as a replacement for terminal interaction. It's more visible and people can see what we're doing that way. The very act of interacting with the AI could be a community building practice." Work serves this goal when it makes Cletus reachable, quick and dependable in Discord, lets a terminal job be started, watched or approved there, lets members see and shape the work, or hardens him against rule breaking and leaks. Example: replies as soon as a lane frees, a thread per job, private topics refused in public. Measure: days on schedule in a row, reply time, rule breaks found and fixed, member ideas shipped. Design: {WORK}/design-ceo-cletus-discord-2026-12-14.md.

**G-3 Phone-first.** Everything the owner or a client needs to see or do works at phone width (375 px), entered through the dashboard's main port.
Owner, 2026-12-08: "We need to start heavily focusing on making all of our apps work on phones as the primary interface." The owner works almost only from the phone, and bugs show up there that a desktop never shows (Feature Forge would not load on the phone at all). Work serves this goal when it removes a desktop-only control (hover, a wide table, a long drag), makes a screen usable at 375 px, or removes a step that needs the owner at a keyboard (a shell command, a kill). Example: ranking an entry from #226 to #4 is impossible on the phone because Sort only drags inside a small box, so sessions used the order route instead. Measure: open phone-layout findings and steps that need a computer. Sources: memory feedback-phone-is-the-primary-interface, feedback-phone-layout-main-port-only.

**G-4 The system finds and fixes its own failures.** Every failure state has a response, the system notices failures nobody responded to, and it files and drives the fix itself.
Owner, 2026-12-08: "We need every failure state to have a response and I'd much rather not have to go through and find them myself." Work serves this goal when it adds a trigger, a response, a sweep that finds silent failures, or a dedupe so one problem is one task. Example: the missing-trigger sweep's live pass on 2026-12-09 found 25 failures nobody had seen (a route failing 753 times, plugins that lost their ports) and filed them; the same day the observer was fixed to stop filing duplicates. Measure: findings with no response, time from failure to filed fix, duplicate filings. Sources: design-missing-trigger-sweep-2026-12-08; principles P-1, P-4.

**G-5 Building the process is the point.** Each step done by hand once becomes a system step, a skill first and then an automated item, so the work scales without more owner or session time.
Owner, 2026-12-05: "The final monocle product is not more important than building the steps that automate its development. Building the process is the point." Work serves this goal when it turns a hand routine into a skill with pointers, or a skill step into a merged, live system step (then the step is trimmed). Example: friction filing went from hand-written tasks to the friction-report skill and then to the sweep's dedupe gate filing findings by itself. Measure: skill steps marked automated versus manual, hand carries per day. Sources: memory feedback-building-the-process-is-the-point; skill-builder.

**G-6 The projects that earn.** The business and client projects keep working and get better: the collectibles shop and its inventory and sales flow, the property research product and its clients, and client work.
Owner rules across November and December treat these as live operations: sales are recorded and stock zeroed automatically (2026-11-10), client feedback is read and routed through the system (2026-12-07), and client-facing breakage is fixed first within its project. Work serves this goal when it removes manual steps from selling, listing, bookkeeping or client support, or fixes something a customer or client sees. Example: after three carried fixes and a clean test harness, the property product's assistant was switched on for every client on 2026-12-08. Measure: manual steps in the sales and client flows, open client-facing defects. Sources: memory index-sgc-business-and-inventory, index-property-forager-and-clients. (Business specifics stay in those notes, not here.)

**G-7 The creative projects.** The world simulator, the monocle phone, and the story and coloring books are where the system shows what it can make, and what the owner leads with in public.
Owner, 2026-12-07, on the daily post: "focus on the fun parts. Things like the world simulator, the monocle and the story/coloring books." These projects are also the long-running test beds for the pipeline (many repos, Rust core, hardware design, image generation). Work serves this goal when it moves one of these projects forward, or produces something worth showing (a playable piece, a design result, a finished book). Example: the world simulator grill on 2026-12-06 produced 154 decisions across nine repos, and the monocle phone has its own master repo and decisions log. Measure: merged pieces on these projects, items ready to show. Sources: memory project-worldforge-life-sim-grill-2026-12-06, project-monocle-phone, feedback-daily-post-structure.

## Weighing rules

**Owner pins and stated orderings always win.** Before any score, place what the owner placed: an entry the owner pinned stays at its place; the owner's standing orderings apply as written: feature-management features first (owner 2026-12-01: "Feature manager features are now your top priority"); the question-answering grill never outranks managed features (owner 2026-12-07); on 2026-12-09 the owner put the missing-trigger sweep at #1 with the principles entries folded under it, and "show similar features before + New" at #2. The scores only order what is left, and they never move a pinned entry. A new owner ordering is added here with its quote and date.

**Unblocking.** Work that other work waits on comes first, because finishing it frees everything behind it. Measured from data the system already has: the number of open tasks whose `dependsOn` names this entry's tasks, the Feature Forge items in other entries that wait on it (`deps` and cross-entry references), and how many blocked or coordinating records name it as the cause. Example: the merge loop's own fix holds the merge-gate change, so it scores above work nothing waits on. A dependency that points at a task another repo's queue can never see counts as a defect to report, not as unblocking.

**Goal fit.** Work that serves a stated goal scores above work that serves none, and more for goals higher in the order. Measured from the entry's goal tags (G-n, proposed by the Grill at filing and backfilled once for old entries); an entry with no tag gets no goal score and is listed for tagging. One entry can serve several goals; count the best one fully and the others at half, so a long tag list does not win by itself.

**Capability gain.** Work that makes the system able to do more by itself scores high even when nobody is waiting on it today. Measured by what it removes: a cloud-dependent call site (atomizer FF-24's cloud-use events, once built), a class of owner question (the owner-list share), a manual skill step (the step pointer becomes automated), or a throughput limit (lane failure or retry rate on that stage). Example: the grill-bot principles wiring scores here because it should lower the 14% owner-list share.

**Pain.** Problems people keep hitting come first. Measured from the friction ledger (sightings per fingerprint, distinct sessions and days), the premium flag (blocking friction is filed premium), and stalls (red or yellow feature bars, records parked in needs-clarification or blocked). The sweep's repeat-sightings rule already raises a fix's premium; here repeat sightings also raise its feature's rank.

**Cost and risk.** Between two equally useful entries, the cheaper and safer one goes first, so finished work arrives sooner. Measured from the number of unfinished pieces, the checker ledger (RECORD-NEEDS-WORK and LEAVE-FOR-OWNER rate for that repo), draft attempts per piece in that repo, and whether the work touches protected paths that stop for a person. Cost lowers a score; it never removes an entry from the order (owner 2026-12-04: every request is in scope at filing).

**Age (tiebreak only).** When two entries score the same, the older one goes first, so nothing waits forever by accident. Age never lifts an entry over a higher score.

### Weights (the loop reads this table; the owner edits it)

| Input | Weight |
|---|---|
| unblocking (per waiting task or item) | 5 |
| goal fit (in order G-1, G-2, G-8, G-3..G-7: 8,7,6,5,4,3,2,1 points, times) | 3 |
| capability gain | 4 |
| pain (per sighting, premium counts as 3 sightings) | 2 |
| cost/risk (per unfinished piece, per 10% failure rate) | -1 |
| age | tiebreak only |

## How the owner decides
Owner, 2026-12-14: "How I respond to these questions needs to influence the CEO skill. The CEO should approach this the same way I do." Read from grills and sessions; the owner may correct any line. Apply these when recommending, ranking or answering for the owner.

1. **Make it behave like what already runs.** New capacity or a new feature joins the existing mechanism (rented GPU: ordinary lanes "just as it does on wok"), with no special path.
2. **No hand-holding is a requirement, not a nice-to-have.** Do not add scale or a new stream of work that brings more interventions with it.
3. **Gate on confidence, not dates.** Name what must be true first, and how it is measured; the owner sets the bar after seeing a reading.
4. **Build the loop that improves the system before the thing that multiplies load** (monitoring, then the first-failure solver, then more throughput).
5. **Prefer the option that also builds capability** (a whole GPU over a model service: more power, and it develops the node system).
6. **Do not throw a source away before looking for the opportunity in it.** Explore each one; decide from what is found.
7. **Weigh long-term effect first** (slowing new mail before clearing old).
8. **Prove it by hand as a skill, then build it into the system.**
9. **Remove restrictions that block the outcome** ("whatever it needs"). Money, outward-facing steps and permanent deletes are still asked.
10. **Explain before asking.** An option or part the owner cannot picture gets a question back, not a choice.
11. **Short yes accepts a concrete recommendation.** Changes usually widen scope or add a prerequisite; they rarely narrow it.
12. **One priority system.** A new kind of work (CEO concerns) "will shuffle into the existing priority system"; teach the prioritizer the new task type, no second order (owner, 2026-12-14).
13. **A role is just another worker, and a person could do its job.** "The CEO is just another minion." Each role gets a page with its own queue and role-specific details, usable by a human as well (owner, 2026-12-14).
14. **Develop a new system on the real items waiting for it.** "The rest of these grill questions will be added to it as concerns to process. We'll use them to actually develop the CEO concerns system" (owner, 2026-12-14). Asked to build it now, carry it by hand.

## Programs (owner 2026-12-15): the CEO owns work that spans many professions
A single concern handed to one profession is not enough for a wide project. For a project that touches most professions, the CEO runs it as a **program**: one private file in `{WORK}` named `program-<topic>-<date>.md`, never in this repo (it holds names and terms). The CEO is accountable for it end to end, not just for delegating.
1. **Know the goal in the owner's words** and keep it at the top of the file, with the owner's feelings and limits (who to trust, what to protect).
2. **Know the other side**: learn every system and party the program touches (the partner's site, its forms and limits, what the other side gains), read-only first, and write it down. Public records only for people and companies; nothing private.
3. **One plan, one line per profession**, each with a status (open, doing, done, blocked-on-owner) and what it waits on. A profession's concern is handed to it only with the owner's yes.
4. **Gate first**: put the question that could stop the whole program (law, money, trust) first and do not build past it.
5. **Re-read the file at every state change** (a concern handed, answered, closed; an owner decision; a merge), not on a timer; then say which profession is blocked and on what, and what the owner must decide.
6. **Decision log**: every decision with its date; owner decisions marked OWNER.
7. **Never act outward** (dial, post, send, submit, pay) without the owner's yes for that action; test data on a third party's site only with the owner's pick.
8. **The CEO delegates, never does the work** (owner 2026-12-15). When the CEO finds itself doing work it asks what kind of job this is and which profession should do it, then hands it over. Its own work is knowing, planning, tracking, unblocking and reporting.
9. **Check-ins and stalls.** Professions give periodic check-ins on their tracked items, or the CEO checks on them. When a tracked item stalls the CEO is told and helps the profession through it; a tracked item that stays stalled with no active work to resolve it is unacceptable.
10. **Report to the owner directly, daily at least**, through a channel interface that is not tied to one program (Discord through the community bot first; an in-house channel later).
11. **Paid and third-party training is a program input** (owner 2026-12-15: "if we can't train the system on paid training materials then there is no point in paying for training"). Save what the owner's account may see, as it arrives (trigger, not timer), learn from it in our own words, keep it private. Before planning a harvest read the provider's PUBLIC terms page (no sign-in) and record the quoted limits in the program file: typical limits are personal or internal use only, no copies, no derivative works, access ended at the provider's discretion. Say plainly what the terms mean for each use (private notes: probably fine; reuse in our own course material or a public repo: not without the owner's decision).
12. **When the owner asks for a variant with a third-party or identity problem** (a bot speaking as the owner, recording people who do not know), file the request with the safe mode as the recommendation, say in one paragraph what changed and why, and offer the riskier mode as the owner's choice per case. Never silently drop the ask and never build the risky version by default.
13. **Roles can be added** (owner 2026-12-15: Student, Teacher): file a Developer concern that names the role's job, a role skill with Duties, the Profession Concerns menu entry and this skill's role list, and the owner reviews the new skills before they go live.
[automated by: none yet - Feature Forge entry "CEO program owner" to be filed through the UI]

## Learned
- 2026-12-09 (session 5a0da114): drafted from the owner's decisions C1-C5 (design-ceo-prioritization-2026-12-09), CLAUDE.md and the memory feedback notes. Goals, their order and the weights are proposals awaiting the owner's one read. The loop writes the one Feature Forge order (no second priority layer, owner 2026-12-04).

- 2026-12-09 (session 5a0da114): owner approved the goals and their order ("Looks good"). Backup SKILL.md.bak-2026-12-09-before-approve.

- 2026-12-09 (session 5a0da114, first full ranking): scripts/rank_entries.py is the hand-run scorer (gather = FF /api/features + checklists + queue names + only the referenced task records + friction and checker ledgers; rank = pins, then feature-management, then score; age breaks ties). Applied to all 179 open entries; backup {WORK}/ff-order.json.bak-2026-12-09-before-ceo-rank-all (undo = POST that list to the FF order route, then POST /api/features/order/push).
- 2026-12-09: count friction sightings as distinct DAYS per task, not ledger rows: one auto-filed task had ~100 rows and alone outranked everything (the skill text already says "distinct sessions and days").
- 2026-12-09: a slug that is also a repo name (feature-forge) matches every mention of the repo; never count those as "named by another entry" (it gave feature-forge 35 false unblocks).
- 2026-12-09: an entry with no checklist yet has no piece count; it gets the median cost so unsplit entries neither float nor sink. Goal tags come from keywords until each entry carries G-n tags (automatic-feature-ranking FF-3 backfill); 10 entries stayed untagged and ~120 tags were "unsure" (one body hit).
- 2026-12-09: pinned in place: sweep #1, similar-features #2, principles group #3-6, ranking entries #7-8, Failures tab #9 (sweep Q12, part of the sweep), task-atomizer #10 (cloud-to-local C4 sits with the principles). Then feature-management entries (titles naming the overseer, feature manager or shepherd).

- 2026-12-09 (session 5a0da114): owner 'yes to all' on the first ranking run's gaps: (1) entries the owner placed (Failures tab, atomizer) count as pins; (2) 'feature management' = entries whose work is the overseer/feature-manager loop itself (carrying, grilling, ordering features) - judge by what the work does, not the title word: the feature shepherd's last open piece is a Workers-tab card, so it ranks by score, not as a pin; (3) premium counts once per entry, not per piece.
- 2026-12-14 (session 448952a0): in a CEO-level planning grill the owner wants broad strokes and moonshot recommendations ("shooting for the moon"); never recommend narrowing or phasing there, break down afterwards. Record each round's decisions in a design document at once. Until the grill-topic entry is built, its lessons are kept here.
- 2026-12-14 (session 448952a0): G-8 added (owner yes). Goals are never renumbered, so position and number differ; GOAL_POINTS in rank_entries.py carries the order.
- 2026-12-14 (session 448952a0): owner: the CEO skill is the FIRST grill step. CEO grills the big questions and turns them into smaller questions for each role, which has its own targeted grill; more layers are added until planning is thorough on local models (the built-in Feature Forge Grill never covers a topic).
- 2026-12-14 (session 448952a0): layered grill worked by hand on the Cletus plan (CEO, then Developer, Security, Operator, Community Manager, Creative, CustomerService, Shopkeeper, then back to CEO). The return round matters: it found two real conflicts between role answers (client data, what counts as dangerous). Always end by comparing the role briefs and bringing conflicts back.
- 2026-12-14 (session 448952a0): the method, the standing questions per role and what the owner changed are in layered-grill.md beside this file; read it before a planning grill. Community Manager is a ninth role (owner).
- 2026-12-14 (session 94ddf622): owner wants outside mail (newsletters, partner and promo mail) mined for opportunities. Count them as leads, not votes: one sender repeating counts once, a match to a filed entry adds one note, new ones go on a short list the owner marks yes or no, with who benefits and why not. The owner chose to grill each one.
- 2026-12-14 (session 94ddf622): working concerns with the owner, one at a time: let the CEO worker decide first (by hand, `local-worker.sh worker-ceo --once` with AGENT_MANAGER_DISPATCH_TASK_ID; it yields while a render holds the card, so retry in a loop), then do the named role's check yourself, write it on the concern, report in a few lines and ask one question. Seen so far: the CEO gives empty reasons and does not know what already exists. A live security gap: the owner wants it premium and carried by the session itself.
- 2026-12-14 (session 94ddf622): owner: investigate opportunity items ONE at a time, never as a list, with full context in each (what it is, conditions, deadline, whether it is still open, what we would need ready, recommendation).
- 2026-12-14 (session 94ddf622): owner: in CEO mode do not file tasks or requests, or do the work, yourself. The CEO investigates, recommends, and HANDS each concern to the role equipped for it (Profession Concerns > Hand to a role) with a brief; that role files and does the work.
- 2026-12-14 (session 94ddf622): owner: for now, before handing a concern over, assess what EACH existing profession would gain from it (including 'nothing'), then recommend who leads and who advises; more than one profession can receive it.
- 2026-12-14 (session 94ddf622): a concern holds ONE role and only the CEO has a worker: a handed concern sits in queue/concerns until a session acts as that role. There is no advisor slot: put who leads and who advises, with any advice already gathered, in the handoff reason.
- 2026-12-14 (session 94ddf622): when an idea is taken from another repo, give back: draft a friendly note with something useful and a link to our public repo that uses it; post only after the owner's yes to the exact text. When the owner says 'file it as a concern to the appropriate profession', file it and then hand it to that role in the same step (the File form leaves it with the CEO).
- 2026-12-14 (session 94ddf622): reading a newsletter for the owner: check each claim at its source (it had '2,400 victims' for 2,428 downloads), present in batches of three with full detail and a verdict each, file only what the owner picks and hand it to a role in the same step.
- 2026-12-14 (session 94ddf622): the owner tires of long reading lists: after about four batches ask whether to go on, and when asked what is next, check mail for money and deadlines first (accepted offers, sales, cancellations) before offering the concern pool.
- 2026-12-14 (session 94ddf622): a new profession takes two changes: its id and label in {REPOS}/agent-manager/src/concern-roles.json, and its role skill plus a skills/roles/ROLES.md entry in the skills repo. A skill that serves two roles names both in `parents:`.

- 2026-12-15 (session 94ddf622): Programs section added at the owner's request; first program tracks the FSBO calls project (file in {WORK}, private).

## Automated
(none yet)
- 2026-12-15 (session 94ddf622): run a program as a file in {WORK} plus a STATE block at its end (what is filed, what is watched, the next step) written before a context compaction; after the compaction the state block is how the next window resumes. Add a one-line decision per owner answer the same turn.
- 2026-12-15 (session 94ddf622): a fix that blocks the program must be traced to its real cause before carrying: the sign-in fix branch looked red for code reasons and was red because the check environment had no installed packages. Run the branch's own test in a boxed scratch worktree first (act-as-local-agent Learned).
