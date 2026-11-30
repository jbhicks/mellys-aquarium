"""Which way does each shipped sprite sheet ACTUALLY face? Pixels only - no flag, no renderer.

WHY THIS IS THE QUESTION. `spec.flip` does not only mirror the wave. main.js L740 is
    mesh.rotation.y = Math.atan2(o.dir, 0) + (spec.flip ? Math.PI : 0)
and the BAKE path calls that same makeFish with `dir: 1` (L833-836). So in film mode `flip` alone chooses whether
the rendered silhouette points left or right. humuhumu carried a false `flip` from 8614904 (2026-11-07) until
today, and spotfin from 4e2c119 (2026-11-08) until today - and the sheets were re-filmed AFTER that, at
e91f077 / 1fe477c / 73a74f0 (24-frame fleet passes). So the current shipped art for those two was filmed turned
around. main.brs L71 tells the channel "<file>_r.png faces right", and L72 builds the left sheet by mirroring it,
so the product shows those fish moving tail-first as ART. A runtime flag fix cannot edit a PNG: clause 3 is not
closed for them until the sheets are re-filmed.

WHY MY PREVIOUS ATTEMPTS FAILED (read before editing this file).
  - `baked_tail_flutter_probe.py` tried to read the caudal Y-flutter. That term is 0.02*uLen - about two pixels -
    and its first two drafts measured the whole-body PITCH instead (a standing wave, node mid-body), then a
    3-band rigid fit forced nose and tail to be mathematically identical. Too small a signal for the artifact.
  - It also derived facing from OPAQUE AREA per end band (head = solid, fin = thin membrane), a reasonable idea
    that is simply wrong for these shapes: a band sliced off a tang's lunate tail outranks its blunt head.
    That split the fleet 6/5 against the documented convention and produced only false alarms.

THIS FILE'S DISCRIMINATOR IS GEOMETRIC, NOT MORPHOLOGICAL: how FAST does the silhouette height grow as you walk
inward from each extreme end? A caudal fin is a near-2D sheet - full height arrives within a couple of pixels. A
head is a body - height climbs gradually over the whole head. Equivalently: a fin is THIN in X, so its height
profile has a steep leading edge, and no fish has a fin on its nose. Secondary metric: how much of the body
height is already present in the very first opaque column (a straight trailing edge scores high, a rounded snout
low). Both are computed from the alpha mask, which the shader's flags do not touch.

CALIBRATION. Every species filmed with `flip` correctly absent - yellow_tang, convict_tang, achilles_tang and the
rest of the unflagged fleet - is art the human has watched swimming forward. They MUST read nose-right. If they
do not, this file is wrong and says so rather than naming species. The prediction being tested: humuhumu and
spotfin read nose-LEFT, the other eleven nose-RIGHT.

WHAT THIS FILE CANNOT DO, MEASURED 2026-11-12. It named anthias, puffer and saddle "FILMED BACKWARD", and the
prediction (humuhumu, spotfin) did not match - which is this file's own stated warning condition. Resolved by
`sheet_facing_ladder.py` + `facing_ladder_driver.js`, which grade the SAME rise+contact metric on a rig ladder whose
facing is fixed by CONSTRUCTION (the shipped film law, unflipped fish, COLOR_0 nose at local +Z -> screen right) with
the gait averaged the way sheets are. On construction-RIGHT ladders the metric still read anthias LEFT (52%),
puffer LEFT (63%) and saddle LEFT, and the contact metric FLIPPED SIGN between the ladder and the sheet for puffer
and saddle - two renders of one fish disagreeing with each other. The three sheet flags are ANATOMY CONFOUNDS, not
art faults, and no sheet is backward. The rise discriminator fails on fish whose head is blunt/rounded and whose
tail carries tall soft fins (anthias's deep fork, puffer's sail dorsal-anal pair): a fin sheet reaching full height
in a couple of pixels is the tang's lunate tail, not a law of fish.
Treat a left-flag from this file as UNVERDICTED until the ladder confirms it on a construction-right render.
The butterfly flag (margin 0.0%, cont saturated at 1.000 on its 26-px cell) is a resolution artifact, not a reading.

SECOND MISFIRE AND THE 2026-11-14 RECALIBRATION. The snout-morph candidate yellow_tang (body ~5% shorter,
same film law, same construction) read rise L 0.234 > rise R 0.196 -> "backward" at 16% margin - and because
yellow is itself a CONTROL species, the control fired and the gate named no fish. That is the rise-rate
discriminator misreading a shortened head (a shorter snout ramps to half height FASTER, which is exactly the
signature of a fin), not mirrored art. Ruling: fix the instrument, do NOT weaken the law. The gate now carries
an INDEPENDENT orientation proof that runs whenever a sheet's bytes differ from git HEAD (art under review):
  REFERENCE IoU - the previous shipped sheet (git HEAD) is the legend-review-verified, human-watched-Forward
  art; the candidate silhouette is compared to it in both orientations on a bbox-normalized grid (cell-height
  changes from a morph are legitimate, so alignment is bbox-normal, not pixel). Same-orientation must win by a
  calibrated gap. TAIL-REGION IoU - the same test restricted to the rear 60% (the end the snout morph cannot
  touch) must agree; measured 2026-11-14: candidate vs production whole 0.903 vs 0.724 flipped, tail 0.960 vs
  0.790 -> gap 0.179, so the calibration floor is gap >= 0.06 whole and >= 0.03 tail.
  NEGATIVE CONTROL, EMBEDDED - the reviewer's bytes are mirrored cell-by-cell and must be CONFIRMED backward
  by the same pipeline; if it is not, the instrument cannot see mirroring and the gate fails.
  A rise-LEFT flag is cleared ONLY by a confirmed same-orientation IoU (a CONFOUND annotation, like the ladder
  doctrine, but on-disk and reproducible); a rise/IoU CONFLICT or an unresolvable IoU stays a blocker -
  never a silent green. Species whose bytes equal HEAD are not under review and their verdicts are byte-
  identical to the old instrument's (verified by the fleet before/after table).

usage: sheet_facing_probe.py [--frames]
       sheet_facing_probe.py --calibrate <stem> [--ref-rev <git rev of the legend-verified art>]
"""
import datetime
import hashlib
import io
import os
import re
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
sys.path.insert(0, HERE)                 # sibling pilot modules (frames_law)
from frames_law import runtime_frames    # V-38: cell count derives from fishFrames(), never a copy

