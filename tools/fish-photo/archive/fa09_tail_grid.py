#!/usr/bin/env python3
"""FA09-T2 — fine-grid coordinate overlay of the ribbon-wrasse tail rock wedge.

Brief: /tmp/opencode/brief-fa09-t2.md (docs/stories/fish-anatomy-and-art.md
FISH-ART-09, follow-up to T1). Image generation ONLY: no anatomy decisions,
no polygon edits. Renders the committed T1 evidence (same input paths, same
matte polygon #2, same cutout-offset re-verification) under a pixel
coordinate grid so the orchestrator can pick exact re-trace vertices.

Coordinate contract is inherited verbatim from fa09_tail_diag.py: the polys
JSON is in src-JPG pixel space, and the tight-crop cutout `cut/flame_angel.png`
maps to src at (OX, OY); the translation is re-verified at every run.

Outputs (created fresh every run, PIL only, optimize=False):
  tools/webgl/shots/FA09/fa09_tail_grid.png        full photo + 25/100 px grid
  tools/webgl/shots/FA09/fa09_tail_grid_zoom.png   2x nearest crop around the
                                                   centroid of polygon #2
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC_JPG = os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.jpg")
POLYS = os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.polys.json")
CUT_PNG = os.path.join(ROOT, "tools", "fish-photo", "cut", "flame_angel.png")
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "FA09")
OUT_PNG = os.path.join(OUT_DIR, "fa09_tail_grid.png")
OUT_ZOOM = os.path.join(OUT_DIR, "fa09_tail_grid_zoom.png")

OX, OY = 181, 144          # measured cutout-in-src translation (verified below)
ALPHA_OPAQUE = 160         # pipeline literal, cutout_subject.py L113

# ---- overlay literals, brief FA09-T2 (pre-solved — do not tune) ------------
GRID_MINOR = (0x00, 0xE5, 0xFF, 0x40)   # #00e5ff40, every 25 px
GRID_MAJOR = (0x00, 0xE5, 0xFF, 0xFF)   # #00e5ff,    every 100 px
GRID_STEP = 25
MAJOR_STEP = 100
LINE_PX = 1
LABEL_PX = 10
LABEL_WHITE = (255, 255, 255, 255)
LABEL_OUTLINE = (0, 0, 0, 255)
STROKE_RED = (255, 0, 0, 255)
STROKE_PX = 2
WEDGE_YELLOW = (255, 255, 0, 77)        # translucent fill of the T1 wedge region
CROP_PX = 300                            # source-px crop side for the zoom
ZOOM = 2


def verify_offset(src, cut, a):
    """Sampled opaque cut pixels must be byte-exact src RGB at (OX, OY)."""
    ys, xs = np.nonzero(a > ALPHA_OPAQUE)
    rng = np.random.default_rng(1)
    idx = rng.choice(ys.size, min(20000, ys.size), replace=False)
    cy, cx = ys[idx], xs[idx]
    got = cut[cy, cx]
    want = src[cy + OY, cx + OX]
    frac = float((got == want).all(axis=1).mean())
    if frac < 0.999:
        raise SystemExit("FA09-T2 FAIL: cut/src translation mismatch "
                         "(frac_exact=%.4f); offset %d,%d is stale" % (frac, OX, OY))
    return frac


def centroid(pts):
    """Area-weighted polygon centroid (shoelace); falls back to vertex mean."""
    n = len(pts)
    twice_area = 0.0
    sx = sy = 0.0
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        cr = x0 * y1 - x1 * y0
        twice_area += cr
        sx += (x0 + x1) * cr
        sy += (y0 + y1) * cr
    if abs(twice_area) < 1e-9:
        return (sum(p[0] for p in pts) / float(n), sum(p[1] for p in pts) / float(n))
    return (sx / (3.0 * twice_area), sy / (3.0 * twice_area))


def label_font():
    try:
        return ImageFont.load_default(LABEL_PX)
    except TypeError:            # older Pillow: fixed 10-px bitmap default
        return ImageFont.load_default()


def draw_grid_and_labels(dr, x_lo, y_lo, w, h, scale):
    """Grid lines every 25/100 px in SOURCE coords over the canvas showing the
    source window that starts at (x_lo, y_lo) and is (w, h) canvas px, i.e.
    upscale factor `scale` (1 for the full photo, 2 for the zoom crop). Labels
    carry SOURCE coordinates and sit on the top and left edges. Major lines are
    drawn last so they win every 100th column."""
    x_hi = x_lo + int(np.ceil(w / float(scale)))          # exclusive bound
    y_hi = y_lo + int(np.ceil(h / float(scale)))
    for minor in (True, False):
        col = GRID_MINOR if minor else GRID_MAJOR
        every = GRID_STEP if minor else MAJOR_STEP
        for x in range(-(-x_lo // every) * every, x_hi, every):
            gx = (x - x_lo) * scale
            dr.line([(gx, 0), (gx, h - 1)], fill=col, width=LINE_PX)
        for y in range(-(-y_lo // every) * every, y_hi, every):
            gy = (y - y_lo) * scale
            dr.line([(0, gy), (w - 1, gy)], fill=col, width=LINE_PX)
    fnt = label_font()
    for x in range(-(-x_lo // MAJOR_STEP) * MAJOR_STEP, x_hi, MAJOR_STEP):
        if x == x_lo:
            continue
        dr.text(((x - x_lo) * scale + 2, 1), str(x), font=fnt, fill=LABEL_WHITE,
                 stroke_width=1, stroke_fill=LABEL_OUTLINE)
    for y in range(-(-y_lo // MAJOR_STEP) * MAJOR_STEP, y_hi, MAJOR_STEP):
        if y == y_lo:
            continue
        dr.text((1, (y - y_lo) * scale + 1), str(y), font=fnt, fill=LABEL_WHITE,
                 stroke_width=1, stroke_fill=LABEL_OUTLINE)


def paint(dr, wedge, poly2, x_lo, y_lo, w, h, scale):
    """Draws the whole overlay on a TRANSPARENT RGBA layer (never on the photo:
    PIL ImageDraw replaces alpha instead of blending). Z-order: wedge, grid,
    labels, polygon stroke last so the re-trace target stays on top."""
    x0, y0, x1, y1 = wedge
    dr.rectangle([(x0 - x_lo) * scale, (y0 - y_lo) * scale,
                  (x1 - x_lo) * scale, (y1 - y_lo) * scale], fill=WEDGE_YELLOW)
    draw_grid_and_labels(dr, x_lo, y_lo, w, h, scale)
    pts = [((p[0] - x_lo) * scale, (p[1] - y_lo) * scale) for p in poly2]
    dr.line(pts + [pts[0]], fill=STROKE_RED, width=STROKE_PX * scale, joint="curve")


def main():
    src = np.asarray(Image.open(SRC_JPG).convert("RGB"), np.uint8)
    cut_rgba = np.asarray(Image.open(CUT_PNG), np.uint8)
    cut, a = cut_rgba[..., :3], cut_rgba[..., 3]
    verify_offset(src, cut, a)

    poly2 = json.load(open(POLYS))[1]   # matte polygon #2 (src x 184-733)
    px = [p[0] for p in poly2]
    py = [p[1] for p in poly2]
    if (min(px), max(px)) != (184, 733):
        raise SystemExit("FA09-T2 FAIL: polys.json[1] x-range is %d..%d, "
                         "expected the brief's 184..733" % (min(px), max(px)))

    # Rock-wedge region as identified by the T1 harness: polygon #2 bbox, clamped.
    x0, x1 = max(0, min(px)), min(src.shape[1] - 1, max(px))
    y0, y1 = max(0, min(py)), min(src.shape[0] - 1, max(py))
    cx, cy = centroid(poly2)

    # ---- Output A: full source photo + grid + wedge + polygon #2 stroke ----
    full = Image.fromarray(src).convert("RGBA")
    ov = Image.new("RGBA", full.size, (0, 0, 0, 0))
    paint(ImageDraw.Draw(ov), (x0, y0, x1, y1), poly2, 0, 0, full.width, full.height, 1)
    Image.alpha_composite(full, ov).convert("RGB").save(OUT_PNG, optimize=False)

    # ---- Output B: 2x nearest upscale of the 300x300 crop around centroid --
    half = CROP_PX // 2
    gx0 = min(max(0, int(round(cx)) - half), src.shape[1] - CROP_PX)
    gy0 = min(max(0, int(round(cy)) - half), src.shape[0] - CROP_PX)
    crop = Image.fromarray(src[gy0:gy0 + CROP_PX, gx0:gx0 + CROP_PX]).convert("RGBA")
    zoom = crop.resize((CROP_PX * ZOOM, CROP_PX * ZOOM), Image.NEAREST)
    zov = Image.new("RGBA", zoom.size, (0, 0, 0, 0))
    paint(ImageDraw.Draw(zov), (x0, y0, x1, y1), poly2, gx0, gy0,
          CROP_PX * ZOOM, CROP_PX * ZOOM, ZOOM)
    Image.alpha_composite(zoom, zov).convert("RGB").save(OUT_ZOOM, optimize=False)

    print("FA09-T2 crop=%d,%d centroid=%.1f,%.1f" % (gx0, gy0, cx, cy))
    print("FA09-T2 GRID OK")


if __name__ == "__main__":
    main()
