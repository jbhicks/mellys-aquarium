"""eye_readability_probe.py - FISH-ART-10 Task 1 STANDALONE PILOT PROBE.

Head-on eye-readability checker over the SHIPPED turn2 sheets (images/fish/
turn2_<species>_{r,l}.png, head-on cell). Report-only: wired into NO production
gate (not in fish_gate.py, not in tools/check_all.py), changes NO art, runtime,
or manifest.

THE LAW (reference-law finding, docs/stories/fish-anatomy-and-art.md
FISH-ART-10 "Reference-law finding", measured 2026-11-28):
  An eye must read as an OUTLINE, not by brightness. A legitimately dark eye
  passes: achilles_tang pupil L~18 = 0.43x head pigment with a periocular
  slate annulus L~73 = 1.7x the L~42 head; moorish_idol pupil core L~30-40
  (same class as its black band L~26-56) encircled by a blue-white ring
  L~145-230 = ~3-6x the band. A "eye region brighter than head" test fails
  both - that is the bug this probe must not have. So the probe asserts:
    L1 bright annular edge: the dark disc (pupil candidate) is surrounded by
       a ring/arc of >= max(RING_HEAD x local head luminance,
       RING_DISC x disc luminance) over at least ARC_MIN of the annulus
       (partial or full annulus - the moorish ring merges rearward into the
       white facial stripe, a measured ~half annulus).
    L2 two separable segments + bright gap: in the eye-row band, dark
       columns form >= 2 clusters separated by >=1 bright gap column
       (GAP_HEAD x head luminance). The queen "cyclops/goggles" defect is
       ONE continuous dark band fused across the forehead: one wide cluster,
       no bright column - measured, not tasted.
  A head with no qualifying dark disc at all (eyeless-head read, the flat
  direct-2D cards) fails L1 with reason=no-dark-disc, never a silent green.

HEAD-ON CELL = index 4 of the 5-cell turn2 sheet, cited from the shipped
contract: turn2_bake.py L2/L199 ("5 cells ... yaw 0/22.5/45/67.5/90", poses
appended per cell k) and turn2_check.py G5 (ws[4] "head-on vs broadside");
fish_face_yaw_probe.py COMBINE likewise crops cell 4 labeled "(head-on)".

SCALE: cells are 21-71 native px wide; the queen ad-hoc probe (the only
existing head-on eye probe, fish_face_yaw_probe.py) measures its eye-line at
6x - same law here: NEAREST x6 upscale before pixel stats so a 2-4 px pupil
still has a measurable core + annulus.

CALIBRATION TARGETS (report honestly; thresholds come from the reference
measurements above, NOT from tuning the fleet green):
  queen_angelfish v4 (fixed fused band) must read PASS; achilles_tang and
  moorish_idol (legitimately dark eyes) must read PASS. Everything else is
  reported as found - FAILs stay FAIL with their numbers.

Species set: the catalog (tools/fish-3d/fish_manifest.json "fish"). Species
without a turn2 sheet are reported "skip" (never PASS): milletseed_butterfly
and pink_maomao are flat-card/direct-2D species whose turn art comes from the
swim card.

Usage:
  python eye_readability_probe.py                 # whole catalog
  python eye_readability_probe.py --species queen_angelfish,achilles_tang
  python eye_readability_probe.py --json PATH
Exit 0 iff every measured species passes (skips are not passes); 1 on any FAIL.
Writes pilot/eye_readability_probe.json with the full measurement dump.
"""
import argparse
import glob
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
MANIFEST = os.path.join(ROOT, 'tools', 'fish-3d', 'fish_manifest.json')

CELLS = 5            # turn2 contract (turn2_check.py G1)
HEAD_ON_CELL = 4     # yaw-90 cell; citation in the module docstring
ALPHA = 8            # content floor (fish_face_yaw_probe.js A_TH film law)
UP = 6               # 6x eye-line scale (fish_face_yaw_probe.py header law)

# ---- thresholds, each from the measured reference law (2026-11-28) ----------
CORE_HEAD_MAX = 0.75   # disc darker than .75x head mean; achilles 0.43x,
                       # moorish pupil-band L30-40 vs idol head mean ~90
RING_HEAD_MIN = 1.35   # ring >= 1.35x head luminance; measured legit floor
                       # is the achilles slate annulus at 1.7x head
RING_DISC_MIN = 2.5    # ring >= 2.5x disc core; achilles 73/18 = 4.1x,
                       # moorish 145-230 / 30-40 = ~3.6-7.7x
