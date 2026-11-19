"""Assembles rendered frames into the repo fish-sheet format, matching the
species' existing sheet geometry (cell size and per-frame content box).

Usage: python tools/fish-3d/make_fish_sheet.py <species> [framesdir]
Looks for <framesdir>/<species>_f0.png .. _f5.png, reads the current
images/fish/<species>_r.png for cell size + content box, writes both files
back (the swap-out happens by design).
"""
import os
import sys

import numpy as np
from PIL import Image

args = sys.argv[1:]
sp = args[0]
framesdir = os.path.abspath(args[1] if len(args) > 1 else "tools/fish-3d/build/frames")
out_dir = "images/fish"

old_path = os.path.join(out_dir, sp + "_r.png")
if os.path.exists(old_path):
    old = Image.open(old_path)
    CELL_W = old.size[0] // 6
    CELL_H = old.size[1]
    old_a = np.asarray(old)[..., 3]
    boxes = []
    for f in range(6):
        cell = old_a[:, f * CELL_W:(f + 1) * CELL_W]
        ys, xs = np.where(cell > 8)
        if len(ys):
            boxes.append((int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)))
    bx0 = int(np.median([b[0] for b in boxes]))
    by0 = int(np.median([b[1] for b in boxes]))
    by1 = int(np.median([b[3] for b in boxes]))
    bx1 = int(np.median([b[2] for b in boxes]))
    old_w, old_h = bx1 - bx0, by1 - by0
    print("old cell %dx%d content %dx%d at (%d,%d)" % (CELL_W, CELL_H, old_w, old_h, bx0, by0))
else:
    # new creature: no engine history; config carries the cell dims and the
    # content fills the cell with a 4px margin
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
    from fish_cfg import SPECIES
    CELL_W, CELL_H = SPECIES[sp]["cell"]
    bx0, by0 = 4, 4
    old_w, old_h = CELL_W - 8, CELL_H - 8
    print("new creature cell %dx%d (config)" % (CELL_W, CELL_H))

frames = [Image.open(os.path.join(framesdir, "%s_f%d.png" % (sp, i))).convert("RGBA")
          for i in range(6)]

ref_w = 0
fb = []
for im in frames:
    a = im.getchannel("A")
    b = a.getbbox()
    fb.append(b)
    ref_w = max(ref_w, b[2] - b[0])
scale = old_w / ref_w
print("render content %d px -> scale x%.3f" % (ref_w, scale))

sheet = Image.new("RGBA", (CELL_W * 6, CELL_H), (0, 0, 0, 0))
for i, (im, b) in enumerate(zip(frames, fb)):
    content = im.crop(b)
    w = max(1, round(content.width * scale))
    h = max(1, round(content.height * scale))
    content = content.resize((w, h), Image.LANCZOS)
    arr = np.asarray(content).copy()
    arr[..., 3][arr[..., 3] < 18] = 0
    content = Image.fromarray(arr)
    if h > CELL_H:
        print("frame %d overflow %d>%d: scaling to fit" % (i, h, old_h))
        h2 = old_h
        w2 = round(w * h2 / h)
        content = content.resize((w2, h2), Image.LANCZOS)
        w, h = w2, h2
    x = i * CELL_W + bx0
    y = by0
    sheet.alpha_composite(content, (x, y))
    print("frame %d: %dx%d at (%d,%d) cellbase %d" % (i, w, h, x - i * CELL_W, y, i * CELL_W))

def mirror_each(img, n):
    """Mirror every frame in place, preserving frame order.

    A whole-sheet FLIP_LEFT_RIGHT also reverses the cell order, which would
    play the swim cycle backwards (v0.21.1).
    """
    w, h = img.size
    cw = w // n
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(n):
        cell = img.crop((i * cw, 0, (i + 1) * cw, h))
        out.paste(cell.transpose(Image.FLIP_LEFT_RIGHT), (i * cw, 0))
    return out


# The renderer's own output is nose-LEFT. The engine wants `_r` to face
# RIGHT, so `_r` is the per-frame mirror of the render and `_l` is the
# render itself. (This used to be the other way round, which is how a
# fleet re-render once produced twelve nose-left sheets - see
# tools/fish-3d/check_facing.py.)
mirror_each(sheet, 6).save(os.path.join(out_dir, sp + "_r.png"))
sheet.save(os.path.join(out_dir, sp + "_l.png"))
print("wrote", sp + "_r.png", "and", sp + "_l.png")
