#!/usr/bin/env python3
"""ceiling_band_pil.py - top-band hue of already-shot PNG frames (static pixels, no browser).

The ceiling-hue law numbers (V-70 regime) were taken from the LIVE page by
pilot/ceiling_hue_probe.py. This script is the pixel arm on frozen frames: it reads the same
band the probe reads (top 50 rows of a 1280x800 frame), mean-converts RGB to HSV, and prints
hue/sat so a shipped frame can be quoted WITHOUT touching a running tank. No writes, no page.
"""
import colorsys
import sys

from PIL import Image

ROWS = 50


def band_stats(path):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    px = im.load()
    rs = gs = bs = 0
    n = 0
    for y in range(min(ROWS, h)):
        for x in range(0, w, 4):  # stride 4: 320 columns per row, sub-MHz cost
            r, g, b = px[x, y]
            rs += r
            gs += g
            bs += b
            n += 1
    R, G, B = rs / n, gs / n, bs / n
    hh, ss, vv = colorsys.rgb_to_hsv(R / 255.0, G / 255.0, B / 255.0)
    return R, G, B, hh * 360.0, ss, vv


def main():
    for path in sys.argv[1:]:
        R, G, B, hue, sat, val = band_stats(path)
        print("%-44s rows 0-%d mean RGB %6.1f %6.1f %6.1f  hue %5.1f  sat %.3f  luma %.1f"
              % (path.split("/")[-1], ROWS - 1, R, G, B, hue, sat, 0.2126 * R + 0.7152 * G + 0.0722 * B))
    print("CEILING-BAND DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
