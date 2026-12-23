#!/usr/bin/env python3
"""record_verdict.py <repoRoot> <branch> <full head sha> <merge|discard|needs-work|hold> <reason> [more reasons ...]

Records ONE branch verdict (source: chat) through the dashboard's verdict route, the same route the Unmerged Branches card uses.
A verdict only labels the branch: it merges and deletes nothing. The merge loop, or scripts/merge_ready.sh, acts on a merge verdict.
Never use the dashboard's Discard button: a discard is recorded as a verdict and the branch goes to the discard pool by itself.

A merge over a standing needs-work or hold of a person on the same commit is refused (409 text with that verdict's time). When the reason for it is
gone, name it: REPLACES_TIME=<its verifiedAt> SUPERSEDE_REASON="<why it no longer holds>" record_verdict.py ... (merge_ready.sh passes both on).

Write reasons a person can check: what you read, what you ran, what you did NOT run.
"""
import json
import os
import sys
import urllib.request

if len(sys.argv) < 6 or sys.argv[4] not in ('merge', 'discard', 'needs-work', 'hold'):
    print(__doc__)
    sys.exit(1)
repo, branch, sha, verdict = sys.argv[1:5]
reasons = [r for r in sys.argv[5:] if r.strip()]
item = {'branch': branch, 'project': repo, 'sha': sha, 'verdict': verdict, 'reasons': reasons, 'source': 'chat'}
item.update({k: os.environ[k.upper()] for k in ('replaces_time', 'supersede_reason') if os.environ.get(k.upper())})
body = json.dumps({'verdicts': [item]}).encode()
req = urllib.request.Request('http://127.0.0.1:7420/api/git/branches/verdicts', data=body, headers={'Content-Type': 'application/json'})
try:
    out = json.loads(urllib.request.urlopen(req, timeout=600).read().decode() or '{}')
    bad = [r for r in out.get('results', []) if not r.get('succeeded', True)]
    if bad:  # 2026-12-08: the route answers 200 with succeeded:false (e.g. a stale cached head); that is NOT recorded
        print('verdict REFUSED:', json.dumps(bad)[:900]); sys.exit(1)
    print('verdict recorded:', json.dumps(out)[:160])
except Exception as exc:  # noqa: BLE001
    print('verdict call failed or did not answer in time:', exc)
    sys.exit(1)
