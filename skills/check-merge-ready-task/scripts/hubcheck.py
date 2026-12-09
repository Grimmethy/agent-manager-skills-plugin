#!/usr/bin/env python3
"""The 'reviewed-diff' check for a HUB branch (many pieces on one branch), used by gather.py.

A plain task's branch is ONE commit and gather compares it with the record's rawDiff. A hub branch is many commits (one per piece, each with a `Task: <id>` trailer)
plus merge commits, so comparing the whole branch with one piece's rawDiff can never pass. This module checks the branch commit by commit:

  * a normal commit must carry the added/removed lines of the record named in its `Task:` trailer (context lines and index lines are ignored, so a piece rebased onto a
    moved base still matches);
  * a merge commit is judged by what it changed BEYOND git's own merge: the diff between `git merge-tree --write-tree <parent1> <parent2>` and the merge commit. An empty
    delta (a clean merge) passes. A non-empty delta (conflict resolutions, edits made while merging) passes only if a review of exactly that delta was recorded with
    record_merge_review.py (a real review-task.js run on a record whose rawDiff is that delta).

Read-only: it runs git and reads files, nothing else.
"""
import hashlib
import json
import os
import re
import subprocess

_MARKER = re.compile(r'^([+-](?:<{7}|>{7}))\s.*$')
STATE_DIR = os.path.expanduser('~/.local/state/build-loop/merge-reviews')


def changed_lines(diff):
    """The ordered +/- lines of a diff plus its `diff --git` file lines (---/+++ headers, hunk headers, context and index lines dropped)."""
    out = []
    for l in diff.splitlines():
        if l.startswith('diff --git'):
            out.append(l)                      # which file the lines belong to matters
        elif l.startswith(('+++', '---')):
            continue
        elif l.startswith(('+', '-')):
            out.append(_MARKER.sub(r'\1', l))   # conflict-marker labels (a sha or a ref name) depend on how merge-tree was called, not on the content
    return out


def digest(diff):
    return hashlib.sha256('\n'.join(changed_lines(diff)).encode()).hexdigest()


def _git(repo, *a, timeout=120):
    return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, timeout=timeout)


def merge_delta(repo, sha):
    """None if `sha` is not a two-parent merge; else the diff between git's own merge of its parents and `sha` (empty string = nothing beyond git's merge)."""
    parents = _git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
    if len(parents) != 2:
        return None
    tree = _git(repo, 'merge-tree', '--write-tree', parents[0], parents[1]).stdout.split('\n', 1)[0].strip()
    if not re.fullmatch(r'[0-9a-f]{40,64}', tree):
        return None
    return _git(repo, 'diff', tree, sha).stdout


def task_id_of(message):
    m = re.search(r'^Task:\s*(\S+)', message, re.M)
    return m.group(1) if m else None


def merge_review_path(sha, state_dir=None):
    return os.path.join(state_dir or STATE_DIR, f'{sha}.json')


def check_hub_commits(repo, base, branch, pipeline_dir, state_dir=None, queue_states=('done', 'review', 'approved', 'blocked')):
    """Returns [(kind, check, detail), ...] for gather.py to print. `branch` is a ref such as origin/agent/x; `base` such as origin/master."""
    shas = _git(repo, 'rev-list', '--reverse', f'{base}..{branch}').stdout.split()
    res = []
    bad_pieces, ok_pieces, unmatched = [], 0, []
    bad_merges, ok_merges, clean_merges = [], 0, 0
    for sha in shas:
        parents = _git(repo, 'rev-list', '--parents', '-n', '1', sha).stdout.split()[1:]
        if len(parents) == 2:
            delta = merge_delta(repo, sha)
            if delta is None:
                bad_merges.append(f'{sha[:8]} (could not compute the merge delta)')
            elif not changed_lines(delta):
                clean_merges += 1
            else:
                ev = None
                try:
                    ev = json.load(open(merge_review_path(sha, state_dir)))
                except Exception:
                    pass
                n = len(changed_lines(delta))
                if ev and ev.get('verdict') == 'approved' and ev.get('mergeSha') == sha and ev.get('deltaDigest') == digest(delta):
                    ok_merges += 1
                else:
                    why = 'no recorded review' if not ev else ('review not approved' if ev.get('verdict') != 'approved' else 'the recorded review is for a different delta')
                    bad_merges.append(f'{sha[:8]} ({n} changed lines beyond git\'s own merge; {why})')
            continue
        msg = _git(repo, 'log', '-1', '--format=%B', sha).stdout
        tid = task_id_of(msg)
        rec = None
        if tid:
            for st in queue_states:
                p = os.path.join(pipeline_dir, 'queue', st, tid + '.json')
                if os.path.exists(p):
                    try:
                        rec = json.load(open(p))
                    except Exception:
                        rec = None
                    break
        if not rec or not rec.get('rawDiff'):
            unmatched.append(f'{sha[:8]} ({tid or "no Task: trailer"})')
            continue
        shown = _git(repo, 'show', sha, '--format=').stdout
        if changed_lines(shown) == changed_lines(rec['rawDiff']):
            ok_pieces += 1
        else:
            bad_pieces.append(f'{sha[:8]} ({tid})')
    if bad_pieces:
        res.append(('FAIL', 'reviewed-diff', f'{len(bad_pieces)} hub commit(s) differ from their reviewed record: {", ".join(bad_pieces)}'))
    if bad_merges:
        res.append(('FAIL', 'reviewed-diff', f'merge commit(s) changed more than git\'s own merge without a recorded review: {", ".join(bad_merges)}'))
    if unmatched:
        res.append(('NOTE', 'reviewed-diff', f'{len(unmatched)} hub commit(s) have no record with a rawDiff to compare with: {", ".join(unmatched)}'))
    if not bad_pieces and not bad_merges:
        res.append(('PASS', 'reviewed-diff', f'{ok_pieces} piece commit(s) match their reviewed records; merge commits: {clean_merges} clean, {ok_merges} with a recorded review of their delta'))
    return res
