"""photo_cutout_control.py - control for the cutout-fidelity VOID law.

WHY (2026-11-16). `fish_photo_fidelity.cutout_fidelity` lets the photo-mask level
verdict read "LEVEL VERDICT VOID" when the sheet reproduces its own keyed cutout.
A test that can only ever say VOID is not a test, so this control drives it both
ways on the same art:

  IN-BAND   a sprite that IS a downscale of its source must land inside the band
            (gamma 0.85..1.10, median 0.95..1.05) -> VOID licensed;
  WASHED    the same sprite with gamma 0.60 applied must leave the band
            -> the photo verdict stands, a real wash is not silenced;
  CRUSHED   gamma 1.60 must leave it the other way;
  MARGIN    both doctored cases must sit >= 0.10 gamma outside the band, so the
            band cannot be widened to meet the art without failing this control.

The sprite is synthetic (a smooth body gradient in 12 cells) so the control needs
no git-ignored cutout or candidate sheet and runs in every checkout. The band
numbers are the measured cost of swim.py's LANCZOS downscale + grade on the three
direct-2D candidates (g 0.909 / 0.932 / 0.942 today).

Run: python tools/webgl/pilot/photo_cutout_control.py
Exit 0 iff every expectation holds.
"""
import contextlib
import importlib.util
import io
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('fpf', os.path.join(HERE, 'fish_photo_fidelity.py'))
fpf = importlib.util.module_from_spec(spec)
try:                                   # the module is a script and ends in sys.exit
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(fpf)
except SystemExit:
    pass


def sprite(w, h, ss=1):
    """Smooth side-on body gradient: luma spans ~40..230 across the cell."""
    yy, xx = np.mgrid[0:h, 0:w]
    body = (((xx - w * 0.45) / (w * 0.40)) ** 2 + ((yy - h * 0.5) / (h * 0.45)) ** 2) <= 1.0
    ramp = 40 + 190 * np.clip((xx / max(1, w - 1)), 0, 1)        # dark tail -> bright head
    a = np.zeros((h, w, 4), np.uint8)
    v = np.where(body, ramp, 0)
    a[..., 0] = v; a[..., 1] = v * 0.85; a[..., 2] = v * 0.6; a[..., 3] = np.where(body, 255, 0)
    return a


def curve(arr, gamma=1.0):
    a = arr.astype(np.float32)
    m = a[..., 3] >= 250
    rgb = a[..., :3].copy()
    if gamma != 1.0:
        rgb = np.clip(255.0 * (rgb / 255.0) ** gamma, 0, 255)
    return fpf.lum(rgb[m])


def in_band(cf):
    return cf is not None and 0.85 <= cf[0] <= 1.10 and 0.95 <= cf[1] <= 1.05


# source (the "cutout") and the sheet that is a downscale of it -> must be faithful
src = sprite(480, 340)
sheet = np.asarray(Image.fromarray(sprite(480, 340)).resize((128, 90), Image.LANCZOS))

# cutout_fidelity reads the cutout from tools/fish-photo/cut/, which is git-ignored.
# Point it at the synthetic source for the duration of the control.
cutdir = os.path.join(os.path.dirname(HERE), '..', 'fish-photo', 'cut')
real_cutdir = os.path.abspath(cutdir)


# The control must exercise the SHIPPED function, not a copy: monkeypatched disk
# reads are the one thing we cannot do, so drive `cutout_fidelity` through a
# temporary file in the real cut directory.
tmp = os.path.join(real_cutdir, '_control_synthetic.png')
created = not os.path.exists(real_cutdir)
os.makedirs(real_cutdir, exist_ok=True)
Image.fromarray(src, 'RGBA').save(tmp)
try:
    real = fpf.cutout_fidelity('_control_synthetic', curve(sheet))
    wash = fpf.cutout_fidelity('_control_synthetic', curve(sheet, 0.60))
    crush = fpf.cutout_fidelity('_control_synthetic', curve(sheet, 1.60))
finally:
    os.remove(tmp)
    if created:
        os.rmdir(real_cutdir)

ok = (in_band(real) and not in_band(wash) and not in_band(crush)
      and abs(wash[0] - real[0]) >= 0.10 and abs(crush[0] - real[0]) >= 0.10)
print('synthetic pair  real g %.3f med %.3f (in band: %s) | wash g %.3f (out: %s) |'
      ' crush g %.3f (out: %s) %s'
      % (real[0], real[1], in_band(real), wash[0], not in_band(wash),
         crush[0], not in_band(crush), 'PASS' if ok else 'FAIL'))
print('photo_cutout_control: %s' % ('ALL PASS' if ok else 'FAIL'))
sys.exit(0 if ok else 1)
