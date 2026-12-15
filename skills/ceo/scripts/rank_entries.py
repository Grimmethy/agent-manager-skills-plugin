#!/usr/bin/env python3
"""Rank Feature Forge entries by the ceo skill (hand-run reference for automatic-feature-ranking FF-1).

Two parts:
  gather(...)  -> list of entry facts (read-only: FF API + feature files, queue NAMES, only the task records the
                  checklists reference, friction ledger, checker ledger). Bounded: no full read of open queues.
  score(...)   -> pure, deterministic: score + one-line reason per entry, given facts and the weights table.
  rank(...)    -> pins and stated orderings first, then by score, ties by age (older first).

Usage:
  rank_entries.py gather OUT.json            # facts
  rank_entries.py rank FACTS.json OUT.json   # proposal (order + reasons + moves)
Weights and goal order come from ~/.claude/skills/ceo/SKILL.md (the table is parsed; defaults below match it).
"""
import json, os, re, sys, glob, urllib.request
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

FF_ROOT = value('REPOS', missing='{REPOS}') + '/feature-forge/features'
FF_API = os.environ.get('CEO_FF_API', 'http://127.0.0.1:7466')
PROJECTS = value('AM_REPO', missing='{AM_REPO}') + '/projects.json'
FRICTION = os.path.expanduser('~/.local/state/agent-manager/friction-ledger.jsonl')
CHECKER = os.path.expanduser('~/.local/state/pipeline-ops/checker-ledger.jsonl')
SKILL = os.path.expanduser('~/.claude/skills/ceo/SKILL.md')
OPEN = ['adhoc', 'pending', 'needs-clarification', 'coordinating', 'blocked', 'drafting', 'review', 'approved', 'awaiting-confirm']
ALL_STATES = OPEN + ['done', '_archived_no_action', '_superseded', 'discarded']

WEIGHTS = {'unblock': 5, 'goal': 3, 'capability': 4, 'pain': 2, 'cost': -1}
GOAL_POINTS = {1: 9, 2: 8, 8: 7, 9: 6, 3: 5, 4: 4, 5: 3, 6: 2, 7: 1}

# Goal keywords (G-n). A tag needs a title hit or >= 2 body hits; one body hit = "unsure".
GOAL_WORDS = {
    1: ['node', 'nodes', 'token usage', 'spend', 'lane scope', 'cloud', 'local model', 'local lane', 'local-only', 'ornith', 'atomiz', 'smaller model', 'haiku', 'sonnet', 'opus', 'gpu', 'ollama', 'arbiter', 'vram'],
    2: ['merge check', 'merge-ready', 'needs-work worker', 'verifier', 'abandoned piece', 'brain dump', 'auto-file', 'feature rank', 'feature-rank', 'priority', 'sortable', 'claims tasks', 'replaces', 'premium setting', 'review becomes', 'needs-clarification', 'owner list', 'owner question', 'ask the owner', 'without the owner', 'hard stop', 'hard-stop', 'grill bot', 'grill-bot', 'auto-answer',
        'answerer', 'hand carry', 'merge loop', 'merger', 'overseer', 'out of the loop'],
    3: ['phone', '375 px', '375px', 'mobile', 'phone layout'],
    4: ['stutter', 'loops', 'swap', 'waives', 'traffic monitor', 'failure state', 'stall', 'stuck', 'friction', 'sweep', 'health', 'crash', 'recover', 'dedupe', 'duplicate', 'silent', 'watchdog', 'no response'],
    5: ['skill', 'automate', 'worker loop', 'by hand', 'hand-run', 'trim'],
    6: ['trade', 'tax filing', 'payment', 'finances', 'books shows', 'books records', 'shopping', 'video publishing', 'content calendar', 'intake', 'webcam', 'learn content', 'ebay', 'inventory', 'square', 'sales', 'listing', 'propertyforager', 'property forager', 'pfscraper', 'cletus', 'clients', 'outreach', 'leads', 'taxharvest',
        'bookkeep', value('BUSINESS_KEYWORD', missing='{BUSINESS_KEYWORD}'), 'zillow', 'county', 'customer', 'newsletter', 'cap rate'],
    7: ['partcad', 'worldforge', 'world sim', 'village', 'monocle', 'story', 'coloring', 'authorforge', 'characterforge', 'promptforge', 'comfyui', 'picture book',
        'game', 'cadforge', 'bomforge', 'modding', 'questforge', 'eventforge', 'settingforge', 'objectforge', 'cad model'],
    8: ['cletus', 'discord'],
    9: ['context window', 'context management', 'context budget', 'wiki link', 'wiki-link', 'indexing', 'index file', 'compaction', 'compact', 'second look', 'token budget', 'summariz', 'skills as context'],
}
CAPABILITY = {
    'cloud call site': GOAL_WORDS[1][:9],
    'owner question class': ['needs-clarification', 'owner list', 'owner question', 'ask the owner', 'hard stop', 'grill bot', 'answerer', 'auto-answer'],
    'manual skill step': ['skill step', 'automated by', 'by hand', 'hand-run', 'hand carry', 'manual step'],
    'throughput limit': ['throughput', 'retry rate', 'failure rate', 'parallel', 'faster', 'lanes claim', 'claim rate', 'green rate'],
}
REPO_LABELS = set()
FM_WORDS = ['overseer', 'feature manager', 'feature-manager', 'feature shepherd', 'managed feature']


