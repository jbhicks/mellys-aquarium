#!/usr/bin/env python3
"""FA09-T3b — approval render of the orchestrator's FINAL replacement loop.

Brief: /tmp/opencode/brief-fa09-t3b.md (FISH-ART-09, follow-up to T3a).
RENDER ONLY: draws the orchestrator's FINAL proposed 14-vertex replacement
loop for matte polygon #2 ON TOP of the committed polygon so the geometry can
be approved BEFORE any re-cut/re-bake. Changes NO production file, re-bakes
NOTHING, edits no polygon data (polys.json, cutouts and sheets are read-only
inputs here).

Reuses fa09_tail_grid.py for input paths, the polygon store location, the
coordinate-contract offset re-verification and the grid / label overlay
style, and fa09_tail_retrace_preview.py's poly_mask + preserved-vertex guard
pattern (strengthened: the whole stored loop must match the 6-vertex current
loop the brief names, else hard-fail).

The FINAL loop (brief FA09-T3b, same winding/order as the stored loop) replaces
the single top vertex (238,580) with the approved fin-top arc and the straight
(184,870)->(355,1194) edge with the fin-bottom arc through five new points,
evicting BOTH the top rock strip and the bottom-left dark wedge.

Output (created fresh every run, PIL rasterisation, optimize=False):
  tools/webgl/shots/FA09/fa09_tail_final.png
    full source photo + 25 px (thin) and 100 px (bold, labeled) grid
    + polygon #2 CURRENT outline, red 2 px
    + FINAL loop outline, green 3 px, white numbered labels 1..14 at vertices
    + EVICTED region (current AND NOT final), translucent magenta
    + ADDED region (final AND NOT current; expected empty, area printed anyway),
      translucent cyan
stdout: eviction area in px^2 and as % of the current polygon area.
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

OUT_PNG = os.path.join(t2.OUT_DIR, "fa09_tail_final.png")

# ---- overlay literals, brief FA09-T3b (pre-solved — do not tune) ------------
CURRENT = [[510, 575], [238, 580], [184, 870],
           [355, 1194], [733, 1140], [700, 820]]          # stored loop #2
FINAL = [(510, 575), (470, 585), (390, 600), (300, 640), (235, 720),
         (184, 870), (225, 905), (280, 960), (330, 1020), (368, 1090),
         (352, 1150), (355, 1194), (733, 1140), (700, 820)]   # 14 vertices
STROKE_GREEN = (0, 255, 0, 255)
GREEN_PX = 3
DOT_R = 7
DOT_EDGE = (0, 64, 0, 255)
FILL_MAGENTA = (255, 0, 255, 88)             # evicted (current AND NOT final)
FILL_CYAN = (0, 229, 255, 88)                # added (final AND NOT current)
CAPTION = "FA09-T3b  red = polygon #2 current | green = FINAL loop (14 pts) | " \
          "magenta = evicted top strip + bottom-left wedge | cyan = added " \
          "(expected none)"


def poly_mask(shape_hw, poly):
    """Boolean inside-mask of a src-coordinate polygon (full-frame raster,
    PIL polygon = scanline fill, deterministic)."""
    m = Image.new("L", (shape_hw[1], shape_hw[0]), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in poly], fill=255)
    return np.asarray(m, bool)


def fill_img(mask, rgba):
    """RGBA raster of a boolean mask painted in one translucent colour."""
    h, w = mask.shape
    out = np.zeros((h, w, 4), np.uint8)
    out[mask] = np.array(rgba, np.uint8)
    return Image.fromarray(out, "RGBA")


def main():
    src = np.asarray(Image.open(t2.SRC_JPG).convert("RGB"), np.uint8)
    cut_rgba = np.asarray(Image.open(t2.CUT_PNG), np.uint8)
    cut, a = cut_rgba[..., :3], cut_rgba[..., 3]
    t2.verify_offset(src, cut, a)                       # coordinate contract

    poly2 = json.load(open(t2.POLYS))[1]               # matte polygon #2
    # Guard: the FINAL loop is defined as an edit of THIS exact 6-vertex loop.
    if [list(p) for p in poly2] != CURRENT:
        raise SystemExit("FA09-T3b FAIL: polys.json[1] is %s, expected the "
                         "brief's current loop %s" % (poly2, CURRENT))
    if len(FINAL) != 14:
        raise SystemExit("FA09-T3b FAIL: FINAL loop has %d vertices, expected "
                         "14" % len(FINAL))

    h, w = src.shape[:2]
    old_m = poly_mask((h, w), poly2)
    new_m = poly_mask((h, w), FINAL)
    evict = old_m & ~new_m
    added = new_m & ~old_m
    n_old = int(old_m.sum())
    n_evict = int(evict.sum())
    n_added = int(added.sum())
    if n_old == 0:
        raise SystemExit("FA09-T3b FAIL: current polygon rasterised empty")
    if n_evict == 0:
        raise SystemExit("FA09-T3b FAIL: eviction region is empty — FINAL loop "
                         "does not cut inside the current polygon")

    # ---- compose on a transparent RGBA layer (same z-order rule as T2/T3a) --
    full = Image.fromarray(src).convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ov.alpha_composite(fill_img(evict, FILL_MAGENTA))
    ov.alpha_composite(fill_img(added, FILL_CYAN))
    dr = ImageDraw.Draw(ov)
    t2.draw_grid_and_labels(dr, 0, 0, w, h, 1)         # 25/100 px grid + labels
    dr.line([tuple(p) for p in poly2] + [tuple(poly2[0])],
            fill=t2.STROKE_RED, width=t2.STROKE_PX, joint="curve")
    dr.line([tuple(p) for p in FINAL] + [tuple(FINAL[0])],
            fill=STROKE_GREEN, width=GREEN_PX, joint="curve")
    fnt = t2.label_font()
    for i, (x, y) in enumerate(FINAL, start=1):        # numbered white labels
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
        raise SystemExit("FA09-T3b FAIL: output width %d < 900 px" % out.width)
    print("FA09-T3b current_px=%d final_px=%d" % (n_old, int(new_m.sum())))
    print("FA09-T3b eviction_px2=%d eviction_pct_of_current=%.2f" %
          (n_evict, 100.0 * n_evict / n_old))
    print("FA09-T3b added_px2=%d (expected 0 = FINAL loop inside current)" % n_added)
    print("FA09-T3b FINAL PREVIEW OK")


if __name__ == "__main__":
    main()
