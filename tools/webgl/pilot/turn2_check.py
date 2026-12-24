"""turn2_check.py - FULL-TURN V2 on-disk art gate (generalized contract).

Checks the SHIPPED bytes in images/fish/, not the bake's in-memory state:

  G1 5-cell contract: sheet exists (RGBA PNG) at exactly 5 x the production
     swim cell, cell re-derived from the shipped swim sheet bytes (the near
     bucket draws swim art at native width//fishFrames() x height, so the turn cell
     MUST equal it or the region swap makes the fish jump).
  G2 Edge law: zero opaque pixels in the outermost row/col of the sheet, and
     every cell's content keeps >= 1 px margin inside its cell.
  G3 Holes: flood-fill of the transparent area from each cell border must
     reach every low-alpha pixel (no enclosed holes - the pancake lesson).
  G4 L/R law: cell k of _l is the BYTE-EXACT horizontal mirror of cell k of
     _r (this is what licenses the runtime's unmirrored second half).
  G5 Pivot/scale continuity: per-cell content bboxes match the bake report,
     widths shrink 0->67 deg (foreshortening) with the yaw-90 fin fan bounded,
     head-on much narrower than broadside, heights inside the species' own
     gait-cycle band; scale errors rejected by the f^2 area law (controls).
  G6 Tone: sheet content mean-luma vs swim cell0 within [0.85, 1.07]; below
     0.93 is a review flag (puffer's 0.889 yaw-0 is content, not a seam).
  G7 Negative control: turn2 art exists ONLY for the v2 species.
  G8 v1 regression: swim sheets and v1 turn sheets untouched in git.

Usage: python turn2_check.py            (repo-root relative, no args)
       python turn2_check.py --selftest (offline G7 leak / set-equality controls)
Writes pilot/turn2_art_gate.json, prints PASS/FAIL lines, exit code 0/1.
"""
import collections
import glob
import json
import os
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)                 # sibling pilot modules (frames_law)
# V-38 promotion contract: the swim cell count IS the runtime law (fishFrames()).
# A literal 24 here half-sliced the 12-cell sheets: 44 size FAILs on untouched art.
from frames_law import runtime_frames

SWIM_FRAMES = runtime_frames()
FISH = os.path.join(ROOT, 'images', 'fish')
# 2026-11-19 turn2 fleet arc (DECISION-LOG): every shipped species is reviewed
# for graded turn art; G7 now guards against art OUTSIDE this set (the leak law).
V2 = ('yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish',
      'spotfin', 'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly',
      'saddle_wrasse', 'anthias', 'stripebelly_puffer', 'cleaner_wrasse',
      'garibaldi_damselfish', 'green_chromis', 'hawaiian_sergeant', 'mandarin_fish',
      'pacific_blue_tang', 'queen_angelfish', 'pyramid_butterfly', 'flame_angel',
      'clown_wrasse', 'milletseed_butterfly', 'pink_maomao')
# Species whose swim/v1 art this round re-films under reviewed gates (v0.25.23
# per-species tang morph round). Their v1 bytes may be dirty during the round;
# a turn2_ sheet for them would still be a leak (only '', 'turn_' allowed).
ROUND_REVIEWED = ('spotfin', 'hawaiian_sergeant', 'green_chromis', 'garibaldi_damselfish',
                  'mandarin_fish', 'pacific_blue_tang', 'queen_angelfish',
                  'yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish',
                  'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
                  'anthias', 'stripebelly_puffer', 'cleaner_wrasse',
                  'milletseed_butterfly', 'pyramid_butterfly',
                  'pink_maomao')  # v0.25.24 re-cut + 2026-11-16 new species + v0.25.28 luminance-preserving color-grade round; pink_maomao promoted 2026-11-22 (direct-2D, v1-fallback art: no turn2 sheet - one appearing for it is a leak)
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


