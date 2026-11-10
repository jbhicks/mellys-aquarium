"""Where are a shipped sheet's absolute-zero pixels: inside the fish, or on its outline?

WHY THIS EXISTS. pilot/fish_photo_fidelity.py now reports that convict_tang prints 2.96% of its body pixels at
absolute zero and achilles_tang 1.83%, where their own photographs hold 0.04% and 0.02%. A sweep of the film rig
at the SHIPPED constants reads 0.34% - so the rig does not produce the shipped sheet's zeros and no lighting
constant explains them. That leaves the one step the sweep skipped: pilot_bake.downscale, the premultiplied-Lanczos
resample from capture resolution to the product's cell width.

WHY THIS CAN BE SETTLED WITHOUT A BROWSER. pilot_bake.py grades the linear negatives (L97), writes the full-res
strip as <species>_master.png (L116) and ONLY THEN downscales it into the shipped sheet (L120). So the master and
the sheet are the same photons with one step between them. That is a cleaner A/B than any re-render: no rig
replication, no framing, no pose mix, no tone chain - all of it is shared by construction.

WHAT DECIDES BETWEEN THE TWO REMAINING STORYS. Both predict dark pixels; only their POSITION differs.
  - the fish's shaded side really is under ACES's black point  -> zeros spread through the INTERIOR, at the same
    distance-from-silhouette distribution as the body as a whole
  - the resample fringes the outline (Lanczos negative lobes ring a sharp dark-to-transparent step below zero,
    which the code then clips, and a dark body has almost no headroom to be clipped out of) -> zeros sit at
    distance 1-2 px from the alpha edge and almost nowhere else
The tell is that the fault appears on exactly the two darkest-bodied species and on no bright one: a bright
outline rings down to 30, a near-black one rings to 0. Same mechanism, different starting value.

If it is the rim, the fix is in the resample (a colour-bleed pass before downscaling, or clamping the ring),
NOT in the art and NOT in the light rig - and the two would cost respectively one re-bake of two species,
twelve skin edits, or a fleet re-film.

usage: clip_rim_probe.py [stem ...]      default: the flagged species plus a healthy control
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
PILOT = os.path.join(ROOT, 'tools', 'webgl', 'pilot')
FISH = os.path.join(ROOT, 'images', 'fish')
FRAMES = 24                     # the gate slices shipped sheets at 24 cells; the masters carry what they carry

DEFAULT = ['convict_tang', 'achilles_tang', 'yellow_tang', 'parrotfish', 'moorish_idol',
           'raccoon_butterfly', 'humuhumu']


def body(path):
    """Graded luminance + body mask of one strip, read the way the channel will (stored sRGB bytes)."""
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float64)
    m = a[..., 3] >= 250
    if m.sum() < 4096:
        return None
    L = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    return L, m


def stats(path):
    """Clip occupancy plus the distance-from-silhouette profile of the clipped pixels."""
    r = body(path)
    if r is None:
        return None
    L, m = r
    # distance to the nearest non-body pixel: 1 = the outline itself, large = deep inside the fish. Computed
    # per cell for free - every frame carries a transparent gutter, so the EDT cannot cross a cell boundary.
    d = ndimage.distance_transform_edt(m)
    ink = m & (L < 1.0)
    deep = m & (L < 4.0)
    n = float(m.sum())
    return dict(n=m.sum(), clip1=ink.sum() / n, clip4=deep.sum() / n,
                # of the ink pixels, how many are ON the outline, within 2 px of it, or further in?
                rim=float((d[ink] <= 1.0).mean()) if ink.sum() else 0.0,
                near=float((d[ink] <= 2.0).mean()) if ink.sum() else 0.0,
                inner=float((d[ink] > 2.0).mean()) if ink.sum() else 0.0,
                d_med=float(np.median(d[m])), d_ink_med=float(np.median(d[ink])) if ink.sum() else 0.0,
                dmax=float(d[m].max()))


def report(stem):
    sheet = os.path.join(FISH, stem + '_r.png')
    master = os.path.join(PILOT, stem + '_master.png')
    print('\n=== %s ===' % stem)
    if not os.path.exists(sheet):
        print('  no shipped sheet at %s' % sheet)
        return None
    s, mm = stats(sheet), (stats(master) if os.path.exists(master) else None)
    if s is None:
        print('  shipped sheet unreadable')
        return None
    print('  %-26s clip1 %6.2f%%   clip4 %6.2f%%' % ('SHIPPED SHEET (post-downscale)', 100 * s['clip1'], 100 * s['clip4']))
    print('     of its ink pixels: %.0f%% ON the outline (d<=1), %.0f%% within 2px, %.0f%% deeper'
          % (100 * s['rim'], 100 * s['near'] - 100 * s['rim'], 100 * s['inner']))
    print('     silhouette depth: body median d %.1f px, ink median d %.1f px, max %.0f px'
          % (s['d_med'], s['d_ink_med'], s['dmax']))
    if mm is None:
        print('  (no master strip - the A/B cannot run; sheet-only evidence above)')
        return s, None
    print('  %-26s clip1 %6.2f%%   clip4 %6.2f%%' % ('MASTER STRIP (pre-downscale)', 100 * mm['clip1'], 100 * mm['clip4']))
    print('     of its ink pixels: %.0f%% ON the outline (d<=1), %.0f%% within 2px, %.0f%% deeper'
          % (100 * mm['rim'], 100 * mm['near'] - 100 * mm['rim'], 100 * mm['inner']))
    print('     silhouette depth: body median d %.1f px, ink median d %.1f px, max %.0f px'
          % (mm['d_med'], mm['d_ink_med'], mm['dmax']))
    print('  -> the downscale alone adds %.2f%% ink (x%.1f), and %.0f%% of the sheet\'s zeros sit at d<=1'
          % (100 * (s['clip1'] - mm['clip1']),
             s['clip1'] / max(mm['clip1'], 1e-9), 100 * s['rim']))
    return s, mm


def main(stems):
    stems = stems or DEFAULT
    print('clip occupancy and silhouette position, master (pre-resample) vs shipped sheet (post-resample)')
    print('the two files differ by ONE pipeline step: pilot_bake.downscale')
    rim_only, interior_too = [], []
    for stem in stems:
        r = report(stem)
        if not r or r[1] is None:
            continue
        s, mm = r
        if s['clip1'] < 0.005:
            continue
        # the discriminator, stated as a number: if the downscale manufactures the zeros AND they hug the
        # outline, a resample change removes them. If ink is deep inside too, part of it is real shading.
        if s['rim'] > 0.8 and s['clip1'] > 2.5 * max(mm['clip1'], 1e-9):
            rim_only.append(stem)
        elif s['inner'] > 0.25:
            interior_too.append(stem)
    print('\nREADING IT')
    print('  RESAMPLE FRINGE (fix = pilot_bake.downscale, one re-bake of the affected species): %s'
          % (', '.join(rim_only) or 'none'))
    print('  REAL INTERIOR SHADING CLIP (fix = the rig or the skin): %s' % (', '.join(interior_too) or 'none'))
    print('  A species with ink at absolute zero AND a rim-dominant distribution is a dark fish wearing a')
    print('  black outline - the sticker edge that reads as CGI at full size even though the fish is correct.')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
