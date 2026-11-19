"""turn2_check.py - FULL-TURN V2 on-disk art gate (generalized contract).

Checks the SHIPPED bytes in images/fish/, not the bake's in-memory state:

  G1 5-cell contract: sheet exists (RGBA PNG) at exactly 5 x the production
     swim cell, cell re-derived from the shipped swim sheet bytes (the near
     bucket draws swim art at native width//24 x height, so the turn cell
     MUST equal it or the region swap makes the fish jump).
  G2 Edge law: zero opaque pixels in the outermost row/col of the sheet, and
     every cell's content keeps >= 1 px margin inside its cell.
  G3 Holes: flood-fill of the transparent area from each cell border must
     reach every low-alpha pixel (no enclosed holes - the pancake lesson).
  G4 L/R law: cell k of _l is the BYTE-EXACT horizontal mirror of cell k of
     _r (this is what licenses the runtime's unmirrored second half).
  G5 Pivot/scale continuity: per-cell content bboxes match the bake report,
     content widths shrink monotonically 0->90 deg (foreshortening), heights
     stay in fish range, head-on much narrower than broadside.
  G6 Tone: sheet content mean-luma vs swim cell0 within [0.85, 1.07]; below
     0.93 is a review flag (puffer's 0.889 yaw-0 is content, not a seam).
  G7 Negative control: turn2 art exists ONLY for the v2 species.
  G8 v1 regression: swim sheets and v1 turn sheets untouched in git.

Usage: python turn2_check.py            (repo-root relative, no args)
Writes pilot/turn2_art_gate.json, prints PASS/FAIL lines, exit code 0/1.
"""
import collections
import glob
import json
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
# 2026-11-19 turn2 fleet arc (DECISION-LOG): every shipped species is reviewed
# for graded turn art; G7 now guards against art OUTSIDE this set (the leak law).
V2 = ('yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish',
      'spotfin', 'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly',
      'saddle_wrasse', 'anthias', 'stripebelly_puffer', 'cleaner_wrasse',
      'garibaldi_damselfish', 'green_chromis', 'hawaiian_sergeant', 'mandarin_fish',
      'pacific_blue_tang', 'queen_angelfish')
# Species whose swim/v1 art this round re-films under reviewed gates (v0.25.23
# per-species tang morph round). Their v1 bytes may be dirty during the round;
# a turn2_ sheet for them would still be a leak (only '', 'turn_' allowed).
ROUND_REVIEWED = ('spotfin', 'hawaiian_sergeant', 'green_chromis', 'garibaldi_damselfish',
                  'mandarin_fish', 'pacific_blue_tang', 'queen_angelfish',
                  'yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish',
                  'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
                  'anthias', 'stripebelly_puffer', 'cleaner_wrasse',
                  'milletseed_butterfly', 'pyramid_butterfly')  # v0.25.24 re-cut + 2026-11-16 new species + v0.25.28 luminance-preserving color-grade round
CELLS = 5
OPAQUE = 64          # alpha above this is content
LOW = 64             # alpha at/below this is transparent for flood/hole laws

fails = []
notes = {}


def fail(msg):
    fails.append(msg)
    print('FAIL', msg)


def ok(msg):
    print('PASS', msg)


def bbox(cell):
    ys, xs = np.where(cell[..., 3] > OPAQUE)
    if len(xs) == 0:
        return None
    return (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max()))


