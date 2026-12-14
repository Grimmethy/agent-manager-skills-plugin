#!/usr/bin/env python3
"""What one hub cost, piece by piece. Read-only.
usage: hub_cost.py <queue dir> <HUBnnnn>
Times are minutes. wait = from the latest earlier piece's approval (or this piece's creation, if later) to its first draft."""
import datetime as dt, glob, json, os, sys

def when(a):
    return dt.datetime.fromisoformat(a.replace('Z', '+00:00'))

def first(history, stage):
    return next((when(h['at']) for h in history if h['stage'] == stage), None)

def main(queue, hub):
    paths = glob.glob(os.path.join(queue, '*', hub + '-*.json')) + glob.glob(os.path.join(queue, 'drafting', '*', hub + '-*.json'))
    rows = []
    for path in (p for p in paths if os.sep + 'worklogs' + os.sep not in p):
        record = json.load(open(path))
        history = record.get('history') or []
        approved = [when(h['at']) for h in history if h['stage'] == 'approved']
        rows.append({
            'name': os.path.basename(path)[:44], 'stage': os.path.relpath(path, queue).split(os.sep)[0],
            'created': when(record.get('createdAt') or history[0]['at']), 'draft': first(history, 'draft-started'),
            'approved': approved[-1] if approved else None,
            **{k: sum(1 for h in history if h['stage'] == k) for k in ('draft-started', 'blocked', 'requeued')},
        })
    rows.sort(key=lambda r: r['name'])
    mins = lambda a, b: '-' if not a or not b else str(round((b - a).total_seconds() / 60))
    print('piece | stage | filed to approved | wait | drafts | blocked | requeued')
    for row in rows:
        earlier = [r['approved'] for r in rows if r['approved'] and row['draft'] and r['approved'] <= row['draft'] and r is not row]
        ready = max(earlier + [row['created']])
        print(' | '.join([row['name'], row['stage'], mins(row['created'], row['approved']), mins(ready, row['draft']),
                          str(row['draft-started']), str(row['blocked']), str(row['requeued'])]))
    done = sum(1 for r in rows if r['approved'])
    print(f"pieces {len(rows)}, approved {done}, drafts {sum(r['draft-started'] for r in rows)}, blocked {sum(r['blocked'] for r in rows)}")

if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    main(sys.argv[1], sys.argv[2])
