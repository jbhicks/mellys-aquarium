#!/usr/bin/env python3
"""FA09-T3a — verification render of the orchestrator's re-trace polygon.

Brief: /tmp/opencode/brief-fa09-t3a.md (FISH-ART-09, follow-up to T2).
RENDER ONLY: draws the orchestrator's proposed fin-top-edge chain ON TOP of
the committed matte polygon #2 so the geometry can be approved BEFORE any
cutout re-bake. Changes NO production file, re-bakes NOTHING, edits no
polygon data.

Reuses fa09_tail_grid.py verbatim for input paths, the polygon store
location, the coordinate-contract offset re-verification, and the grid /
label overlay style.

Output (created fresh every run, PIL only, optimize=False):
  tools/webgl/shots/FA09/fa09_tail_retrace.png
    full source photo + 25 px (thin) and 100 px (bold, labeled) grid
    + polygon #2 CURRENT outline, red 2 px
    + the replacement chain, solid green 3 px, numbered green dot at each
      of the 7 vertices (white index labels 1..7)
    + the eviction strip — area inside the current polygon but outside the
      proposed replacement boundary, i.e. the rock strip between the old
      straight top edge and the new fin-top trace, filled translucent
      magenta.

The eviction strip is computed as (current polygon #2) AND NOT (replacement
polygon): the replacement ring = the 7 brief vertices (reversed, to follow
the stored ring direction) + the preserved remaining vertices of polygon #2,
exactly as the brief specifies ("keep every other vertex"; the existing
right edge continues from the chain end). The brief quotes the old straight
diagonal as (225,590)->(565,820); the committed polygon's replaced boundary
path is (510,575)->(238,580)->(184,870) and that is what the strip is
measured against — both are visible in the render (red under magenta).
"""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:                    # sibling-module import, script dir
    sys.path.insert(0, HERE)
import fa09_tail_grid as t2                # paths, offset check, grid style

OUT_PNG = os.path.join(t2.OUT_DIR, "fa09_tail_retrace.png")

# ---- overlay literals, brief FA09-T3a (pre-solved — do not tune) ------------
CHAIN = [(200, 870), (235, 720), (300, 640), (390, 600),
         (470, 585), (545, 585), (558, 600)]           # 7 vertices, src px
STROKE_GREEN = (0, 255, 0, 255)
GREEN_PX = 3
DOT_R = 7
DOT_EDGE = (0, 64, 0, 255)
FILL_MAGENTA = (255, 0, 255, 88)                       # eviction strip fill
CAPTION = "FA09-T3a  red = polygon #2 current | green = proposed fin-top " \
          "re-trace (old chord ~(225,590)-(565,820)) | magenta = strip the " \
          "fix evicts from the cutout"


def poly_mask(shape_hw, poly):
    """Boolean inside-mask of a src-coordinate polygon (full-frame raster,
    PIL polygon = scanline fill, deterministic)."""
    m = Image.new("L", (shape_hw[1], shape_hw[0]), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in poly], fill=255)
    return np.asarray(m, bool)


def main():
    src = np.asarray(Image.open(t2.SRC_JPG).convert("RGB"), np.uint8)
    cut_rgba = np.asarray(Image.open(t2.CUT_PNG), np.uint8)
    cut, a = cut_rgba[..., :3], cut_rgba[..., 3]
    t2.verify_offset(src, cut, a)                       # coordinate contract

    poly2 = json.load(open(t2.POLYS))[1]               # matte polygon #2
    px = [p[0] for p in poly2]
    py = [p[1] for p in poly2]
    if (min(px), max(px)) != (184, 733):
        raise SystemExit("FA09-T3a FAIL: polys.json[1] x-range is %d..%d, "
                         "expected the brief's 184..733" % (min(px), max(px)))
    # The brief keeps the three non-replaced vertices of polygon #2; assert the
    # exact stored values the replacement ring is built from.
    preserved = [[355, 1194], [733, 1140], [700, 820]]
    if [list(p) for p in poly2[3:]] != preserved:
        raise SystemExit("FA09-T3a FAIL: polys.json[1] tail vertices changed: "
                         "%s, expected %s" % (poly2[3:], preserved))

    h, w = src.shape[:2]
    # Replacement ring: brief chain (reversed to follow the stored ring
    # direction: leftmost-top vertex -> along fin top -> right-edge start)
    # + preserved remaining vertices, closed.
    repl = list(reversed(CHAIN)) + preserved
    old_m = poly_mask((h, w), poly2)
    new_m = poly_mask((h, w), repl)
    evict = old_m & ~new_m
    n_evict = int(evict.sum())
    if n_evict == 0:
        raise SystemExit("FA09-T3a FAIL: eviction strip is empty — chain does "
                         "not cut inside the current polygon")

    # ---- compose on a transparent RGBA layer (same z-order rule as T2) ------
    full = Image.fromarray(src).convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    ev_img = Image.fromarray(np.where(evict[..., None], np.array(FILL_MAGENTA, np.uint8),
                                      np.array((0, 0, 0, 0), np.uint8))
                             .astype(np.uint8).reshape(h, w, 4))
    ov.alpha_composite(ev_img)
    t2.draw_grid_and_labels(dr, 0, 0, w, h, 1)         # 25/100 px grid + labels
    dr.line([tuple(p) for p in poly2] + [tuple(poly2[0])],
            fill=t2.STROKE_RED, width=t2.STROKE_PX, joint="curve")
    dr.line([tuple(p) for p in CHAIN], fill=STROKE_GREEN, width=GREEN_PX,
            joint="curve")
    fnt = t2.label_font()
    for i, (x, y) in enumerate(CHAIN, start=1):        # numbered green dots
        dr.ellipse([x - DOT_R, y - DOT_R, x + DOT_R, y + DOT_R],
                   fill=STROKE_GREEN, outline=DOT_EDGE, width=2)
        lx, ly = min(x + DOT_R + 3, w - 24), max(y - DOT_R - 12, 1)
        dr.text((lx, ly), str(i), font=fnt, fill=t2.LABEL_WHITE,
                stroke_width=1, stroke_fill=t2.LABEL_OUTLINE)
    dr.text((4, 4), CAPTION, font=fnt, fill=t2.LABEL_WHITE,
            stroke_width=1, stroke_fill=t2.LABEL_OUTLINE)
    Image.alpha_composite(full, ov).convert("RGB").save(OUT_PNG, optimize=False)

    # ---- self-checks on the written bytes ------------------------------------
    out = Image.open(OUT_PNG)
    if out.width < 900:
        raise SystemExit("FA09-T3a FAIL: output width %d < 900 px" % out.width)
    print("FA09-T3a eviction_px=%d chain=%s" % (n_evict, CHAIN))
    print("FA09-T3a RETRACE PREVIEW OK")


if __name__ == "__main__":
    main()