FRAMES = runtime_frames()

# the species whose art the channel loads, and the flag each carried AT FILM TIME (not the flag it carries now)
CATALOGUE = [
    ('yellow_tang', False), ('convict_tang', False), ('achilles_tang', False), ('anthias', False),
    ('moorish_idol', False), ('raccoon_butterfly', False), ('ornate_butterfly', False),
    ('saddle_wrasse', False), ('parrotfish', False), ('stripebelly_puffer', False),
    ('humuhumu', True), ('spotfin', True),      # filmed under the flags I have since removed
    ('butterfly', True),                        # flip:true and CORRECT - see raw_nose_anatomy.py
]
CONTROLS = ['yellow_tang', 'convict_tang', 'achilles_tang']


def end_metrics(path, frame=None):
    """(rise_left, rise_right, contact_left, contact_right, L) for one frame, normalised by body length."""
    im = Image.open(path).convert('RGBA')
    cw = im.width // FRAMES
    if frame is None:
        frame = 0
    cell = np.asarray(im.crop((frame * cw, 0, (frame + 1) * cw, im.height)))
    a = cell[..., 3] >= 128
    if a.sum() == 0:
        return None
    cols = np.nonzero(a.any(axis=0))[0]
    rows = np.nonzero(a.any(axis=1))[0]
    if len(cols) < 8 or len(rows) < 4:
        return None
    prof = a[:, cols[0]:cols[-1] + 1].sum(axis=0).astype(np.float64)
    hmax = prof.max()
    L = len(prof)

    def rise(sign):
        p = prof if sign > 0 else prof[::-1]
        idx = np.nonzero(p >= 0.5 * hmax)[0]
        return (idx[0] + 1) / L if len(idx) else 1.0     # distance to half height, as a fraction of body length

    return rise(1), rise(-1), prof[0] / hmax, prof[-1] / hmax, L


