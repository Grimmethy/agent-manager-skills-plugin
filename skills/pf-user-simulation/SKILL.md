---
name: pf-user-simulation
description: Act as a brand-new Property Forager user in the real browser - go through all of the in-product training, learn the job ONLY from that material, then use the Property Forager site to collect and fill in every field a lead needs for the partner's form, filing a friction report for every gap on the way. Use when the owner says "pretend to be a Property Forager user", "go through the training", "fill out a lead on Property Forager", "can a user do this on the site", "learn it from the training only", or works on the FSBO calls program.
parents: [Developer, CEO]
---

# Property Forager user simulation

## Purpose
Owner, 2026-12-15: "a dedicated task skill built specifically for an AI to pretend to be a user on the property forager's site, go through all of the training. Learn how to do the job only from the material in the training itself. Then use the property forager website to fill out the information to send to [the partner]. Filing friction reports the whole way. If we can get all of the required information filled in on a property forager it's going to be a short step away from auto populating [the partner's] page." Part of the FSBO calls program: {WORK}/program-fsbo-calls-2026-12-15.md (the partner's field list is there). This is the Developer's test of the whole user path, and the CEO's check that the program can work for someone who knows nothing.

## 0. Rules (first)
- **Know only what the training says.** Do not use what the session already knows about the product, the partner or the code. When the training does not say how to do something, that is a friction finding (the training has a gap), not something to work out from memory.
- **Phone layout, main entry** (CLAUDE.md rule 0): 375 x 812; enter the way a real user does (the public site address), never a plugin port. Say in the report where desktop width was used.
- **Account (owner 2026-12-15): the owner's own Property Forager account may be used** ("it is an extension of myself"), through the browser's existing signed-in session. The session never types, fills or submits a password, never ticks the terms box and never presses Sign in: if the site shows a sign-in page (as it did on 2026-12-15, "session expired"), stop and ask the owner to sign in, then carry on. Label every lead the run creates with TEST in a visible field so it cannot be mistaken for a real seller, use made-up sellers and addresses (never a real person's data), and report each record created so the owner can archive it. Never delete.
- **Nothing leaves the site.** The simulation fills Property Forager only. Nothing is posted to the partner's site, nothing is dialed, no message is sent, without the owner's yes for that action.
- **Native dialogs are not clicked** (chrome-ui-session section 1).

## Steps
1. **Set up the run.** Read the program file's field list. Check a browser is connected (chrome-ui-session section 1) and that a test account exists; ask the owner for one if not. Open a notes file `{WORK}/pf-sim-<date>.md` and write each step, what the training said, what you did, and every hesitation as you go. [stays manual: the owner supplies the account]
2. **Find the training.** Start from the front door as a new user and find the in-product training by what the screen tells you. If you cannot find it, that is the first finding. [automated by: none yet - Feature Forge entry to be filed with the Developer concern]
3. **Go through all of it, in order.** Every lesson, unit and exercise. After each unit write in the notes what a new user would now know and can do. Do not skip units that look familiar. [stays manual: reading and doing the training is the point]
4. **Learn the job from the training alone.** Write the job as the training describes it: how a lead is found, what to look for, what to record. Mark each statement with the unit it came from. A statement with no source is deleted. [stays manual: judgement]
5. **Do the job on the site.** Pick or create a test lead the way the training says. Fill in, in the site, everything the partner's form requires (the field list is in the program file). For each field note: where on the site it is entered, whether the training told you, whether the site accepted it. Stop with every field filled or every gap named. [stays manual: this is the test]
6. **File friction as you go, not at the end** (friction-report skill: search first, one task per fix, premium when a step cannot be completed, report line per task). Typical findings: a field the training never mentions, a required partner field the site has no place for, a step that needs a computer on a phone, a message that hides the cause, a slow page (over about 3 seconds). [automated by: none yet - the friction-report skill's own Feature Forge entry]
7. **Report.** One page: what was tested and in which mode; the partner's fields, each marked "entered on the site: yes/no, taught by the training: yes/no"; every finding with its task and premium yes/no; what the next user would trip on; how many hand steps the owner would still have to do. End with whether every required field can be filled on the site, which is the test of the program's first stage. [stays manual: the report is the session's account]
8. **Record what you learned the same day** in Learned, save with `skill_commit.py` if the skill is linked into the skills repo, and update the program file's decision log. [stays manual: judgement of what is a lesson]

## Scripts
None yet. A later piece is a script that reads the program's field list and checks each field against the site's form, so step 5 can be re-run after fixes.

## Learned
- 2026-12-15 (session 94ddf622): created at the owner's request. Not yet run. The owner allowed the use of their own account the same day. The app can open on an expired session with a password filled in by the browser: the owner presses Sign in, never the session. The public marketing page is a different address.

- 2026-12-15 (session 94ddf622): first run stopped at step 2. The training is the Learn tab (about 40 short units). Run it with network tracking on from the first page load (read_network_requests only records from its first call). A sign-in that kept dropping was a server fault, not a user mistake: it was found by timing the first page's requests and reading the backend's own log. Check the two fixes filed that day are live before re-running.

## Automated
(none yet)
- 2026-12-16 (session 94ddf622): checking a portal change at true phone width: the tab's `resize_window` leaves the window 1366 wide, so also run the check in the 375 px frame. Host the frame on a same-origin JSON page (navigate to a small JSON page of the app, then `document.open(); document.write("<iframe id='phone' src='<the app address>' style='width:375px;height:560px;border:0'></iframe>")`), which keeps the owner's signed-in session; an image page (favicon.png) cannot host it. Start `read_network_requests` (with clear) before the frame loads, read durations with `contentWindow.performance.getEntriesByType('resource')` and return only numbers (URLs with query strings are blocked from javascript_tool output). What the first page asks for differs by width, so measure at 375 px.
