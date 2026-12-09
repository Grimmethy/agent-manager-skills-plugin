#!/usr/bin/env python3
"""Read-only load snapshot: pressure, per-disk load and the processes behind it.

Usage: python3 io_snap.py [seconds=10]
Remote: ssh <host> python3 - 10 < io_snap.py   (no install needed; stdlib only)

Prints:
  PSI       cpu / io / memory 'some' avg10 and avg60 (percent of time something waited)
  DISK      per whole disk: read/write MB/s, reads+writes per second, busy %, rotational, scheduler
  VERDICT   seek-bound / throughput-bound / cpu-bound / memory-bound / ok, by the rules below
  TOP IO    processes by bytes read+written from disk during the window
  TOP SCAN  processes by read/write syscalls (syscr+syscw) - finds file scanners whose reads hit
            the page cache or metadata (directory walks, many small JSON files) and so show few bytes
  TOP CPU   processes by CPU seconds used during the window
Nothing is changed.
"""
import glob, os, sys, time

N = float(sys.argv[1]) if len(sys.argv) > 1 else 10.0
HZ = os.sysconf('SC_CLK_TCK')


def psi():
    out = {}
    for k in ('cpu', 'io', 'memory'):
        try:
            line = open(f'/proc/pressure/{k}').readline().split()
            out[k] = {p.split('=')[0]: float(p.split('=')[1]) for p in line[1:4]}
        except OSError:
            out[k] = {}
    return out


def whole_disks():
    return [os.path.basename(d) for d in glob.glob('/sys/block/*') if not os.path.basename(d).startswith(('loop', 'ram', 'zram'))]


def diskstats():
    names = set(whole_disks())
    d = {}
    for l in open('/proc/diskstats'):
        f = l.split()
        if f[2] in names:
            d[f[2]] = (int(f[3]), int(f[5]), int(f[7]), int(f[9]), int(f[12]))  # reads, sectors r, writes, sectors w, ms busy
    return d


def sysfs(disk, name):
    try:
        return open(f'/sys/block/{disk}/queue/{name}').read().strip()
    except OSError:
        return '?'


def mounts():
    m = {}
    for l in open('/proc/mounts'):
        dev, mp = l.split()[:2]
        if dev.startswith('/dev/'):
            base = os.path.basename(os.path.realpath(dev))
            for disk in whole_disks():
                if base.startswith(disk):
                    m.setdefault(disk, []).append(mp)
    return m


def procs():
    p = {}
    for pd in glob.glob('/proc/[0-9]*'):
        pid = pd[6:]
        try:
            io = dict(l.split(': ') for l in open(pd + '/io').read().splitlines())
            st = open(pd + '/stat').read().rsplit(')', 1)[1].split()
            cpu = (int(st[11]) + int(st[12])) / HZ
            cmd = open(pd + '/cmdline', 'rb').read().replace(b'\0', b' ').decode(errors='replace').strip()[:120]
            p[pid] = (int(io['read_bytes']), int(io['write_bytes']), int(io['syscr']) + int(io['syscw']), cpu, cmd)
        except (OSError, KeyError, ValueError, IndexError):
            pass
    return p


d0, p0 = diskstats(), procs()
time.sleep(N)
d1, p1, ps = diskstats(), procs(), psi()
mp = mounts()

print(f'PSI (some avg10/avg60 %): ' + '  '.join(f"{k} {v.get('avg10', 0):.0f}/{v.get('avg60', 0):.0f}" for k, v in ps.items()))
verdicts = []
for k in sorted(d1):
    if k not in d0:
        continue
    a, b = d0[k], d1[k]
    rops, wops = (b[0] - a[0]) / N, (b[2] - a[2]) / N
    rmb, wmb = (b[1] - a[1]) * 512 / N / 1e6, (b[3] - a[3]) * 512 / N / 1e6
    busy = (b[4] - a[4]) / N / 10
    rota = sysfs(k, 'rotational') == '1'
    print(f'DISK {k:8} {"HDD" if rota else "SSD"} busy {busy:5.1f}%  r {rmb:6.1f} w {wmb:6.1f} MB/s  ops {rops + wops:6.0f}/s  sched {sysfs(k, "scheduler")}  {",".join(mp.get(k, []))[:60]}')
    if busy > 80:
        if (rmb + wmb) < 20 and rota:
            verdicts.append(f'{k}: SEEK-BOUND (busy {busy:.0f}% at {rmb + wmb:.1f} MB/s, {rops + wops:.0f} ops/s): many small random reads/writes; look at TOP SCAN and file counts on its mounts')
        else:
            verdicts.append(f'{k}: THROUGHPUT-BOUND ({rmb + wmb:.0f} MB/s): look at TOP IO')
    if busy > 50 and rota and '[bfq]' not in sysfs(k, 'scheduler'):
        verdicts.append(f'{k}: scheduler is not bfq, so ionice classes have NO effect on this disk')
if ps['cpu'].get('avg60', 0) > 50:
    verdicts.append(f"CPU-BOUND (cpu some avg60 {ps['cpu']['avg60']:.0f}%): look at TOP CPU")
if ps['memory'].get('avg60', 0) > 10:
    verdicts.append(f"MEMORY PRESSURE (memory some avg60 {ps['memory']['avg60']:.0f}%)")
print('VERDICT: ' + ('; '.join(verdicts) if verdicts else 'ok'))

rows = [(v[0] + v[1] - p0[k][0] - p0[k][1], v[2] - p0[k][2], v[3] - p0[k][3], k, v) for k, v in p1.items() if k in p0]
print('TOP IO (MB read / written in window):')
for t, _, _, pid, v in sorted(rows, key=lambda r: -r[0])[:8]:
    if t > 0:
        print(f'  {pid:>7} r {(v[0] - p0[pid][0]) / 1e6:7.1f} w {(v[1] - p0[pid][1]) / 1e6:7.1f}  {v[4]}')
print('TOP SCAN (read+write syscalls in window):')
for _, s, _, pid, v in sorted(rows, key=lambda r: -r[1])[:8]:
    if s > 0:
        print(f'  {pid:>7} {s:9d}  {v[4]}')
print('TOP CPU (cpu seconds in window):')
for _, _, c, pid, v in sorted(rows, key=lambda r: -r[2])[:8]:
    if c > 0.05:
        print(f'  {pid:>7} {c:6.1f}s  {v[4]}')
