"""floor_rebuild.py - the builder floor path (re-produced the shipped
sand_floor.png pixel-exact as of 2026-11-18; see STATUS below for 2026-11-23).

HISTORY (why this file changed twice in two days, 2026-11-18). The recipe
recorded on 2026-11-16 pinned occupancy to git 319e04e (v0.25.16) plus F3
(contact anchor, cap 0.30) and F2 (tone, 0.32/694). It left a "10,924 px
irreproducible residual", which determinism_check --floor reported as a known
gap (determinism_check.py retired 2026-11-23, see STATUS; this paragraph is
history). That residual was an ARTEFACT OF THE STALE PIN, not an irreproducible
asset: the floor was RE-PROMOTED at 821e2c4 (v0.25.27, 2026-11-17), so the
pinned recipe was grading bytes that no longer exist (it measured 129,768 px
against the current file; the mid_reef comparison bailed even earlier on shape).

STATUS (2026-11-23, REEF05R tooling review): the vs-shipped pixel-identity law
below held only for the 2026-11-18 bytes. The shipped floor is now REEF-06e-P
sandC3 (35566f1, md5 43f7f95d) - this recorded builder path PLUS the scoped
b01 contact-AO slice - so the vs-shipped comparison now measures 107,049 px
and is a historical diagnostic, not a gate. The MODULE stays live: occupancy()
and rebuild() are the documented builder floor path that the AO-law harnesses
(pilot/reef06e_sand_rebake.py, pilot/reef06e_sand_ao.py) accumulate against.

Measured recipe for the shipped bytes of its day (2026-11-18) - pixel-identical,
0 px changed, max delta 0, verified 2026-11-18 against both the full
build_scene.py output (out/sand_floor.png) and this in-process rebuild:

    occupancy  union alpha of the working-tree mid_reef / fg_left / fg_right
               PNGs placed at their manifest.json x/y (exactly the alpha the
               builder feeds build_floor, build_scene.py `occ = alpha_screen(...)`)
    build      build_scene.build_floor(occ) -> Layer.render(extra_dark=dark)
    post       build_scene.bottom_fade(arr, 20, strength=0.45)   (gate G1)
    crop       build_scene.crop_alpha

floor_fix.rebuild_floor() alone does NOT reproduce the current bytes (24,320 px
delta): it predates bottom_fade. F3/F2 are gone from the pipeline; the
v0.25.16-era floor bytes they describe live in git history.

Usage:
  python floor_rebuild.py            diagnose the rebuild against the shipped floor
Exit 0 iff pixel-identical - it is NOT since REEF-06e-P (see STATUS; a real
drift of the shipped bytes past its recorded recipe must be explained, never
re-pinned blind).
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCENE = os.path.join(ROOT, 'images', 'scenery')
sys.path.insert(0, HERE)
import floor_fix as FF                                    # noqa: E402

BS = FF.BS                       # the current builder module
OCC_LAYERS = ('mid_reef', 'fg_left', 'fg_right')
FADE_PX, FADE_STRENGTH = 20, 0.45      # build_scene.py floor post-step (gate G1)


def occupancy():
    """Union alpha of the shipped mid/fg layers at their manifest x/y (720x1280)."""
    man = json.load(open(os.path.join(SCENE, 'manifest.json')))
    acc = np.zeros((720, 1280), np.float32)
    for name in OCC_LAYERS:
        e = man['layers'][name]
        a = np.asarray(Image.open(os.path.join(SCENE, name + '.png'))
                       .convert('RGBA'))[:, :, 3].astype(np.float32) / 255
        x, y = e['x'], e['y']
        a = a[:720 - y, :1280 - x]
        acc[y:y + a.shape[0], x:x + a.shape[1]] = \
            1 - (1 - acc[y:y + a.shape[0], x:x + a.shape[1]]) * (1 - a)
    return acc


def rebuild(occ=None):
    """build_floor + bottom_fade + crop, exactly the builder's floor path."""
    occ = occupancy() if occ is None else occ
    fl, dark = BS.build_floor(occ)
    arr = fl.render(extra_dark=dark)
    arr = BS.bottom_fade(arr, FADE_PX, strength=FADE_STRENGTH)
    _, _, c = BS.crop_alpha(fl, arr)
    return c


def main():
    built = rebuild()
    shipped = np.asarray(Image.open(os.path.join(SCENE, 'sand_floor.png')).convert('RGBA'))
    if built.shape != shipped.shape:
        print('sand_floor: recipe %s vs shipped %s - shape differs' % (built.shape, shipped.shape))
        return 1
    d = np.abs(built.astype(np.int16) - shipped.astype(np.int16)).max(2)
    n = int((d > 0).sum())
    print('sand_floor: recorded recipe (build_floor + bottom_fade %d/%.2f, manifest occupancy)'
          ' %dx%d vs shipped | changed px %d, max delta %d'
          % (FADE_PX, FADE_STRENGTH, built.shape[1], built.shape[0], n, int(d.max())))
    print('PASS: pixel-identical' if n == 0 else
          'FAIL: the floor no longer matches the recorded recipe - rebuild/promote, do not re-pin blind')
    return 0 if n == 0 else 1


if __name__ == '__main__':
    sys.exit(main())
