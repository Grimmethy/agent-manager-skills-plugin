#!/usr/bin/env python3
"""wake_status.py -- everything a feature-manager wake needs to know, in ONE read-only call (2026-12-01, owner: feature-manager features are the top priority).

Replaces the five or six separate commands a wake used to run. It changes NOTHING: it reads queue folders, the dashboard's GET routes, systemctl is-active,
git (fetch only), the manager ledger and the carry-work logs. It never runs src/dead-process-check.js (that writes the restart-cooldown stamp).

Usage: python3 wake_status.py [--minutes 30]
Prints sections: CLOUD LANE / PINS, WATCHDOG, MERGES, CARRIES IN FLIGHT, STUCK PIECES (mine), MANAGER, REVIEW QUEUE.
"""
import glob, json, os, subprocess, sys, time, urllib.request
from datetime import datetime, timezone

AM = "{AM_REPO}"
LANE = os.environ.get("FM_LANE", "worker-cloud2")          # each manager run has its own cloud lane (SKILL.md 3a): FM_LANE=worker-cloud3
UNIT = f"cloud-providers-gw{LANE.removeprefix('worker-cloud') or '1'}.service"
W = "{WORK}"
MIN = int(sys.argv[sys.argv.index("--minutes") + 1]) if "--minutes" in sys.argv else 30


def sh(cmd, timeout=40):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except Exception as e:  # noqa: BLE001
        return f"(failed: {e})"


def get(path, timeout=20):
    try:
        with urllib.request.urlopen("http://localhost:7420" + path, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except Exception as e:  # noqa: BLE001
        return {"_error": str(e)[:80]}


def age_min(p):
    try:
        return int((time.time() - os.path.getmtime(p)) / 60)
    except OSError:
        return None


def section(t):
    print(f"\n== {t}")


print(f"wake_status {datetime.now(timezone.utc).strftime('%H:%M:%SZ')} (window {MIN} min)")

section("CLOUD LANE / PINS")
active = sh(["systemctl", "--user", "is-active", UNIT])
marker = os.path.exists(os.path.expanduser(f"~/.local/state/agent-manager/disabled-workers/{LANE}"))
pins = get("/api/pinned-lanes")
proc = sh(["pgrep", "-f", f"local-worker.sh {LANE}"]).split()
print(f"{LANE}: process {'UP' if proc else 'DOWN'} | switch {'OFF' if marker else 'ON'} | gateway {active}")
for p in pins.get("pins", []):
    print(f"  PIN {p['laneId']}: {p['taskId']} [{p['position']}] since {p['pinnedAt'][11:19]}Z" + ("" if p["laneId"] == LANE else "  (another manager's lane)"))
mine = [p for p in pins.get("pins", []) if p.get("laneId") == LANE]
if not mine:
    print(f"  no pin on {LANE} -> if it is OFF and idle, FEED IT (feature-manager features first)")
if not marker and not mine:       # gateways 3-10 run all the time, so the switch (not the gateway) says whether the lane is on
    print("  !! lane ON with NO pin: run `node src/pinned-lane-cli.js settle` or file a premium defect")

section("WATCHDOG")
hb = get("/api/instances")
xs = hb if isinstance(hb, list) else hb.get("instances", [])
for i in xs:
    if i.get("instanceId") == "watchdog":
        print(f"heartbeat age {i.get('heartbeatAgeSeconds')} s, status {i.get('status')}")
sweeps = sh(["bash", "-c", "ps -eo pid,etimes,args | grep brain-dump-reconcile-sweep | grep -v grep"])
print(f"reconcile sweep: {sweeps if sweeps else 'not running'}")

section("MERGES (last window, all three bases)")
for repo, base in (("agent-manager", "master"), ("agent-manager-pipeline-ops", "main"), ("feature-forge", "main")):
    d = f"{REPOS}/{repo}"
    sh(["git", "-C", d, "fetch", "-q", "origin"], 60)
    out = sh(["git", "-C", d, "log", f"origin/{base}", f"--since={MIN} minutes ago", "--merges", "--format=%h %ar %s"])
    print(f"{repo}: {out.replace(chr(10), ' ; ')[:260] if out else '-'}")

section("CARRIES IN FLIGHT (merge logs)")
logs = sorted(glob.glob(f"{W}/merge-*.log"), key=os.path.getmtime, reverse=True)[:3]
for l in logs:
    tail = sh(["bash", "-c", f"grep -E 'RESULT|READY|NOT READY|verdict recorded|MERGED' {l} | tail -1"])
    print(f"{os.path.basename(l)} ({age_min(l)} min ago): {tail[:150]}")

section("STUCK PIECES (blocked / needs-clarification touched in the window; hub pieces, feature pieces and my carries)")
n = 0
for state in ("blocked", "needs-clarification"):
    for f in glob.glob(f"{AM}/queue/{state}/*.json"):
        name = os.path.basename(f)
        if not (name.startswith("HUB") or name.startswith("adhoc-ff-") or name.startswith("adhoc-carried")):
            continue
        a = age_min(f)
        if a is not None and a <= MIN:
            try:
                r = json.load(open(f))
                why = str(r.get("blockedReason") or "")[:110]
            except Exception:  # noqa: BLE001
                why = ""
            print(f"  {state}: {name[:70]} ({a} min) {why}")
            n += 1
if not n:
    print("  none in the window")

section("MANAGER (Feature Forge)")
ff = "{REPOS}/feature-forge"
led = f"{ff}/features/.manager-ledger.jsonl"
try:
    rows = [json.loads(x) for x in open(led) if x.strip()]
    now = time.time()
    recent = []
    for r in rows[-400:]:
        t = r.get("at") or r.get("ts") or ""
        try:
            ts = datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
        except Exception:  # noqa: BLE001
            continue
        if now - ts <= MIN * 60 and r.get("kind") == "result":
            recent.append(r)
    from collections import Counter
    c = Counter((r.get("outcome"), r.get("mode")) for r in recent)
    print(f"result rows in window: {dict(c) if c else 'none'}; bump acting: {[r.get('item') for r in recent if r.get('outcome') == 'bump' and r.get('mode') != 'dry-run'][:3]}")
except Exception as e:  # noqa: BLE001
    print(f"ledger unreadable: {e}")
print("feature-forge tracked changes:", len([l for l in sh(["git", "-C", ff, "status", "--short"]).splitlines() if not l.startswith("??")]))

section("REVIEW QUEUE")
rv = sorted(os.listdir(f"{AM}/queue/review"))
print(f"{len(rv)} item(s): {', '.join(x[:50] for x in rv[:5])}")
print(f"pending {len(os.listdir(AM + '/queue/pending'))}, adhoc {len(os.listdir(AM + '/queue/adhoc'))}, blocked {len(os.listdir(AM + '/queue/blocked'))}, needs-clarification {len(os.listdir(AM + '/queue/needs-clarification'))}")
