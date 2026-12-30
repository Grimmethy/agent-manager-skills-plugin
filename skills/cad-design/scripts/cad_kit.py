#!/usr/bin/env python3
"""cad_kit.py: helpers for a box-model design in PartCAD. One script of yours holds the sizes; this does the checks, the package and the picture.

A part is a dict: n name, x y z near corner, w d h size (inches), c '#rrggbb', k 'box' or 'cyl' (upright, w = diameter).
  overlaps(parts)              pairs that cut into each other (faces that only touch are allowed)
  outside(parts, lo, hi)       parts that leave the space
  sweep(moves, fixed)          moves = [(label, (x,y,z,w,d,h))]: every volume a moving part passes through, against the fixed parts
  write_package(dir, name, parts, desc)   PartCAD package: one shape per size, one assembly
  check_export(dir, name, parts)          triangles of the glTF export; raises Stop unless every part is there, exactly, in a fresh export
  draw(triangles, owner, parts, file)     3D picture with a depth buffer
The last two need numpy (and Pillow for draw)."""
import itertools
import json
import math
import os
import struct
from pathlib import Path

INCH = 25.4


class Stop(Exception):
    """The export and the sizes do not agree: do not draw, do not send."""


def box(p):
    return (p['x'], p['y'], p['z'], p['w'], p['d'], p['h'])


def hit(a, b, eps=1e-6):
    return all(a[i] < b[i] + b[i + 3] - eps and b[i] < a[i] + a[i + 3] - eps for i in range(3))


def overlaps(parts):
    return [(a['n'], b['n']) for a, b in itertools.combinations(parts, 2) if hit(box(a), box(b))]


def outside(parts, lo, hi):
    return [p['n'] for p in parts if any(box(p)[i] < lo[i] - 1e-6 or box(p)[i] + box(p)[i + 3] > hi[i] + 1e-6 for i in range(3))]


def sweep(moves, fixed):
    return [(label, p['n']) for label, b in moves for p in fixed if hit(b, box(p))]


BOX = ('import build123d as bd\nw = 10.0\nd = 10.0\nh = 10.0\nwith bd.BuildPart() as result:\n    bd.Box(w, d, h, align=(bd.Align.MIN,)*3)\n'
       'if "show_object" in locals():\n    show_object(result.part.wrapped, name="box")\n')
CYL = ('import build123d as bd\nw = 10.0\nh = 10.0\nwith bd.BuildPart() as result:\n    with bd.Locations((w/2, w/2, 0)):\n'
       '        bd.Cylinder(w/2, h, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))\n'
       'if "show_object" in locals():\n    show_object(result.part.wrapped, name="cyl")\n')


def write_package(folder, name, parts, desc='Design'):
    names = [p['n'] for p in parts]
    if len(set(names)) != len(names):
        raise Stop('two parts share a name')
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / 'box.py').write_text(BOX)
    (folder / 'cyl.py').write_text(CYL)
    shapes = {}
    for p in parts:
        shapes.setdefault((p.get('k', 'box'), round(p['w'], 3), round(p['d'], 3), round(p['h'], 3)), []).append(p)
    y = f'desc: {json.dumps(desc)}\npartcad: ">=0.10.43"\nparts:\n'
    for kind, keys in (('box', 'wdh'), ('cyl', 'wh')):
        y += f'  {kind}:\n    type: build123d\n    path: {kind}.py\n    parameters:\n'
        y += ''.join(f'      {q}: {{type: float, default: 10.0}}\n' for q in keys)
    a = 'links:\n'
    for (kind, w, d, h), same in shapes.items():
        n = same[0]['n']
        dims = f'w: {w * INCH:.3f}, ' + (f'd: {d * INCH:.3f}, ' if kind == 'box' else '') + f'h: {h * INCH:.3f}'
        y += f'  {n}:\n    type: enrich\n    source: :{kind}\n    with: {{{dims}}}\n'
        for p in same:
            a += (f"  - part: :{n}\n    name: {p['n']}\n"
                  f"    location: [[{p['x'] * INCH:.3f}, {p['y'] * INCH:.3f}, {p['z'] * INCH:.3f}], [0, 0, 1], 0]\n")
    (folder / 'partcad.yaml').write_text(y + f'assemblies:\n  {name}:\n    type: assy\n')
    (folder / f'{name}.assy').write_text(a)
    return len(shapes)