ARC_MIN = 0.35         # fraction of the annulus meeting the ring law; moorish
                       # ring is a measured half-annulus (merges into stripe)
GAP_HEAD_MIN = 1.15    # bright gap column >= 1.15x head mean between eye
                       # segments (forehead/saddle brightness between pupils)
SEG_MIN_W = 0.08       # segment >= 8% of head-row width to count as an eye
                       # (noise/speck filter at the 6x scale)
FUSE_REL = 0.55        # a single dark cluster >= 55% of the head-row opaque
                       # run is reported as a fused band (cyclops signature)
EYE_BAND = (0.08, 0.62)   # search band, fraction of content height from top
                          # (eyes sit on the upper face; verified against the
                          # 22-species head-on contact montage 2026-11-28)


def lum(rgb):
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def boxsums(mask, vals, rad):
    """Un-normalized box sums over the (2*rad+1)^2 window (constant 0 border)."""
    k = 2 * rad + 1
    cnt = ndimage.uniform_filter(mask.astype(float), k, mode='constant') * k * k
    tot = ndimage.uniform_filter(vals * mask, k, mode='constant') * k * k
    return cnt, tot


def disc_score(L, M, r):
    """Core mean, annulus mean, annulus content fraction per disc candidate."""
    nc, sc = boxsums(M, L, r)
    with np.errstate(invalid='ignore', divide='ignore'):
        core = sc / nc
    core[nc < 0.5 * (2 * r + 1) ** 2] = np.nan          # disc off the silhouette
    ri = 2 * r
    n2, s2 = boxsums(M, L, ri)
    n1, s1 = boxsums(M, L, r)
    nann, sann = n2 - n1, s2 - s1
    area = (2 * ri + 1) ** 2 - (2 * r + 1) ** 2
    with np.errstate(invalid='ignore', divide='ignore'):
        ring = sann / nann
    ring[nann < 0.25 * area] = np.nan                   # <25% annulus on fish
    return core, ring, nann / area


def arc_fraction(L, M, cy, cx, r, thr):
    """Fraction of on-silhouette annulus px at/above the ring-law threshold."""
    y0, y1 = max(0, cy - 2 * r), min(L.shape[0], cy + 2 * r + 1)
    x0, x1 = max(0, cx - 2 * r), min(L.shape[1], cx + 2 * r + 1)
    yy, xx = np.mgrid[y0:y1, x0:x1]
    cheb = np.maximum(np.abs(yy - cy), np.abs(xx - cx))
    ann = (cheb > r) & (cheb <= 2 * r) & M[y0:y1, x0:x1]
    if ann.sum() == 0:
        return 0.0
    return float((L[y0:y1, x0:x1][ann] >= thr).mean())


def clusters_in_band(dark, band, run_w):
    """Column clusters of `dark` (luma law already applied) inside rows `band`."""
    cols = dark[band[0]:band[1] + 1].any(axis=0)
    out, start = [], -1
    for x in range(len(cols) + 1):
        if x < len(cols) and cols[x]:
            if start < 0:
                start = x
        elif start >= 0:
            out.append((start, x - 1, x - start))
            start = -1
    return out


