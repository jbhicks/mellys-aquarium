"""Repair the yellow tang turn sheet's chroma bleed.

The turn poses are rendered by rotating the sculpt, which exposes fin
polygons whose UVs fall outside the skin islands and sample the magenta
chroma background. Those fins come out solid magenta (about 4.5k opaque
pixels), so a 0.21 s turn flashes pink.

This is a colour-only repair: every magenta/red-orange pixel is hue-shifted
to the fin yellow while keeping its saturation, value and alpha, so the fin
shading and silhouette survive. The swim sheets are untouched.

Usage: python tools/fish-3d/fix_tang_turn.py [species]
Default species is yellow_tang; both _r and _l sheets are processed.
"""
import os
import sys

import colorsys
from PIL import Image

sp = sys.argv[1] if len(sys.argv) > 1 else "yellow_tang"

# Fin yellow, matching the body's dominant hue.
FIN_HUE = 48.0 / 360.0


def fix(path):
    im = Image.open(path).convert("RGBA")
    px = im.load()
    n = 0
    for y in range(im.size[1]):
        for x in range(im.size[0]):
            r, g, b, a = px[x, y]
            if a == 0:
                continue
            h, s, v = colorsys.rgb_to_hsv(r / 255.0, g / 255.0, b / 255.0)
            deg = h * 360.0
            # magenta (fins) plus the salmon anti-aliased edge; the body's
            # yellow (about 48 deg) and the dark pupil are outside the range
            if (deg >= 300.0 or (deg <= 20.0 and s > 0.35)) and s > 0.20 and v > 0.10:
                nr, ng, nb = colorsys.hsv_to_rgb(FIN_HUE, min(s, 0.92), v)
                px[x, y] = (int(nr * 255), int(ng * 255), int(nb * 255), a)
                n += 1
    q = im.quantize(
        colors=256, method=Image.Quantize.FASTOCTREE,
        dither=Image.Dither.FLOYDSTEINBERG)
    q.save(path, optimize=True)
    print("%s: recolored %d px, %d bytes" % (path, n, os.path.getsize(path)))


for facing in ("r", "l"):
    p = os.path.join("images", "fish", "turn_%s_%s.png" % (sp, facing))
    if os.path.isfile(p):
        fix(p)
    else:
        print("missing", p)