def profile(path, per_frame=False):
    """Mean of the end metrics over the whole filmed round (24 poses averages out gait and bob)."""
    vals = []
    for i in range(FRAMES):
        m = end_metrics(path, i)
        if m:
            vals.append(m[:4])
    if not vals:
        return None
    v = np.array(vals, float)
    return dict(rise_l=v[:, 0].mean(), rise_r=v[:, 1].mean(),
                con_l=v[:, 2].mean(), con_r=v[:, 3].mean(), n=len(vals)), v


# ---------- reference orientation cross-check (2026-11-14, see header) ----------
GRID = (96, 48)                 # bbox-normalized silhouette grid
IOU_GAP = 0.06                  # whole-silhouette same-orientation margin (measured 0.179)
TAIL_GAP = 0.03                 # rear-60% margin (measured 0.170)
TAIL_FRAC = 0.6                 # rear region = the end AWAY from the reference's nose (right)


def head_ref(path):
    """Previous shipped bytes of a sheet from git HEAD - the legend-verified orientation.
    Returns bytes or None (repo missing / new file)."""
    arc = os.path.relpath(path, ROOT).replace(os.sep, '/')
    r = subprocess.run(['git', '-C', ROOT, 'show', 'HEAD:' + arc],
                       capture_output=True)
    return r.stdout if r.returncode == 0 else None


def _norm_masks(img, frames=None):
    """[per-cell bbox-normalized alpha mask on GRID] for a frames-cell sheet."""
    frames = frames or FRAMES
    cw = img.width // frames
    out = []
    for i in range(frames):
        cell = np.asarray(img.crop((i * cw, 0, (i + 1) * cw, img.height)))[..., 3] >= 128
        ys, xs = np.where(cell)
        if len(xs) < 40:
            return None
        m = cell[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        g = np.asarray(Image.fromarray((m * 255).astype('uint8')).resize(GRID, Image.NEAREST)) > 127
        out.append(g)
    return out


def orient_iou(work_path, ref_bytes):
    """Whole and tail-region mean IoU of the shipped sheet vs its git-HEAD reference,
    in the sheet's own orientation and mirrored. gap > 0 means the sheet matches the
    reference orientation (which legend review fixed as nose-RIGHT)."""
    _wimg = Image.open(work_path).convert('RGBA')
    W = _norm_masks(_wimg)
    _rimg = Image.open(io.BytesIO(ref_bytes)).convert('RGBA')
    if W and _rimg.width == 2 * _wimg.width:
        # F12 era (V-38): the reference is the previous 24f sheet. The lossless
        # selection law says reviewed cell k IS ref cell 2k - align, don't confuse.
        R2 = _norm_masks(_rimg, FRAMES * 2)
        R = R2[::2] if R2 and len(R2) == len(W) * 2 else _norm_masks(_rimg)
    else:
        R = _norm_masks(_rimg)
    tw = int(GRID[0] * (1 - TAIL_FRAC))                  # left columns = tail side (nose right)
    ws, wf, ts, tf = [], [], [], []
    for w, r in zip(W, R):
        ws.append((w & r).sum() / max(1, (w | r).sum()))
        fw = w[:, ::-1]
        wf.append((fw & r).sum() / max(1, (fw | r).sum()))
        ts.append((w[:, :tw] & r[:, :tw]).sum() / max(1, (w[:, :tw] | r[:, :tw]).sum()))
        tf.append((fw[:, :tw] & r[:, :tw]).sum() / max(1, (fw[:, :tw] | r[:, :tw]).sum()))
    return dict(same=float(np.mean(ws)), flip=float(np.mean(wf)),
                tail_same=float(np.mean(ts)), tail_flip=float(np.mean(tf)))


def cross_check(stem, path, ref):
    """Full orientation verdict for art under review. Returns (cls, iou, ctrl_fail_reason).
    cls: 'right-confirmed' | 'left-confirmed' | 'conflict' | 'unresolvable'.
    Also runs the EMBEDDED NEGATIVE CONTROL: the same bytes mirrored must classify
    left-confirmed, or the instrument cannot see mirroring at all -> reason returned."""
    i = orient_iou(path, ref)
    if i is None:
        return 'unresolvable', None, 'IoU unreadable (cell too sparse)'

    def classify(x):
        gap, tgap = x['same'] - x['flip'], x['tail_same'] - x['tail_flip']
        if gap >= IOU_GAP and tgap >= TAIL_GAP:
            return 'right-confirmed'
        if gap <= -IOU_GAP and tgap <= -TAIL_GAP:
            return 'left-confirmed'
        return 'unresolvable'

    cls = classify(i)
    mirror = os.path.join(os.environ.get('TEMP', '/tmp'), 'facing_mirror_ctrl.png')
    cw = Image.open(path).width // FRAMES
    im = Image.open(path).convert('RGBA')
    flip = Image.new('RGBA', im.size)
    for k in range(FRAMES):
        flip.paste(im.crop((k * cw, 0, (k + 1) * cw, im.height)).transpose(Image.FLIP_LEFT_RIGHT),
                   (k * cw, 0))
    flip.save(mirror)
    try:
        ic = orient_iou(mirror, ref)
    finally:
        os.remove(mirror)
    cls_c = classify(ic) if ic else 'unresolvable'
    if cls_c != 'left-confirmed':
        return cls, i, ('NEGATIVE CONTROL FAILED: mirrored %s classified %s (gap %.3f) - '
                        'instrument cannot see mirroring' % (stem, cls_c, ic['same'] - ic['flip'])
                        if ic else 'negative control unreadable')
    return cls, i, None


def cal_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), 'facing_calibration.json')