def measure_cell(arr):
    """One head-on cell (RGBA uint8, native scale). Returns measures + verdict."""
    h, w = arr.shape[:2]
    big = np.asarray(Image.fromarray(arr).resize((w * UP, h * UP), Image.NEAREST))
    M = big[..., 3] > ALPHA
    L = lum(big)
    ys, xs = np.where(M)
    if len(xs) == 0:
        return {'empty': True, 'verdict': 'FAIL', 'reason': 'empty cell'}
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    Hm = float(L[M].mean())
    content_w, content_h = x1 - x0 + 1, y1 - y0 + 1
    out = {'head_mean_luma': round(Hm, 1), 'content_wh': [int(content_w), int(content_h)]}

    # ---- L1: best bright-ringed dark disc in the head band ---------------------
    best = None
    for rf in (0.05, 0.07, 0.10, 0.14):
        r = max(3, int(round(rf * content_w)))
        core, ring, _ = disc_score(L, M, r)
        score = ring - core
        band = np.zeros(L.shape, bool)
        band[int(y0 + EYE_BAND[0] * content_h):int(y0 + EYE_BAND[1] * content_h), :] = True
        cand = band & np.isfinite(score) & (core <= CORE_HEAD_MAX * Hm)
        if not cand.any():
            continue
        cy, cx = np.unravel_index(np.nanargmax(np.where(cand, score, -np.inf)), L.shape)
        c, rg = float(core[cy, cx]), float(ring[cy, cx])
        thr = max(RING_HEAD_MIN * Hm, RING_DISC_MIN * c)
        rec = {'r': int(r), 'disc_luma': round(c, 1), 'disc_over_head': round(c / Hm, 3),
               'ring_luma': round(rg, 1), 'ring_over_head': round(rg / Hm, 3),
               'ring_over_disc': round(rg / max(1e-6, c), 3),
               'pos': [int(cx), int(cy)], 'pos_y_over_content': round((cy - y0) / content_h, 3)}
        rec['arc'] = round(arc_fraction(L, M, cy, cx, r, thr), 3)
        rec['ring_thr'] = round(thr, 1)
        rec['l1'] = bool(rec['arc'] >= ARC_MIN)
        if best is None or (rec['l1'], score[cy, cx]) > (best['l1'], score[best['cy'], best['cx']]):
            rec['cy'], rec['cx'] = cy, cx
            best = rec
    if best is None:
        out.update(disc=None, l1=False, l2=None, verdict='FAIL',
                   reason='no-dark-disc: no dark compact disc found in the eye band')
        return out
    disc = {k: v for k, v in best.items() if k not in ('cy', 'cx')}
    out['disc'] = disc
    cy, cx, r = best['cy'], best['cx'], best['r']

    # ---- L2: two separable dark segments with a bright gap in the eye row -----
    dark = M & (L <= CORE_HEAD_MAX * Hm)
    b0, b1 = max(0, cy - r), min(L.shape[0] - 1, cy + r)
    row_opaque = int(M[b0:b1 + 1].any(axis=0).sum())     # head-row opaque width
    # bright-gap columns: any px in the band brighter than the gap law
    bright = np.zeros(L.shape[1], bool)
    for x in range(L.shape[1]):
        sel = M[b0:b1 + 1, x] & ~dark[b0:b1 + 1, x]     # bright-on-silhouette px
        if sel.any():
            bright[x] = float(L[b0:b1 + 1, x][sel].max()) >= GAP_HEAD_MIN * Hm
    cl = clusters_in_band(dark, (b0, b1), row_opaque)
    segs, gap_cols = [], 0
    merged = []                                          # clusters split by bright cols
    for (a, b, n) in cl:
        cur = None
        for x in range(a, b + 1):
            if bright[x]:
                if cur:
                    merged.append(cur)
                cur = None
                gap_cols += 1
            else:
                if cur is None:
                    cur = [x, x]
                else:
                    cur[1] = x
        if cur:
            merged.append(cur)
    for (a, b) in merged:
        n = b - a + 1
        if n >= max(2, int(round(SEG_MIN_W * row_opaque))):
            segs.append({'x0': int(a), 'x1': int(b), 'w': int(n),
                         'w_over_head': round(n / max(1, row_opaque), 3)})
    widest = max((s['w'] for s in segs), default=0)
    out['eye_row'] = {'band_rows': [int(b0), int(b1)], 'head_row_w': row_opaque,
                      'n_segments': len(segs), 'segments': segs,
                      'gap_columns': gap_cols,
                      'fused_band_w_over_head': round(widest / max(1, row_opaque), 3)}
    l2 = len(segs) >= 2
    out['l1'], out['l2'] = bool(disc['l1']), bool(l2)
    if out['l1'] and l2:
        out['verdict'] = 'PASS'
    elif not out['l1']:
        out['verdict'] = 'FAIL'
        out['reason'] = ('ring edge: arc %.2f < %.2f (ring %.1f vs head %.1f = %.2fx, '
                          'vs disc %.2fx)' % (disc['arc'], ARC_MIN, disc['ring_luma'],
                          Hm, disc['ring_over_head'], disc['ring_over_disc']))
    else:
        out['verdict'] = 'FAIL'
        fused = out['eye_row']['fused_band_w_over_head'] >= FUSE_REL
        out['reason'] = ('%s: %d segment(s) in the eye row, widest %.2f of head run, '
                          'bright gap columns %d' % ('fused band' if fused else 'single eye read',
                          len(segs), out['eye_row']['fused_band_w_over_head'], gap_cols))
    return out


def load_cell(path):
    im = Image.open(path).convert('RGBA')
    cw = im.width // CELLS
    a = np.asarray(im)[:, HEAD_ON_CELL * cw:(HEAD_ON_CELL + 1) * cw]
    return a


