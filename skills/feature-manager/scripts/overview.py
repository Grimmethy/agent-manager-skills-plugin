#!/usr/bin/env python3
"""READ-ONLY overview of every Feature Forge feature: filed pieces by state, merged count, stalls. Sorted for the manager loop:
pipeline repos first (agent-manager, agent-manager-pipeline-ops, grillbot, feature-forge, agent-manager-*), then by how close to done."""
import os, sys, json, collections
sys.path.insert(0, os.path.expanduser('~/.claude/skills/feature-manager/scripts'))
import feature_status as fs
PIPE = ('agent-manager', 'agent-manager-pipeline-ops', 'grillbot', 'feature-forge')
projs = fs.projects(); rows = []
for slug in sorted(os.listdir(fs.FF)):
    p = os.path.join(fs.FF, slug, 'checklist.md')
    try: text = open(p, encoding='utf-8').read()
    except OSError: continue
    pieces = fs.task_ids(text)
    if not pieces: continue
    st = collections.Counter(); merged = 0; repos = collections.Counter(); stalled = []; unclaimed = []; applied = []
    for label, title, tid, repo in pieces:
        pr, state, rec, path = fs.locate(tid, repo, projs)
        if pr is None: st['missing'] += 1; continue
        on, mg, b = fs.branch_facts(pr['repoRoot'], tid, rec)
        repos[pr.get('label') or os.path.basename(pr['repoRoot'])] += 1
        if mg: merged += 1; st['merged'] += 1; continue
        if state.startswith('done/_'): st['archived'] += 1; continue
        if state == 'done' and (rec or {}).get('terminalDisposition') == 'noop': st['noop'] += 1; continue   # finished: no code change was needed (Feature Forge ticks it too)
        st[state] += 1
        if state in ('blocked', 'needs-clarification', 'awaiting-confirm'): stalled.append(label)
        elif state in ('adhoc', 'pending') and not (rec.get('dependsOn') or []) and not (rec.get('claimedBy') or rec.get('pinnedWorker')): unclaimed.append(label)
        elif state == 'done' and on: applied.append(label)
    open_ = sum(v for k, v in st.items() if k not in ('merged', 'archived', 'noop'))
    repo = repos.most_common(1)[0][0] if repos else '?'
    pipe = repo in PIPE or repo.startswith('agent-manager')
    rows.append((0 if pipe else 1, open_ == 0, -(merged / max(1, merged + open_)), slug, repo, merged, open_, dict(st), stalled, unclaimed, applied))
rows.sort()
for pipe, done, _, slug, repo, merged, open_, st, stalled, unclaimed, applied in rows:
    if done and '--all' not in sys.argv: continue
    print(f"{'P' if pipe == 0 else '-'} {merged:2d}/{merged + open_:<2d} {repo[:26]:26s} {slug[:70]:70s} stalled {','.join(stalled) or '-'} | unclaimed {','.join(unclaimed) or '-'} | applied-unmerged {','.join(applied) or '-'}")