def check_species(stem, rep, fish_dir=FISH, swim_dir=FISH):
    r_path = os.path.join(fish_dir, 'turn2_%s_r.png' % stem)
    l_path = os.path.join(fish_dir, 'turn2_%s_l.png' % stem)
    swim_path = os.path.join(swim_dir, '%s_r.png' % stem)
    for p in (r_path, l_path, swim_path):
        if not os.path.exists(p):
            fail('%s missing: %s' % (stem, os.path.basename(p)))
            return
    swim = Image.open(swim_path).convert('RGBA')
    cell_w, cell_h = swim.width // SWIM_FRAMES, swim.height   # near-bucket native law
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
    # 2026-11-19 fleet G5 rework (DECISION-LOG [A]): the pilot-pair absolute
    # bands broke honestly on fleet fin anatomy (measured across all 19 swim
    # cycles): yaw-90 pectoral/anal fan adds up to 6% of body length, heights
    # swing with the dorsal beat. Laws keep the physics: foreshortening
    # dominates 0->3 (hard monotone), pose4 may fan past pose3 by fin spread
    # only, head-on stays much narrower than broadside, heights may FLATTEN
    # freely (body rolls out of the frame plane) and rise only by fin flare.
    if any(w2 > w1 for w1, w2 in zip(ws[:3], ws[1:4])):
        fail('%s content widths not shrinking 0->3: %s' % (stem, ws))
    elif ws[4] > ws[3] + 0.15 * ws[0]:
        fail('%s yaw-90 fin fan too wide: %s' % (stem, ws))
    elif ws[4] > 0.75 * ws[0]:
        fail('%s head-on not narrow vs broadside: %s' % (stem, ws))
    else:
        ok('%s foreshortening widths %s (head-on %.2fx broadside)' % (stem, ws, ws[4] / ws[0]))
    if any(h < 0.85 * hs[0] or h > hs[0] + 3 for h in hs):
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
    # Identity law vs the species' OWN full gait cycle (fishFrames() cells, same alpha>64 law),
    # not cell0 alone: height swings with the dorsal beat, and the turn rig
    # films at 25% amplitude (flatter body - fleet max 3px below cycle floor).
    cyc = [bbox(sc[:, i * cell_w:(i + 1) * cell_w])
           for i in range(swim.width // cell_w)]
    cyc_h = [b[3] - b[1] + 1 for b in cyc if b is not None]
    c_lo, c_hi = min(cyc_h), max(cyc_h)
    info['swim_cycle_height_px'] = [c_lo, c_hi]
    if not c_lo - 3 <= hs[0] <= c_hi + 2:
        fail('%s pose0 height %d outside swim cycle %d-%d (-3/+2 amp+gait band)'
             % (stem, hs[0], c_lo, c_hi))
    # G5 negative control (DECISION-LOG [A]): an artificially re-scaled pose0
    # (the "wrong fish/scale" signature) must land out of the area band at
    # EVERY size. NOTE the ratio is f^2 x (t_area/s_area) - the live ratio, so
    # thin-pose0 species are not propped up by f^2 alone. Height bands are
    # gait-relative and a few px wide on 40px fish; area is the scale law.
    def _scaled_area(f):
        im = Image.fromarray(a[:, 0:cell_w])
        im = im.resize((max(4, round(cell_w * f)), max(4, round(cell_h * f))),
                       Image.LANCZOS)
        return int((np.asarray(im)[..., 3] > OPAQUE).sum())
    ctrl = {f: _scaled_area(f) / s_area for f in (0.88, 1.12)}
    if any(0.85 <= (r / (t_area / s_area)) <= 1.20 for r in ctrl.values()):
        fail('%s G5 CONTROL FAILED: scaled pose0 areas %s still inside band'
             % (stem, ctrl))
    elif not 0.85 <= t_area / s_area <= 1.20:
        fail('%s pose0 content area ratio %.2f vs swim cell0 (gait-independent size drift)'
             % (stem, t_area / s_area))
    elif abs(sb[2] - sb[0] + 1 - ws[0]) > 0.10 * ws[0]:
        print('NOTE %s pose0 width %d vs swim cell0 %d - tail-beat phase difference'
              ' (same 1-frame gait snap as v1 at swap)' % (stem, ws[0], sb[2] - sb[0] + 1))
    else:
        ok('%s pose0 == swim fish (height in gait-cycle band, area ok, scaled'
           ' controls %.3f/%.3f rejected)'
           % (stem, ctrl[0.88], ctrl[1.12]))
    if not 0.85 <= ratio <= 1.07:
        fail('%s tone ratio %.3f outside [0.85,1.07]' % (stem, ratio))
    elif ratio < 0.93:
        print('NOTE %s tone ratio %.3f below 0.93 - review flag (content, not seam)'
              % (stem, ratio))
    else:
        ok('%s tone ratio %.3f' % (stem, ratio))

    # G9: midpoint mirror-swap symmetry (2026-12-24 queen_angelfish C-bend tail-teleport law).
    # Uncapped 3D species cross r[4] -> l[4] = fliplr(r[4]) at yaw=90 deg; cell 4 must stay
    # horizontally centred (|cx(l4)-cx(r4)| <= 2.5 px) and silhouette-symmetric (IoU >= 0.65)
    # so the tail never teleports across the face mid-turn.
    if rep.get('source') != 'direct-2D flat card (photo route)':
        r4 = a[:, 4 * cell_w:5 * cell_w]
        l4 = np.fliplr(r4)
        m_r4 = r4[..., 3] > OPAQUE
        m_l4 = l4[..., 3] > OPAQUE
        iou_mid = float((m_r4 & m_l4).sum()) / max(1, int((m_r4 | m_l4).sum()))
        dx_mid = abs(float(np.where(m_l4)[1].mean()) - float(np.where(m_r4)[1].mean()))
        info['midpoint_sym_iou'] = round(iou_mid, 4)
        info['midpoint_sym_dx_px'] = round(dx_mid, 2)
        if dx_mid > 2.5 or iou_mid < 0.65:
            fail('%s G9 midpoint r4->l4 mirror jump: dx=%.2fpx (>2.5) or IoU=%.3f (<0.65)'
                 % (stem, dx_mid, iou_mid))
        else:
            ok('%s midpoint r4->l4 symmetry: IoU=%.3f dx=%.2fpx' % (stem, iou_mid, dx_mid))

    # report cross-checks (pivot recorded, mirror flag honest)
    if not rep.get('mirror_exact'):
        fail('%s report says mirror_exact false' % stem)
    info['pivot_in_cell'] = rep['pivot_in_cell']
    info['scale'] = rep['scale']
    info['fit_cap'] = rep['fit_cap']
    if not (1 <= rep['pivot_in_cell'][0] <= cell_w - 1 and 1 <= rep['pivot_in_cell'][1] <= cell_h - 1):
        fail('%s pivot %s outside cell' % (stem, rep['pivot_in_cell']))
    return info


def g7_file_set_errors(fish_dir):
    """G7: turn2_*.png under fish_dir must equal exactly the V2 r/l set."""
    found = sorted(os.path.basename(p) for p in glob.glob(os.path.join(fish_dir, 'turn2_*.png')))
    want = sorted('turn2_%s_%s.png' % (s, sd) for s in V2 for sd in 'rl')
    if found != want:
        return ['turn2 file set %r != %r (v1 species leak or missing)' % (found, want)]
    return []


def selftest() -> int:
    """Offline G7: exact V2 set PASSes; planted leak / missing file refuse."""
    print('turn2_check --selftest')
    with tempfile.TemporaryDirectory() as td:
        want = ['turn2_%s_%s.png' % (s, sd) for s in V2 for sd in 'rl']
        for name in want:
            open(os.path.join(td, name), 'wb').close()
        errs = g7_file_set_errors(td)
        if errs:
            print('SELFTEST FAIL: exact V2 set refused')
            for e in errs:
                print(' -', e)
            return 1
        print('ok     exact V2 turn2 set accepted')

        open(os.path.join(td, 'turn2___leak_species_r.png'), 'wb').close()
        errs = g7_file_set_errors(td)
        if not errs:
            print('SELFTEST FAIL: planted leak species accepted')
            return 1
        print('ok     planted leak species refused')

        os.unlink(os.path.join(td, 'turn2___leak_species_r.png'))
        os.unlink(os.path.join(td, want[0]))
        errs = g7_file_set_errors(td)
        if not errs:
            print('SELFTEST FAIL: missing V2 sheet accepted')
            return 1
        print('ok     missing V2 sheet refused')

    print('turn2_check --selftest PASS')
    return 0


def main():
    import argparse
    parser = argparse.ArgumentParser(description="turn2 art gate")
    parser.add_argument('--species', default=None, help='Check single species candidate')
    parser.add_argument('--fish-dir', default=FISH, help='Fish directory (default: images/fish)')
    parser.add_argument('--report', default=os.path.join(HERE, 'turn2_report.json'), help='Report path')
    parser.add_argument('--selftest', action='store_true',
                        help='offline G7 leak / set-equality controls only')
    args = parser.parse_args()
    if args.selftest:
        sys.exit(selftest())

    rep = json.load(open(os.path.abspath(args.report)))
    if rep.get('cells') != CELLS:
        fail('report cells=%r != %d' % (rep.get('cells'), CELLS))

    if args.species:
        stem = args.species
        if stem not in rep.get('species', {}):
            fail('report missing species %s' % stem)
        else:
            notes[stem] = check_species(stem, rep['species'][stem], fish_dir=os.path.abspath(args.fish_dir)) or {}
        print('GATE:', 'FAIL (%d)' % len(fails) if fails else 'PASS')
        sys.exit(1 if fails else 0)

    for stem in V2:
        if stem not in rep['species']:
            fail('report missing species %s' % stem)
            continue
        notes[stem] = check_species(stem, rep['species'][stem]) or {}

    # G7 negative control: ONLY v2 species have turn2 art
    g7_errs = g7_file_set_errors(FISH)
    if g7_errs:
        for e in g7_errs:
            fail(e)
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
    # Bank sidecars (bank_<stem>_{r,l}.png) are loaded by bankArtFor (/2 cell law), gated by
    # fish_gate + provenance_audit and their own class checks in manifest_build/sholes/ship —
    # they are not turn2 swim/turn v1 sheets. Allow bank_ ONLY for real cruise-sheet stems on
    # disk so unknown bank names still convict under species-leak control (row 98 promote word).
    bank_stems = {f[:-len('_r.png')] for f in os.listdir(os.path.join(ROOT, 'images', 'fish'))
                  if f.endswith('_r.png') and not f.startswith(('turn', 'bank_'))}
    bank_allowed = {'bank_%s_%s.png' % (s, sd) for s in bank_stems for sd in 'rl'}
    dirty = []
    for ln in st:
        name = os.path.basename(ln.strip().split(' ', 1)[-1])
        if name not in allowed and name not in bank_allowed:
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
