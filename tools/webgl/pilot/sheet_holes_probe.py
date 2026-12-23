"""sheet_holes_probe.py - see-through/clipped geometry catcher, SHEET space
(stage 7c). Every catalog swim/turn sheet checked as the shipping artifact -
the file the viewer actually composites - not only the studio J render.

For each cell (fishFrames() swim / 3 turn) of every *_r.png:
  - ENCLOSED BACKGROUND HOLES: alpha<=8 pixels unreachable from the cell border
    (background flood). These are exactly the pixels through which the viewer
    sees the tank: torn shells, culled-membrane slivers, bake cracks.
  - DUST vs ANATOMY (calibrated 2026-11-13 on the whole shipped catalog):
      BODY-INTERIOR - holes inside THICK solid: local tissue (distance from the hole
      pixels to any background, measured in the hole-FILLED mask) reaches >= 2x
      BODY_MIN_R px. The viewer sees the tank through FLESH. Any occurrence is a
      HARD FAIL. LAW FIXED 2026-11-14: the original text said '2px ring >90% inside
      the 3x-eroded solid' - that test is mathematically dead (the erosion always
      eats the 3px band around the hole, which is exactly where the ring sits, so
      the share can never exceed 0); tear_control.py proved a punched 3px torso
      tear reported body=0. Measured re-validation (hole_thickness.py): every one
      of the 1580 real enclosed holes across the shipped fleet has local inscribed
      radius <= 9.5 px; the synthetic flesh tear reads 35.1. New law fires on the
      tear, 0 across the fleet - the same conclusion the dead law asserted, now
      on a law that can actually fire.
      MEMBRANE DUST - small specks (<=64 px) inside thin fin tissue: real
      pipeline damage, root-caused 2026-11-13 to FrontSide culling of the
      peeled double-wall membrane at film yaw (film-pose A/B at true sheet
      scale: spotfin Front 266 enclosed holes vs DoubleSide 25; raccoon
      control 114 vs 66). Shipped-sheet counts carried today (swim+turn):
      tang family/cleaner 0, parrot 1, saddle 3, puffer 25, anthias 111,
      ornate 126, humuhumu 192, raccoon 349, moorish 614, spotfin 441+2big.
      Clean films exist at 0 with the same pipeline, so the law is dust > 0:
      pre-existing carry-over shows per species in the line, not hidden.
      BIG systematic gaps (present in (nearly) every cell, low area CV:
      anthias fork, spotfin sail) are ANATOMY - real fish show water there
      (render_holes_probe law, kept). BIG phase-FLICKERING gaps (hole in some
      phases, gone in others) are gait-dependent culling: HARD FAIL.
  - EDGE CLIPPING: opaque pixels on the cell border = the union crop hit the
    capture frame edge. Border-graze (tall fins) is calibrated tolerance;
    hard contact counts above EDGE_CONTACT_MAX fail.

usage: python sheet_holes_probe.py [art-stem|species-id ...]  (default: catalog)
exit: 1 if any sheet violates the hard laws.
"""
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))

# V-38 promotion contract: swim cell count is the runtime law itself. A literal 24
# silently sliced a 12-cell sheet as 24 half-cells (1320 % 24 == 0) - never again.
sys.path.insert(0, HERE)                 # sibling pilot modules (frames_law)
from frames_law import runtime_frames

FISH_FRAMES = runtime_frames()
FISH = os.path.join(ROOT, 'images', 'fish')
DUST_MAX_PX = 64
EDGE_CONTACT_MAX = 40   # px of opaque art on a cell border (graze tolerance)
BODY_MIN_R = 12         # sheet px; see body-interior law in the docstring

# fish_gate.py passes fleet SPECIES ids; the sheets carry art stems.
ID2STEM = {
    'yellow': 'yellow_tang', 'convict': 'convict_tang', 'achilles': 'achilles_tang',
    'puffer': 'stripebelly_puffer', 'raccoon': 'raccoon_butterfly',
    'ornate': 'ornate_butterfly', 'saddle': 'saddle_wrasse', 'cleaner': 'cleaner_wrasse',
    'parrot': 'parrotfish', 'moorish': 'moorish_idol', 'butterfly': 'butterflyfish',
}


def art_stem(name):
    stem = ID2STEM.get(name, name)
    if os.path.exists(os.path.join(FISH, stem + '_r.png')):
        return stem
    cands = [f[:-len('_r.png')] for f in os.listdir(FISH)
             if f.endswith('_r.png') and not f.startswith(('turn_', 'turn2_', 'bank_'))
             and name in f]
    return cands[0] if len(cands) == 1 else stem