def parse_weights(path=SKILL):
    """Read the weights table from the skill (the owner edits it there). Falls back to defaults per row."""
    w = dict(WEIGHTS)
    try:
        txt = open(path).read()
    except OSError:
        return w
    keys = {'unblocking': 'unblock', 'goal fit': 'goal', 'capability gain': 'capability', 'pain': 'pain', 'cost/risk': 'cost'}
    for line in txt.splitlines():
        m = re.match(r'\|\s*([a-z/ ]+?)\s*(\(.*?\))?\s*\|\s*(-?\d+)\s*\|', line)
        if m and m.group(1).strip() in keys:
            w[keys[m.group(1).strip()]] = int(m.group(3))
    return w


ITEM_RE = re.compile(r'^(\s*)- \[([ x])\] (\S+) (.*?)(?:<!--(.*?)-->)?\s*$')


def parse_checklist(text):
    items = []
    for line in text.splitlines():
        m = ITEM_RE.match(line)
        if not m:
            continue
        meta = m.group(5) or ''
        task = re.search(r'task: (\S+)', meta)
        deps = re.search(r'deps: ([A-Za-z0-9,\- ]*?)(?: [a-z]+:|$)', meta)
        items.append({'piece': len(m.group(1)) > 0, 'done': m.group(2) == 'x', 'id': m.group(3), 'title': m.group(4).strip(),
                      'task': task.group(1) if task else None, 'premium': 'premium: true' in meta,
                      'merged': 'merged:' in meta or 'done-by:' in meta,
                      'deps': [d for d in re.split(r'[ ,]+', deps.group(1)) if d.startswith('FF-')] if deps else []})
    return items


def task_index():
    """name -> (state, path) across every project's queue. Names only (no reads)."""
    idx = {}
    seen = set()
    for p in json.load(open(PROJECTS)):
        d = p['pipelineDir']
        if d in seen:
            continue
        seen.add(d)
        for st in ALL_STATES:
            q = os.path.join(d, 'queue', st)
            if not os.path.isdir(q):
                continue
            for root, ds, fs in os.walk(q):
                ds[:] = [x for x in ds if x != 'worklogs']
                for f in fs:
                    if f.endswith('.json'):
                        tid = f[:-5]
                        if st in OPEN or tid not in idx:
                            idx[tid] = (st, os.path.join(root, f), p.get('label'))
    return idx


