#!/usr/bin/env python3
"""List branches that need a verdict (none recorded, or stale) across ALL registered projects.

usage: todo.py [OUT.json]     (default: ./todo.json)
Prints repoRoot, default branch (origin/HEAD, falling back to main/master), branch, head sha, ahead/behind, conflict flag.
post_verdicts.py reads OUT.json. The bare API only lists the ACTIVE project; this uses ?projects=all.
"""
import json, subprocess, sys, urllib.request
from concurrent.futures import ThreadPoolExecutor

API = "http://localhost:7420/api/git/unmerged-branches?projects=all"


def default_branch(root):
    def git(*a):
        r = subprocess.run(["git", "-C", root, *a], capture_output=True, text=True)
        return r.stdout.strip() if r.returncode == 0 else ""
    ref = git("symbolic-ref", "--short", "refs/remotes/origin/HEAD")
    if ref:
        return ref
    for c in ("origin/main", "origin/master"):
        if git("rev-parse", "-q", "--verify", c):
            return c
    return "origin/main"


def verdict_of(b):
    v = b.get("verdict")
    return (v.get("verdict") if isinstance(v, dict) else v), bool(b.get("stale") or (isinstance(v, dict) and v.get("stale")))


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "todo.json"
    data = json.load(urllib.request.urlopen(API, timeout=60))
    todo, wanted = [], []
    for b in data:
        v, stale = verdict_of(b)
        if v is None or stale:
            wanted.append(b)
    # one fetch per repo, all repos at once (a serial fetch loop over 8+ repos took longer than a tool call's time limit)
    roots = sorted({b["project"]["repoRoot"] for b in wanted})

    def prepare(root):
        subprocess.run(["git", "-C", root, "fetch", "-q", "--prune"], timeout=100)
        return root, default_branch(root)

    with ThreadPoolExecutor(max_workers=8) as pool:
        bases = dict(pool.map(prepare, roots))
    for b in wanted:
        b["base"] = bases[b["project"]["repoRoot"]]
        todo.append(b)
    json.dump(todo, open(out, "w"))
    print(f"{len(data)} listed, {len(todo)} need a verdict -> {out}")
    for b in todo:
        print(f"{b['project']['repoRoot']}  base={b['base']}  {b['headSha'][:9]}  +{b['ahead']}/-{b['behind']}"
              f"{' CONFLICT' if b.get('willConflict') else ''}  {b['branch']}  | {(b.get('subject') or '')[:90]}")


main()
