---
name: course-replay-pull
description: Pull transcripts of recorded classes and live sessions the owner is entitled to (a partner's replays tab with Zoom cloud-recording links, a course site's replays) into a private local library for the Student profession to learn from. Use when the owner says "pull the transcripts", "save the replays", "get the class recordings", "train on the course", or a new replay appears.
parents: [Student]
---

# Course replay pull

## Purpose
Owner, 2026-12-15: "If we can't train the system on paid training materials then there is no point in paying for training" and "just pull the transcripts now, we'll worry about security later". This is the hand-run version of the Student profession's intake. The saved text is PRIVATE: it never goes into a public repo, a skill, a post or a Discord answer (Cletus answers in his own words). Specific partner names, folders and links live in the program file in `{WORK}` (`program-<topic>-<date>.md`), not here.

## Steps
1. **Check the program file** for the provider's public terms (copy limits) and what is already saved (`{WORK}`, and the transcripts folder it names). Read the public terms page without signing in and quote the limits there if not yet recorded. [stays manual: judgement of what the terms mean]
2. **Open the replays page in the owner's already signed-in browser session** (never type a password; if a sign-in appears stop and ask). List the classes and counts with `javascript_tool`. Never press anything that logs the owner's activity ("I attended", "mark watched"). [claude-only: Chrome extension; fallback: the owner exports the list] [automated by: none yet - Student concern "Student joins Zoom meetings and live training sessions" plus the paid-course-material concern (Developer)]
3. **Open one replay on its own tab**: `location.href = a.href` from the card's "Watch now" link (an `a.click()` opens a tab outside the group). The share page needs no sign-in. Make a real `left_click` on the Transcript tab. [automated by: none yet - same concerns]
4. **Start the receiver** as a background task and note its pid: `scripts/recv_multi.py <output folder>` for many files (POST /<filename>, keeps running) or `scripts/recv_once.py <output file>` for one. Listens on 127.0.0.1:7791 only. [stays manual: a one-shot helper]
5. **Collect and send** with `scripts/collect_send_compact.js` (one call: replace NAME, DATE, FILE; fire and forget). For a whole class use the per-replay batch pattern in Learned (links kept in the replays page's localStorage; batch A navigates, batch B clicks Transcript and runs the script). The first send may hang until the owner clicks a Zoom permission prompt on their screen: say so, never click it for them. Check the file arrived (`ls -la`, `head`). [automated by: none yet - bulk saver in the Student concern]
6. **Name and file** it in the private transcripts folder (a `live-replays/` subfolder, `GMT<yyyymmdd>-<class>-replay.md`), one file per session, with a header line holding class, date and the date pulled. Add it to the program file's list. [stays manual: filing]
7. **Stop the receiver by its pid** and report: sessions saved, sizes, any gap, anything skipped. [stays manual: report]

## Scripts
- `scripts/recv_multi.py <outdir>`: receiver that keeps running, one file per POST path.
- `scripts/recv_once.py <outfile>`: one-shot local receiver (127.0.0.1:7791).
- `scripts/collect_send_compact.js`: the short one-call collect and send.
- `scripts/collect_zoom_transcript.js`: collector for the Zoom share-page transcript, plus the send snippet.

## Learned
- 2026-12-15 (session 94ddf622): first run. A 65 minute session came out as 478 rows (about 60 kB) in one call. Only the first line of each speaker block carries speaker and time; the rest are continuation lines (write them as "(continued)"). A Blob download from the page left no file; the local receiver worked once the owner allowed a Zoom prompt. By hand each replay is about four tool calls, so for hundreds of replays build the Student's bulk saver instead of doing them in a session.
- 2026-12-15: take the replay classes that show the real work first, then the rest.

- 2026-12-15 (session 94ddf622): for a class with many replays, open the class dialog once on the replays page and store the replay links in that page's localStorage (`JSON.stringify` of the "Watch now" hrefs), then for each replay: batch A = navigate to the replays page, `location.href = JSON.parse(localStorage.replay_links)[i]`, wait 6, screenshot; batch B = real click on the Transcript tab (1064,108), wait 3, collect and send. A batch stops at the first action after a site change, so A and B must be separate calls; the first call of B is answered "repeat the identical call once" unless the page was seen (the screenshot in A counts, but repeat anyway when asked). Use `scripts/recv_multi.py <outdir>` (POST /<filename>) so one receiver serves all files; stop it by its pid at the end. A replay costs about 3 tool calls by hand.
- Zoom's own transcript is machine-made (names of attendees are Zoom display names, other bots such as a notetaker are in the chat).

- 2026-12-15 (session 94ddf622): 14 of 15 replays of one class came out as 460 to 1,180 transcript lines each (64 to 170 KB). One replay was a Google Drive video link instead of a Zoom share page: its Transcript button was greyed out, so it has no text; record it as a gap (a download needs the owner's yes with the size, and speech-to-text goes through the pipeline or the GPU broker). Zoom page titles vary ("Recording 1", the class name): name files by date and class, not by the page title.

- 2026-12-15 (session 94ddf622): keep a per-class list of saved sessions in the program file so a new replay is a diff, not a re-pull.

- 2026-12-15 (session 94ddf622): a single-threaded receiver can block on one stalled connection (a page waiting on a permission prompt leaves a half-sent request) and then every later POST silently vanishes while the page still reports 'sent N'. recv_multi.py is now threaded with a 60 s socket timeout. ALWAYS prove arrival: after each send run `ls -la <outdir> | grep <name>` (or test the receiver with `curl -m 5 -X POST --data x http://127.0.0.1:7791/zz-test.txt` and expect 204) before moving to the next replay. Four transcripts were redone because this check was skipped.

- 2026-12-15 (session 94ddf622): the page-to-receiver POST can start failing with no prompt on screen: `fetch` rejects in about 26 ms ("Failed to fetch") while `curl` to the same receiver returns 204. Cause: the browser's per-site permission for reaching this computer's own services (set to Blocked or expired). Fix, done by the owner in the browser: address bar icon at the left end > Site settings > the local network / apps on this device permission > Allow (all Zoom replay pages are one site). Test before a run with an AbortController fetch of a small POST (expect "ok" and a file in the output folder). Use `await fetch(...)` in the collector, never fire and forget: a blocked request then shows as an error in the same call instead of a false "sent N".

- 2026-12-15 (session 94ddf622): before pulling a class, compare its dates with what is already local (the earlier Zoom exports match by `GMT<yyyymmdd>` in the file name) and pull only the missing dates. Some replays have no transcript: the page says "No transcript available", the older `rec/play` player shows only chat, or the link is a Drive video with a greyed Transcript button. Detect it with the collector's `no-transcript` answer (the first collect call returns it when there is no `.transcript-list-item`), note the gap in the program file, and move on; a gap needs the video downloaded (owner yes, size first) and speech-to-text through the pipeline or GPU broker.

## Automated
(none yet)
- 2026-12-16 (session 94ddf622): the same save-then-learn flow was used for another vendor's material (a public page with videos, handouts and linked articles): YouTube auto captions via a current yt-dlp in a private venv gave transcripts without speech-to-text (video files can still 403); Drive connector downloads stop at 10 MB. Filed as its own CEO concern (batches of three, verdict per item, upsell list); this skill does not cover it yet.
