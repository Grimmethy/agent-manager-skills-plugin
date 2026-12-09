#!/usr/bin/env python3
"""Mechanical check of the candidate sections a branch ADDS to a Docs/*_CANDIDATES.md.

usage: candcheck.py REPO_ROOT BASE_REF HEAD_SHA DOC_PATH      (BASE_REF from todo.py, e.g. origin/main)
For each added `### AC-n` section (full text not present in the base doc) prints one status:
  DUP-OF-BASE        same Files + same snippet as a base section
  DUP-IN-BRANCH:AC-n same Files + snippet as an earlier added section
  FILE-MISSING:path  the first Files path does not exist at BASE_REF (moved/retired file)
  SNIPPET-NOT-IN-FILE(m/n) at least half the snippet lines are gone from the file
  OK                 none of the above (still read the Problem text: a snippet can contradict it)
The dedupe key is file + snippet, so a candidate refiled under a new path or with a different surrounding window can slip past it; eyeball repeated titles.
"""
import collections, re, subprocess, sys

repo, base, head, doc = sys.argv[1:5]


def git(*a):
    r = subprocess.run(["git", "-C", repo, *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def secs(t):
    return [(m.group(1), m.group(2), m.group(0)) for m in
            re.finditer(r"^### (AC-\d+) · (.*?)\n.*?(?=^### AC-|\Z)", t, re.S | re.M)]


def key(body):
    f = re.search(r"^Files?:\s*(.*)$", body, re.M)
    sn = re.search(r"```\n?(.*?)```", body, re.S)
    files = [x.strip() for x in (f.group(1).split(",") if f else []) if x.strip()]
    return files, sn.group(1) if sn else "", (files[0] if files else "", re.sub(r"\s+", "", sn.group(1)) if sn else "")


new, old = git("show", f"{head}:{doc}") or "", git("show", f"{base}:{doc}") or ""
old_texts = {b.strip() for _, _, b in secs(old)}
old_keys = {key(b)[2] for _, _, b in secs(old)}
seen = collections.defaultdict(list)
added = 0
for ac, title, body in secs(new):
    if body.strip() in old_texts:
        continue
    added += 1
    files, snip, k = key(body)
    st = []
    if k in old_keys: st.append("DUP-OF-BASE")
    if k in seen: st.append("DUP-IN-BRANCH:" + ",".join(seen[k]))
    seen[k].append(ac)
    if files:
        content = git("show", f"{base}:{files[0]}")
        if content is None:
            st.append("FILE-MISSING:" + files[0])
        else:
            have = {l.strip() for l in content.splitlines()}
            lines = [l.strip() for l in snip.splitlines() if len(l.strip()) > 12]
            miss = [l for l in lines if l not in have]
            if lines and len(miss) >= max(1, len(lines) // 2):
                st.append("SNIPPET-NOT-IN-FILE(%d/%d)" % (len(miss), len(lines)))
    print(ac, "|", title[:60], "|", files[:1], "|", " ".join(st) or "OK")
print(f"{added} added section(s)")
