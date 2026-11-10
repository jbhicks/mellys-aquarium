"""Near-black area inside the SKIN textures: an artifact of projection, or a genuinely dark fish?

WHY THIS EXISTS. The fleet's residual tone fault is per species, not a rig constant (see BOARD 05:3x-06:1x:
the light sweep was non-monotone, banding is absent, the 8-bit linear RT is cleared). pilot/skin_vs_lit_probe.py
tried to localise that fault by comparing each skin's unlit albedo against the species' photograph, and it
answered "THE SKIN" for all four species INCLUDING yellow_tang, the fleet's known-healthy reference fish. That
comparison is invalid in a physical way, not a numerical one: a photograph is a LIT fish and the albedo pass is
the same fish UNLIT, so it has no expected value at all. It was retired.

But the same pass surfaced a measurement that needs NO photograph and is therefore sound: the humuhumu skin's
8th percentile luminance is 0.375 and the raccoon's 7.4, where yellow_tang's is 133.6 and parrotfish's 120.1.
Huge dark fractions like that are one of two very different things, and they want opposite fixes:
  - a genuinely dark species (a raccoon butterflyfish really does have black bands) -> leave the art alone
  - UNPROJECTED UV ISLANDS, i.e. texture area the photo projection never covered, left at black by
    tools/fish-3d/prep_fish_skin.py -> the fish ships with black holes in its skin. Not contrast: dirt.

The two are separable, and not by brightness. Natural dark markings are PART of the animal: they carry the
surrounding hue and they sit as bands and bellies. A projection gap is empty canvas: it is chroma-free, it is
a single large connected blob rather than a marking, it is flat (near-zero internal variance), and it tends to
touch the texture border. So this tool measures the dark texels' CHROMA, their BLOB STRUCTURE and their INTERNAL
SPREAD, and compares species on those - a quantity every species is entitled to be compared on, because none of
it involves a lit reference.

usage: skin_dark_audit.py [--skins DIR]
"""
import glob
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
SKINS = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins')
BLACK = 12.0        # luminance below this = "black" in the sense a projection gap would produce
GREY = 18.0         # max channel spread below this = achromatic, i.e. empty canvas, not pigment


def audit(path):
    """Dark-area statistics for one skin. Returns None when the file has no usable alpha mask."""
    a = np.asarray(Image.open(path).convert('RGBA')).astype(np.float64)
    al = a[..., 3]
    rgb = a[..., :3]
    L = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]
    # opaque only: fully transparent texels are legitimately empty and must not be called black holes
    solid = al >= 250
    if solid.sum() < 4096:
        return None
    dark = solid & (L < BLACK)
    frac = dark.sum() / float(solid.sum())
    out = dict(frac=frac, n=solid.sum(), dark=dark.sum(), w=a.shape[1], h=a.shape[0])
    if dark.sum() < 64:
        out.update(chroma=0.0, blobs=0, biggest=0.0, internal=0.0, border=0.0)
        return out
    # chroma: channel spread. A pigment is a colour; a gap is (0,0,0).
    spread = rgb.max(axis=2) - rgb.min(axis=2)
    out['chroma'] = float(np.median(spread[dark]))
    # blob structure: one gap is a few large components, natural markings are many
    lab, n = ndimage.label(dark)
    out['blobs'] = int(n)
    if n:
        sizes = ndimage.sum(dark, lab, range(1, n + 1))
        biggest = float(sizes.max())
        out['biggest'] = biggest / float(dark.sum())
        # internal spread INSIDE the biggest blob: flat = unpainted canvas, textured = real markings
        key = int(np.argmax(sizes)) + 1
        blk = lab == key
        out['internal'] = float(np.std(L[blk]))
        # does the biggest blob run to the texture border? projection gaps usually do, markings usually don't
        ys, xs = np.nonzero(blk)
        out['border'] = float(((ys < 2) | (xs < 2) | (ys > a.shape[0] - 3) | (xs > a.shape[1] - 3)).mean())
    else:
        out.update(biggest=0.0, internal=0.0, border=0.0)
    return out


def main(argv):
    d = SKINS
    if '--skins' in argv:
        d = argv[argv.index('--skins') + 1]
    files = sorted(glob.glob(os.path.join(d, '*_skin.png')) + glob.glob(os.path.join(d, '*_diffuse.png')))
    if not files:
        raise SystemExit('no skin textures found under %s' % d)
    print('skins under %s' % os.path.relpath(d, ROOT).replace(os.sep, '/'))
    print('%-26s %5s %8s %7s %7s %8s %8s %7s' % (
        'texture', 'size', 'dark%', 'chroma', 'blobs', 'biggest', 'flatness', 'border'))
    print('-' * 92)
    rows = []
    for f in files:
        r = audit(f)
        if r is None:
            continue
        name = os.path.basename(f).replace('_skin.png', '').replace('_diffuse.png', '')
        rows.append((name, r))
        print('%-26s %4dx%-4d %7.1f%% %7.1f %7d %7.0f%% %8.1f %6.0f%%' % (
            name, r['w'], r['h'], 100 * r['frac'], r['chroma'], r['blobs'], 100 * r['biggest'],
            r['internal'], 100 * r['border']))
    print('\nREADING IT: chroma ~0 + biggest ~100% + flatness ~0 = ONE flat achromatic blob = an UNPROJECTED')
    print('UV island left black by prep_fish_skin.py, i.e. a hole in the skin, not shading. High chroma, many')
    print('blobs, real internal spread = the animal is genuinely dark there, and the art is correct.')
    sus = [(n, r) for n, r in rows
           if r['frac'] > 0.05 and r['biggest'] > 0.5 and r['internal'] < 6.0]
    print('\nSUSPECT PROJECTION GAPS (>5%% black, one blob >50%% of it, near-flat inside): %d' % len(sus))
    for n, r in sus:
        print('   %-22s dark %.1f%% of the skin, biggest blob %.0f%% of that, internal spread %.1f,'
              ' chroma %.1f, border %.0f%%' % (n, 100 * r['frac'], 100 * r['biggest'], r['internal'],
                                               r['chroma'], 100 * r['border']))
    if not sus:
        print('   (no skin contains a flat achromatic dark blob - the darks are pigment, not empty canvas)')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
