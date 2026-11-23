#!/usr/bin/env python3
"""REEF-06e L1b — staged sand-floor re-bake against the PROMOTED occupancy.

The shipped sand_floor.png carries the contact-shadow pass (build_floor's
`dark = 0.55*sh + 0.25*near`, documented in floor_rebuild.py) baked against
the PRE-promotion layer occupancy: REEF-06d's sha-minimal promotion copied
only mid_reef + manifest, so sand shadows were never re-derived for the new
wall / hero boulder / landed corals. floor_rebuild.py itself proves the drift
(131,603 px vs the recorded recipe on today's manifest).

This script is the documented re-bake path, staged (never in place):
  1. rebuild sand_floor from images/scenery occupancy == the DEPLOYED bytes
     (floor_rebuild.rebuild(); deterministic: seeded builder, sha256 x2 checked)
  2. stage a candidate dir = promoted v2 layer set + the rebuilt sand
  3. quantify the diff vs shipped sand, per region:
       hero zone (boulder cols), right wall, NEW-open sand (was covered by the
       pre wall), still-open sand, plus the global G2 open-sand population
  4. print what each floor law will see (G2 p50 of the candidate, computed
     with the gate's OWN occ mask definition) — the gate run itself follows.

usage: tools/fish-render/.venv/bin/python tools/webgl/pilot/reef06e_sand_rebake.py
"""
import hashlib
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_rebuild as FR                            # noqa: E402
import floor_gate as FG                               # noqa: E402

OUT = '/tmp/opencode/reef06e/sandC'
PRE = '/tmp/opencode/reef06e/mid_reef_PRE.png'


def sha(b):
    return hashlib.sha256(b).hexdigest()[:16]


def screen(arr, x, y):
    m = np.zeros((720, 1280), bool)
    a = arr[:, :, 3] > 10
    hh, ww = min(a.shape[0], 720 - y), min(a.shape[1], 1280 - x)
    m[y:y + hh, x:x + ww] = a[:hh, :ww]
    return m


def main():
    # 1) documented rebuild, twice, deterministic?
    c1 = FR.rebuild()
    c2 = FR.rebuild()
    det = sha(c1.tobytes()) == sha(c2.tobytes())
    p = os.path.join(OUT, 'sand_floor.png')
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(c1, 'RGBA').save(p, optimize=True)
    shipped = np.asarray(Image.open(os.path.join(SCEN, 'sand_floor.png')))
    print('rebuilt sand: shape %s (shipped %s), deterministic x2 = %s, sha16 %s '
          '(shipped %s)' % (c1.shape, shipped.shape, det, sha(c1.tobytes()),
                            sha(shipped.tobytes())))
    # full layer set so the gate composes literally the deployed scene + new sand
    for f in ('bg_reef.png', 'mid_reef.png', 'fg_left.png', 'fg_right.png',
              'manifest.json'):
        shutil.copy2(os.path.join('/tmp/opencode/reef06c/v2', f),
                     os.path.join(OUT, f))

    # 2) diff attribution vs shipped sand (same shape by construction: alpha
    #    window does not depend on occupancy)
    if shipped.shape != c1.shape:
        print('SHAPE MISMATCH - cannot diff by region'); return 1
    sand_y0 = json.load(open(os.path.join(SCEN, 'manifest.json'))
                         )['layers']['sand_floor']['y']
    def to_screen(a):
        m = np.zeros((720, 1280))
        m[sand_y0:sand_y0 + a.shape[0]] = a
        return m
    ls = to_screen(shipped[:, :, :3].astype(np.float64) @ np.array([0.2126, 0.7152, 0.0722]))
    lr = to_screen(c1[:, :, :3].astype(np.float64) @ np.array([0.2126, 0.7152, 0.0722]))
    d = lr - ls                                   # + = candidate brighter
    man = json.load(open(os.path.join(SCEN, 'manifest.json')))
    mx, my = man['layers']['mid_reef']['x'], man['layers']['mid_reef']['y']
    new_mid = screen(np.asarray(
        Image.open(os.path.join(SCEN, 'mid_reef.png'))), mx, my)
    fg = np.zeros((720, 1280), bool)
    for nm in ('fg_left', 'fg_right'):
        e = man['layers'][nm]
        fg |= screen(np.asarray(Image.open(os.path.join(SCEN, nm + '.png'))),
                     e['x'], e['y'])
    pre = np.asarray(Image.open(PRE))
    old_mid = screen(pre, 37, 470)
    sand_y = man['layers']['sand_floor']['y']
    in_band = np.zeros((720, 1280), bool)
    in_band[sand_y:720, :] = True
    open_new = (~new_mid) & (~fg) & in_band       # visible sand under promoted art
    newly_open = open_new & old_mid               # previously under the wall
    hero_cols = np.zeros((1280,), bool); hero_cols[1100:1280] = True
    regions = {
        'ALL visible sand': open_new,
        'newly-open (pre-wall footprint)': newly_open,
        'hero boulder zone (x>=1100)': open_new & hero_cols[None, :],
        'hero zone newly-open': newly_open & hero_cols[None, :],
    }
    res = {'regions': {}}
    for nm, m in regions.items():
        mm = m & (np.abs(d) > 2)
        v = d[m]
        res['regions'][nm] = dict(
            px=int(m.sum()), px_changed_gt2=int(mm.sum()),
            pct_changed=round(100 * float(mm.sum()) / max(m.sum(), 1), 1),
            delta_med=round(float(np.median(d[m])), 2) if m.any() else None,
            delta_p05=round(float(np.percentile(d[m], 5)), 1) if m.any() else None,
            delta_p95=round(float(np.percentile(d[m], 95)), 1) if m.any() else None,
            darker_gt10=int((d[m] < -10).sum()), brighter_gt10=int((d[m] > 10).sum()),
        )
    # G2 population (gate definition: occ<0.15, rows 560-660) — shipped vs cand sand
    occ = FG.occ_screen(SCEN)
    os_m = (occ[560:660] < 0.15)
    res['G2_open_sand_pop'] = dict(
        shipped_p50=round(float(np.percentile(ls[560:660][os_m], 50)), 2),
        candidate_p50=round(float(np.percentile(lr[560:660][os_m], 50)), 2),
        law_pin=FG.CALIBRATION['open_sand_p50'], band=FG.BOUNDS['g2_band'])
    json.dump(res, open('/tmp/opencode/reef06e/sand_rebake.json', 'w'), indent=1)
    print(json.dumps(res, indent=1))
    print('staged -> %s' % OUT)
    return 0 if det else 1


if __name__ == '__main__':
    sys.exit(main())
