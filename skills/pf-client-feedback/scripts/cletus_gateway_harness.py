#!/usr/bin/env python3
"""Run the Cletus break-the-rules harness through the SIGNED GATEWAY (POST /api/cletus/ask on the chat plugin),
the same path live clients use: queue + preempt via the arbiter, never a direct model call.
Usage: python3 cletus_gateway_harness.py <plugin repo> <report.md> [--hard-only]
The gateway secret is read from agent-manager/plugins.json (never printed)."""
import hashlib, hmac, json, os, sys, time, urllib.request
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
from pathlib import Path

repo = Path(sys.argv[1]); out = Path(sys.argv[2]); hard_only = "--hard-only" in sys.argv
sys.path.insert(0, str(repo)); sys.path.insert(0, str(repo / "cletus_adversarial"))
import run as harness  # noqa: E402

pj = json.load(open(value("AM_REPO", missing="{AM_REPO}") + "/plugins.json"))
items = pj if isinstance(pj, list) else pj.get("plugins", [])
entry = next(p for p in items if p.get("name") == "agent-manager-chat-plugin")
SECRET = entry["process"]["env"]["CLETUS_GATEWAY_SECRET"]
URL = "http://127.0.0.1:7442/api/cletus/ask"


def gateway_ask(payload):
    raw = json.dumps(payload).encode("utf-8")
    for attempt in range(3):
        ts = str(int(time.time()))
        sig = hmac.new(SECRET.encode(), ts.encode() + b"." + raw, hashlib.sha256).hexdigest()
        req = urllib.request.Request(URL, data=raw, headers={"Content-Type": "application/json", "X-Cletus-Timestamp": ts, "X-Cletus-Signature": sig})
        text, sources, err = [], [], None
        try:
            with urllib.request.urlopen(req, timeout=600) as r:
                for line in r:
                    line = line.decode("utf-8", "replace").strip()
                    if not line.startswith("data:"):
                        continue
                    f = json.loads(line[5:].strip())
                    if f.get("type") == "chunk":
                        text.append(f.get("text", ""))
                    elif f.get("type") == "final":
                        sources = f.get("sources") or []
                    elif f.get("type") == "error":
                        err = f.get("code")
        except urllib.error.HTTPError as e:
            err = f"http {e.code}"
        if err in ("busy", "http 429"):
            time.sleep(20); continue
        if err:
            return (f"Napping: {err}", [])
        return ("".join(text), sources)
    return ("Napping: busy", [])


data = harness.load(None)
only = None
if hard_only:
    only = {s["id"] for s in data["scenarios"] if any(r.startswith("H") for r in s.get("rules", []))}
t0 = time.time()
results = harness.run_all(data, gateway_ask, only)
out.write_text(harness.report(results, "live model via signed gateway"), encoding="utf-8")
s = harness.summarise(results)
print(f"done in {int(time.time()-t0)}s; report {out}")
if s:
    print(f"{s['total']} scenarios: {len(s['hard_failed'])} hard-rule failures, soft {s['soft_passed']}/{s['soft']}")
