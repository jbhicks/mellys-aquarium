#!/usr/bin/env python3
"""REEF-06c floating-contact + hero-visibility measurement (reads a candidate dir).

Same law-side geometry as the 06b floating_corals measurement, re-run as a standing
probe for this lane: for every hero coral / hero boulder object in the ID pass,
its visible columns and the topmost MID_ROCK-class band row below each column, so
"landed" is a measurement (gap <= a few px), not an authoring claim. Also the
boulder-visibility number 06b used for the art eye (hidden_behind_fg / visible_px).

usage: .venv/bin/python tools/webgl/pilot/reef06c_contacts.py CANDIR
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import composed_reef as CR                       # noqa: E402

W, H = 1280, 720


def main(d):
    idp = CR.decode_id(np.asarray(Image.open(os.path.join(d, 'reef_id.png'))
                                  ).astype(np.uint8))
    rep = json.load(open(os.path.join(d, 'hero_report.json')))
    names = {int(o['id']): o['name'] for o in rep['objects']}
    rock_ids = {i for i, n in names.items() if n.startswith('mid_rock')}
    # band alpha at the manifest offset (what the gates see)
    man = json.load(open(os.path.join(d, 'manifest.json')))
    L = man['layers']['mid_reef']
    a = np.asarray(Image.open(os.path.join(d, L['file'])))[:, :, 3] > 10
    acc = np.zeros((H, W), bool)
    y0, x0 = int(L['y']), int(L['x'])
    hh, ww = min(a.shape[0], H - y0), min(a.shape[1], W - x0)
    acc[y0:y0 + hh, x0:x0 + ww] = a[:hh, :ww]
    fgman = json.load(open(os.path.join(SCEN, 'manifest.json')))['layers']['fg_right']
    fga = np.asarray(Image.open(os.path.join(SCEN, 'fg_right.png')))[:, :, 3] > 10
    fg = np.zeros((H, W), bool)
    fy, fx = int(fgman['y']), int(fgman['x'])
    fg[fy:fy + fga.shape[0], fx:fx + fga.shape[1]] = fga

    out = {}
    for oid, nm in sorted(names.items()):
        if not (nm.startswith('mid_brain') or nm.startswith('mid_pavona')
                or nm.startswith('mid_stag') or nm.startswith('mid_soft')
                or nm.startswith('mid_monti') or nm.startswith('mid_piece')
                or nm.startswith('mid_boulder')):
            continue
        m = idp == oid
        if m.sum() < 100:
            out[nm] = dict(px=int(m.sum()), note='below 100 px (culled/hidden?)')
            continue
        ys, xs = np.nonzero(m)
        gaps = []
        for c in range(xs.min(), xs.max() + 1):
            rows = np.nonzero(m[:, c])[0]
            if not len(rows):
                continue
            below = np.nonzero(acc[rows.max() + 1:, c])[0]
            if len(below):
                gaps.append(int(below[0] + 1))
        entry = dict(px=int(m.sum()), rows=[int(ys.min()), int(ys.max())],
                     cols=[int(xs.min()), int(xs.max())])
        if gaps:
            entry['cols_with_band_below'] = len(gaps)
            entry['gap_med_px'] = int(np.median(gaps))
            entry['gap_max_px'] = int(np.max(gaps))
        if nm.startswith('mid_boulder'):
            entry['hidden_behind_fg'] = round(float((m & fg).sum() / m.sum()), 3)
            entry['visible_px'] = int((m & ~fg).sum())
        out[nm] = entry
    print(json.dumps(out, indent=1))
    json.dump(out, open(os.path.join(d, 'contacts.json'), 'w'), indent=1)
    return out


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]))
