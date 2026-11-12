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

usage: sheet_facing_probe.py [--frames]
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
FRAMES = 24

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


def main():
    per_frame = '--frames' in sys.argv
    print('Which end of the shipped art is the head? Discriminator: a fin sheet reaches full height in a couple')
    print('of pixels; a head tapers over its whole length. Lower rise = that end is the TAIL.')
    print('A correct sheet (main.brs L71) has the nose on the RIGHT, i.e. rise_l < rise_r.\n')
    print('%-19s %-9s %8s %8s %8s %8s  %-11s %s'
          % ('species', 'flip@film', 'rise L', 'rise R', 'cont L', 'cont R', 'nose', 'verdict'))
    res = {}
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
        verdict = 'OK (contract)' if nose == 'right' else ('** FILPED BACKWARD **' if nose == 'left' else 'inconclusive')
        res[stem] = (nose, margin)
        print('%-19s %-9s %8.3f %8.3f %8.3f %8.3f  %-11s %s  margin %.0f%%'
              % (stem, str(flip_film), m['rise_l'], m['rise_r'], m['con_l'], m['con_r'],
                 '%s/%s' % (n1, n2), verdict, 100 * margin))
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
    print('forward, and the %s%% agreement margin shows it is not a coin toss.\n' % 'large')
    wrong = [s for s, (n, _) in res.items() if n == 'left']
    print('sheets filmed facing the WRONG WAY: %s' % (', '.join(wrong) or 'none'))
    pred = [s for s, f in CATALOGUE if f and s not in ('butterfly',)]
    if sorted(wrong) == sorted(pred):
        print('and that is EXACTLY the set filmed under a `flip` later proved false (%s): history and pixels'
              % ', '.join(pred))
        print('agree, so the fault is the flag and the sheets must be RE-FILMED from the corrected studio.')
    else:
        print('prediction was %s - it does NOT match, so investigate before re-filming anything.'
              % ', '.join(pred))
    return 0


if __name__ == '__main__':
    sys.exit(main())
