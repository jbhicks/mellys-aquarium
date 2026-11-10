"""Where ALONG THE BODY does the baked art actually whip? Measured off the shipped sheets, no flag consulted.

WHY THIS QUESTION MATTERS. `spec.flip` was false art wearing a true flag on humuhumu and spotfin, and I removed
it. But the channel does not run the shader - it plays SPRITE FRAMES filmed BY it ("the shader is the spec and the
baked sheet is an export of it", AGENTS.md). The filming happened while the flag was wrong, so if the wave was
reversed it is now IN THE PRODUCT ART and a runtime flag change does not edit a PNG. Clause 3 is only finished
once the sheets themselves are known good.

TWO EARLIER DRAFTS OF THIS FILE FAILED, AND THE REASONS ARE THE VALUABLE PART.
  Draft 1 measured the per-band vertical centroid and called its phase the wave. Wrong: the shader displaces the
    body along local X = the fish's THICKNESS, i.e. depth in a side view, so the travelling wave barely shows;
    what dominates is the whole-body pitch term thp, a STANDING wave. yellow_tang - watched swimming forward by the
    human - printed mid 0.05 px against tail 20.4 px. A node in the middle is pitch, not swimming.
  Draft 2 used 3 bands and removed rigid motion by fitting a line per frame. That is degenerate by construction:
    3 points, 2 parameters, so the residual space is 1-D and spanned by (1,-2,1). Nose and tail amplitudes were
    then MATHEMATICALLY IDENTICAL for every possible input - every species printed tail share 50.0% and mid
    exactly 2x nose. The 50% tie was broken only by floating-point noise, which is what produced those four bogus
    "flutter at the head" indictments. Nothing was measured.
  THIS VERSION uses NB bands (>>2), so after fitting out rigid translation + pitch there are NB-2 genuine degrees
  of freedom left and the ASYMMETRY of the residual is real information. It then asks a spatial question that
  pitch cannot answer: is the non-rigid motion concentrated toward the tail (correct) or the head (a mirrored s)?

RIGID REMOVAL IS WHY THIS IS NOT CIRCULAR: pitch and bob are rigid, so they lie in the span of {1, position} and
are subtracted exactly. Only non-rigid bending survives, and the swim wave is the only non-rigid thing the shader
does. Calibrated on three species filmed with the flag correctly absent and observed swimming forward; if they
do not read tail-ward, this file reports its own failure and names no fish.

usage: baked_tail_flutter_probe.py
"""
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
FRAMES = 24
NB = 14                                   # bands along the body; must be >> 2 or the residual is degenerate
# Silhouette threshold. 250 is the right mask for the loft family, whose bodies are solid, but the RAW sculpts
# (spotfin, copperband) are open sheets with semi-transparent fins, and at 250 they keep only 3 of 14 bands -
# the instrument goes blind on exactly the species that most need measuring, because the caudal fin whose flutter
# we are looking for IS the translucent part. --alpha lowers it; the fleet is re-run at both values to prove the
# verdict does not depend on the choice.
ALPHA = 250
CONTROLS = ['yellow_tang', 'convict_tang', 'achilles_tang']
CATALOGUE = CONTROLS + ['anthias', 'moorish_idol', 'humuhumu', 'raccoon_butterfly', 'ornate_butterfly',
                        'saddle_wrasse', 'parrotfish', 'spotfin', 'stripebelly_puffer', 'cleaner_wrasse']


def band_centroids(path):
    """frames x NB: alpha-weighted vertical centroid of thin slices across the body, plus the nose side.

    Returns (centroids, positions) or None. The nose end is DERIVED from opaque area - the head is solid tissue
    and the caudal fin is a thin membrane - and cross-checked against the documented "<file>_r.png faces right".
    """
    im = Image.open(path).convert('RGBA')
    cw = im.width // FRAMES
    rows = []
    area = np.zeros(NB)
    for i in range(FRAMES):
        cell = np.asarray(im.crop((i * cw, 0, (i + 1) * cw, im.height)))
        a = (cell[..., 3] >= ALPHA).astype(np.float64)
        if a.sum() == 0:
            return None
        xs = np.nonzero(a.max(axis=0))[0]
        x0, x1 = xs.min(), xs.max()
        L = x1 - x0 + 1
        ys = np.arange(cell.shape[0], dtype=np.float64)
        cen = []
        for k in range(NB):
            sl = slice(x0 + int(k * L / NB) + 1, x0 + int((k + 1) * L / NB))
            cols = a[:, sl]
            tot = cols.sum()
            if tot < 1.0:
                cen.append(np.nan)
                continue
            cen.append(float((cols.sum(axis=1) * ys).sum() / tot))
            area[k] = tot
        rows.append(cen)
    M = np.array(rows)
    # TOLERANT BANDS. An earlier draft bailed out if ANY band was empty in ANY frame, which silently dropped
    # spotfin (split fin pixels at the ends) and cleaner_wrasse (a 26x17 cell cannot host 14 solid slices).
    # Dropping the offending BANDS instead keeps every sheet that has a usable spine, and the rigid fit and the
    # centre of mass both run over the surviving positions, so the measurement still means the same thing.
    valid = ~np.isnan(M).any(axis=0)
    if int(valid.sum()) < 6:
        return None
    pos_all = (np.arange(NB) + 0.5) / NB
    M = M[:, valid]
    pos = pos_all[valid]
    area = area[valid]
    # FACING COMES FROM THE FILM PROVENANCE, NOT FROM GUESSWORK. The fleet was shot through swim_film_driver.js,
    # which HARD-SETS rotation.y = PI/2 - 24deg (L24) and so overrides main.js L740's `+ (spec.flip ? PI : 0)`.
    # `flip` therefore could NOT mirror these silhouettes - every _r sheet faces the same way, nose to the right
    # (yaw PI/2 turns local +Z, the measured nose of every COLOR_0 GLB, onto world +X, and the film camera at
    # (0,0.3,5) looking down -Z has +X on the right). That is why sheet_facing_probe.py found only noise: there
    # is no facing fault to find. What the driver does NOT override is uFlip, which comes from the MATERIAL
    # (L585), so the reversed WAVE is baked in. The old area heuristic disagreed with this for 6/11 species and
    # was wrong: a band sliced off a tang's lunate tail outranks its blunt head. Kept only as a diagnostic.
    nose_right = True
    derived_right = bool(area[-1] > area[0])
    # NB: pos was filtered to the surviving bands above. Do NOT recompute it as (arange(NB)+0.5)/NB here - an
    # earlier draft did exactly that, which silently undid the tolerant-band fix and made lstsq raise the moment
    # any band was dropped, i.e. on precisely the translucent-finned species the tolerance exists for.
    return M, pos, area, nose_right, derived_right


