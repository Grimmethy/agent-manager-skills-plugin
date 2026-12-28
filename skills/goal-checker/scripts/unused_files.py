#!/usr/bin/env python3
"""List code files added to a repo's main branch since a date that nothing outside tests and documents names. Reads git only."""
import argparse
import os
import re
import subprocess
import sys

CODE = re.compile(r"\.(js|mjs|cjs|py)$")
SKIP = re.compile(r"(^|/)(tests?|__tests__|fixtures?|vendor|node_modules|docs?)/|\.(test|spec)\.|(^|/)test_|_test\.", re.I)
NOT_A_USER = [":!*.md", ":!*.txt", ":!*.jsonl", ":!*allowlist*"]


def git(repo, *args, ok=(0,)):
    done = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    if done.returncode not in ok:
        raise RuntimeError(done.stderr.strip() or f"git {args[0]} failed")
    return done.stdout


def main_ref(repo):
    for ref in ("origin/HEAD", "origin/main", "origin/master", "HEAD"):
        if git(repo, "rev-parse", "-q", "--verify", ref, ok=(0, 1)).strip():
            return ref
    raise RuntimeError("no main branch found")


def unused(repo, since):
    """(new code files, those nothing names) on the main branch."""
    ref = main_ref(repo)
    here = set(git(repo, "ls-tree", "-r", "--name-only", ref).splitlines())
    added = git(repo, "log", f"--since={since}T00:00:00", "--diff-filter=A", "--name-only", "--format=", ref).splitlines()
    new = sorted({f for f in added if f in here and CODE.search(f) and not SKIP.search(f) and not f.endswith("__init__.py")})
    names = {}
    for f in new:
        names.setdefault(os.path.splitext(os.path.basename(f))[0], []).append(f)
    used = set()
    if names:
        hits = git(repo, "grep", "-owE", "|".join(re.escape(n) for n in names), ref, "--", ".", *NOT_A_USER, ok=(0, 1))
        for line in hits.splitlines():
            path, _, name = line[len(ref) + 1:].rpartition(":")
            if name in names and path not in names[name] and not SKIP.search(path):
                used.add(name)
    return new, sorted(f for n, files in names.items() if n not in used for f in files)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("repos", nargs="+")
    p.add_argument("--since", required=True, help="YYYY-MM-DD")
    a = p.parse_args(argv)
    failed = False
    for repo in a.repos:
        try:
            new, dead = unused(repo, a.since)
        except (RuntimeError, OSError) as err:
            print(f"{repo}: could not check: {err}", file=sys.stderr)
            failed = True
            continue
        print(f"{repo}: {len(new)} new code files, {len(dead)} that nothing names")
        for f in dead:
            print(f"  {f}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
