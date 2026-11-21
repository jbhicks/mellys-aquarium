#!/usr/bin/env python3
"""LIFE-01 eel matte: tight polygon + luma keep, straight-alpha PNG.

Why not the fish mats: H. luteolus here has a PALE flank (sat ~0.14) against
dark water, so cutout_subject's chroma filter carves the belly out of the
subject, and cutout.py's plane fit dies on the rubble/sand bokeh. The fish is
sharp on a blurred background and bright on dark water, so the honest matte is
an anatomical polygon (the poly JSON sits next to the source, provenance law)
intersected with a luma floor that keeps the pale belly but drops mis-traced
water. shortcut: luma floor 0.30 assumes fish-vs-water split; if the subject is
ever re-cut against bright substrate, upgrade the polygon to trace edges.

usage: eel_cut.py src.jpg poly.json out.png
"""
import json
import sys

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

LUMA_FLOOR = 0.30
# shortcut: a faint bokeh speck fringe survives on ~40px of the nape chord
# (bright motes sit inside the polygon there); acceptable for a source matte -
# upgrade = trace that chord to the pixel edge if it ever feeds a direct-2D bake.


def main():
    src = Image.open(sys.argv[1]).convert('RGB')
    polys = json.load(open(sys.argv[2]))
    m = Image.new('L', src.size, 0)
    d = ImageDraw.Draw(m)
    for pl in polys:
        d.polygon([tuple(p) for p in pl], fill=255)
    pm = np.asarray(m) > 0
    lum = np.asarray(src, np.float32).max(2) / 255.0
    keep = pm & (lum > LUMA_FLOOR)
    keep = ndimage.binary_closing(keep, np.ones((9, 9)))
    keep = ndimage.binary_fill_holes(keep)
    lab, n = ndimage.label(keep)
    if n > 1:  # keep the biggest component (the fish)
        sz = np.bincount(lab.ravel())
        keep = lab == (int(sz[1:].argmax()) + 1)
    # bokeh specks ride the polygon's straight chords off the concave nape:
    # an opening severs their thin necks, then the fish is the lone survivor.
    keep = ndimage.binary_opening(keep, iterations=4)
    lab, n = ndimage.label(keep)
    if n > 1:
        sz = np.bincount(lab.ravel())
        keep = lab == (int(sz[1:].argmax()) + 1)
    keep = ndimage.binary_dilation(keep, iterations=1)  # 1px AA fringe
    a = np.where(keep, 255, 0).astype(np.uint8)
    rgb = np.asarray(src)
    out = np.dstack([rgb, a])
    ys, xs = np.nonzero(a > 8)
    pad = 6
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0),
           min(xs.max() + pad + 1, src.width), min(ys.max() + pad + 1, src.height))
    Image.fromarray(out[box[1]:box[3], box[0]:box[2]], 'RGBA').save(sys.argv[3])
    print('%s: fish %dx%d' % (sys.argv[1], box[2] - box[0], box[3] - box[1]))


if __name__ == '__main__':
    main()