def cells_of(path):
    im = Image.open(path)
    W, H = im.size
    if im.mode != 'RGBA':
        a = np.asarray(im.convert('RGBA'))
        if 'A' not in im.getbands():
            print('  %-34s MODE %s - NO ALPHA CHANNEL (contract violation)' % (
                os.path.basename(path), im.mode))
    else:
        a = np.asarray(im)
    al = a[..., 3]
    nf = FISH_FRAMES if W % FISH_FRAMES == 0 and W // FISH_FRAMES >= 40 else (3 if W % 3 == 0 else None)
    if nf is None:
        raise SystemExit('%s: cannot divide into cells (%dx%d)' % (path, W, H))
    return al, nf


def run_sheet(path, report):
    al, nf = cells_of(path)
    cw = al.shape[1] // nf
    dust = big = body = edge_hard = 0
    bigs = []
    edge_max = [0, 0, 0, 0]
    fills = []
    for c in range(nf):
        A = al[:, c * cw:(c + 1) * cw] > 8
        if not A.any():
            continue
        edge_max = [max(a, b) for a, b in zip(edge_max, [
            int(A[0, :].sum()), int(A[-1, :].sum()), int(A[:, 0].sum()), int(A[:, -1].sum())])]
        lab, k = ndimage.label(~A)
        border = set(np.unique(np.concatenate([lab[0, :], lab[-1, :], lab[:, 0], lab[:, -1]])))
        sizes = np.bincount(lab.ravel())
        for i in range(1, k + 1):
            if i in border:
                continue
            comp = lab == i
            n = int(sizes[i])
            ys, xs = np.where(comp)
            cy, cx = round(float(ys.mean()) / al.shape[0], 3), round(float(xs.mean()) / cw, 3)
            if n <= DUST_MAX_PX:
                dust += 1
            else:
                big += 1
                bigs.append((c, n, cx, cy))
            if ndimage.distance_transform_edt(A | comp)[ys, xs].max() > BODY_MIN_R:
                body += 1
    hard_edge = [e for e in edge_max if e > EDGE_CONTACT_MAX]
    # flickering bigs: same (x,y) neighbourhood present in SOME cells only.
    # system_frac = share of cells having >=1 big hole; anatomy -> ~1.0
    cells_with_big = len({b[0] for b in bigs})
    sys_frac = cells_with_big / float(nf)
    flicker = big >= 2 and sys_frac < 0.8
    entry = dict(sheet=os.path.basename(path), cells=nf, dust=dust, big=big,
                 body=body, edge_contact=edge_max, hard_edge=bool(hard_edge),
                 sys_frac=round(sys_frac, 2),
                 bigs=sorted(bigs, key=lambda t: -t[1])[:6])
    report.append(entry)
    fails = []
    if body:
        fails.append('body-interior x%d' % body)
    if dust:
        fails.append('membrane dust x%d' % dust)
    if flicker:
        fails.append('flickering big holes (%d, on %.0f%% of cells)' % (big, 100 * sys_frac))
    if hard_edge:
        fails.append('edge clip %s' % edge_max)
    ok = not fails
    return ok, entry, fails


def main():
    stems = [a for a in sys.argv[1:] if not a.startswith('--')]
    stems = [art_stem(a) for a in stems] if stems else sorted(
        {f[:-len('_r.png')] for f in os.listdir(FISH)
         if f.endswith('_r.png') and not f.startswith(('turn_', 'turn2_', 'bank_'))})
    # turn2_* sheets are gated by turn2_check.py (5-cell contract, per-cell
    # edge/hole/mirror laws), and bank_* sheets are the 2-cell climb/dive
    # still pair loaded by bankArtFor (/2 cell law, FM02-RT2) - neither is
    # this 24-cell swim / 3-cell turn probe's contract, so both are skipped.
    fails_n, report = 0, []
    for stem in stems:
        bad = []
        for p in (os.path.join(FISH, stem + '_r.png'),
                  os.path.join(FISH, 'turn_' + stem + '_r.png')):
            if not os.path.exists(p):
                continue
            ok, entry, why = run_sheet(p, report)
            if not ok:
                bad.append('%s: %s' % (entry['sheet'], '; '.join(why)))
        print('%-20s %s' % (stem, 'OK' if not bad else 'FAIL'))
        for b in bad:
            print('   ' + b)
        fails_n += bool(bad)
    out = os.path.join(os.environ.get('TEMP', HERE), 'sheet_holes_report.json')
    with open(out, 'w') as fh:
        json.dump(report, fh, indent=1)
    clean = [e['sheet'] for e in report if not (e['dust'] or e['body'] or e['big'] or e['hard_edge'])]
    print('\nholes (sheet space): %d species checked, %d fail   [%s]' % (len(stems), fails_n, out))
    print('clean sheets (%d/%d): %s' % (len(clean), len(report), ', '.join(clean) or 'none'))
    sys.exit(1 if fails_n else 0)


if __name__ == '__main__':
    main()
