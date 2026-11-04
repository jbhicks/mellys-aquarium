"""Assembles rendered tang frames into the repo fish-sheet format.

Per frame (220x216 render): find the alpha content box, scale it so the
content is ~106 px wide (the old yellow_tang sheet's frame occupancy), paste
left-padded 2 px and vertically centered into a 110x108 cell, compose six
cells into a 660x108 sheet, and mirror in place for the _l sheet.

Usage: python tools/fish-3d/make_sheet.py <framesdir> <basename> <outname>
Looks for <framesdir>/<basename>_f0.png .. _f5.png, writes images/fish/<outname>_r/_l.png.
"""
import os
import sys

import numpy as np
from PIL import Image

args = sys.argv[1:]
framesdir, base, outname = os.path.abspath(args[0]), args[1], args[2]
outdir_species = args[3] if len(args) > 3 else "images/fish"

CELL_W, CELL_H = 110, 108
NFRAME = 6
CONTENT_W = 106.0

frames = []
for i in range(NFRAME):
    p = os.path.join(framesdir, "%s_f%d.png" % (base, i))
    frames.append(Image.open(p).convert("RGBA"))

# scale every frame by the same factor so all six stay consistent: use the
# WIDEST frame's content width as the reference
by_box = []
for im in frames:
    a = im.getchannel("A")
    box = a.getbbox()
    by_box.append(box)
ref_w = max(b[2] - b[0] for b in by_box)
scale = CONTENT_W / ref_w
print("content width %d px -> scale x%.3f" % (ref_w, scale))

sheet = Image.new("RGBA", (CELL_W * NFRAME, CELL_H), (0, 0, 0, 0))
for i, (im, box) in enumerate(zip(frames, by_box)):
    content = im.crop(box)
    w = max(1, round(content.width * scale))
    h = max(1, round(content.height * scale))
    content = content.resize((w, h), Image.LANCZOS)
    # kill sub-pixel alpha speckle (JPEG noise + silhouette fringe)
    arr = np.asarray(content).copy()
    arr[..., 3][arr[..., 3] < 18] = 0
    content = Image.fromarray(arr)
    if h > CELL_H:
        # crop round error overflow from the bottom
        content = content.crop((0, 0, w, CELL_H))
        h = CELL_H
    x = i * CELL_W + 2
    y = (CELL_H - h) // 2
    sheet.alpha_composite(content, (x, y))
    print("frame %d: content %dx%d at cell (%d,%d)" % (i, w, h, x - i * CELL_W, y))

left = sheet.transpose(Image.FLIP_LEFT_RIGHT)
# repo convention: _r faces RIGHT (nose right). The renderer orients the
# mesh nose to -Y which reads nose-LEFT on screen, so the mirrored copy is
# the right-facing one: swap the save targets (v0.21.1 fix). Sheets are
# palette-quantized for zip room (same as the turn sheets).


def save_quantized(img, path):
    q = img.quantize(colors=256, method=Image.Quantize.FASTOCTREE,
                     dither=Image.Dither.FLOYDSTEINBERG)
    q.save(path, optimize=True)


right_png = os.path.join(out_dir, outname + "_r.png")
left_png = os.path.join(out_dir, outname + "_l.png")
save_quantized(left.convert("RGBA"), right_png)
save_quantized(sheet.convert("RGBA"), left_png)
print("wrote", right_png, "and", left_png)
