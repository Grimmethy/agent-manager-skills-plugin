#!/usr/bin/env python3
"""Record verdicts from a JSON file, then re-list and say what is still unverified (new branches can appear mid-round).

usage: post_verdicts.py TODO.json VERDICTS.json
VERDICTS.json: {"<head-sha-prefix>": {"verdict": "merge|needs-work|hold|discard", "reasons": ["specific evidence", ...]}, ...}
Project, sha and url-encoding are resolved from TODO.json (made by todo.py). source is always "chat".
Every todo branch must have an entry (prefix matches exactly one head); extra entries are an error.
Uses POST /api/git/branches/verdicts (one request) when the dashboard has it, else one request per verdict.
"""
import json, subprocess, sys, urllib.error, urllib.parse, urllib.request

todo = json.load(open(sys.argv[1]))
verdicts = json.load(open(sys.argv[2]))
unmatched = set(verdicts)
for b in todo:
    hits = [p for p in verdicts if b["headSha"].startswith(p)]
    if len(hits) != 1:
        sys.exit(f"no/ambiguous verdict for {b['branch']} ({b['headSha'][:9]}): {hits}")
    unmatched.discard(hits[0])
if unmatched:
    sys.exit(f"verdict entries matching no todo branch: {sorted(unmatched)}")
items = []
for b in todo:
    p = next(p for p in verdicts if b["headSha"].startswith(p))
    v = verdicts[p]
    assert v["verdict"] in ("merge", "needs-work", "hold", "discard") and v["reasons"], p
    items.append((b, v))

# One request when the dashboard has the batch route (POST /api/git/branches/verdicts: no per-verdict project refresh, so a 35-branch round takes
# seconds instead of ~10 s each); a 404/405 means the dashboard predates it, so fall back to one request per verdict.
def post(url, payload, timeout):
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"}, method="POST")
    return urllib.request.urlopen(req, timeout=timeout)

batched = False
try:
    r = post("http://localhost:7420/api/git/branches/verdicts", {"verdicts": [
        {"branch": b["branch"], "project": b["project"]["repoRoot"], "sha": b["headSha"], "verdict": v["verdict"], "reasons": v["reasons"], "source": "chat"}
        for b, v in items]}, 300)
    results = json.load(r)["results"]
    for (b, v), res in zip(items, results):
        print("OK " if res.get("succeeded") else "ERR", v["verdict"], b["project"]["repoRoot"].rsplit("/", 1)[-1], b["branch"][:70],
              "" if res.get("succeeded") else res.get("reason", ""))
    batched = True
except urllib.error.HTTPError as e:
    if e.code not in (404, 405):
        print("ERR batch", e.code, e.read()[:200])
        batched = True   # a real error from the batch route: do not silently re-post everything one by one
except (urllib.error.URLError, OSError) as e:
    print("ERR batch", e)
    batched = True
if not batched:
    for b, v in items:
        url = "http://localhost:7420/api/git/branches/%s/verdict?project=%s" % (
            urllib.parse.quote(b["branch"], safe="/"), urllib.parse.quote(b["project"]["repoRoot"], safe=""))
        try:
            r = post(url, {"verdict": v["verdict"], "reasons": v["reasons"], "source": "chat", "sha": b["headSha"]}, 300)
            print(r.status, v["verdict"], b["project"]["repoRoot"].rsplit("/", 1)[-1], b["branch"][:70])
        except urllib.error.HTTPError as e:   # 404 not listed, 400 bad body, 409 head moved -> re-verify
            print("ERR", e.code, e.read()[:200], b["branch"][:70])
print("--- read-back")
subprocess.run([sys.executable, __file__.replace("post_verdicts.py", "todo.py"), "/dev/null"])
