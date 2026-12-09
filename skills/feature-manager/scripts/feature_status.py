#!/usr/bin/env python3
"""feature_status.py <words from the feature title or its folder name>

READ-ONLY. Prints one line per filed piece of ONE Feature Forge feature, with the facts a feature manager needs:
where the task record is (queue state), premium, what it depends on, which lane has it, how long it has been in that
state, whether its branch is on origin and whether that branch is already in the base branch. Then a short list of
what needs attention. It changes nothing and calls no dashboard route.

Examples:
    python3 feature_status.py grill-bot-tuning-round-2
    python3 feature_status.py hold whose branch is gone
    python3 feature_status.py --list          (every feature folder, newest first)
"""
import glob
import json
import os
import re
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
import os as _os, sys as _sys  # noqa: E401,E402
_SC = [_os.path.join(_os.path.dirname(_os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       _os.path.dirname(_os.path.realpath(_os.path.expanduser('~/.local/bin/skill-config')))]
_sys.path[:0] = [p for p in _SC if _os.path.isfile(_os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
import subprocess
import sys
import time

FF = value('REPOS', missing='{REPOS}') + '/feature-forge/features'
PROJECTS = value('AM_REPO', missing='{AM_REPO}') + '/projects.json'
STATES = ['adhoc', 'pending', 'drafting', 'review', 'approved', 'blocked', 'needs-clarification', 'awaiting-confirm',
          'coordinating', 'done', 'done/_archived_no_action', 'done/_superseded']
# what each queue state means for the manager
MEANING = {
    'adhoc': 'filed, not claimed yet', 'pending': 'waiting for a lane', 'drafting': 'a lane is building it', 'review': 'in review',
    'approved': 'approved, waiting for apply', 'blocked': 'STALL: review or a gate blocked it', 'needs-clarification': 'STALL: it asks a question',
    'awaiting-confirm': 'STALL: waits for a confirmation', 'coordinating': 'a hub: its pieces are separate records',
    'done': 'applied (see branch columns for merged or not)', 'done/_archived_no_action': 'archived, nothing built', 'done/_superseded': 'replaced by another task',
}


def projects():
    try:
        data = json.load(open(PROJECTS))
    except (OSError, ValueError):
        return []
    return data.get('projects', []) if isinstance(data, dict) else data


def find_feature(words):
    names = sorted(os.listdir(FF))
    key = '-'.join(w.lower() for w in words)
    exact = [n for n in names if n == key]
    if exact:
        return exact
    return [n for n in names if all(w.lower() in n for w in words)]


def task_ids(checklist_text):
    """[(item label, title, task id, repo label)] for every line that carries a task id."""
    out = []
    for line in checklist_text.split('\n'):
        m = re.search(r'<!--(.*?)-->', line)
        if not m:
            continue
        meta = m.group(1)
        task = re.search(r'\btask:\s*(\S+)', meta)
        if not task:
            continue
        repo = re.search(r'\brepo:\s*(\S+)', meta)
        head = re.sub(r'<!--.*?-->', '', line).strip()
        head = re.sub(r'^- \[[ xX]\]\s*', '', head)
        label, _, title = head.partition(' ')
        out.append((label, title.strip()[:60], task.group(1), repo.group(1) if repo else None))
    return out


def locate(task_id, repo_label, projs):
    """(project, state, record) of the task record; searches the named repo first, then every project."""
    ordered = [p for p in projs if repo_label and (p.get('label') == repo_label or os.path.basename(p.get('repoRoot', '')) == repo_label)]
    ordered += [p for p in projs if p not in ordered]
    for p in ordered:
        q = os.path.join(p.get('pipelineDir') or '', 'queue')
        for state in STATES:
            path = os.path.join(q, state, task_id + '.json')
            if os.path.exists(path):
                try:
                    return p, state, json.load(open(path)), path
                except (OSError, ValueError):
                    return p, state, {}, path
    return None, None, None, None


def replaced_by(task_id, project):
    """Other task records of the same project whose text names this task id (a hand-carried record says which lane record it replaces)."""
    q = os.path.join(project.get('pipelineDir') or '', 'queue')
    hits = []
    for state in ('done', 'approved', 'review', 'drafting', 'pending', 'adhoc'):
        folder = os.path.join(q, state)
        try:
            names = os.listdir(folder)
        except OSError:
            continue
        for name in names:
            if not name.endswith('.json') or name == task_id + '.json':
                continue
            path = os.path.join(folder, name)
            try:
                if os.path.getmtime(path) < time.time() - 14 * 86400:
                    continue
                text = open(path, encoding='utf-8', errors='replace').read()
            except OSError:
                continue
            if task_id in text:
                try:
                    rec = json.loads(text)
                except ValueError:
                    rec = {}
                hits.append((name[:-5], state, bool(rec.get('mergedAt'))))
    return hits


def git(repo, *args):
    try:
        return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None


def branch_facts(repo, task_id, record):
    """(on origin?, merged into base?, branch name) from the checkout's remote-tracking refs (no network call)."""
    names = [record.get('branch'), (record.get('stacked') or {}).get('branch') if isinstance(record.get('stacked'), dict) else None, 'agent/' + task_id]
    base = None
    sym = git(repo, 'symbolic-ref', '-q', '--short', 'refs/remotes/origin/HEAD')
    if sym and sym.returncode == 0:
        base = sym.stdout.strip()
    if not base:
        for cand in ('origin/main', 'origin/master'):
            r = git(repo, 'rev-parse', '-q', '--verify', 'refs/remotes/' + cand)
            if r and r.returncode == 0:
                base = cand
                break
    for name in [n for n in names if n]:
        r = git(repo, 'rev-parse', '-q', '--verify', 'refs/remotes/origin/' + name)
        if r and r.returncode == 0:
            sha = r.stdout.strip()
            merged = bool(base) and (git(repo, 'merge-base', '--is-ancestor', sha, base) or type('x', (), {'returncode': 1})).returncode == 0
            return True, merged, name
    if record.get('mergedAt'):
        return False, True, None
    # The branch is gone and the record has no merge date: a merge whose record was never stamped still shows in the base log as 'Merge <title> ...'.
    title = str(record.get('title') or '').strip()
    if base and len(title) >= 20:
        r = git(repo, 'log', base, '-1', '--format=%h', '--fixed-strings', '--grep=Merge ' + title[:70])
        if r and r.returncode == 0 and r.stdout.strip():
            return False, True, None
    return False, False, None


def age(path):
    try:
        s = time.time() - os.path.getmtime(path)
    except OSError:
        return '?'
    return '%dm' % (s // 60) if s < 7200 else '%dh' % (s // 3600) if s < 172800 else '%dd' % (s // 86400)


def main(argv):
    if not argv or argv[0] in ('-h', '--help'):
        print(__doc__)
        return 0
    if argv[0] == '--list':
        for n in sorted(os.listdir(FF), key=lambda n: -os.path.getmtime(os.path.join(FF, n)))[:60]:
            print(n)
        return 0
    found = find_feature(argv)
    if len(found) != 1:
        print('%d feature folders match %r:' % (len(found), ' '.join(argv)))
        for n in found[:20]:
            print('  ', n)
        print('Give more words until exactly one matches (or --list).')
        return 1
    slug = found[0]
    folder = os.path.join(FF, slug)
    try:
        text = open(os.path.join(folder, 'checklist.md'), encoding='utf-8').read()
    except OSError:
        print('no checklist.md in', folder)
        return 1
    items = len(re.findall(r'^- \[[ xX]\] FF-\d+', text, flags=re.M))
    pieces = task_ids(text)
    print('FEATURE', slug)
    print('checklist items: %d | filed task records: %d | manager ledger: %s' % (items, len(pieces), 'yes' if glob.glob(os.path.join(folder, 'manager.*')) else 'NO (create manager.md)'))
    if not pieces:
        print('Nothing is filed yet: open the feature in Feature Forge (http://localhost:7466), run its Grill, apply the checklist and press File.')
        return 0
    projs = projects()
    attention = []
    for label, title, tid, repo_label in pieces:
        p, state, rec, path = locate(tid, repo_label, projs)
        if p is None:
            print('%-4s %-60s | RECORD NOT FOUND in any queue (%s)' % (label, title, tid))
            attention.append('%s: no task record anywhere: it was never written or was removed (%s)' % (label, tid))
            continue
        on_origin, merged, bname = branch_facts(p['repoRoot'], tid, rec)
        deps = rec.get('dependsOn') or []
        lane = rec.get('claimedBy') or rec.get('pinnedWorker') or '-'
        hist = rec.get('history') or []
        last = hist[-1] if hist else {}
        print('%-4s %-60s | %s' % (label, title, tid))
        print('     repo %-28s state %-20s (%s) for %s | premium %s | lane %s | depends on %d | branch on origin %s | merged %s'
              % (p.get('label') or os.path.basename(p['repoRoot']), state, MEANING.get(state, '?'), age(path), 'yes' if rec.get('premiumPriority') else 'no',
                 lane, len(deps), 'yes' if on_origin else 'no', 'YES' if merged else 'no'))
        if state in ('blocked', 'needs-clarification', 'awaiting-confirm'):
            why = rec.get('blockedReason') or rec.get('needsClarification') or last.get('detail') or ''
            times = sum(1 for h in hist if h.get('stage') in ('blocked', 'needs-clarification'))
            line = '%s is %s (stalled %d time(s) so far): %s' % (label, state, times, str(why).replace('\n', ' ')[:260])
            for other, other_state, other_merged in replaced_by(tid, p)[:3]:
                other_rec = {}
                try:
                    other_rec = json.load(open(os.path.join(p['pipelineDir'], 'queue', other_state, other + '.json')))
                except (OSError, ValueError):
                    pass
                on2, merged2, _ = branch_facts(p['repoRoot'], other, other_rec)
                line += '\n      REPLACED? another task names this one: %s (state %s, merged %s). If that task is merged, this record is finished business: archive it, do not answer or re-queue it.' % (
                    other, other_state, 'YES' if (merged2 or other_merged) else 'no')
            attention.append(line)
        elif state in ('adhoc', 'pending') and lane == '-':
            if not deps:
                attention.append('%s is unclaimed for %s: pin it to a lane (references/lanes-and-projects.md) if that is more than 15 minutes' % (label, age(path)))
        elif state == 'done' and on_origin and not merged:
            attention.append('%s is applied but NOT merged: branch %s waits for the merge loop (references/merging.md)' % (label, bname))
    print()
    if attention:
        print('NEEDS ATTENTION:')
        for a in attention:
            print('  -', a)
    else:
        print('Nothing needs attention: every filed piece is moving or merged. Do not act on moving pieces.')
    unfiled = items - len({l.split('.')[0] for l, _, _, _ in pieces}) if items else 0
    print('Note: checklist items with no task id are not filed (File button in Feature Forge) or are being carried by hand under another task id.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