def run_species(stem):
    entry = {}
    for side in ('r', 'l'):
        p = os.path.join(FISH, 'turn2_%s_%s.png' % (stem, side))
        if not os.path.exists(p):
            entry[side] = {'verdict': 'skip', 'reason': 'no turn2 sheet'}
            continue
        m = measure_cell(load_cell(p))
        m['sheet'] = os.path.basename(p)
        entry[side] = m
    verdicts = [entry[s]['verdict'] for s in 'rl']
    if 'skip' in verdicts and all(v == 'skip' for v in verdicts):
        entry['verdict'] = 'skip'
    elif 'FAIL' in verdicts:
        entry['verdict'] = 'FAIL'
    elif 'skip' in verdicts:                       # one side only: still a defect
        entry['verdict'] = 'FAIL'
    else:
        entry['verdict'] = 'PASS'
    return entry


def evidence_png(stem, side, m, outdir):
    """Crosshair overlay of the chosen disc + eye band on the head-on cell."""
    if m.get('verdict') == 'skip' or 'disc' not in m:
        return None
    cell = load_cell(os.path.join(FISH, 'turn2_%s_%s.png' % (stem, side)))
    big = np.asarray(Image.fromarray(cell).resize(
        (cell.shape[1] * UP, cell.shape[0] * UP), Image.NEAREST))
    im = Image.fromarray(big).convert('RGB')
    d = ImageDraw.Draw(im)
    cx, cy = m['disc']['pos']
    r = m['disc']['r']
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=(255, 40, 40))
    d.ellipse((cx - 2 * r, cy - 2 * r, cx + 2 * r, cy + 2 * r), outline=(255, 200, 0))
    b0, b1 = m['eye_row']['band_rows']
    d.line((0, b0, im.width, b0), fill=(40, 255, 40))
    d.line((0, b1, im.width, b1), fill=(40, 255, 40))
    p = os.path.join(outdir, 'eye_evidence_%s_%s.png' % (stem, side))
    im.save(p)
    return p


def main():
    ap = argparse.ArgumentParser(
        description='FISH-ART-10 head-on eye-readability pilot probe (report-only).')
    ap.add_argument('--species', default=None,
                    help='comma-separated subset (default: whole fish_manifest catalog)')
    ap.add_argument('--json', default=os.path.join(HERE, 'eye_readability_probe.json'),
                    help='output JSON path')
    A = ap.parse_args()
    catalog = sorted(json.load(open(MANIFEST))['fish'])
    if A.species:
        want = [s for s in A.species.split(',') if s]
        unknown = [s for s in want if s not in catalog]
        catalog = [s for s in want if s in catalog]
        for s in unknown:
            print('WARN not in manifest catalog: %s (measured anyway)' % s)
            catalog.append(s)
    results = {}
    for stem in catalog:
        results[stem] = run_species(stem)
    # orphan sheets: turn2 art outside the catalog (info only)
    stems_on_disk = sorted(os.path.basename(p)[6:-6] for p in
                           glob.glob(os.path.join(FISH, 'turn2_*_r.png')))
    orphans = [s for s in stems_on_disk if s not in catalog]
    counts = {v: 0 for v in ('PASS', 'FAIL', 'skip')}
    for stem, e in results.items():
        counts[e['verdict']] += 1
        e_line = ''
        if e['verdict'] == 'FAIL':
            reasons = [e[s].get('reason', 'cell FAIL') for s in 'rl'
                       if e[s]['verdict'] == 'FAIL']
            e_line = '  <- ' + ' | '.join(dict.fromkeys(reasons))
        print('%-20s %s%s' % (stem, e['verdict'], e_line))
    print('SUMMARY eye_readability: %d PASS, %d FAIL, %d skip of %d catalog species'
          ' (turn2 sheets on disk for %d%s)'
          % (counts['PASS'], counts['FAIL'], counts['skip'], len(results),
             len(stems_on_disk), ('; orphans: %s' % orphans) if orphans else ''))
    out = {'law': {'head_on_cell': HEAD_ON_CELL, 'upscale': UP, 'alpha_floor': ALPHA,
                   'core_head_max': CORE_HEAD_MAX, 'ring_head_min': RING_HEAD_MIN,
                   'ring_disc_min': RING_DISC_MIN, 'arc_min': ARC_MIN,
                   'gap_head_min': GAP_HEAD_MIN, 'seg_min_w': SEG_MIN_W,
                   'fuse_rel': FUSE_REL, 'eye_band': EYE_BAND},
           'counts': counts, 'orphans': orphans, 'species': results}
    with open(A.json, 'w') as fh:
        json.dump(out, fh, indent=1)
    print('->', A.json)
    sys.exit(1 if counts['FAIL'] else 0)


if __name__ == '__main__':
    main()
