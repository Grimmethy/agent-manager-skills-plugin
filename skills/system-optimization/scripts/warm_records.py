#!/usr/bin/env python3
"""Read the record folders of the named queues into the page cache, in disk order. Read-only.

Why: after a restart many drains re-read the same record folders at once with a cold cache and slow each other to a standstill on a hard disk.
One reader that goes in disk order fills the cache once for all of them.
usage: warm_records.py --release <big file>   (drops only that file's cached copy, for a model that already sits on the graphics card; the file is not changed)
       warm_records.py [--seconds N] <queue folder> [<queue folder> ...]   (only the flat folders named in SUBS are listed, nothing is walked)
"""
import os, sys, time
from concurrent.futures import ThreadPoolExecutor
SUBS = ['done', 'pending', 'adhoc', 'review', 'approved', 'blocked', 'needs-clarification', 'coordinating', 'done/_archived_no_action', 'derived', 'node-packages']
def main():
    a = sys.argv[1:]; limit = 60.0
    if a[:1] == ['--release']:
        fd = os.open(a[1], os.O_RDONLY); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd); return
    if a[:1] == ['--seconds']: limit = float(a[1]); a = a[2:]
    end = time.time() + limit; total = files = 0
    for q in a:
        for s in SUBS:
            d = os.path.join(q, s)
            try: names = [(e.inode(), e.path) for e in os.scandir(d) if e.name.endswith('.json')]
            except OSError: continue
            names.sort(); t = time.time()
            def one(p):
                if time.time() > end: return -1
                try:
                    with open(p, 'rb', buffering=0) as f:
                        return len(f.read())
                except OSError: return 0
            # Many requests at once, in inode order: the disk can sort them; one at a time waits its turn behind every other reader.
            with ThreadPoolExecutor(64) as ex: got = [x for x in ex.map(one, [p for _, p in names]) if x >= 0]
            n = len(got); b = sum(got)
            files += n; total += b
            print(f'{d}: {n}/{len(names)} files, {b/1e6:.0f} MB in {time.time()-t:.0f} s', flush=True)
            if time.time() > end: print('time is up'); return
    print(f'done: {files} files, {total/1e6:.0f} MB')
main()