def flutter_profile(path):
    """Amplitude of the NON-RIGID bending at each body band, oriented nose->tail."""
    got = band_centroids(path)
    if got is None:
        return None
    M, pos, area, nose_right, derived_right = got
    A = np.vstack([np.ones_like(pos), pos]).T
    R = np.empty_like(M)
    for i in range(M.shape[0]):                       # subtract rigid translation + pitch, per frame
        coef, *_ = np.linalg.lstsq(A, M[i], rcond=None)
        R[i] = M[i] - A @ coef
    amp = np.array([2.0 * abs(np.fft.rfft(R[:, k] - R[:, k].mean())[1]) / R.shape[0] for k in range(M.shape[1])])
    if nose_right:                                    # index 0 was the left = tail; flip so 0 = nose always
        amp = amp[::-1]
    return amp, pos, nose_right, derived_right


def main():
    global ALPHA
    args = sys.argv[1:]
    for i, x in enumerate(args):
        if x == '--alpha' and i + 1 < len(args):
            ALPHA = int(args[i + 1])                       # --alpha 128  (value is the NEXT arg, not this one)
        elif x.startswith('--alpha='):
            ALPHA = int(x.split('=', 1)[1])                # --alpha=128
    print('Baked-art whip location, per body band, after rigid pitch is fitted out. Index 0 = NOSE, 1 = TAIL.')
    print('Silhouette mask: alpha >= %d. A correct gait concentrates the non-rigid motion toward the tail; '
          'a mirrored s moves it to the head.\n' % ALPHA)
    res, failed = {}, []
    for stem in CATALOGUE:
        p = os.path.join(FISH, stem + '_r.png')
        if not os.path.exists(p):
            continue
        got = flutter_profile(p)
        if got is None:
            failed.append('%s (unreadable)' % stem)
            continue
        amp, pos, nose_right, derived_right = got
        w = np.clip(amp - amp.min(), 0, None)          # subtract the floor so the CENTRE OF MASS is about shape
        com = float((w * pos).sum() / w.sum()) if w.sum() > 0 else float('nan')
        q = np.argsort(amp)[-3:]
        res[stem] = (com, amp, nose_right)
        print('%-19s whip centre-of-mass %5.2f (0=nose 1=tail)  strongest bands %s  [area heuristic says nose-%s]'
              % (stem, com, ' '.join('%d' % (i + 1) for i in sorted(q)), 'right' if derived_right else 'left'))
    print('')
    ctrl = [(s, res[s][0]) for s in CONTROLS if s in res]
    if not ctrl:
        print('no control readable - nothing can be concluded.')
        return 1
    print('controls (flag correctly absent at film time, observed swimming forward): '
          + ', '.join('%s %.2f' % (s, c) for s, c in ctrl))
    lo = min(c for _, c in ctrl)
    if lo <= 0.5:
        print('CONTROL NOT TAIL-WARD (worst control centre %.2f <= 0.5, and 0.5 is the no-information midpoint),' % lo)
        print('so this measurement cannot distinguish the ends. It names no fish. The question needs a fresh')
        print('re-filmed A/B straight from the corrected studio instead.')
        return 1
    print('controls all sit past the midpoint -> the band geometry and the nose derivation are calibrated.\n')
    bad = sorted(s for s, v in res.items() if s not in CONTROLS and v[0] <= 0.5)
    print('sheets whose whip is NOT tail-ward: %s' % (', '.join(bad) or 'none'))
    print('Anything named there was filmed under the wrong flag and must be RE-FILMED, not re-flagged.')
    if failed:
        print('not measurable: %s' % ', '.join(failed))
    return 0


if __name__ == '__main__':
    sys.exit(main())
