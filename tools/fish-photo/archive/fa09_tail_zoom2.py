#!/usr/bin/env python3
"""FA09-T3c — micro-zoom renders of the two polygon #2 boundary regions.

Brief: /tmp/opencode/brief-fa09-t3c.md (FISH-ART-09, follow-up to T3a).
RENDER ONLY: two annotated 2x crops of polygon #2 boundaries so the
orchestrator can rule on the lower-left edge (the TOP edge is already
approved). No anatomy decisions, no polygon edits, no production file writes.

Reuses fa09_tail_grid.py verbatim for the input paths, the coordinate-
contract offset re-verification, and the 25/100 px grid + label style, and
fa09_tail_retrace_preview.py's approved-chain vertex list and green-overlay
literals. Reads the stored polygon #2 vertex list from polys.json (index 1).

Outputs (created fresh every run, PIL only, optimize=False; each 1000 px wide):
  tools/webgl/shots/FA09/fa09_tail_zoom2_top.png     500x300 src crop, 2x
                                                     nearest, center (380,690)
  tools/webgl/shots/FA09/fa09_tail_zoom2_bottom.png  500x300 src crop, 2x
                                                     nearest, center (270,1030)
  tools/webgl/shots/FA09/fa09_tail_zoom2.png         A stacked over B with
                                                     TOP / BOTTOM captions
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:                    # sibling-module import, script dir
    sys.path.insert(0, HERE)
import fa09_tail_grid as t2                # paths, offset check, grid style

OUT_DIR = t2.OUT_DIR
OUT_TOP = os.path.join(OUT_DIR, "fa09_tail_zoom2_top.png")
OUT_BOTTOM = os.path.join(OUT_DIR, "fa09_tail_zoom2_bottom.png")
OUT_STACK = os.path.join(OUT_DIR, "fa09_tail_zoom2.png")

# ---- overlay literals, brief FA09-T3c (pre-solved — do not tune) ------------
CROP_W, CROP_H = 500, 300                  # source-px crop size
ZOOM = 2                                   # nearest upscale factor
CROP_A = ("top", 380, 690)                 # panel label, src center (x, y)
CROP_B = ("bottom", 270, 1030)
CHAIN = [(200, 870), (235, 720), (300, 640), (390, 600),
         (470, 585), (545, 585), (558, 600)]           # approved top chain
STROKE_GREEN = (0, 255, 0, 255)
GREEN_PX = 3
DOT_R = 7
DOT_EDGE = (0, 64, 0, 255)
CAPTION_PX = 14
BAR_H = 20                                 # black caption strip above a panel


def label_font(px):
    try:
        return ImageFont.load_default(px)
    except TypeError:                       # older Pillow: fixed bitmap default
        return ImageFont.load_default()


def in_crop(p, x_lo, y_lo, x_hi, y_hi):
    return x_lo <= p[0] < x_hi and y_lo <= p[1] < y_hi


def render_crop(src, poly2, center_x, center_y):
    """2x nearest upscale of the CROP_W x CROP_H source crop centered at
    (center_x, center_y), with grid + labels in source coords, polygon #2
    outline red 2 px, and the approved chain (green line + dots) clipped to
    the crop — dots only at vertices that fall inside, the connecting line
    drawn through all transformed vertices so PIL crops it at the panel edge.
    Returns a CROP_W*ZOOM x CROP_H*ZOOM RGBA image."""
    x_lo = center_x - CROP_W // 2
    y_lo = center_y - CROP_H // 2
    x_hi, y_hi = x_lo + CROP_W, y_lo + CROP_H
    if x_lo < 0 or y_lo < 0 or x_hi > src.shape[1] or y_hi > src.shape[0]:
        raise SystemExit("FA09-T3c FAIL: crop center %d,%d puts the %dx%d crop "
                         "outside the %dx%d source"
                         % (center_x, center_y, CROP_W, CROP_H,
                            src.shape[1], src.shape[0]))

    crop = Image.fromarray(src[y_lo:y_hi, x_lo:x_hi]).convert("RGBA")
    zoom = crop.resize((CROP_W * ZOOM, CROP_H * ZOOM), Image.NEAREST)

    # overlay on a transparent RGBA layer (never on the photo: PIL ImageDraw
    # replaces alpha instead of blending — same rule as T2/T3a)
    ov = Image.new("RGBA", zoom.size, (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    t2.draw_grid_and_labels(dr, x_lo, y_lo, CROP_W * ZOOM, CROP_H * ZOOM, ZOOM)
    pts = [((p[0] - x_lo) * ZOOM, (p[1] - y_lo) * ZOOM) for p in poly2]
    dr.line(pts + [pts[0]], fill=t2.STROKE_RED, width=t2.STROKE_PX,
            joint="curve")
    cpts = [((p[0] - x_lo) * ZOOM, (p[1] - y_lo) * ZOOM) for p in CHAIN]
    dr.line(cpts, fill=STROKE_GREEN, width=GREEN_PX, joint="curve")
    for (sx, sy), (cx, cy) in zip(CHAIN, cpts):   # dots: inside vertices only
        if in_crop((sx, sy), x_lo, y_lo, x_hi, y_hi):
            dr.ellipse([cx - DOT_R, cy - DOT_R, cx + DOT_R, cy + DOT_R],
                       fill=STROKE_GREEN, outline=DOT_EDGE, width=2)
    return Image.alpha_composite(zoom, ov)


def captioned(panel, label):
    """Black BAR_H-px strip with the white 14px panel label above a panel."""
    img = Image.new("RGBA", (panel.width, BAR_H + panel.height), (0, 0, 0, 255))
    dr = ImageDraw.Draw(img)
    dr.text((4, 2), label, font=label_font(CAPTION_PX), fill=t2.LABEL_WHITE,
            stroke_width=1, stroke_fill=t2.LABEL_OUTLINE)
    img.alpha_composite(panel, dest=(0, BAR_H))
    return img


def main():
    src = np.asarray(Image.open(t2.SRC_JPG).convert("RGB"), np.uint8)
    cut_rgba = np.asarray(Image.open(t2.CUT_PNG), np.uint8)
    cut, a = cut_rgba[..., :3], cut_rgba[..., 3]
    t2.verify_offset(src, cut, a)                       # coordinate contract

    poly2 = json.load(open(t2.POLYS))[1]               # matte polygon #2
    px = [p[0] for p in poly2]
    if (min(px), max(px)) != (184, 733):
        raise SystemExit("FA09-T3c FAIL: polys.json[1] x-range is %d..%d, "
                         "expected the brief's 184..733" % (min(px), max(px)))

    top = render_crop(src, poly2, CROP_A[1], CROP_A[2]).convert("RGB")
    top.save(OUT_TOP, optimize=False)
    bottom = render_crop(src, poly2, CROP_B[1], CROP_B[2]).convert("RGB")
    bottom.save(OUT_BOTTOM, optimize=False)

    a_top = captioned(top.convert("RGBA"), "TOP")
    a_bot = captioned(bottom.convert("RGBA"), "BOTTOM")
    stack = Image.new("RGB", (a_top.width, a_top.height + a_bot.height),
                      (0, 0, 0))
    stack.paste(a_top.convert("RGB"), (0, 0))
    stack.paste(a_bot.convert("RGB"), (0, a_top.height))
    stack.save(OUT_STACK, optimize=False)

    # ---- self-checks on the written bytes --------------------------------
    for path in (OUT_TOP, OUT_BOTTOM, OUT_STACK):
        w = Image.open(path).width
        if w != 1000:
            raise SystemExit("FA09-T3c FAIL: %s width %d != 1000 px" % (path, w))
    n_top = sum(in_crop(p, CROP_A[1] - CROP_W // 2, CROP_A[2] - CROP_H // 2,
                         CROP_A[1] + CROP_W // 2, CROP_A[2] + CROP_H // 2)
                for p in CHAIN)
    n_bot = sum(in_crop(p, CROP_B[1] - CROP_W // 2, CROP_B[2] - CROP_H // 2,
                         CROP_B[1] + CROP_W // 2, CROP_B[2] + CROP_H // 2)
                for p in CHAIN)
    print("FA09-T3c crops A=%d,%d B=%d,%d chain_dots top=%d bottom=%d"
          % (CROP_A[1], CROP_A[2], CROP_B[1], CROP_B[2], n_top, n_bot))
    print("FA09-T3c ZOOM2 OK")


if __name__ == "__main__":
    main()
