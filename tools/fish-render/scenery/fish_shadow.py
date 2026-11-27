"""Fish shadows for the sand floor (v0.23.0).

The reef is lit from almost overhead, so every fish throws a soft shadow
onto the sand below it. Without that cue the fish read as stickers pasted
on top of the background; with it they sit in the water.

One PNG holds five cells with the same shape and five alpha levels, so the
engine can fade the shadow as the fish rises (higher fish -> softer, wider
shadow) without extra bitmaps:

    cell 0  alpha 0.20  (fish close to the sand)
    cell 1  alpha 0.14
    cell 2  alpha 0.09
    cell 3  alpha 0.05  (fish high in the water)
    cell 4  alpha 0.015 (night: no sun, so barely any shadow at all)

Usage: python tools/fish-render/scenery/fish_shadow.py
Writes images/scenery/fish_shadow.png (980x114, RGBA).
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "images", "scenery", "fish_shadow.png")

CELL_W, CELL_H = 130, 48
SMALL_W, SMALL_H = 130, 48
BIG_W, BIG_H = 196, 66
ALPHAS = [0.20, 0.14, 0.09, 0.05, 0.015]
SS = 3  # supersample, then downscale for a soft edge


def cell(alpha, w, h):
    W, H = w * SS, h * SS
    ys, xs = np.mgrid[0:H, 0:W]
    cx, cy = (W - 1) / 2.0, (H - 1) / 2.0
    # slightly squashed ellipse, 2.6:1, with a soft quadratic falloff
    r = np.sqrt(((xs - cx) / (W * 0.46)) ** 2 + ((ys - cy) / (H * 0.44)) ** 2)
    a = np.clip(1.0 - r * r, 0.0, 1.0) ** 1.6
    a = a * alpha
    rgb = np.zeros((H, W, 3), np.float32)
    rgb[..., 2] = 35  # a touch of blue: shadows in water are not black
    out = np.dstack([rgb, a * 255.0]).astype(np.uint8)
    im = Image.fromarray(out)
    return im.resize((w, h), Image.LANCZOS)


def strip(w, h):
    im = Image.new("RGBA", (w * len(ALPHAS), h), (0, 0, 0, 0))
    for i, a in enumerate(ALPHAS):
        im.alpha_composite(cell(a, w, h), (i * w, 0))
    return im


def main():
    # row 0: small fish, row 1: big fish. The engine picks the row by the
    # fish's width, so the shadow scales with the animal casting it.
    small = strip(SMALL_W, SMALL_H)
    big = strip(BIG_W, BIG_H)
    sheet = Image.new("RGBA", (max(small.size[0], big.size[0]),
                               small.size[1] + big.size[1]), (0, 0, 0, 0))
    sheet.alpha_composite(small, (0, 0))
    sheet.alpha_composite(big, (0, small.size[1]))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, sheet.size, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
