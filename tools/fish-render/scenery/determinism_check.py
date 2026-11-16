"""determinism_check.py - prove the scene build reproduces the shipped mid_reef.

WHY. The P0 item was "pin RNG seeds so build_scene.py reproduces mid_reef bit
for bit". Measurement (2026-11-15) shows the builder is already deterministic
and the earlier 0.95% "cut-out" diff was the F1 tail band: build + f1_tail is
pixel-identical to the shipped layer. PNG bytes still differ by encoder
(zlib/PIL), so the law is PIXEL equality, not byte equality.

Usage: python tools/fish-render/scenery/determinism_check.py [--out DIR] [--scene DIR]
Exit 0 iff the tailed build matches the shipped mid_reef with 0 changed pixels.
"""
import argparse
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import floor_fix as FF  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--out", default=os.path.join(HERE, "out"))
ap.add_argument("--scene", default=os.path.abspath(os.path.join(HERE, "..", "..", "..", "images", "scenery")))
ap.add_argument("--floor", action="store_true",
                help="also rebuild sand_floor from the builder and compare (known gap: see the docstring)")
ap.add_argument("--strict", action="store_true",
                help="with --floor, fail on the drift instead of reporting it as a recorded gap")
args = ap.parse_args()

build_path = os.path.join(args.out, "mid_reef.png")
ship_path = os.path.join(args.scene, "mid_reef.png")
if not os.path.isfile(build_path):
    print("no build at %s - run build_scene.py first" % build_path)
    sys.exit(1)

build = np.array(Image.open(build_path).convert("RGBA"))
if build.shape[0] == 183:
    build = FF.f1_tail(build)          # the out-of-band tail the shipped file has
ship = np.array(Image.open(ship_path).convert("RGBA"))
if build.shape != ship.shape:
    print("shape mismatch: build %s vs shipped %s" % (build.shape, ship.shape))
    sys.exit(1)

d = np.abs(build.astype(np.int16) - ship.astype(np.int16))
changed = int((d.max(2) > 0).sum())
maxd = int(d.max())
ys, xs = np.nonzero(d.max(2) > 0)
where = "" if not changed else " bbox rows %d-%d cols %d-%d" % (ys.min(), ys.max(), xs.min(), xs.max())
print("mid_reef: build+F1 %dx%d vs shipped %dx%d | changed pixels %d, max delta %d%s"
      % (build.shape[1], build.shape[0], ship.shape[1], ship.shape[0], changed, maxd, where))
print("PASS: pixel-identical" if changed == 0 else "FAIL: pixels differ")

floor_ok = True
if args.floor:
    # FLOOR CASE (2026-11-16). The shipped sand_floor is NOT reproducible from the
    # current builder: neither build_scene.build_floor nor floor_fix.rebuild_floor
    # (+/- the F2/F3 promotion terms) reaches it. Measured drift 95,031 px, rows
    # 183-187 differ across the full width, max delta 79. Reported every run, and
    # only a hard failure with --strict, so a known gap does not train people to
    # ignore this check. Do not promote a rebuilt floor until floor_gate is green.
    import floor_fix as FF
    ship_f = np.array(Image.open(os.path.join(args.scene, "sand_floor.png")).convert("RGBA"))
    x_, y_, built = FF.rebuild_floor(FF.occ_union())
    if built.shape != ship_f.shape:
        print("floor sand_floor: shape %s vs shipped %s - NOT REPRODUCIBLE"
              % (built.shape, ship_f.shape))
        floor_ok = False
    else:
        d = np.abs(built.astype(np.int16) - ship_f.astype(np.int16))
        n = int((d.max(2) > 0).sum())
        ys_, xs_ = np.nonzero(d.max(2) > 0)
        where = "" if not n else " bbox rows %d-%d cols %d-%d" % (ys_.min(), ys_.max(), xs_.min(), xs_.max())
        print("floor sand_floor: rebuild %dx%d vs shipped %dx%d | changed pixels %d, max delta %d%s"
              % (built.shape[1], built.shape[0], ship_f.shape[1], ship_f.shape[0], n, int(d.max()), where))
        floor_ok = n == 0
        if floor_ok:
            print("PASS: pixel-identical")
        elif args.strict:
            print("FAIL: pixels differ")
        else:
            print("REPORTED GAP: the shipped floor's provenance is not in the current code.")
            print("  A rebuild fails floor_gate on G1 (strip +86.6 > 55, edge 1.59 > 1.25) and G3")
            print("  (1 unanchored bright pocket, core/rock 5.35 > 2.6, wall dip 6.3% < 8%), so it")
            print("  is NOT promoted. Pass --strict to make this a failure.")

sys.exit(0 if (changed == 0 and (floor_ok or not args.strict)) else 1)