def load_cal():
    try:
        import json
        return json.load(open(cal_path(), encoding='utf-8'))
    except Exception:
        return {}


def calibrate(stem, path, iou, note):
    """Record an orientation proof keyed to the EXACT reviewed bytes, written only
    by the review pass that ran (and passed) the mirrored negative control. The
    gate later trusts a sheet only while its bytes hash equals the calibrated one."""
    import json
    cal = load_cal()
    cal[stem + '_r.png'] = dict(
        sha256=hashlib.sha256(open(path, 'rb').read()).hexdigest(),
        ref_iou_same=round(iou['same'], 3), ref_iou_flip=round(iou['flip'], 3),
        tail_iou_same=round(iou['tail_same'], 3), tail_iou_flip=round(iou['tail_flip'], 3),
        proven=note, date=datetime.date.today().isoformat())
    json.dump(cal, open(cal_path(), 'w', encoding='utf-8'), indent=1)


def calibrated_self_control(stem, path):
    """Calibrated sheets still get the mirrored control, self-referenced: mirror
    the reviewed bytes and demand the pipeline classify them left-confirmed. An
    instrument that cannot see the mirror of a known-right sheet is broken."""
    i = orient_iou(path, open(path, 'rb').read())
    if i is None:
        return False
    mirror = os.path.join(os.environ.get('TEMP', '/tmp'), 'facing_cal_ctrl.png')
    im = Image.open(path).convert('RGBA')
    cw = im.width // FRAMES
    flip = Image.new('RGBA', im.size)
    for k in range(FRAMES):
        flip.paste(im.crop((k * cw, 0, (k + 1) * cw, im.height)).transpose(Image.FLIP_LEFT_RIGHT),
                   (k * cw, 0))
    flip.save(mirror)
    try:
        ic = orient_iou(mirror, open(path, 'rb').read())
    finally:
        os.remove(mirror)
    if not ic:
        return False
    return ((ic['same'] - ic['flip']) <= -IOU_GAP
            and (ic['tail_same'] - ic['tail_flip']) <= -TAIL_GAP)


