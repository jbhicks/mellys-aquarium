"""Authoritative nose-side gate for pipeline loft GLBs. The FISH_GLTF export
writes fin_s into COLOR_0: r = fin flag, g = s along body with s=0 AT THE NOSE
(render_fish.py). So: mean z of verts with g < 0.05 vs g > 0.95 — the low-s end
IS the nose, by construction, independent of silhouette heuristics. Report the
sign: nose at +Z (moorish convention) or -Z (would need flip)."""
import json
import os
import struct
import sys
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
GLB_DIR = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf')
SP = sys.argv[1:] or ['raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
                      'anthias', 'stripebelly_puffer', 'moorish_idol', 'cleaner_wrasse']


def read_glb(p):
    with open(p, 'rb') as f:
        f.read(12)
        clen, _ = struct.unpack('<II', f.read(8))
        j = json.loads(f.read(clen))
        blen, btype = struct.unpack('<II', f.read(8))
        bin_ = f.read(blen)
    return j, bin_


for name in SP:
    p = os.path.join(GLB_DIR, name + '.glb')
    if not os.path.exists(p):
        print(f'{name}: MISSING'); continue
    j, bin_ = read_glb(p)
    accs = j['accessors']
    results = []
    for m in j.get('meshes', []):
        for pr in m['primitives']:
            ca = pr['attributes'].get('COLOR_0')
            pa = pr['attributes'].get('POSITION')
            if ca is None or pa is None:
                continue
            c, pacc = accs[ca], accs[pa]
            comp = {'VEC3': 3, 'VEC4': 4}[c['type']]
            ct = {'5126': ('f', 4), '5123': ('H', 2), '5121': ('B', 1)}[str(c['componentType'])]
            cb = c.get('bufferView') if isinstance(c.get('bufferView'), int) else None
            if cb is None:
                continue
            bv = j['bufferViews'][cb]
            off = bv.get('byteOffset', 0) + c.get('byteOffset', 0)
            data = np.frombuffer(bin_[off:off + bv['byteLength'] - (bv['byteLength'] % (comp * ct[1]))],
                                 dtype=np.dtype(ct[0]))
            cols = data.reshape(-1, comp)[:, :2].astype(float)
            if ct[0] in 'BH':
                cols /= 255.0
            pbv = j['bufferViews'][accs[pa]['bufferView']]
            po = pbv.get('byteOffset', 0) + accs[pa].get('byteOffset', 0)
            pos = np.frombuffer(bin_[po:po + pbv['byteLength']], dtype=np.float32).reshape(-1, 3)
            n = min(len(cols), len(pos))
            s, z = cols[:n, 1], pos[:n, 2]
            nose, tail = s < 0.05, s > 0.95
            if nose.sum() and tail.sum():
                results.append((float(z[nose].mean()), float(z[tail].mean()),
                                int(nose.sum()), int(tail.sum())))
    if not results:
        print(f'{name}: no COLOR_0 s-data found'); continue
    nz, tz, nn, tn = results[0]
    verdict = '+Z (moorish convention, no flip)' if nz > tz else '-Z (FLIP NEEDED)'
    print(f'{name:20s} nose_z={nz:+.2f} (n={nn}) tail_z={tz:+.2f} (n={tn})  ->  nose at {verdict}')