def gather():
    REPO_LABELS.update(p.get('label') for p in json.load(open(PROJECTS)))
    feats = json.load(urllib.request.urlopen(FF_API + '/api/features', timeout=120))
    feats = feats.get('features', feats) if isinstance(feats, dict) else feats
    order = json.load(open(os.path.join(FF_ROOT, 'order.json')))
    order = order if isinstance(order, list) else order.get('order', [])
    idx = task_index()
    sightings = {}
    for line in open(FRICTION):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if r.get('taskId'):  # skill: count distinct days, not raw rows (an auto-filer can write hundreds a day)
            sightings.setdefault(r['taskId'], set()).add((r.get('at') or '')[:10])
    repo_checks = {}
    for line in open(CHECKER):
        try:
            r = json.loads(line)
        except ValueError:
            continue
        repo = (r.get('key') or '').split('|')[0]
        c = repo_checks.setdefault(repo, [0, 0])
        c[0] += 1
        c[1] += r.get('outcome') == 'RECORD-NEEDS-WORK'
    out = []
    for f in feats:
        if f.get('status') == 'Done':
            continue
        slug = f['slug']
        d = os.path.join(FF_ROOT, slug)
        try:
            req = open(os.path.join(d, 'request.md')).read()
        except OSError:
            req = ''
        try:
            items = parse_checklist(open(os.path.join(d, 'checklist.md')).read())
        except OSError:
            items = []
        tasks = {}
        for it in items:
            t = it['task']
            if not t:
                continue
            st, path, label = idx.get(t, (None, None, None))
            rec = {'state': st, 'repo': label, 'dependsOn': [], 'attempts': 0, 'premium': False}
            if st in OPEN and path:
                try:
                    r = json.load(open(path))
                    dep = r.get('dependsOn') or []
                    rec['dependsOn'] = dep if isinstance(dep, list) else [dep]
                    rec['attempts'] = len(r.get('draftAttempts') or [])
                    rec['premium'] = bool(r.get('premiumPriority') or r.get('premium'))
                except (OSError, ValueError):
                    pass
            rec['sightings'] = len(sightings.get(t, ()))
            tasks[t] = rec
        repo = (re.search(r'^repo: (\S+)', req, re.M) or [None, f.get('repo')])[1] or f.get('repo')
        rc = repo_checks.get(repo, [0, 0])
        try:
            born = os.stat(os.path.join(d, 'request.md')).st_mtime
        except OSError:
            born = 0
        out.append({'slug': slug, 'title': f.get('title', ''), 'status': f.get('status'), 'repo': repo,
                    'stall': (f.get('stall') or {}).get('colour') if isinstance(f.get('stall'), dict) else None,
                    'text': (f.get('title', '') + '\n' + req[:4000]), 'items': items, 'tasks': tasks,
                    'repoNeedsWorkRate': (rc[1] / rc[0]) if rc[0] else None, 'born': born})
    return {'order': order, 'entries': out, 'repoLabels': sorted(x for x in REPO_LABELS if x)}


# ---------------- pure part ----------------

def goal_tags(title, text):
    t, b = title.lower(), text.lower()
    tags, unsure = [], []
    for g, words in GOAL_WORDS.items():
        th = sum(1 for w in words if w in t)
        bh = sum(b.count(w) for w in words)
        if th or bh >= 3:
            tags.append(g)
        elif bh:
            unsure.append(g)
    return tags, unsure


def score(e, others_waiting, w, median_cost=0):
    """Pure: entry facts + count of outside work waiting on it -> (score, reason, detail)."""
    tags, unsure = goal_tags(e['title'], e['text'])
    if tags:
        best = min(tags)
        goal = GOAL_POINTS[best] + sum(GOAL_POINTS[g] / 2 for g in tags if g != best)
    else:
        goal = 0
    low = e['text'].lower()
    caps = [k for k, words in CAPABILITY.items() if any(x in low for x in words)]
    open_items = [i for i in e['items'] if not i['done'] and not i['merged']]
    leaves = [i for i in open_items if i['piece']] or [i for i in open_items if not any(j['piece'] for j in e['items'])]
    premium = any(i['premium'] for i in open_items) or any(v['premium'] for v in e['tasks'].values() if v['state'] in OPEN)
    sight = sum(v['sightings'] for v in e['tasks'].values())
    stuck = sum(1 for v in e['tasks'].values() if v['state'] in ('needs-clarification', 'blocked'))
    pain = sight + (3 if premium else 0) + (1 if e['stall'] == 'red' else 0) + stuck
    rate = e['repoNeedsWorkRate'] or 0
    cost = (len(leaves) if e['items'] else median_cost) + int(rate * 10)
    s = (w['unblock'] * others_waiting + w['goal'] * goal + w['capability'] * len(caps) + w['pain'] * pain + w['cost'] * cost)
    bits = []
    if others_waiting:
        bits.append(f'unblocks {others_waiting}')
    if tags:
        bits.append('goals ' + ','.join(f'G-{g}' for g in sorted(tags)))
    if caps:
        bits.append('removes ' + ', '.join(caps))
    if pain:
        bits.append(f'pain {pain}' + (' (premium)' if premium else ''))
    bits.append(f'cost {cost} (' + (f'{len(leaves)} open pieces' if e['items'] else 'no checklist yet: median') + (f', {int(rate*100)}% needs-work' if rate else '') + ')')
    return s, '; '.join(bits), {'tags': tags, 'unsure': unsure, 'caps': caps, 'pain': pain, 'cost': cost, 'premium': premium}


