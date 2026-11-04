"""Assembles turn-through frames into turn_<species> sheets (3 cells at the
species' existing cell size) for the engine's flip animation.

Usage: python tools/fish-3d/make_turn_sheet.py <species> [framesdir]
Looks for <framesdir>/turn_f0..2.png.
"""
import os
import sys

import numpy as np
from PIL import Image

args = sys.argv[1:]
sp = args[0]
framesdir = os.path.abspath(args[1] if len(args) > 1 else "tools/fish-3d/build/turns")

old = Image.open(os.path.join("images", "fish", sp + "_r.png"))
CELL_W = old.size[0] // 6
CELL_H = old.size[1]

frames = [Image.open(os.path.join(framesdir, "turn_f%d.png" % i)).convert("RGBA")
          for i in range(3)]
# uniform scale: fit the widest frame's content to match the swim sheet's
# typical content occupancy (max of the 6-frame content isn't available here,
# so fit by the render's own content with a small margin)
boxes = [f.getchannel("A").getbbox() for f in frames]
ref_w = max(b[2] - b[0] for b in boxes)
scale = (CELL_W * 0.94) / ref_w
print("scale x%.3f (render content %d px)" % (scale, ref_w))

sheet = Image.new("RGBA", (CELL_W * 3, CELL_H), (0, 0, 0, 0))
for i, (im, b) in enumerate(zip(frames, boxes)):
    content = im.crop(b)
    w = max(1, round(content.width * scale))
    h = max(1, round(content.height * scale))
    content = content.resize((w, h), Image.LANCZOS)
    arr = np.asarray(content).copy()
    arr[..., 3][arr[..., 3] < 18] = 0
    content = Image.fromarray(arr)
    if h > CELL_H:
        h2 = CELL_H
        w2 = round(w * h2 / h)
        content = content.resize((w2, h2), Image.LANCZOS)
        w, h = w2, h2
    cx = i * CELL_W + (CELL_W - w) // 2
    cy = (CELL_H - h) // 2
    sheet.alpha_composite(content, (cx, cy))
    print("turn frame %d: %dx%d at (%d,%d)" % (i, w, h, cx - i * CELL_W, cy))

def mirror_each(img, n):
    """Mirror every frame in place, preserving frame order.

    A whole-sheet FLIP_LEFT_RIGHT also reverses the cell order, which would
    play the yaw poses 85/58/28 instead of 28/58/85 (v0.21.1).
    """
    w, h = img.size
    cw = w // n
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(n):
        cell = img.crop((i * cw, 0, (i + 1) * cw, h))
        out.paste(cell.transpose(Image.FLIP_LEFT_RIGHT), (i * cw, 0))
    return out


def save_quantized(img, path):
    # palette-quantize for zip room (the repo already does this for other
    # sheets): octree on RGBA keeps an alpha-aware 256-color map
    q = img.convert("RGBA").quantize(
        colors=256, method=Image.Quantize.FASTOCTREE,
        dither=Image.Dither.FLOYDSTEINBERG)
    q.save(path, optimize=True)


# Renders are nose-LEFT; _r must face RIGHT, and the poses must stay in
# 28/58/85 order, so mirror each cell rather than the whole sheet.
rp = os.path.join("images", "fish", "turn_" + sp + "_r.png")
lp = os.path.join("images", "fish", "turn_" + sp + "_l.png")
save_quantized(mirror_each(sheet, 3), rp)
save_quantized(sheet, lp)
print("wrote", rp, "and", lp)
