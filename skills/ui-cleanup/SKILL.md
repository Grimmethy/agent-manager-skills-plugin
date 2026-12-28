---
name: ui-cleanup
description: Clean up a cluttered screen or tab - measure it at phone width, group what takes the space, verify anything believed dead before removing it, grill the owner on keep/fold/remove, then file. Use when the owner says "it's cluttered", "clean up the UI", "clean up this tab", "simplify this screen", "UI cleanup".
parents: [Developer]
---

# UI cleanup

## Purpose
Owner, 2026-12-19: "We need to make sure that UI cleanup is a skill." First run and worked example: the Workers tab (design: {WORK}/design-workers-tab-2026-12-19.md). A UI designer role is planned to own this.

## Steps
1. **Open the screen as the owner does**: dashboard main port at 375 px (chrome-ui-session). Say the mode. Change nothing. [stays manual: looking is the session's job]
2. **Measure it**: total height, and each block's height and title, by script in the page; report it in phone screens with a short table of the biggest blocks. Time the load and read the slow requests. [stays manual: no filed item yet; candidate for the UI-conformance checks]
3. **Check what you are told is dead or done**: is the old part still running (processes, logs), is a "merged" hide/collapse helper actually called, does anything else use a file a removal would delete. [stays manual: judgement of what to check]
4. **File wrong or slow things as they are found** (friction-report), apart from the layout. [stays manual: friction rules]
5. **Grill** (grill-topic): what the first screen must answer; per block keep, fold or remove; what moves to a sub window; failure states. Explain each control in plain words. [stays manual: the owner's design choices]
6. **File after the owner's yes** (ff-entry-update): search first; one entry per repo; update other entries the design touches instead of repeating them. [stays manual: rule 1a]
7. **After the build merges, measure again** and compare with step 2. [stays manual: no filed item yet]

## Learned
- 2026-12-19 (Workers tab): 25 phone screens, mostly repeated per-item tables, full cards for switched-off things and finished history; measure first, the owner decides fast from a size table.
- 2026-12-19: "reviewers were folded into workers" was half true (daemons still ran), and the filed removal step would have deleted a script the workers use.
- 2026-12-19: an entry marked merged (show one offline cloud card) had its helper loaded but never called.
