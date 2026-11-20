#!/usr/bin/env python3
"""tone_regrade.py - certified deterministic tone tool (LAW T, human decision A 2026-11-20).

WHY. A legacy species whose v1 negatives went archival cannot lawfully change its
v1 turn bytes through any bake route (no emitter). SKIN-01 darkened saddle's SWIM
sheet 8%; the v1 turn could not follow, so G2 reads lumR 1.072 (cell0, band
[0.945,1.060]). The only legal fix is a post-hoc tone edit that carries its own
provenance, so the bytes are never anonymous again: this tool emits a record
(LAW T) = source-sheet md5 + gain + op + output md5s into bake_provenance.json,
and v1_parity_check accepts turn bytes ONLY through a record chaining the
source md5 to the frozen baseline (the pre-law identity of the bytes it edits).

THE OP (the whole law, no hidden state): for every pixel,
    out.rgb = uint8(min(255, floor(in.rgb * gain + 0.5)))   # premul-safe scale
    out.a   = in.a
Pure function of (bytes, gain) - no RNG, no history, byte-identical re-runs are
the determinism certificate (this script proves it by re-applying and comparing).

Usage: tone_regrade.py <stem> <gain> [--dry]
"""
import hashlib
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
PROV_PATH = os.path.join(HERE, 'bake_provenance.json')
BASE_PATH = os.path.join(HERE, 'v1_parity_baseline.json')


def md5(p):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()


def regrade(src, dst, gain):
    im = Image.open(src).convert('RGBA')
    a = np.asarray(im).copy()
    a[..., :3] = np.minimum(255, (a[..., :3].astype(np.float64) * gain + 0.5)
                            .astype(np.uint16)).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(dst, optimize=False)  # no optimizer: bytes=f(op)


def main():
    stem = sys.argv[1]
    gain = float(sys.argv[2])
    sides = ['turn_%s_r.png' % stem, 'turn_%s_l.png' % stem]
    srcs = [os.path.join(FISH, s) for s in sides]
    for s in srcs:
        if not os.path.exists(s):
            raise SystemExit('no sheet %s' % s)
    frozen = json.load(open(BASE_PATH))
    src_md5 = md5(srcs[0])
    if frozen.get(stem) != src_md5:
        raise SystemExit('REFUSING: current %s_r md5 != frozen baseline (%s) - '
                         'the bytes are not the pre-law population this law edits'
                         % (stem, frozen.get(stem)))
    if any(md5(p) in {h for r in json.load(open(PROV_PATH)) for h in
                      r['sheets'].values()} for p in srcs):
        raise SystemExit('REFUSING: source bytes already carry a provenance '
                         'record - fix the emitter instead')
    if '--dry' in sys.argv:
        print('dry: would regrade %s at gain %.3f (source md5 %s chained to '
              'frozen baseline)' % (sides, gain, src_md5))
        return
    tmp = '/tmp/opencode/tone_regrade_%s' % stem
    os.makedirs(tmp, exist_ok=True)
    outs = {}
    for s, name in zip(srcs, sides):
        o = os.path.join(tmp, name)
        regrade(s, o, gain)
        # determinism certificate: re-apply on a copy of the source, bytes must match
        s2 = os.path.join(tmp, 'src_' + name)
        o2 = os.path.join(tmp, 'again_' + name)
        shutil.copy2(s, s2)
        regrade(s2, o2, gain)
        if md5(o) != md5(o2):
            raise SystemExit('NOT DETERMINISTIC: second run differs - refusing')
        outs[name] = o
    rec = {
        'tool': 'tools/webgl/pilot/tone_regrade.py',
        'route': 'tone',
        'species': stem,
        'op': {'gain': gain, 'law': 'out.rgb=uint8(min(255,floor(in.rgb*g+0.5))) per '
               'channel; alpha unchanged (premultiplied-safe)'},
        'source': {'file': 'images/fish/' + sides[0], 'md5': src_md5,
                   'md5s': {n: md5(s) for n, s in zip(sides, srcs)}},
        'edited_at': __import__('datetime').datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        'note': 'LAW T post-hoc tone re-grade, human decision 2026-11-20 (policy A)',
    }
    for p, name in zip(srcs, sides):
        shutil.copy2(outs[name], p)  # promote last: all checks passed first
    rec['sheets'] = {('turn_r' if n.endswith('_r.png') else 'turn_l'): md5(os.path.join(FISH, n))
                     for n in sides}
    prov = json.load(open(PROV_PATH))
    prov.append(rec)
    with open(PROV_PATH, 'w') as fh:
        json.dump(prov, fh, indent=1)
        fh.write('\n')
    print('regraded + certified:', json.dumps(rec['sheets']), 'gain', gain,
          '| determinism: two runs byte-identical')


if __name__ == '__main__':
    main()
