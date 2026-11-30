#!/usr/bin/env python3
"""film_scale_sweep.py - RING-SURVIVAL follow-up fleet sweep (READ-ONLY,
report-only, always exits 0). No art, no gate, no law touched.

The scout (ring_survival_scout.py, 2026-11-29) exonerated the supersample/
resize lever on the two species whose film provenance is byte-verifiable
(yellow_tang, humuhumu): the gate's own law fails at FULL FILM RESOLUTION.
V-34's reformulate-path asks for a fleet-wide reading; this sweep walks every
held-defect species that has a studio film master on disk with the SAME law
(eye_readability_probe.measure_cell, the gate's own) at two stations:

  M   master film frame (native film resolution; pilot-era swim film; even-
      spaced subsample of frames), and
  C   the shipped turn2 head-on cell 4 (the gate's measurement basis).

Provenance honesty (scout law): a pilot master is the shipped SWIM sheet's
ancestor where bake_provenance mtimes match (checked per species and recorded
as master_matches_swim_bake); the shipped TURN2 fleet is the later C-bend
generation, so M-vs-C compares verdicts ACROSS GENERATIONS at a ~10x
resolution gap - verdict agreement still attributes the defect to the render,
not the resize, because the resize only exists on the C side.
Species without a master on disk are listed as skip with the reason (honest
gaps, never silent). Writes pilot/film_scale_sweep.json.
"""
import importlib.util
import json
import os
import sys
import time

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
Image.MAX_IMAGE_PIXELS = None

spec = importlib.util.spec_from_file_location('erp', os.path.join(HERE, 'eye_readability_probe.py'))
P = importlib.util.module_from_spec(spec)
spec.loader.exec_module(P)

HELD = ['anthias', 'convict_tang', 'hawaiian_sergeant', 'humuhumu',
        'garibaldi_damselfish', 'mandarin_fish', 'ornate_butterfly',
        'parrotfish', 'stripebelly_puffer', 'yellow_tang']
MAX_FRAMES = 6


def master_path(stem):
    p = os.path.join(HERE, 'tang_master.png' if stem == 'yellow_tang'
                      else '%s_master.png' % stem)
    return p if os.path.exists(p) else None


def frames_of(im):
    a = np.asarray(im)
    col = a[..., 3].max(0) > 8
    runs, x = [], 0
    while x < len(col):
        if col[x]:
            x0 = x
            while x < len(col) and col[x]:
                x += 1
            runs.append((x0, x))
        else:
            x += 1
    return runs


def gate_law(arr):
    r = P.measure_cell(np.ascontiguousarray(arr))
    disc = r.get('disc') or {}
    return dict(verdict=r.get('verdict'), reason=r.get('reason', 'ring law'),
                ring_over_disc=disc.get('ring_over_disc'),
                head=r.get('head_mean_luma'), content=r.get('content_wh'))


def main():
    bp = json.load(open(os.path.join(HERE, 'bake_provenance.json')))
    bakes = {}
    for r in bp:
        bakes.setdefault(r['species'], []).append(r.get('baked_at', ''))
    snap = json.load(open(os.path.join(HERE, 'eye_readability_gate.json')))
    out = {'tool': 'film_scale_sweep.py', 'mode': 'READ-ONLY report-only',
           'law': 'eye_readability_probe.measure_cell (the gate law)',
           'species': {}}
    for stem in HELD:
        mp = master_path(stem)
        if mp is None:
            out['species'][stem] = {'skip': 'no film master on disk (not filmed '
                                            'by the studio pilot route, or frames pruned)'}
            print('%-20s SKIP (no master)' % stem)
            continue
        mt = time.strftime('%F %T', time.localtime(os.path.getmtime(mp)))
        near = any(abs(time.mktime(time.strptime(b, '%Y-%m-%d %H:%M:%S')) -
                     os.path.getmtime(mp)) < 2 * 3600 for b in bakes.get(stem, []))
        im = Image.open(mp)
        runs = frames_of(im)
        idx = sorted(set(int(round(i * (len(runs) - 1) / (MAX_FRAMES - 1)))
                         for i in range(MAX_FRAMES)))
        mrows = []
        for i in idx:
            x0, x1 = runs[i]
            mrows.append(dict(frame=i, **gate_law(np.asarray(im.crop((x0, 0, x1, im.height))))))
        cell4 = snap['species'].get(stem + '_r') or {}
        c_verdict = cell4.get('verdict')
        m4 = cell4.get('measure') or {}
        c_reason = m4.get('reason', 'ring law')
        c_rd = (m4.get('disc') or {}).get('ring_over_disc')
        fails = [m for m in mrows if m['verdict'] == 'FAIL']
        out['species'][stem] = dict(
            master=os.path.basename(mp), master_mtime=mt,
            master_matches_swim_bake=near,
            master_frames=len(runs), frames_measured=idx,
            master_fails=len(fails), master_passes=len(mrows) - len(fails),
            master_ring_over_disc=[m['ring_over_disc'] for m in mrows],
            master_sample_reason=fails[0]['reason'] if fails else mrows[0]['reason'],
            shipped_turn2_cell4=dict(verdict=c_verdict, reason=c_reason, ring_over_disc=c_rd))
        agree = (str(c_verdict) == 'FAIL' and len(fails) == len(mrows)) or \
                (str(c_verdict) == 'PASS' and not fails)
        print('%-20s master %s/%s frames FAIL (ring/disc %s) | shipped turn2 %s (%s) | %s%s'
              % (stem, len(fails), len(mrows),
                 ','.join(str(x) for x in out['species'][stem]['master_ring_over_disc']),
                 c_verdict, str(c_reason)[:28],
                 'AGREE' if agree else 'DISAGREE',
                 '' if near else '  [master predates shipped swim bake]'))
    with open(os.path.join(HERE, 'film_scale_sweep.json'), 'w') as fh:
        json.dump(out, fh, indent=1)
    print('SWEEP VERDICT: see pilot/film_scale_sweep.json (verdict agreement across '
          '~10x resolution gap attributes the defect to the render, not the resize)')
    sys.exit(0)


if __name__ == '__main__':
    main()
