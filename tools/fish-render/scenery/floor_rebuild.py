"""floor_rebuild.py - recorded rebuild recipe for the shipped sand_floor.png.

WHY (2026-11-16). `sand_floor.png` has been the one scenery layer that no build
step reproduces: determinism_check --floor reports ~96,800 px of drift, and
`floor_fix.F4`'s own self-check would abort. The cause is now measured, not
guessed: the shipped bytes are the v0.25.16 promotion - `build_floor` rendered
against THAT commit's mid/fg occupancy, then F3 (contact anchor) and F2 (tone)
applied with the promotion's parameters. Rebuilding against today's occupancy
cannot match, because the contact shadow is derived from the layers, and the mid
band has changed since (v0.25.18 plate, v0.25.27 lobe, the REEF-05 clone and gap
fixes).

This tool encodes that recipe with the parameters written down:

    occupancy  git commit 319e04e  (v0.25.16, the commit that introduced the
                                    shipped floor bytes) -> mid/fg layers
    F3 anchor  add_cap 0.30        (floor_fix CLI default; 0.55 measures worse)
    F2 tone    tmax 0.32, tlo 694  (floor_fix docstring: the promotion run)
    order      F3 then F2

Measured against the shipped bytes: **10,924 px, max delta 31**, and the whole
residual is ABOVE row 694 - the F2 tone band reproduces exactly (0 px), so the
unexplained part is the F3 anchor's effect on the asset's bottom four rows. No
add_cap value reproduces it (0.20..0.55 scanned; 0.30 is the minimum). So the
floor stays NOT promoted: determinism_check --floor keeps reporting.

Usage:
  python floor_rebuild.py            report the residual against the shipped bytes
  python floor_rebuild.py --write    write the rebuilt floor to images/scenery
Exit 0 iff the rebuild is pixel-identical (it is not, today).
"""
import argparse
import os
import subprocess
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCENE = os.path.join(ROOT, 'images', 'scenery')
sys.path.insert(0, HERE)
import floor_fix as FF                                    # noqa: E402

PIN_COMMIT = '319e04e'          # v0.25.16 "promote C5 static floor/reef bottom-edge"
F3_ADDCAP = 0.30
F2_TMAX = 0.32
F2_TLO = 694.0
LAYERS = (('mid_reef', (37, 535)), ('fg_left', (0, 504)), ('fg_right', (908, 496)))


def layer_from_commit(name):
    """The pinned layer's RGBA array, straight out of git (no working-tree state)."""
    blob = subprocess.run(['git', '-C', ROOT, 'show', '%s:images/scenery/%s.png'
                           % (PIN_COMMIT, name)], capture_output=True)
    if blob.returncode != 0:
        raise SystemExit('cannot read %s at %s: %s' % (name, PIN_COMMIT, blob.stderr[:200]))
    import io
    return np.asarray(Image.open(io.BytesIO(blob.stdout)).convert('RGBA'))


def occupancy():
    acc = np.zeros((720, 1280), np.float32)
    for name, (x, y) in LAYERS:
        a = layer_from_commit(name)[:, :, 3].astype(np.float32) / 255
        a = a[:720 - y, :1280 - x]
        acc[y:y + a.shape[0], x:x + a.shape[1]] = \
            1 - (1 - acc[y:y + a.shape[0], x:x + a.shape[1]]) * (1 - a)
    return acc


def rebuild(occ=None):
    """F3 then F2 on a fresh build_floor render, with the recorded parameters."""
    occ = occupancy() if occ is None else occ
    _, _, base = FF.rebuild_floor(occ)
    sand = FF.f3_anchor(base.astype(np.float32), occ, add_cap=F3_ADDCAP)
    sand = FF.f2_tone(sand, tmax=F2_TMAX, tlo=F2_TLO)
    return np.clip(sand + 0.5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--write', action='store_true', help='write the result into images/scenery')
    a = ap.parse_args()
    built = rebuild()
    shipped = np.asarray(Image.open(os.path.join(SCENE, 'sand_floor.png')).convert('RGBA'))
    same_shape = built.shape == shipped.shape
    n = -1
    if same_shape:
        d = np.abs(built.astype(np.int16) - shipped.astype(np.int16)).max(2)
        n = int((d > 0).sum())
        lo, hi = (int((d[:int(F2_TLO)] > 0).sum()), int((d[int(F2_TLO):] > 0).sum()))
        print('sand_floor: pinned recipe %dx%d vs shipped %dx%d | changed px %d, max delta %d'
              % (built.shape[1], built.shape[0], shipped.shape[1], shipped.shape[0], n, int(d.max())))
        print('  residual split: rows < %d: %d px | rows >= %d (F2 tone band): %d px'
              % (F2_TLO, lo, F2_TLO, hi))
        if n:
            print('REPORTED GAP: the F3 anchor term is not fully recovered; the floor stays'
                  ' unpromoted and determinism_check --floor keeps reporting.')
    else:
        print('sand_floor: pinned recipe %s vs shipped %s - shape differs' % (built.shape, shipped.shape))
    if a.write:
        Image.fromarray(built, 'RGBA').save(os.path.join(SCENE, 'sand_floor.png'), optimize=True)
        print('wrote', os.path.relpath(os.path.join(SCENE, 'sand_floor.png'), ROOT))
    return 0 if (same_shape and n == 0) else 1


if __name__ == '__main__':
    sys.exit(main())
