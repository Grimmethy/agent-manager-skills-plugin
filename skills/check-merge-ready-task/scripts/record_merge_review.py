#!/usr/bin/env python3
"""Store the evidence that a hub's merge commit was reviewed, so gather.py (hubcheck.py) can pass it.

usage: record_merge_review.py <reviewed record json> <merge sha> --repo <repo root>

The record is the scratch task record of a REVIEW-ONLY task whose rawDiff is the delta of the merge commit (the diff between git's own merge of its parents and the commit),
after the real review-task.js has run on it. This script refuses unless: the record's status is 'approved' with at least two real votes, the merge commit has two parents,
and the record's changed lines are exactly the recomputed delta of THIS merge sha. It then writes ~/.local/state/build-loop/merge-reviews/<sha>.json. It writes nowhere else
and never touches a queue.
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hubcheck as hc  # noqa: E402


def main(argv):
    if len(argv) < 5 or '--repo' not in argv:
        print(__doc__)
        return 2
    rec_path, sha = argv[1], argv[2]
    repo = argv[argv.index('--repo') + 1]
    state_dir = os.environ.get('BUILD_LOOP_MERGE_REVIEWS') or hc.STATE_DIR
    rec = json.load(open(rec_path))
    votes = [v for v in (rec.get('localVotes') or []) if isinstance(v, dict)]
    if rec.get('status') != 'approved':
        print(f'REFUSED: the record status is {rec.get("status")!r}, not approved')
        return 1
    if len(votes) < 2:
        print(f'REFUSED: only {len(votes)} recorded vote(s); the real review records at least two')
        return 1
    delta = hc.merge_delta(repo, sha)
    if delta is None:
        print(f'REFUSED: {sha[:8]} is not a two-parent merge commit in {repo}')
        return 1
    full = hc._git(repo, 'rev-parse', sha).stdout.strip()
    if hc.digest(rec.get('rawDiff') or '') != hc.digest(delta):
        print('REFUSED: the record\'s diff is not this merge commit\'s delta (it would not match what is on the branch)')
        return 1
    os.makedirs(state_dir, exist_ok=True)
    out = hc.merge_review_path(full, state_dir)
    with open(out, 'w') as f:
        json.dump({'mergeSha': full, 'verdict': 'approved', 'deltaDigest': hc.digest(delta), 'record': rec.get('id'), 'reviewedAt': rec.get('reviewedAt'),
                   'votes': len(votes), 'changedLines': len(hc.changed_lines(delta))}, f, indent=2)
    print(f'RECORDED {out}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
