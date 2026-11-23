#!/usr/bin/env python3
"""REEF-06e L1 — contact grounding audit on the DEPLOYED reef bytes.

Question (lever 1 of the sticker-refinement pass): does any hero/mid body in
the promoted composition sit on sand with a VISIBLE BRIGHT RIM under its exposed
bottom edge? A bright rim means the contact line has no grounding shadow = the
body reads as a sticker pasted on the sand.

Instrument (quality-loop law: verdicts from the rig, reef_id/depth passes used):
  * judged pixels are literally what the gates judge: floor_gate.compose() of
    the candidate dir (default /tmp/opencode/reef06c/v2 — byte-identical to the
    promoted images/scenery), STATIC-DAY bucket (no caustic term, so grounding
    is measured without the moving light), luminance = the gate LUMA weights.
  * per ID-pass body: screen mask = (id == oid) AND the drawn mid-layer alpha;
    visible mask = not covered by fg_left/fg_right (they draw after mid).
  * exposed base edge per column: the body's lowest visible row r where the
    pixels a few rows below are OPEN SAND (no layer coverage at all).
      rim_luma    = median of open-sand pixels rows r+1..r+4 (same column)
      ambient_luma= median of open-sand pixels rows r+14..r+34 (same column)
      rim_delta   = rim_luma - ambient_luma  -> NEGATIVE = grounded (contact
                    shading exists), POSITIVE = bright rim = sticker signature.
  * body-edge lift: the body's own last 3 edge rows vs its interior rows
    6..16 above (the tone_layer fringe is tinted toward bright sand by design;
    a strong lift at a SAND edge is a visible bright line on the rock itself).
  * ghost-shadow forensics: sand pixels the PRE-promotion occupancy (git
    4578a05^ mid_reef 23ccab68, x37 y470) covered but the promoted occupancy
    left open, vs the same-column ambient — quantifies stale contact shadows
    the byte-minimal promotion left behind.

usage (scenery venv has numpy/scipy/PIL):
  tools/fish-render/.venv/bin/python tools/webgl/pilot/reef06e_contact_audit.py \
      [--cand DIR] [--pre PRE_PNG] [--json OUT.json]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_gate as FG                       # noqa: E402
import composed_reef as CR                    # noqa: E402

W, H = 1280, 720
LUMA = FG.LUMA
RIM_ROWS = (1, 2, 3, 4)          # sand rows below the body edge (sticker band)
AMB_ROWS = (14, 34)              # same-column open-sand ambient window


def screen_mask(png_arr, x, y):
    m = np.zeros((H, W), bool)
    a = png_arr[:, :, 3] > 10
    hh, ww = min(a.shape[0], H - y), min(a.shape[1], W - x)
    m[y:y + hh, x:x + ww] = a[:hh, :ww]
    return m


def lay(man, nm):
    return int(man['layers'][nm]['x']), int(man['layers'][nm]['y'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cand', default='/tmp/opencode/reef06c/v2')
    ap.add_argument('--pre', default='/tmp/opencode/reef06e/mid_reef_PRE.png')
    ap.add_argument('--json', default='/tmp/opencode/reef06e/contact_audit.json')
    a = ap.parse_args()
    d = os.path.abspath(a.cand)

    # judged static-day composite (same call the G-laws run)
    comp = FG.compose(d, SCEN, 137.0, 2)
    lum = comp @ LUMA

    man = json.load(open(os.path.join(d, 'manifest.json')))
    pman = json.load(open(os.path.join(SCEN, 'manifest.json')))
    mid = np.asarray(Image.open(os.path.join(d, 'mid_reef.png')))
    mx, my = lay(man, 'mid_reef')
    midA = screen_mask(mid, mx, my)
    fgA = np.zeros((H, W), bool)
    for nm in ('fg_left', 'fg_right'):
        arr = np.asarray(Image.open(os.path.join(SCEN, nm + '.png')))
        fx, fy = lay(pman, nm)
        fgA |= screen_mask(arr, fx, fy)
    sand = np.asarray(Image.open(os.path.join(SCEN, 'sand_floor.png')))
    sx, sy = lay(pman, 'sand_floor')
    sandA = screen_mask(sand, sx, sy)
    open_sand = sandA & ~midA & ~fgA

    idp = CR.decode_id(np.asarray(Image.open(os.path.join(d, 'reef_id.png')))
                       .astype(np.uint8))
    rep = json.load(open(os.path.join(d, 'hero_report.json')))
    names = {int(o['id']): o['name'] for o in rep['objects']}

    def ambient_col(c, r0, fallback_pool):
        rows = np.arange(r0 + AMB_ROWS[0], min(H, r0 + AMB_ROWS[1]))
        pix = lum[rows, c][open_sand[rows, c]]
        if len(pix) >= 5:
            return float(np.median(pix)), len(pix)
        return fallback_pool, 0
    # global open-sand luma by row (fallback ambient + depth fairness)
    row_amb = {}
    for r in range(H):
        p = lum[r][open_sand[r]]
        if len(p) > 50:
            row_amb[r] = float(np.median(p))

    def band_amb(r0):
        vals = [row_amb[r] for r in range(r0 + AMB_ROWS[0], min(H, r0 + AMB_ROWS[1]))
                if r in row_amb]
        return float(np.median(vals)) if vals else np.nan

    bodies = []
    agg = {}
    for oid, nm in sorted(names.items()):
        if not nm.startswith('mid_'):
            continue
        agg[nm] = agg.get(nm, (np.zeros((H, W), bool))) | (idp == oid)
    for nm, m in sorted(agg.items()):
        m = m & midA
        mv = m & ~fgA
        if mv.sum() < 200:
            continue
        bodies.append((nm, m, mv))
    # hero first, then the boulder/rock band, then corals
    def order(t):
        nm = t[0]
        return (0 if nm == 'mid_boulder04' else
                1 if nm.startswith(('mid_rock', 'mid_rock_')) else 2, nm)
    bodies.sort(key=order)

    out = {'composite': 'floor_gate.compose STATIC-DAY (bucket 2)', 'bodies': {}}
    for nm, m, mv in bodies:
        cols = np.nonzero(mv.any(axis=0))[0]
        rims, ambs, lifts, edge_l, deltas_rowref = [], [], [], [], []
        exp_cols, exp_rows = [], []       # exposed-edge geometry (for the L1 card)
        exp_deltas = []                    # per-column row-ref rim delta (aligned)
        n_edge = 0
        for c in cols:
            rows = np.nonzero(mv[:, c])[0]
            r = int(rows.max())
            below = np.arange(r + RIM_ROWS[0], r + RIM_ROWS[-1] + 1)
            below = below[(below < H) & open_sand[below, c]]
            if len(below) < 3:
                continue                    # edge not exposed on open sand
            n_edge += 1
            exp_cols.append(int(c))
            exp_rows.append(r)
            edge_l.append(float(lum[r, c]))
            rim = float(np.median(lum[below, c]))
            fb = band_amb(r)
            amb, _ = ambient_col(c, r, fb)
            rims.append(rim)
            ambs.append(amb)
            # gradient-free reference: same ROWS across ALL open-sand columns
            # (the perspective brightening toward the bottom biases any lower
            # same-column window; row median is the honest contact reference)
            refv = [row_amb[rr] for rr in below if rr in row_amb]
            if refv:
                deltas_rowref.append(rim - float(np.median(refv)))
                exp_deltas.append(round(rim - float(np.median(refv)), 2))
            else:
                exp_deltas.append(None)
            inner = np.arange(max(0, r - 16), max(0, r - 5))
            inner = inner[m[inner, c]]
            if len(inner) >= 3:
                lifts.append(float(np.median(lum[inner, c])))
        e = {'body_px_visible': int(mv.sum()), 'edge_cols': n_edge,
             'exposed_cols': exp_cols, 'exposed_rows': exp_rows,
             'exposed_deltas': exp_deltas}
        if deltas_rowref:
            dref = np.array(deltas_rowref)
            e.update(
                rim_vs_row_sand=round(float(np.median(dref)), 2),
                rim_luma_med=round(float(np.median(rims)), 1),
                rim_delta_rowref_med=round(float(np.median(dref)), 2),
                rim_delta_rowref_p90=round(float(np.percentile(dref, 90)), 2),
                rim_delta_rowref_max=round(float(dref.max()), 2),
                bright_rim_frac_rowref=round(float((dref > 3.0).mean()), 3),
            )
        if rims:
            deltas = np.array(rims) - np.array(ambs)
            e.update(
                rim_luma_med=round(float(np.median(rims)), 1),
                ambient_luma_med=round(float(np.median(ambs)), 1),
                rim_delta_med=round(float(np.median(deltas)), 2),
                rim_delta_p90=round(float(np.percentile(deltas, 90)), 2),
                rim_delta_max=round(float(deltas.max()), 2),
                bright_rim_frac=round(float((deltas > 3.0).mean()), 3),
            )
        if edge_l and lifts:
            el = float(np.median(edge_l))
            e['body_edge_luma_med'] = round(el, 1)
            e['body_interior_luma_med'] = round(float(np.median(lifts)), 1)
            e['edge_lift'] = round(el - float(np.median(lifts)), 2)
        out['bodies'][nm] = e

    # ---- ghost shadows: covered by PRE occupancy, open under promoted art ----
    pre = np.asarray(Image.open(a.pre))
    prem = json.loads(json.dumps(pman))          # pre manifest geometry below
    prem['layers']['mid_reef'] = {'x': 37, 'y': 470}
    preA = screen_mask(pre, 37, 470)
    old_occ = preA | fgA
    new_occ = midA | fgA
    ghost = old_occ & ~new_occ & sandA
    gst = []
    if ghost.any():
        ys, xs = np.nonzero(ghost)
        for c, r in zip(xs[::7], ys[::7]):
            # row-band ambient (per-column windows would overlap the stain itself)
            gst.append(float(band_amb(min(r, H - 40)) - lum[r, c]))
        gst = np.array([g for g in gst if np.isfinite(g)])
    out['ghost_shadows'] = {
        'px': int(ghost.sum()),
        'stain_luma_med': round(float(np.median(gst)), 2) if len(gst) else None,
        'stain_luma_p90': round(float(np.percentile(gst, 90)), 2) if len(gst) else None,
        'note': 'luma drop below same-column ambient under the PRE-promotion '
                'layer footprint that the promoted layer no longer covers',
    }

    print(json.dumps(out, indent=1))
    with open(a.json, 'w') as f:
        json.dump(out, f, indent=1)
    print('-> %s' % a.json)


if __name__ == '__main__':
    main()
