"""Fish shadows for the sand floor (v0.23.0).

The reef is lit from almost overhead, so every fish throws a soft shadow
onto the sand below it. Without that cue the fish read as stickers pasted
on top of the background; with it they sit in the water.

One PNG holds four cells with the same shape and four alpha levels, so the
engine can fade the shadow as the fish rises (higher fish -> softer, wider
shadow) without extra bitmaps:

    cell 0  alpha 0.62  (fish close to the sand)
    cell 1  alpha 0.44
    cell 2  alpha 0.30
    cell 3  alpha 0.16  (fish high in the water)
    cell 4  alpha 0.04  (night: no sun, so barely any shadow at all)

Usage: python tools/fish-render/scenery/fish_shadow.py
Writes images/scenery/fish_shadow.png (440x44, RGBA).
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "images", "scenery", "fish_shadow.png")

CELL_W, CELL_H = 130, 48
ALPHAS = [0.62, 0.44, 0.30, 0.16, 0.04]
SS = 3  # supersample, then downscale for a soft edge


def cell(alpha):
    w, h = CELL_W * SS, CELL_H * SS
    ys, xs = np.mgrid[0:h, 0:w]
    cx, cy = (w - 1) / 2.0, (h - 1) / 2.0
    # slightly squashed ellipse, 2.6:1, with a soft quadratic falloff
    r = np.sqrt(((xs - cx) / (w * 0.46)) ** 2 + ((ys - cy) / (h * 0.44)) ** 2)
    a = np.clip(1.0 - r * r, 0.0, 1.0) ** 1.6
    a = a * alpha
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[..., 2] = 26  # a touch of blue: shadows in water are not black
    out = np.dstack([rgb, a * 255.0]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA")
    return im.resize((CELL_W, CELL_H), Image.LANCZOS)


def main():
    sheet = Image.new("RGBA", (CELL_W * len(ALPHAS), CELL_H), (0, 0, 0, 0))
    for i, a in enumerate(ALPHAS):
        sheet.alpha_composite(cell(a), (i * CELL_W, 0))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, sheet.size, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