def check_export(folder, name, parts):
    import numpy as np
    folder = Path(folder)
    if os.path.getmtime(folder / f'{name}.json') < os.path.getmtime(folder / f'{name}.assy'):
        raise Stop('old export: the last export did not finish')
    g = json.loads((folder / f'{name}.json').read_text())
    raw = (folder / f'{name}.bin').read_bytes()

    def read(i, n, f, size):
        a = g['accessors'][i]
        v = g['bufferViews'][a['bufferView']]
        o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        step = v.get('byteStride', n * size)
        return [struct.unpack_from('<%d%s' % (n, f), raw, o + k * step) for k in range(a['count'])]
    tris = []
    for m in g['meshes']:
        for p in m['primitives']:
            if p.get('mode', 4) != 4:
                continue
            pts = np.array(read(p['attributes']['POSITION'], 3, 'f', 4)) / .0254      # metres, Z up
            f, s = {5121: ('B', 1), 5123: ('H', 2), 5125: ('I', 4)}[g['accessors'][p['indices']]['componentType']]
            idx = [t[0] for t in read(p['indices'], 1, f, s)]
            tris += [pts[idx[k:k + 3]] for k in range(0, len(idx), 3)]
    t = np.array(tris)
    owner = -np.ones(len(t), int)
    wrong = []
    for i, p in enumerate(parts):
        a = np.array(box(p)[:3])
        e = a + box(p)[3:]
        ok = (t.min(1) >= a - .01).all(1) & (t.max(1) <= e + .01).all(1) & (owner < 0)
        if p.get('k', 'box') == 'box':
            ok &= ((np.abs(t - a) < .01) | (np.abs(t - e) < .01)).all((1, 2))
        owner[ok] = i
        q = t[ok]
        if len(q) < 12 or not (np.allclose(q.min((0, 1)), a, atol=.02) and np.allclose(q.max((0, 1)), e, atol=.02)):
            wrong.append(p['n'])
    stray = int((owner < 0).sum())
    if wrong or stray:
        raise Stop(f'{len(wrong)} of {len(parts)} parts missing or wrong {wrong[:8]}, {stray} triangles match nothing')
    return t, owner


def draw(t, owner, parts, out, yaw=24, pitch=28, size=(1300, 900), title=''):
    import numpy as np
    from PIL import Image, ImageDraw, ImageFont
    w, h = size
    cy, sy, cp, sp = (f(math.radians(v)) for v in (yaw, pitch) for f in (math.cos, math.sin))
    p = t @ np.array(((cy, sy, 0), (-sy * sp, cy * sp, -cp), (-sy * cp, cy * cp, sp))).T        # screen x, screen y, nearness
    lo, hi = p.min((0, 1)), p.max((0, 1))
    s = min((w - 60) / (hi[0] - lo[0]), (h - 130) / (hi[1] - lo[1]))                             # always fits the frame
    n = np.abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]))
    shade = (n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]) @ np.array([.74, .88, 1.0])
    img, near, ids = np.full((h, w, 3), 255, np.uint8), np.full((h, w), -1e9), -np.ones((h, w), int)
    for q, o, k in zip(p, owner, shade):
        x, y, z = 30 + (q[:, 0] - lo[0]) * s, 90 + (q[:, 1] - lo[1]) * s, q[:, 2]
        den = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
        if abs(den) < 1e-6:
            continue
        r = slice(max(0, int(y.min())), min(h, int(y.max()) + 2)), slice(max(0, int(x.min())), min(w, int(x.max()) + 2))
        gy, gx = np.mgrid[r]
        u = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / den
        v = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / den
        d = u * z[0] + v * z[1] + (1 - u - v) * z[2]
        m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (d > near[r])
        c = parts[o]['c']
        near[r][m], ids[r][m] = d[m], o * 4 + int(k * 3.9)
        img[r][m] = [int(int(c[i:i + 2], 16) * min(k, 1)) for i in (1, 3, 5)]
    edge = np.zeros((h, w), bool)
    edge[:, 1:] |= ids[:, 1:] != ids[:, :-1]
    edge[1:] |= ids[1:] != ids[:-1]
    img[edge] = 50
    im = Image.fromarray(img)
    ImageDraw.Draw(im).text((30, 24), title, font=ImageFont.load_default(30), fill='black')
    im.save(out)
