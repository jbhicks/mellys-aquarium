#!/usr/bin/env python3
"""Key a fish off a CLUTTERED in-situ background (rubble, rocks, dark water).

usage: cutout_subject.py src.jpg out.png [--sat 0.45] [--pad 6]
                                          [--poly polys.json]

cutout.py fits a smooth background plane and cannot survive photos where
mid-ground rubble touches the subject (tested 2026-11-19 on the flame
angelfish refs: every coral/rubble branch survived as opaque). This matte
instead separates by chroma: subject pixels are saturated (fish body + violet
fin fringes) against desaturated stone and dark water. The largest component
becomes the fish; enclosed gaps (black bars, translucent patches) are filled;
interior colour is copied from the photo untouched, so the pigment gate still
judges real photo pixels.

--poly switches to the anatomical-mask path for subjects that are chromatically
continuous with their background (flame angelfish on red rubble): a JSON list
of pixel-space polygons traced on the fish outline, kept, grown a few px into
the matte, then filtered to the components touching the eroded interior. The
polygon file lives next to the src photo (provenance law) - polygons were
read on a 100 px overlay grid; at sheet scale (100 px fish) any trace error
is 1-2 px membrane, judged by the fleet gates like every other art route.

Output contract is identical to cutout.py: straight-alpha RGBA PNG, tight
crop plus --pad. Same numpy/scipy/PIL stack, no new deps.
"""
import argparse
import json

import numpy as np
from PIL import Image
from scipy import ndimage


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('src')
    ap.add_argument('out')
    ap.add_argument('--sat', type=float, default=0.45,
                    help='minimum chroma for subject pixels')
    ap.add_argument('--pad', type=int, default=6)
    ap.add_argument('--poly', help='anatomical-mask JSON: list of polygons')
    a = ap.parse_args()

    img = np.asarray(Image.open(a.src).convert('RGB'), np.float32) / 255.0
    mx = img.max(2)
    mn = img.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0.0)
    # hue in [0,1) like colorsys
    d = np.maximum(mx - mn, 1e-6)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    hue = np.where(mx == r, (g - b) / d, np.where(mx == g, 2 + (b - r) / d, 4 + (r - g) / d))
    hue = (hue / 6.0) % 1.0
    chroma = (sat > 0.25) & (mx > 0.18)

    if a.poly:
        from PIL import ImageDraw
        poly = Image.new('L', (img.shape[1], img.shape[0]), 0)  # (w, h) not shape
        dd = ImageDraw.Draw(poly)
        for pl in json.load(open(a.poly)):
            dd.polygon([tuple(p) for p in pl], fill=255)
        pm = np.asarray(poly) > 0
        fish = pm & ndimage.binary_dilation(chroma, iterations=1)
        fish = ndimage.binary_fill_holes(fish)
        # keep only components that touch the eroded interior (drops rubble
        # blobs the dilation bridge reached), then drop components under 5% of
        # the main body area: remaining specks in the flame pass measured 0.7%
        # of body and sit off the silhouette; a legitimately detached hero fin
        # (the class worth keeping) is always >5% at these sheet sizes.
        core = ndimage.binary_erosion(pm, iterations=80)
        lab, n = ndimage.label(fish)
        keep = np.unique(lab[core])
        fish = np.isin(lab, keep[keep > 0])
        lab, n = ndimage.label(fish)
        sz = np.bincount(lab.ravel())
        if n > 1:
            big = int(sz[1:].max())
            small = np.where(sz < 0.05 * big)[0]
            small = small[small > 0]
            fish = fish & ~np.isin(lab, small)
    else:
        warm = (hue < 0.11) & (sat > a.sat)                  # red-orange body
        violet = (hue > 0.62) & (hue < 0.95) & (sat > 0.55)  # blue-violet fringe
        mask = (warm | violet) & (mx > 0.15)                 # dark water excluded
        # bridges: rubble can touch the fish via thin chroma streaks. Kill thin
        # connections with a large opening to seed the fish blob, then grow back
        # along the full chroma mask via the mask component that touches the
        # seed (restores thin fin rays). Enclosed gaps are filled last.
        seed = ndimage.binary_opening(mask, iterations=6)
        lab_s, ns = ndimage.label(seed)
        if ns == 0:
            raise SystemExit('no subject pixels found; raise saturation with --sat')
        ssz = np.bincount(lab_s.ravel())
        fish_seed = lab_s == (int(ssz[1:].argmax()) + 1)
        lab_m, nm = ndimage.label(mask)
        touch = np.unique(lab_m[fish_seed])
        fish = np.isin(lab_m, touch[touch > 0])
        fish = ndimage.binary_closing(fish, np.ones((9, 9)))
        fish = ndimage.binary_fill_holes(fish)
    # ~1 px feathered edge (matches cutout.py's soft matte law)
    alpha = ndimage.gaussian_filter(fish.astype(np.float32), 1.2).clip(0, 1)
    alpha = np.clip((alpha - 0.25) / 0.5, 0, 1)

    ys, xs = np.nonzero(alpha > 0.3)
    x0, x1 = max(0, xs.min() - a.pad), min(img.shape[1], xs.max() + 1 + a.pad)
    y0, y1 = max(0, ys.min() - a.pad), min(img.shape[0], ys.max() + 1 + a.pad)
    out = np.zeros((*img.shape[:2], 4), np.float64)
    out[..., :3] = img
    out[..., 3] = alpha
    out = (out[y0:y1, x0:x1] * 255 + 0.5).clip(0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(a.out)
    print('%s: fish %dx%d, %d%% opaque' % (a.src, x1 - x0, y1 - y0,
                                          int(100 * (out[..., 3] > 160).mean())))


if __name__ == '__main__':
    main()