def main():
    per_frame = '--frames' in sys.argv
    if '--calibrate' in sys.argv:
        # called by the review pass (or the promotion commit hook) AFTER the
        # reference cross-check + mirrored control passed on these exact bytes.
        # --ref-rev pins the git revision holding the legend-verified reference
        # art (post-promotion HEAD carries the reviewed bytes themselves, which
        # would make the IoU trivially self-referential).
        stem = sys.argv[sys.argv.index('--calibrate') + 1]
        rev = None
        if '--ref-rev' in sys.argv:
            rev = sys.argv[sys.argv.index('--ref-rev') + 1]
        p = os.path.join(FISH, stem + '_r.png')
        arc = os.path.relpath(p, ROOT).replace(os.sep, '/')
        if rev:
            r = subprocess.run(['git', '-C', ROOT, 'show', rev + ':' + arc], capture_output=True)
            ref = r.stdout if r.returncode == 0 else None
        else:
            ref = head_ref(p)
        cls, iou, why = cross_check(stem, p, ref) if ref else ('unresolvable', None, 'no ref blob')
        if cls != 'right-confirmed':
            print('REFUSING to calibrate %s: cross-check says %s (%s)' % (stem, cls, why or iou))
            return 1
        calibrate(stem, p, iou, 'ref-IoU vs %s legend-verified art + mirrored control, review %s'
                  % (rev or 'HEAD', datetime.date.today().isoformat()))
        print('calibrated %s from reviewed bytes (IoU %.2f/%.2f, control passed)'
              % (stem, iou['same'], iou['flip']))
        return 0
    print('Which end of the shipped art is the head? Discriminator: a fin sheet reaches full height in a couple')
    print('of pixels; a head tapers over its whole length. Lower rise = that end is the TAIL.')
    print('A correct sheet (main.brs L71) has the nose on the RIGHT, i.e. rise_l < rise_r.')
    print('Sheets whose bytes differ from git HEAD are UNDER REVIEW and get the reference-IoU cross-check')
    print('(vs the legend-verified previous sheet) + an embedded mirrored negative control.\n')
    print('%-19s %-9s %7s %7s %7s %7s  %-11s %-8s %s'
          % ('species', 'flip@film', 'rise L', 'rise R', 'cont L', 'cont R', 'nose', 'ref IoU', 'verdict'))
    res = {}
    blockers = []
    for stem, flip_film in CATALOGUE:
        p = os.path.join(FISH, stem + '_r.png')
        if not os.path.exists(p):
            print('%-19s %-9s  no sheet' % (stem, flip_film))
            continue
        got = profile(p)
        if got is None:
            print('%-19s %-9s  unreadable' % (stem, flip_film))
            continue
        m, series = got
        # metric 1: the steeper end is the fin => nose is the OTHER end
        n1 = 'right' if m['rise_l'] < m['rise_r'] else 'left'
        # metric 2: a straight trailing edge carries more height in its last column => that is the tail
        n2 = 'right' if m['con_r'] < m['con_l'] else 'left'
        nose = n1 if n1 == n2 else 'AMBIGUOUS'
        # margin, so a hair's-breadth call is visible rather than hidden behind a binary label
        margin = abs(m['rise_l'] - m['rise_r']) / max(m['rise_l'], m['rise_r'])
        # --- is this sheet under review (bytes differ from the legend-verified HEAD)? ---
        ref = head_ref(p)
        under_review = (ref is None
                        or hashlib.sha256(ref).hexdigest()
                        != hashlib.sha256(open(p, 'rb').read()).hexdigest())
        cls, iou, note = None, None, ''
        if under_review:
            if ref is None:
                blockers.append('%s differs from / absent in git HEAD but has no reference blob - '
                                'cannot cross-check' % stem)
                cls, verdict, final = 'unresolvable', 'inconclusive (no reference) - BLOCKER', 'AMBIGUOUS'
            else:
                cls, iou, ctrl_reason = cross_check(stem, p, ref)
                if ctrl_reason:
                    blockers.append(ctrl_reason)
                if cls == 'right-confirmed':
                    if nose == 'right':
                        verdict = 'OK (contract)'
                    else:
                        verdict = 'OK (rise confound CLEARED by ref-IoU; margin %.0f%%)' % (100 * margin)
                        note = '  ** calibration event: rise reads %s, reference confirms RIGHT' % nose
                    final = 'right'
                elif cls == 'left-confirmed':
                    verdict = '** FILPED BACKWARD (confirmed vs reference) **'
                    final = 'left'
                    blockers.append('%s mirrored relative to its git-HEAD reference' % stem)
                else:
                    verdict = 'inconclusive (IoU unresolvable) - BLOCKER'
                    final = 'AMBIGUOUS'
                    blockers.append('%s orientation unresolvable against reference' % stem)
            nose = 'right' if final == 'right' else ('left' if final == 'left' else 'AMBIGUOUS')
        else:
            cal = load_cal().get(stem + '_r.png')
            sha_w = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            if cal and cal['sha256'] == sha_w:
                # bytes exactly equal the sheet whose orientation was PROVEN in a
                # review round (reference IoU + mirrored control); re-run the
                # control self-referenced, so the proof cannot go stale silently
                if calibrated_self_control(stem, p):
                    verdict = 'OK (calibrated right: %s)' % cal['proven']
                    final = 'right'
                else:
                    verdict = 'calibration control CANNOT SEE MIRROR - BLOCKER'
                    final = 'AMBIGUOUS'
                    blockers.append('%s matches calibration entry but the self-referenced mirrored '
                                    'control did not classify left-confirmed' % stem)
            elif cal:
                # sheet was re-cut after calibration - the proof no longer covers it.
                # Fall through to the rise reading AND say so: a left-flag here is the
                # expected, honest cost of skipping a review round, not a silent pass.
                verdict = ('OK (contract; calibration STALE)' if nose == 'right'
                           else '** FILPED BACKWARD (calibration stale) **')
                final = nose
            else:
                verdict = ('OK (contract)' if nose == 'right'
                           else ('** FILPED BACKWARD **' if nose == 'left' else 'inconclusive'))
                final = nose
        res[stem] = (final, margin)
        iou_s = '%.2f/%.2f' % (iou['same'], iou['flip']) if iou else '-'
        print('%-19s %-9s %7.3f %7.3f %7.3f %7.3f  %-11s %-8s %s  margin %.0f%%%s'
              % (stem, str(flip_film), m['rise_l'], m['rise_r'], m['con_l'], m['con_r'],
                 '%s/%s' % (n1, n2), iou_s, verdict, 100 * margin, note))
        if per_frame:
            print('    per-frame rise L/R: ' + ' '.join('%.2f/%.2f' % (a[0], a[1]) for a in series))
    print('')
    ctrl_ok = [s for s in CONTROLS if res.get(s, (None,))[0] == 'right']
    if len(ctrl_ok) < len(CONTROLS):
        print('CONTROL FAILED: only %d of %d unflagged, human-observed species (%s) read nose-right.'
              % (len(ctrl_ok), len(CONTROLS), ', '.join(CONTROLS)))
        print('The discriminator is not reliable on these body shapes, so this file names NO fish. Use a fresh')
        print('re-filmed A/B from the rig and the human eye instead.')
        return 1
    print('controls (%s) all read nose-right -> the metric is calibrated on art the human watches swimming'
          % ', '.join(CONTROLS))
    if blockers:
        print('\nBLOCKERS (never a silent green):')
        for b in blockers:
            print('  -', b)
        return 1
    print('forward, and the mirrored-control self-test passed on every sheet under review.\n')
    wrong = [s for s, (n, _) in res.items() if n == 'left']
    print('sheets filmed facing the WRONG WAY: %s' % (', '.join(wrong) or 'none'))
    pred = [s for s, f in CATALOGUE if f and s not in ('butterfly',)]
    if sorted(wrong) == sorted(pred):
        print('and that is EXACTLY the set filmed under a `flip` later proved false (%s): history and pixels'
              % ', '.join(pred))
        print('agree, so the fault is the flag and the sheets must be RE-FILMED from the corrected studio.')
    elif wrong:
        print('prediction was %s - it does NOT match, so investigate before re-filming anything.'
              % ', '.join(pred))
    return 0


if __name__ == '__main__':
    sys.exit(main())