def hole_count(cell):
    """transparent pixels unreachable from the cell border by 4-flood."""
    mask = cell[..., 3] > LOW
    h, w = mask.shape
    seen = np.zeros_like(mask)
    q = collections.deque()
    for x in range(w):
        for y in (0, h - 1):
            if not mask[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if not mask[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and not mask[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    trapped = int(np.count_nonzero(~mask & ~seen))
    return trapped


def check_species(stem, rep):
    r_path = os.path.join(FISH, 'turn2_%s_r.png' % stem)
    l_path = os.path.join(FISH, 'turn2_%s_l.png' % stem)
    swim_path = os.path.join(FISH, '%s_r.png' % stem)
    for p in (r_path, l_path, swim_path):
        if not os.path.exists(p):
            fail('%s missing: %s' % (stem, os.path.basename(p)))
            return
    swim = Image.open(swim_path).convert('RGBA')
    cell_w, cell_h = swim.width // 24, swim.height      # near-bucket native law
    info = {'cell': [cell_w, cell_h]}

    # G1 contract vs report AND vs shipped swim bytes
    if [cell_w, cell_h] != rep['cell']:
        fail('%s cell from shipped bytes %dx%d != report %dx%d'
             % (stem, cell_w, cell_h, rep['cell'][0], rep['cell'][1]))
    sheets = {}
    for side, p in (('r', r_path), ('l', l_path)):
        im = Image.open(p)
        if im.mode != 'RGBA':
            fail('%s_%s mode %s != RGBA' % (stem, side, im.mode))
            return
        if im.size != (cell_w * CELLS, cell_h):
            fail('%s_%s size %s != %s' % (stem, side, im.size, (cell_w * CELLS, cell_h)))
            return
        sheets[side] = np.asarray(im)
    ok('%s 5-cell contract: %d x %dx%d == %s, cell == swim cell'
       % (stem, CELLS, cell_w, cell_h, sheets['r'].shape[1::-1]))

    a = sheets['r']
    # G2 edge law on the whole sheet + per-cell margin
    ring = np.concatenate([a[0, :, 3], a[-1, :, 3], a[:, 0, 3], a[:, -1, 3]])
    if (ring > OPAQUE).any():
        fail('%s opaque pixels on sheet edge ring' % stem)
    else:
        ok('%s edge ring clean (0 px alpha>%d)' % (stem, OPAQUE))
    boxes = []
    for k in range(CELLS):
        cell = a[:, k * cell_w:(k + 1) * cell_w]
        bb = bbox(cell)
        if bb is None:
            fail('%s cell %d empty' % (stem, k))
            return
        boxes.append(bb)
        rb = rep['poses'][k]['content_bbox_in_cell']
        if any(abs(p - q) > 1 for p, q in zip(bb, rb)):
            fail('%s cell %d bbox %s != report %s (stale art vs report?)' % (stem, k, bb, rb))
        if bb[0] < 1 or bb[1] < 1 or bb[2] > cell_w - 2 or bb[3] > cell_h - 2:
            fail('%s cell %d content touches cell border %s' % (stem, k, bb))
    if not any('bbox' in f and stem in f for f in fails):
        ok('%s content bboxes match report (+-1px), all cells margined' % stem)

    # G3 holes per cell (both sides)
    for side in ('r', 'l'):
        for k in range(CELLS):
            hc = hole_count(sheets[side][:, k * cell_w:(k + 1) * cell_w])
            if hc:
                fail('%s_%s cell %d has %d enclosed low-alpha px' % (stem, side, k, hc))
    if not any('enclosed' in f and stem in f for f in fails):
        ok('%s no alpha holes (flood from borders, both sides)' % stem)

    # G4 byte-exact per-cell mirror from disk
    exact = all(np.array_equal(sheets['l'][:, k * cell_w:(k + 1) * cell_w],
                               np.fliplr(sheets['r'][:, k * cell_w:(k + 1) * cell_w]))
                for k in range(CELLS))
    if not exact:
        fail('%s L is NOT the byte-exact per-cell mirror of R on disk' % stem)
    else:
        ok('%s L/R byte-exact per-cell mirror (second half legal)' % stem)

    # G5 foreshortening monotone + head-on anatomy
    ws = [bb[2] - bb[0] + 1 for bb in boxes]
    hs = [bb[3] - bb[1] + 1 for bb in boxes]
    if any(w2 > w1 for w1, w2 in zip(ws, ws[1:])):
        fail('%s content widths not monotone shrinking: %s' % (stem, ws))
    elif ws[4] * 2 > ws[0]:
        fail('%s head-on not narrow vs broadside: %s' % (stem, ws))
    else:
        ok('%s foreshortening widths %s (head-on %.2fx broadside)' % (stem, ws, ws[4] / ws[0]))
    if any(h < 0.8 * hs[0] or h > 1.05 * hs[0] for h in hs):
        fail('%s content heights out of range: %s' % (stem, hs))

    # G6 tone vs swim cell0 (same law as the bake: content mean luma)
    tone = float(a[..., :3].mean(2)[a[..., 3] > 8].mean())
    sc = np.asarray(swim)
    sm = sc[:, 0:cell_w]
    tone_s = float(sm[..., :3].mean(2)[sm[..., 3] > 8].mean())
    ratio = tone / tone_s
    info['tone_ratio'] = round(ratio, 3)
    sb = bbox(sm)
    s_area = int((sm[..., 3] > OPAQUE).sum())
    t_area = int((a[:, 0:cell_w, 3] > OPAQUE).sum())
    info['pose0_vs_swim0'] = {'wh': [ws[0], hs[0]], 'area': t_area,
                              'swim_wh': [sb[2] - sb[0] + 1, sb[3] - sb[1] + 1],
                              'swim_area': s_area}
    # gait-invariant identity checks: pose0 and swim cell0 are the same fish at
    # possibly different tail-beat phases (v1's turn cells behaved the same), so
    # HEIGHT and content AREA carry the law, not the stroke-swinging width.
    sw_h = sb[3] - sb[1] + 1
    h_ratio = hs[0] / sw_h
    info['pose0_swim0_height_ratio'] = round(h_ratio, 3)
    info['pose0_swim0_height_px'] = [hs[0], sw_h]
    if not 0.90 <= h_ratio <= 1.01:
        fail('%s pose0/swim0 content-height ratio %.3f (%d vs %d px) outside [0.90,1.01]'
             % (stem, h_ratio, hs[0], sw_h))
    # G5 negative control: an artificially vertically re-scaled pose0 (the
    # "wrong fish/scale" signature the old absolute rule was the only defence
    # against) must land out of band, or the relative law is blind.
    def _scaled_h(f):
        im = Image.fromarray(a[:, 0:cell_w])
        im = im.resize((cell_w, max(4, round(cell_h * f))), Image.LANCZOS)
        ys = np.where(np.asarray(im)[..., 3] > OPAQUE)[0]
        return int(ys.max() - ys.min() + 1)
    ctrl = {f: _scaled_h(f) / sw_h for f in (0.88, 1.10)}
    if any(0.90 <= r <= 1.01 for r in ctrl.values()):
        fail('%s G5 CONTROL FAILED: scaled pose0 %s still inside band' % (stem, ctrl))
    elif not 0.85 <= t_area / s_area <= 1.20:
        fail('%s pose0 content area ratio %.2f vs swim cell0 (gait-independent size drift)'
             % (stem, t_area / s_area))
    elif abs(sb[2] - sb[0] + 1 - ws[0]) > 0.10 * ws[0]:
        print('NOTE %s pose0 width %d vs swim cell0 %d - tail-beat phase difference'
              ' (same 1-frame gait snap as v1 at swap)' % (stem, ws[0], sb[2] - sb[0] + 1))
    else:
        ok('%s pose0 == swim fish (height ratio %.3f in band, area ok, scaled controls'
           ' %.3f/%.3f rejected)' % (stem, h_ratio, ctrl[0.88], ctrl[1.10]))
    if not 0.85 <= ratio <= 1.07:
        fail('%s tone ratio %.3f outside [0.85,1.07]' % (stem, ratio))
    elif ratio < 0.93:
        print('NOTE %s tone ratio %.3f below 0.93 - review flag (content, not seam)'
              % (stem, ratio))
    else:
        ok('%s tone ratio %.3f' % (stem, ratio))

    # report cross-checks (pivot recorded, mirror flag honest)
    if not rep.get('mirror_exact'):
        fail('%s report says mirror_exact false' % stem)
    info['pivot_in_cell'] = rep['pivot_in_cell']
    info['scale'] = rep['scale']
    info['fit_cap'] = rep['fit_cap']
    if not (1 <= rep['pivot_in_cell'][0] <= cell_w - 1 and 1 <= rep['pivot_in_cell'][1] <= cell_h - 1):
        fail('%s pivot %s outside cell' % (stem, rep['pivot_in_cell']))
    return info


def main():
    rep = json.load(open(os.path.join(HERE, 'turn2_report.json')))
    if rep.get('cells') != CELLS:
        fail('report cells=%r != %d' % (rep.get('cells'), CELLS))
    for stem in V2:
        if stem not in rep['species']:
            fail('report missing species %s' % stem)
            continue
        notes[stem] = check_species(stem, rep['species'][stem]) or {}

    # G7 negative control: ONLY v2 species have turn2 art
    found = sorted(os.path.basename(p) for p in glob.glob(os.path.join(FISH, 'turn2_*.png')))
    want = sorted('turn2_%s_%s.png' % (s, sd) for s in V2 for sd in 'rl')
    if found != want:
        fail('turn2 file set %r != %r (v1 species leak or missing)' % (found, want))
    else:
        ok('negative control: turn2 art exists only for %s' % (V2,))

    # G8 v1 regression: nothing else in images/fish modified/deleted.
    # ROUND_REVIEWED lists species whose swim/v1 art was re-filmed this round
    # (each with its own gates + legend review); their v2 names are NOT allowed
    # - a v2 sheet appearing for them is still a leak.
    st = subprocess.run(['git', 'status', '--porcelain', '--', 'images/fish'],
                        cwd=ROOT, capture_output=True, text=True).stdout.splitlines()
    allowed = set()
    for s in V2:
        for pre in ('', 'turn_', 'turn2_'):
            allowed |= {'%s%s_%s.png' % (pre, s, sd) for sd in 'rl'}
    for s in ROUND_REVIEWED:
        for pre in ('', 'turn_'):
            allowed |= {'%s%s_%s.png' % (pre, s, sd) for sd in 'rl'}
    dirty = []
    for ln in st:
        name = os.path.basename(ln.strip().split(' ', 1)[-1])
        if name not in allowed:
            dirty.append(ln)
    if dirty:
        fail('changes in images/fish outside the reviewed v2 species art: %r' % dirty)
    else:
        ok('species-leak control: only reviewed v2 species art modified (git)')

    out = {'fails': fails, 'species': notes}
    with open(os.path.join(HERE, 'turn2_art_gate.json'), 'w') as fh:
        json.dump(out, fh, indent=1)
    print('->', os.path.join(HERE, 'turn2_art_gate.json'))
    print('GATE:', 'FAIL (%d)' % len(fails) if fails else 'PASS')
    sys.exit(1 if fails else 0)


if __name__ == '__main__':
    main()
