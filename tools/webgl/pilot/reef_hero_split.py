"""REEF-06a-P2 split stage — runs under tools/fish-render/.venv/bin/python.

Splits the collected bake passes into a candidate layer dir using the EXISTING
composed_reef.py code paths (decode_depth, tone_layer, crop_alpha, build_manifest)
+ floor_fix.f1_tail, but with PINNED depth thresholds measured from the
committed composed_c passes, so scenario A/B differs only by actual pixels.
Part of pilot/reef_hero_measure.py. Measure-only: writes under /tmp only.
"""
import json
import os
import shutil
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
COMP_C = os.path.join(REPO, 'tools', 'fish-render', 'scenery', 'composed_c')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import composed_reef as CR                       # noqa: E402
import floor_fix as FF                           # noqa: E402

W, H = 1280, 720
TH_MID, TH_FAR = 38.56, 68.06
# FINDING (REEF-06a-P2, 2026-11-22): reef_bake.js bufToPng() pastes the raw
# render-target readback (bottom row first) straight into a top-first ImageData ->
# every baked pass is stored VERTICALLY MIRRORED (verified: fg boulders at world
# z=+7 occupy rows 0-129 of reef_color.png; the far ridge z=-31 occupies ~179-289).
# Production files are NOT edited (measure-only lane); this split stage flips the
# passes upright before splitting, so candidate gates judge what the eye would see.
FLIP = True


def split_dir(out_dir):
    color = np.asarray(Image.open(os.path.join(out_dir, 'reef_color.png'))).astype(np.uint8)
    depth = CR.decode_depth(np.asarray(Image.open(os.path.join(out_dir, 'reef_depth.png'))
                                       ).astype(np.uint8))
    idp = CR.decode_id(np.asarray(Image.open(os.path.join(out_dir, 'reef_id.png'))
                                  ).astype(np.uint8))
    if FLIP:
        color = np.flipud(color)
        depth = np.flipud(depth)
        idp = np.flipud(idp)
    mask = color[..., 3] > 10
    dvals = depth[mask]
    print('reef px %d  depth p0/p30/p50/p70/p100: %s' % (
        int(mask.sum()),
        ', '.join('%.1f' % np.percentile(dvals, q) for q in (0, 30, 50, 70, 100))))
    mid_mask = mask & (depth >= TH_MID) & (depth < TH_FAR)
    print('mid px %d (pinned th %.2f..%.2f)' % (int(mid_mask.sum()), TH_MID, TH_FAR))
    layer = np.zeros((H, W, 4), np.uint8)
    layer[mid_mask] = color[mid_mask]
    layer = CR.tone_layer(layer)
    x, y, c = CR.crop_alpha(layer)
    Crop = (int(x), int(y))                       # TRUE crop offset for the manifest
    Image.fromarray(c, 'RGBA').save(os.path.join(out_dir, 'mid_reef.png'), optimize=True)
    for nm in ('bg_reef', 'fg_left', 'fg_right', 'sand_floor'):
        shutil.copy2(os.path.join(SCEN, nm + '.png'), os.path.join(out_dir, nm + '.png'))
    mid = np.asarray(Image.open(os.path.join(out_dir, 'mid_reef.png')))
    mid = FF.f1_tail(mid)
    Image.fromarray(mid, 'RGBA').save(os.path.join(out_dir, 'mid_reef.png'), optimize=True)
    man = CR.build_manifest(out_dir)
    # composed_reef mirrors the PRODUCTION manifest (no draw_order/screen);
    # stamp the candidate's own from composed_c's (same layer set/format).
    ref = json.load(open(os.path.join(COMP_C, 'manifest.json')))
    man['screen'] = ref.get('screen', [W, H])
    if 'draw_order' in ref:
        man['draw_order'] = ref['draw_order']
    # MEASURE-ONLY FIX: composed_reef.build_manifest keeps PRODUCTION x/y for a
    # PNG cropped to its own bbox -> the layer draws displaced (all prior REEF-06
    # candidate gate numbers inherit this). Stamp the true crop offsets instead.
    man['layers']['mid_reef']['x'], man['layers']['mid_reef']['y'] = Crop
    man['layers']['mid_reef']['w'], man['layers']['mid_reef']['h'] = c.shape[1], mid.shape[0]
    json.dump(man, open(os.path.join(out_dir, 'manifest.json'), 'w'), indent=1)
    # ---- C1 direct: per-object projected silhouettes from the ID pass ----------
    # (actual composed render, not a bbox proxy): boulder vs every rock_09 instance,
    # aspect-preserving 64x64 normalised outlines, same metric as the C1 candidate law.
    iou_rep = {}
    try:
        hr = json.load(open(os.path.join(out_dir, 'hero_report.json')))
        olist = hr['objects']
        if isinstance(olist, dict):                  # older nested capture shape
            olist = olist.get('objects', [])
        id_names = {o['id']: o['name'] for o in olist}
        shapes = {}
        for oid in np.unique(idp):
            if oid == 0:
                continue
            m = idp == oid
            ys, xs = np.nonzero(m)
            if len(ys) < 400:
                continue
            s = CR.silhouette(m)
            if s is not None:
                shapes[int(oid)] = s
        bid = next((i for i, n in id_names.items() if n.startswith('mid_boulder')), None)
        if bid is not None:
            rows = []
            for oid, s in shapes.items():
                if oid == bid:
                    continue
                u = np.logical_or(s, shapes[bid]).sum()
                iou = float(np.logical_and(s, shapes[bid]).sum() / u) if u else 0.0
                rows.append(dict(id=oid, name=id_names.get(oid, '?'), iou_vs_boulder=round(iou, 3)))
            rows.sort(key=lambda r: -r['iou_vs_boulder'])
            iou_rep = dict(boulder_id=bid, vs=rows[:8],
                           max_iou=rows[0]['iou_vs_boulder'] if rows else None)
    except Exception as e:                       # measurement aid only, never fatal
        iou_rep = dict(error=repr(e))
    json.dump(iou_rep, open(os.path.join(out_dir, 'hero_iou.json'), 'w'), indent=1)
    print('C1 direct (ID pass): max boulder-vs-rock IoU', iou_rep.get('max_iou'))
    print('candidate dir ->', out_dir)


if __name__ == '__main__':
    split_dir(os.path.abspath(sys.argv[1]))
