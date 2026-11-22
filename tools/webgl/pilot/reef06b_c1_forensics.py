#!/usr/bin/env python3
"""REEF-06b C1 forensics — which OBJECT is each repeated silhouette?

`reef_density_probe.py --candidate` judges the visible bytes only (that is the law:
no placement sidecar is trusted), so when it reports a repeated-silhouette pair in
the mid band it names screen columns, not assets. This reads the bake's own object-ID
pass (`reef_id.png`) + the hero page's object list and resolves each reported body
to the object that owns its skyline, so the report can say whether the C1 repeats
are the rock_09 pillars or a coral.

usage: python3 tools/webgl/pilot/reef06b_c1_forensics.py CANDIR GATE_JSON
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import composed_reef as CR                       # noqa: E402


def band_screen(d, nm, W=1280, H=720):
    """Layer alpha painted at its manifest offset (what the gates see)."""
    man = json.load(open(os.path.join(d, 'manifest.json')))
    L = man['layers'][nm]
    a = np.asarray(Image.open(os.path.join(d, L['file'])))[:, :, 3] > 10
    acc = np.zeros((H, W), bool)
    y0, x0 = int(L['y']), int(L['x'])
    hh, ww = min(a.shape[0], H - y0), min(a.shape[1], W - x0)
    acc[y0:y0 + hh, x0:x0 + ww] = a[:hh, :ww]
    return acc, man


def owner(idp, acc, x0, x1):
    """Dominant object id along the body's skyline (top visible row of each column,
    sampled a few px inward so antialiased edges cannot win)."""
    cols = range(max(0, x0), min(idp.shape[1], x1 + 1))
    votes = {}
    for c in cols:
        rows = np.nonzero(acc[:, c])[0]
        if not len(rows):
            continue
        for r in rows[:6]:
            oid = int(idp[r, c])
            if oid:
                votes[oid] = votes.get(oid, 0) + 1
    if not votes:
        return None, 0
    oid = max(votes, key=votes.get)
    return oid, votes[oid]


def main(d, gate_json):
    idp = CR.decode_id(np.asarray(Image.open(os.path.join(d, 'reef_id.png'))
                                  ).astype(np.uint8))
    rep = json.load(open(os.path.join(d, 'hero_report.json')))
    objs = rep.get('objects', rep)
    if isinstance(objs, dict):
        objs = objs.get('objects', [])
    names = {int(o['id']): o['name'] for o in objs}
    acc, _ = band_screen(d, 'mid_reef')
    gate = json.load(open(gate_json))
    c1 = gate['laws']['C1']
    out = {}
    for band in ('mid_reef',):
        b = c1['bands'][band]
        rows = []
        for pair in b['clone_pairs']:
            (a, bb, iou) = pair
            oa, na = owner(idp, acc, a[0], a[1])
            ob, nb = owner(idp, acc, bb[0], bb[1])
            rows.append(dict(pair=[a, bb], iou=iou,
                             a=dict(owner=names.get(oa, '?'), id=oa, votes=na),
                             b=dict(owner=names.get(ob, '?'), id=ob, votes=nb)))
        cl = []
        for cluster in b['clusters']:
            cl.append(sorted({names.get(owner(idp, acc, e[0], e[1])[0], '?') for e in cluster}))
        out[band] = dict(clone_pairs=rows, cluster_owners=cl,
                         fail=b['worst_pair_iou'] >= 0.90)
    # every distinct silhouette owner in the band, for the authoring queue
    kinds = {}
    for c in range(0, 1280, 4):
        rows = np.nonzero(acc[:, c])[0]
        if len(rows):
            oid = int(idp[rows[0] + min(5, len(rows) - 1), c])
            if oid:
                kinds[names.get(oid, '?')] = kinds.get(names.get(oid, '?'), 0) + 1
    out['band_skyline_object_columns'] = dict(sorted(kinds.items(), key=lambda kv: -kv[1]))
    print(json.dumps(out, indent=1))
    return out


if __name__ == '__main__':
    main(os.path.abspath(sys.argv[1]), sys.argv[2])