def waiting_on(entries):
    """Outside work waiting on each entry: other entries naming its slug, and other entries' open tasks whose dependsOn hits its tasks."""
    owner = {}
    for e in entries:
        for t in e['tasks']:
            owner[t] = e['slug']
    count = {e['slug']: 0 for e in entries}
    for e in entries:
        for t, v in e['tasks'].items():
            if v['state'] not in OPEN:
                continue
            for d in v['dependsOn']:
                src = owner.get(d) or next((owner[k] for k in owner if isinstance(d, str) and d and d in k), None)
                if src and src != e['slug']:
                    count[src] += 1
    repos = {e['repo'] for e in entries} | REPO_LABELS
    for e in entries:
        for o in entries:
            # a slug that is also a repo name (feature-forge) matches every mention of the repo: not a reference
            if o['slug'] != e['slug'] and o['slug'] not in repos and o['slug'] in e['text']:
                count[o['slug']] += 1
    return count


def is_feature_management(e):
    t = e['title'].lower()
    return any(w in t for w in FM_WORDS)


def rank(facts, pins, w):
    entries = facts['entries']
    REPO_LABELS.update(facts.get('repoLabels', []))
    wait = waiting_on(entries)
    scored = {}
    sizes = sorted(len([i for i in e['items'] if not i['done'] and not i['merged'] and i['piece']]) or
                   len([i for i in e['items'] if not i['done'] and not i['merged']]) for e in entries if e['items'])
    median_cost = sizes[len(sizes) // 2] if sizes else 0
    for e in entries:
        s, why, det = score(e, wait[e['slug']], w, median_cost)
        scored[e['slug']] = (s, why, det, e['born'])
    live = {e['slug'] for e in entries}
    head = [p for p in pins if p in live]
    fm = sorted([e['slug'] for e in entries if is_feature_management(e) and e['slug'] not in head],
                key=lambda s: (-scored[s][0], scored[s][3], s))
    rest = sorted([e['slug'] for e in entries if e['slug'] not in head and e['slug'] not in fm],
                  key=lambda s: (-scored[s][0], scored[s][3], s))
    new = head + fm + rest
    reasons = {}
    for s in new:
        tag = 'pinned (owner)' if s in head else ('feature management (owner 2026-12-01)' if s in fm else '')
        reasons[s] = (tag + '; ' if tag else '') + f'score {scored[s][0]:.1f}: ' + scored[s][1]
    return new, reasons, scored


def main():
    if sys.argv[1] == 'gather':
        json.dump(gather(), open(sys.argv[2], 'w'))
        return
    facts = json.load(open(sys.argv[2]))
    pins = json.load(open(sys.argv[3])) if len(sys.argv) > 4 else []
    w = parse_weights()
    new, reasons, scored = rank(facts, pins, w)
    old = [s for s in facts['order'] if s in set(new)]
    pos_old = {s: i + 1 for i, s in enumerate(old)}
    moves = [{'slug': s, 'from': pos_old.get(s), 'to': i + 1, 'reason': reasons[s]} for i, s in enumerate(new)]
    json.dump({'weights': w, 'order': new, 'moves': moves,
               'unsure': {s: scored[s][2]['unsure'] for s in new if scored[s][2]['unsure']},
               'untagged': [s for s in new if not scored[s][2]['tags']]}, open(sys.argv[-1], 'w'), indent=1)


if __name__ == '__main__':
    main()
