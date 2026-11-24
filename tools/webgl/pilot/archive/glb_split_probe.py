"""Bilateral-split probe: the turn-sheet defect (head-on cell shows TWO mirrored
fish with empty space between) says the loft GLB's two body halves may not meet
at the centerline. Side views hide it (halves overlap along the view axis), so
the swim gates never saw it. Measure directly: histogram vertex X (lateral)
across all primitives; a solid centered body peaks at x=0; a split body has an
EMPTY X-GAP in the middle — report the widest empty band and where it sits.
Usage: python glb_split_probe.py [glb-stem ...]
"""
import json
import os
import struct
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
GLB_DIR = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf')
SP = sys.argv[1:] or ['moorish_idol', 'raccoon_butterfly', 'ornate_butterfly',
                      'saddle_wrasse', 'anthias', 'stripebelly_puffer', 'cleaner_wrasse',
                      'parrotfish', 'humuhumu_webgl', 'yellow_tang_webgl']

CT = {5120: 'b', 5121: 'B', 5122: 'h', 5123: 'H', 5125: 'I', 5126: 'f'}


def parse(path):
    with open(path, 'rb') as f:
        assert f.read(4) == b'glTF'
        f.read(8)
        clen, _ = struct.unpack('<II', f.read(8))
        j = json.loads(f.read(clen))
        blen, _ = struct.unpack('<II', f.read(8))
        binch = f.read(blen)
    for m in j.get('meshes', []):
        for pr in m.get('primitives', []):
            a = j['accessors'][pr['attributes']['POSITION']]
            bv = j['bufferViews'][a['bufferView']]
            n = a['count']
            comp = {'VEC3': 3, 'VEC2': 2, 'VEC4': 4}[a['type']]
            fmt = CT[a['componentType']]
            size = struct.calcsize(fmt)
            stride = bv.get('byteStride', comp * size)
            off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            if stride == comp * size and a.get('sparse') is None:
                arr = np.frombuffer(binch, dtype=np.dtype(f'<{fmt}'),
                                    count=n * comp, offset=off).reshape(n, comp)
            else:                                        # strided: element read
                arr = np.array([struct.unpack_from(f'<{fmt * comp}', binch,
                                                   off + i * stride) for i in range(n)])
            yield arr


for name in SP:
    p = os.path.join(GLB_DIR, name + '.glb')
    if not os.path.exists(p):
        print(f'{name:22s} MISSING'); continue
    xs, ys, zs = [], [], []
    for arr in parse(p):
        xs.append(arr[:, 0]); zs.append(arr[:, 2])
        ys.append(arr[:, 1])
    x = np.concatenate(xs); z = np.concatenate(zs); y = np.concatenate(ys)
    # widest empty band in x between the two half extents, in units of full width
    edges = np.linspace(x.min(), x.max(), 201)
    hist, _ = np.histogram(x, bins=edges)
    empty = hist == 0
    best = cur = 0; bestmid = 0.0
    for i, e in enumerate(empty):
        cur = cur + 1 if e else 0
        if cur > best:
            best = cur; bestmid = 0.5 * (edges[i] + edges[i - cur + 1])
    gapW = best / 200 * (x.max() - x.min())
    centermass = float(np.abs(x.mean())) / max(x.max() - x.min(), 1e-9)
    frac_c = float((np.abs(x) < 0.06 * (x.max() - x.min())).mean())
    print(f'{name:22s} verts={len(x):,} xrange=({x.min():.3f},{x.max():.3f}) '
          f'zrange=({z.min():.2f},{z.max():.2f}) gap={gapW:.3f} '
          f'({100*gapW/max(x.max()-x.min(),1e-9):.1f}% of width) at x={bestmid:+.3f} '
          f'frac|cx|<6%={frac_c:.3f}')
