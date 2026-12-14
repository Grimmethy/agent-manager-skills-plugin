#!/usr/bin/env python3
"""Run a queued PromptForge picture batch: preflight, test pictures first, run, watch, report.

Talks only to PromptForge's job routes (and reads Agent Manager's Forge mode). Never calls ComfyUI, never removes a job or a picture."""
import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

PF = os.environ.get("PROMPTFORGE_URL", "http://localhost:7430").rstrip("/")
AM = os.environ.get("AGENT_MANAGER_URL", "http://localhost:7420").rstrip("/")


def state_path():
    base = os.environ.get("XDG_STATE_HOME") or os.path.expanduser("~/.local/state")
    return os.path.join(base, "image-generation-handler", "held.json")


def render_disk():
    """The drive the pictures are written to: beside the repos, not the home drive."""
    try:
        done = subprocess.run(["skill-config", "get", "REPOS"], capture_output=True, text=True, timeout=30)
        path = done.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        path = ""
    return path if os.path.isdir(path) else os.path.expanduser("~")


def http(method, url, body=None):
    req = urllib.request.Request(url, method=method, data=None if body is None else json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return json.load(res)
    except urllib.error.HTTPError as exc:
        text = exc.read().decode("utf-8", "replace")
        raise SystemExit("%s %s refused (%s): %s" % (method, url, exc.code, text[:300]))
    except urllib.error.URLError as exc:
        raise SystemExit("cannot reach %s: %s" % (url, exc.reason))


def jobs(call):
    return call("GET", PF + "/api/jobs")["jobs"]


def queued(all_jobs):
    return [j for j in all_jobs if j["state"] == "queued"]


def read_held():
    try:
        with open(state_path(), encoding="utf-8") as fh:
            return json.load(fh)
    except FileNotFoundError:
        return []


def write_held(ids):
    path = state_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(ids, fh)


def problems(call, card=None):
    """Why a run cannot start now; empty when it can."""
    out = []
    waiting = queued(jobs(call))
    if not waiting:
        out.append("nothing is queued")
    if call("GET", PF + "/api/jobs/run").get("running"):
        out.append("a render run is already going")
    reply = call("GET", PF + "/api/gpu/cards")
    cards = {c["id"]: c for c in reply.get("cards", [])}
    wanted = {card} if card else {j.get("card") or reply.get("default") for j in waiting}
    for cid in sorted(w for w in wanted if w):
        found = cards.get(cid)
        if found is None:
            out.append("card %s is not known" % cid)
        elif not found.get("canHost"):
            out.append("card %s cannot host a render" % cid)
        elif found.get("held_by"):
            out.append("card %s is held by %s" % (cid, found["held_by"]))
    return out


def preflight(call, card=None):
    waiting = queued(jobs(call))
    counts = {}
    for job in waiting:
        key = (job["requester"], job["priority"])
        counts[key] = counts.get(key, 0) + 1
    print("queued: %d" % len(waiting))
    for (who, priority), n in sorted(counts.items()):
        print("  %s (%s): %d" % (who, priority, n))
    estimate = call("GET", PF + "/api/jobs/estimate")
    if estimate.get("total_seconds") is not None:
        rough = " (rough)" if estimate.get("rough") else ""
        print("estimate: %d min%s" % (round(estimate["total_seconds"] / 60), rough))
    print("disk free: %d GB" % (shutil.disk_usage(render_disk()).free // 1024 ** 3))
    found = problems(call, card)
    for line in found:
        print("cannot run: " + line)
    if not found:
        print("ready")
    return not found


def preview(call):
    """Hold everything that is not urgent, so a run renders only the test pictures."""
    waiting = queued(jobs(call))
    urgent = [j for j in waiting if j["priority"] == "urgent"]
    if not urgent:
        raise SystemExit("no urgent jobs: mark the test pictures urgent first")
    held = read_held()
    for job in waiting:
        if job["priority"] != "urgent":
            call("POST", "%s/api/jobs/%s/hold" % (PF, job["id"]))
            held.append(job["id"])
            write_held(held)
    print("test run: %d pictures queued, %d held" % (len(urgent), len(held)))


def release(call):
    """Put back only what preview held."""
    states = {j["id"]: j["state"] for j in jobs(call)}
    held = read_held()
    released = 0
    while held:
        jid = held[0]
        if states.get(jid) == "held":
            call("POST", "%s/api/jobs/%s/release" % (PF, jid))
            released += 1
        held = held[1:]
        write_held(held)
    print("released: %d" % released)


def start(call, hours, owner_yes):
    if not (owner_yes or "").strip():
        raise SystemExit("not started: pass --owner-yes with the owner's words approving this run")
    found = problems(call)
    if found:
        raise SystemExit("not started: " + "; ".join(found))
    call("POST", PF + "/api/jobs/run", {"hours": hours})
    print("started for up to %s h" % hours)


def status(call):
    run = call("GET", PF + "/api/jobs/run")
    print("run: %s, %s pictures, %s jobs done, %s failed" % (run.get("phase"), run.get("pictures"), run.get("jobs_done"), run.get("jobs_failed")))
    for reason in run.get("reasons") or []:
        print("  " + str(reason))
    print("forge mode: " + json.dumps(call("GET", AM + "/api/pipeline/forge-mode")))
    held = read_held()
    if held:
        print("held for the test run: %d (release when the owner approves)" % len(held))


def report(call):
    counts = {}
    failed = []
    for job in jobs(call):
        if job["state"] == "removed":
            continue
        row = counts.setdefault(job["requester"], {})
        row[job["state"]] = row.get(job["state"], 0) + 1
        if job["state"] in ("failed", "blocked"):
            failed.append("%s %s: %s" % (job["requester"], job["purpose"], job.get("error")))
    for who, row in sorted(counts.items()):
        print("%s: %s" % (who, ", ".join("%s %d" % (k, v) for k, v in sorted(row.items()))))
    for line in failed:
        print(line)


def main(argv=None, call=http):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("preflight").add_argument("--card")
    run = sub.add_parser("start")
    run.add_argument("--hours", type=float, default=2)
    run.add_argument("--owner-yes", default="")
    for name in ("preview", "release", "status", "stop", "report"):
        sub.add_parser(name)
    args = parser.parse_args(argv)
    if args.cmd == "preflight":
        return 0 if preflight(call, args.card) else 1
    if args.cmd == "start":
        start(call, args.hours, args.owner_yes)
    elif args.cmd == "stop":
        call("POST", PF + "/api/jobs/run/stop")
        print("stop requested: the picture in hand finishes first")
    else:
        {"preview": preview, "release": release, "status": status, "report": report}[args.cmd](call)
    return 0


if __name__ == "__main__":
    sys.exit(main())
