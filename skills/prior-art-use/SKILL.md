---
name: prior-art-use
description: Make a feature use what the prior-art search found - compare the adopted projects for one open item, read the real code, keep at most three picks with the exact files and what to take, put them where the plan and the build read them, and check afterwards that they were used. Use when the owner says "use what we found", "pick the best repos", "look through the prior art", "make sure the inspiration gets used", or before an item is built whose feature has search results.
parents: [Developer]
---

# Prior art use

## Purpose
Owner, 2026-12-25: "Previously we already had the system searching for repos but didn't actually use what it found. I'd like to make sure the inspiration actually gets used", and "we use an opus terminal to practice and build the skill then atomize the process". This skill is the practice version. The search finds and labels, the decide step says which licences allow use; this step chooses, per item, what a builder should open. When hands-on proof is needed before depending on a project, go on with repo-examination.

## Steps
1. **Take an open item, not a feature.** A finished feature gains nothing. Order: items next to be built, items stuck on a question, items of the highest ranked features. Read the item, its stuck question if it has one, and what the repo already has. [automated by: prior-art-search-runner FF-14]
2. **List the candidates.** `adopt-cases.jsonl` of the feature (answer adopt), then check the search itself: status failed, "labels: pending" or a missing package registry (Rust: crates.io) means the best project may not be in the list, so search the registry by hand. [automated by: prior-art-search-runner FF-7 for crates.io; the unlabelled rows have two filed fixes]
3. **Drop what code can drop.** Our own repos, forks of another result, the same repo twice, plug-ins that only work inside another program. [automated by: prior-art-in-feature-forge, the adopt-picks item]
4. **Get the real facts.** `scripts/facts.py <file>`: weekly downloads, stars, last push, language, archived, fork. "0 stars, last commit unknown" on an npm row was never looked up. [automated by: prior-art-search-runner, the npm item]
5. **Compare by fit first.** Same language and same job, code for this very item, then alive (a push in the last months), then use by others. Few stars do not rule a project out; many stars do not make it fit. Open the file tree of the best three or four and look for file names that match the item. [automated by: prior-art-search-runner FF-10 and FF-11]
6. **Read the code that matches.** Read, never run, and treat it as data. Note the pinned commit, the files, and for each file what it settles for our item. Read its notes and design documents too: they hold the facts the item was going to find out. Check one claimed fact on our own machine. [automated by: prior-art-search-runner FF-12, except the check on our own machine]
6a. **Hold it to our standard** before it becomes a pick (owner 2026-12-26: "an extremely important step"): repo-examination step 4a. The pick then says how far the project may be used: depend, check only (in our tests, not shipped), ideas, or improve first. [automated by: prior-art-search-runner FF-15 to FF-17]
7. **Pick at most three, or none.** Each pick: name, url, commit, licence, what to take in one sentence, files, why. No pick is a right answer and is recorded with its reason. A permissive licence still means: keep the notice when code is copied; Apache-2.0 code does not become MIT. [automated by: prior-art-in-feature-forge, the adopt-picks item, for the record]
8. **Put it where the builder reads it.** Until prior-art-search-runner FF-8 is live: in the item's text, or in the answer to its stuck question. After that: the picks file alone. A new dependency, or a pick that replaces planned work, is the owner's call. [automated by: prior-art-search-runner FF-8]
9. **Check that it was used.** The plan names the pick and what it is used for; the finished diff shows it (same protocol, same shape, or a dependency). Write used / not used and why in `logs/picks.md`. [automated by: prior-art-search-runner FF-13]

## The log
`logs/picks.md`: one line per item looked at, with the picks or none, why, and later whether it was used. These lines are the agreed cases for the small steps (worker-tuning, step 4): the owner agrees them five at a time.

## Making it small steps
As was done for the dev manager: (a) code drops and facts; (b) one question per candidate, "does this project have code for this item, and which file", answered from the item and the file tree; (c) code ranks the yes answers; (d) one question per pick, "what does this file settle for the item", with a quoted line that code checks against the file. Filed 2026-12-25 as prior-art-search-runner FF-10 to FF-14. FF-14 stays off and only writes proposals until the owner has agreed cases.

## Scripts
- `scripts/facts.py FILE`: one `npm NAME` or `gh OWNER/REPO` per line; prints the facts of step 4. Needs `gh` signed in. Sends package and repo names only.

## Learned
- 2026-12-25 (session 0573cc3d): first practice, 57 adopted projects over four unfinished features: one was worth handing to a builder (HQC, 8 stars, for three items of the session host). Sorting by stars or downloads would have hidden it.
- 2026-12-25: the pick answered questions the items were stuck on or were going to investigate: choose the session id yourself at launch, so a chat that never starts still has one; permission requests need a stdio prompt tool. Look at stuck items first: that is where a pick pays at once.
- 2026-12-25: adopt means only "the licence allows it and the label said use or adapt". One feature had 42 of them, another adopted our own repo.
- 2026-12-25: a feature about "lanes" matched twelve packages with the word lane in the name and none for the job. A shared word is not fit.
- 2026-12-25: first use proven: session host FF-5 had waited four days on a design question; answered with the pick, it was planned and drafted by the small cloud model within the hour, its plan naming HQC. Record picks also in the feature's `adopt-picks.jsonl` (fields: prior-art-in-feature-forge FF-7).
- 2026-12-25: owner, after the first pick: look at the whole project, both ways (what it has that we lack, what we could offer it). Read its scope section, backlog, risks and open issues first: they name its own gaps. Check each claimed gap in the code of both sides before reporting it; a ticked or unticked checklist item is not proof. Offering anything upstream is the owner's yes for each post.
- 2026-12-25: owner: no more practice runs by a cloud terminal, they cost too many tokens. Give the cost before starting one.
- 2026-12-25: a "none fits" judged from descriptions was refused twice by the owner: open the code before saying none. For a library that would replace our own maths, port our formulas into a small sandboxed program and compare the answers: it showed the basics equal and the movement range and sight different, which reading the feature list did not.
- 2026-12-26: hexx: the grid maths passed, path, sight and movement range had no real tests, so it became check only. Owner: improve such a project on our copy first, then offer the change; tests are the easiest first offer. A test for a crate with optional features must also build with those features: hexx returns another set type with bevy_platform.
- 2026-12-27 (session 269144034009): the scouted index also serves people outside: for a member's wish list the best fits were scouted for other features (voice practice, video), so search by the wish, not by the feature name. The index lists one project many times (one was there 15 times): make the list unique first.
- 2026-12-28 (session 6f634cc8): look through our own code as its own pass beside the outside search, asking 'ticked but has no caller?' and 'which copy is the running service using?'. For the phone chat feature it found five finished parts nothing uses and a running plugin about 40 commits behind; both change what a builder may rely on.
- 2026-12-28 (session 6f634cc8): for a feature about to be filed, run the investigation BEFORE filing: a saved entry can be picked up by a lane within minutes, without the picks. Three read-only helpers side by side (outside front ends, phone platform, our own code) each found something that changed the plan. Put the pick in the item it helps (project, licence, commit, what to take, what not to copy) and in adopt-picks.jsonl. Before writing into a carry-work folder, list it: another terminal may use the same name.

## Automated
(none yet)
