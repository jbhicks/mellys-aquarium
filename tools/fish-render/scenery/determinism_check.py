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
sys.exit(0 if changed == 0 else 1)
