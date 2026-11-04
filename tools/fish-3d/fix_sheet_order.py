"""One-time repair (v0.21.1b): rebuild every _r sheet as a PER-FRAME mirror
of its _l sheet.

The sheet makers used a whole-sheet FLIP_LEFT_RIGHT, which mirrors each cell
but also reverses the cell order. For the 6-frame swim cycle that plays the
tail wave backwards; for the 3-frame turn sheet it runs the yaw poses
85/58/28 instead of 28/58/85, so the turn widens instead of narrowing.

`_l` is the renderer's own output (nose-left, frame order 0..N), so the
correct `_r` is `_l` with each cell mirrored in place.

Usage: python tools/fish-3d/fix_sheet_order.py
"""
import glob
import os

from PIL import Image


def mirror_each(img, n):
    w, h = img.size
    cw = w // n
    out = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for i in range(n):
        cell = img.crop((i * cw, 0, (i + 1) * cw, h))
        out.paste(cell.transpose(Image.FLIP_LEFT_RIGHT), (i * cw, 0))
    return out


fixed = 0
for r in sorted(glob.glob("images/fish/*_r.png")):
    l = r[: -len("_r.png")] + "_l.png"
    if not os.path.exists(l):
        continue
    name = os.path.basename(r)
    n = 3 if name.startswith("turn_") else 6
    src = Image.open(l).convert("RGBA")
    if src.size[0] % n != 0:
        print("SKIP", name, "width", src.size[0], "not divisible by", n)
        continue
    out = mirror_each(src, n)
    if n == 3:
        # turn sheets stay palette-quantized (both facings ship that way)
        out = out.quantize(colors=256, method=Image.Quantize.FASTOCTREE,
                           dither=Image.Dither.FLOYDSTEINBERG)
    # swim sheets stay RGBA so _r and _l have identical color quality
    out.save(r, optimize=True)
    fixed += 1
    print("rebuilt", name, "from", os.path.basename(l), "(%d frames)" % n)

print("done,", fixed, "sheets")
