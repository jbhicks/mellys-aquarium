"""Accept or reject a re-baked sheet BEFORE it replaces the shipped art.

WHY A SEPARATE CHECK. The clamp is in pilot_bake.downscale and a re-bake from the surviving negatives is cheap,
so the tempting move is to overwrite images/fish and re-run the fleet gate. That conflates two different
questions: the fleet gate asks whether the SHIPPED art is right, this file asks whether a CANDIDATE is safe to
ship. A candidate can clear the clip fault and still be the wrong sheet - a different cell width, a different
crop, a silent re-grade, a shifted g - and every one of those would be an art change smuggled in under a bug fix.
So the rule here is: change ONE thing. The candidate must match the shipped sheet on everything except the
ringing ink, and "everything" is measured, not assumed.

WHAT MUST HOLD
  dimensions and cell count   the channel contract (24-frame round, per-species cell width) - a mismatch here is
                              a different bake, not a re-bake
  clip occupancy              must fall, toward the photograph's own number, which is the entire point
  sharpness                   must stay: a fix that softens the fish trades one CGI tell for another
  corrected g                 must stay near unchanged: if the tone moved, the art changed and the fleet table
                              the human has been reading would be stale
  mean level                  same reason, in absolute units

usage: rebake_verify.py <stem>=<candidate sheet> [...]
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from bake_light_probe import ROOT, load_gate                      # noqa: E402
from downscale_clip_ab import clip_occ                            # noqa: E402  one metric, not two
from PIL import Image                                             # noqa: E402

G = load_gate(os.path.join(HERE, 'fish_photo_fidelity.py'))
FISH = os.path.join(ROOT, 'images', 'fish')
PHOTO = os.path.join(ROOT, 'tools', 'fish-photo', 'src')


def rig_g(mode, exposure):
    """The tone chain's own g, so the reported number is the art's and not the renderer's."""
    lin = np.linspace(0.004, 1.0, 4000)
    plain = G['srgb_encode'](lin) * 255.0
    r = G['fit_gamma'](G['grade'](plain, mode, exposure), plain)
    return r[1] if r else None


def corrected_g(path, photo, g_rig, frames):
    sh = G['sheet_luminance'](path, frames)
    if sh is None or photo is None:
        return None
    r = G['fit_gamma'](sh, photo)
    return r[1] / g_rig if r else None


def photo_clip(photo):
    n = float(photo.size)
    return (100.0 * (photo < 1.0).sum() / n, 100.0 * (photo < 4.0).sum() / n)


def check(stem, cand):
    ship = os.path.join(FISH, stem + '_r.png')
    print('\n=== %s ===' % stem)
    if not os.path.exists(cand):
        print('  candidate missing: %s' % cand)
        return False
    a, b = Image.open(ship).convert('RGBA'), Image.open(cand).convert('RGBA')
    frames = 24
    ok = True
    if a.size != b.size:
        print('  SIZE %s vs %s -> the bake is not the same geometry, REJECT' % (a.size, b.size))
        # STOP HERE. The pixel diff below masks the two sheets together, so with different heights it does not
        # merely fail, it raises - and an exception on a REJECT makes the whole batch look like a broken tool
        # rather than a rejected candidate. Geometry mismatch IS the verdict, so return it.
        print('  (this gate compares a RE-BAKE of surviving negatives; a RE-FILM legitimately changes the swept'
              '\n   bbox because the gait moved, so use audit_sheets/loft_batch_audit + the fleet tone gate instead)')
        return False
    else:
        print('  size %dx%d, %d cells of %d px - matches the shipped sheet'
              % (b.width, b.height, frames, b.width // frames))
    s_old, s_new = clip_occ(a), clip_occ(b)
    pp = os.path.join(PHOTO, stem + '.jpg')
    photo = G['fish_luminance'](pp) if os.path.exists(pp) else None
    pc = photo_clip(photo) if photo is not None else (float('nan'), float('nan'))
    st = G['tone_settings']()
    g_rig = rig_g(st[0], st[1]) if st else None
    g_old = corrected_g(ship, photo, g_rig, frames)
    g_new = corrected_g(cand, photo, g_rig, frames)
    print('  %-9s %9s %9s %8s %10s %8s' % ('', 'ink <1', 'below 4', 'mean', 'sharpness', 'g corr'))
    print('  %-9s %8.2f%% %8.2f%% %8.1f %10.3f %8.3f'
          % ('shipped', s_old['clip1'], s_old['clip4'], s_old['mean'], s_old['grad'], g_old or float('nan')))
    print('  %-9s %8.2f%% %8.2f%% %8.1f %10.3f %8.3f'
          % ('candidate', s_new['clip1'], s_new['clip4'], s_new['mean'], s_new['grad'], g_new or float('nan')))
    print('  %-9s %8.2f%% %8.2f%% %8s %10s %8s   <- the photograph, the target'
          % ('photo', pc[0], pc[1], '-', '-', '-'))
    # acceptance, in the order the risks matter
    if s_new['clip1'] > 0.5 * s_old['clip1']:
        print('  REJECT: ink did not fall (=%.0f%% of before) - the clamp is not reaching this sheet'
              % (100.0 * s_new['clip1'] / max(s_old['clip1'], 1e-9)))
        ok = False
    sg = 100.0 * s_new['grad'] / s_old['grad']
    if sg < 94.0:
        print('  REJECT: sharpness fell to %.0f%% - the ink was removed by softening the fish' % sg)
        ok = False
    if None not in (g_old, g_new) and abs(g_new - g_old) > 0.05:
        print('  REJECT: corrected g moved %.3f -> %.3f (%+.3f): this is an art change, not a resample fix'
              % (g_old, g_new, g_new - g_old))
        ok = False
    if abs(s_new['mean'] - s_old['mean']) > 1.5:
        print('  REJECT: level moved %+.1f stored units - the bake re-graded the fish'
              % (s_new['mean'] - s_old['mean']))
        ok = False
    # how much of the image actually changed, and is any of it a surprise
    xa = np.asarray(a).astype(np.float64)
    xb = np.asarray(b).astype(np.float64)
    m = (xa[..., 3] >= 250) & (xb[..., 3] >= 250)
    d = np.abs(xa[..., :3] - xb[..., :3]).max(axis=2)[m]
    print('  changed body px: %.1f%% of %d, mean |diff| %.2f, max %d stored units'
          % (100.0 * (d > 0).sum() / m.sum(), m.sum(), d.mean() if m.sum() else 0, int(d.max()) if m.sum() else 0))
    print('  ink against its photograph: %.2f%% -> %.2f%% (photo %.2f%%)'
          % (s_old['clip1'], s_new['clip1'], pc[0]))
    if ok:
        print('  ACCEPT: geometry and level and tone held, the ringing ink is gone, sharpness kept')
    return ok


def main(specs):
    st = G['tone_settings']()
    if st is None:
        raise SystemExit('cannot read the tone chain from main.js - g cannot be corrected')
    results = []
    for s in specs:
        stem, cand = s.split('=', 1)
        results.append((stem, check(stem, cand)))
    print('\nVERDICT')
    for stem, good in results:
        print('  %-18s %s' % (stem, 'accept' if good else 'DO NOT SHIP'))
    return 0 if all(g for _, g in results) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
