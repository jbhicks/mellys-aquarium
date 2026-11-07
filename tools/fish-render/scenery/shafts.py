"""Drifting light shafts for the water column (v0.24.0).

The reef's own shafts are baked into the background, so they never move.
The original's moved with the water, and moving light is most of what makes
a still frame feel alive.

Rather than re-rendering the background (which costs a frame's worth of
work every few seconds), the shafts are drawn as compositor sprites that
drift on their own. One PNG holds three cells of the same soft, slightly
leaning wedge: bright, dim and empty (the empty cell is used at night,
when there is no sun to make a shaft).

Usage: python tools/fish-render/scenery/shafts.py
Writes images/scenery/shafts.png (570x560, RGBA).
"""
import os

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
OUT = os.path.join(ROOT, "images", "scenery", "shafts.png")

CELL_W, CELL_H = 260, 760
ALPHAS = [0.13, 0.07, 0.0]
SS = 2


def cell(alpha):
    w, h = CELL_W * SS, CELL_H * SS
    ys, xs = np.mgrid[0:h, 0:w]
    cx = (w - 1) / 2.0
    # the shaft leans: its centre drifts right as it goes down
    lean = (ys / (h - 1.0)) * 0.14 * w
    # wide at the top (it comes from the surface) and tapering with depth
    halfw = (w * 0.42) * (1.0 - 0.42 * (ys / (h - 1.0)))
    u = (xs - cx - lean) / halfw
    # soft-edged wedge: 1 at the centre, 0 at the edges
    prof = np.clip(1.0 - u * u, 0.0, 1.0) ** 1.4
    # fades out with depth; the top of the sprite sits above the frame, so
    # the beam never shows an edge where it enters the picture
    vfade = np.clip(1.0 - (ys / (h - 1.0)) ** 1.25, 0.0, 1.0)
    a = prof * vfade * alpha
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[..., 0] = 236
    rgb[..., 1] = 248
    rgb[..., 2] = 255
    out = np.dstack([rgb, a * 255.0]).astype(np.uint8)
    return Image.fromarray(out).resize((CELL_W, CELL_H), Image.LANCZOS)


def main():
    sheet = Image.new("RGBA", (CELL_W * len(ALPHAS), CELL_H), (0, 0, 0, 0))
    for i, a in enumerate(ALPHAS):
        sheet.alpha_composite(cell(a), (i * CELL_W, 0))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sheet.save(OUT, optimize=True)
    print("wrote", OUT, sheet.size, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
