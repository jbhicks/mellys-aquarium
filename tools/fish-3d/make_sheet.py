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

def mirror_each(img, n):
    """Mirror every frame in place, preserving frame order.

    A whole-sheet FLIP_LEFT_RIGHT also reverses the cell order; for a swim
    cycle that plays the tail wave backwards (v0.21.1).
    """
    w, h = img.size
    cw = w // n
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(n):
        cell = img.crop((i * cw, 0, (i + 1) * cw, h))
        out.paste(cell.transpose(Image.FLIP_LEFT_RIGHT), (i * cw, 0))
    return out


# The renderer orients the mesh nose-LEFT. Repo convention: _r faces RIGHT
# (nose right), so _r is the per-frame mirror; _l is the render as-is.
# Keep swim sheets RGBA (not palette) so both facings have the same color
# quality; the turn sheets are the only ones quantized.
right_png = os.path.join(outdir_species, outname + "_r.png")
left_png = os.path.join(outdir_species, outname + "_l.png")
mirror_each(sheet, NFRAME).save(right_png, optimize=True)
sheet.save(left_png, optimize=True)
print("wrote", right_png, "and", left_png)
