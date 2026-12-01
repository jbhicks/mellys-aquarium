#!/usr/bin/env python3
"""FA09-T1 — flame_angel tail-zone diagnostic overlay (READ-ONLY evidence).

Brief: /tmp/opencode/brief-fa09-t1.md (docs/stories/fish-anatomy-and-art.md
FISH-ART-09). Produces the picture the orchestrator picks the polygon
re-trace fix from; changes nothing except its own two output files.

Outputs (created fresh every run):
  tools/webgl/shots/FA09/fa09_tail_diag.png   2-row 0.5x composite
  tools/webgl/shots/FA09/fa09_tail_diag.json  the measured numbers

Coordinate contract: the polys JSON is in src-JPG pixel space. The cutout
`cut/flame_angel.png` is a TIGHT CROP of the same JPG with no scaling
(cutout_subject.py L104-111): cut(x,y) == src(x+OX, y+OY). The offset was
measured 2026-11-29 by quarter-res masked-SSD FFT search plus full-res
refinement: 100% of 40k sampled opaque cut pixels are byte-exact JPG RGB
at (181, 144). The script RE-VERIFIES that translation at every run and
hard-fails (exit 1) if the bytes no longer agree, so a stale constant can
never silently misalign the evidence.

Heuristics below are the brief's literals — do not tune.
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SRC_JPG = os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.jpg")
POLYS = os.path.join(ROOT, "tools", "fish-photo", "src", "flame_angel_maerz.polys.json")
CUT_PNG = os.path.join(ROOT, "tools", "fish-photo", "cut", "flame_angel.png")
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "FA09")
OUT_PNG = os.path.join(OUT_DIR, "fa09_tail_diag.png")
OUT_JSON = os.path.join(OUT_DIR, "fa09_tail_diag.json")

OX, OY = 181, 144          # measured cutout-in-src translation (verified below)
ALPHA_OPAQUE = 160         # pipeline literal, cutout_subject.py L113
MAGENTA = np.array([255, 0, 255], np.float64)
SCALE = 0.5                # composite scale factor
LINE_PX = 2                # polygon outline width, brief literal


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
        raise SystemExit("FA09-DIAG FAIL: cut/src translation mismatch "
                         "(frac_exact=%.4f); offset %d,%d is stale" % (frac, OX, OY))
    return frac


def main():
    src = np.asarray(Image.open(SRC_JPG).convert("RGB"), np.uint8)
    cut_rgba = np.asarray(Image.open(CUT_PNG), np.uint8)
    cut, a = cut_rgba[..., :3], cut_rgba[..., 3]
    verify_offset(src, cut, a)

    poly2 = json.load(open(POLYS))[1]   # matte polygon #2 (src x 184-733)
    px = [p[0] for p in poly2]
    py = [p[1] for p in poly2]
    if (min(px), max(px)) != (184, 733):
        raise SystemExit("FA09-DIAG FAIL: polys.json[1] x-range is %d..%d, "
                         "expected the brief's 184..733" % (min(px), max(px)))

    # Tail region: src x 184..733, full y-range polygon #2 covers, clamped.
    x0, x1 = max(0, min(px)), min(src.shape[1] - 1, max(px))
    y0, y1 = max(0, min(py)), min(src.shape[0] - 1, max(py))
    rw, rh = x1 - x0 + 1, y1 - y0 + 1

    # ---- stats in the region (src coords; cut px = same coords minus offset)
    src_reg = src[y0:y1 + 1, x0:x1 + 1].astype(np.float64)
    cx0, cx1 = x0 - OX, x1 - OX                      # region in cut coords
    cy0, cy1 = y0 - OY, y1 - OY
    if cx0 < 0 or cy0 < 0 or cx1 > cut.shape[1] - 1 or cy1 > cut.shape[0] - 1:
        raise SystemExit("FA09-DIAG FAIL: mapped region leaves cutout canvas")
    cut_reg = cut[cy0:cy1 + 1, cx0:cx1 + 1].astype(np.float64)
    a_reg = a[cy0:cy1 + 1, cx0:cx1 + 1]
    opaque = a_reg > ALPHA_OPAQUE
    n_opaque = int(opaque.sum())
    pct = 100.0 * n_opaque / float(rw * rh)
    op = opaque.ravel()
    cut_mean = cut_reg.reshape(-1, 3)[op].mean(axis=0)
    src_mean = src_reg.reshape(-1, 3)[op].mean(axis=0)
    r, g, b = src_reg[..., 0], src_reg[..., 1], src_reg[..., 2]
    fin_orange = int(((r > 170) & (g >= 40) & (g <= 140) & (b < 110)).sum())

    # ---- composite: TOP src region, BOTTOM cutout over magenta, 0.5x
    def half(rgb):
        return Image.fromarray(rgb.astype(np.uint8)).resize(
            (max(1, int(round(rw * SCALE))), max(1, int(round(rh * SCALE)))),
            Image.LANCZOS)

    top = half(src_reg).convert("RGB")
    al = a_reg.astype(np.float64)[..., None] / 255.0
    bottom = half(cut_reg * al + MAGENTA * (1.0 - al)).convert("RGB")
    sep = 2
    comp = Image.new("RGB", (top.width, top.height + bottom.height + sep), (0, 0, 0))
    comp.paste(top, (0, 0))
    comp.paste(bottom, (0, top.height + sep))
    outline = [((p[0] - x0) * SCALE, (p[1] - y0) * SCALE) for p in poly2]
    dd = ImageDraw.Draw(comp)
    dd.line(outline + [outline[0]], fill=(255, 0, 0), width=LINE_PX)  # closed

    os.makedirs(OUT_DIR, exist_ok=True)
    comp.save(OUT_PNG)
    report = {
        "poly2_points": poly2,
        "region": [x0, y0, x1, y1],
        "cutout_offset_xy": [OX, OY],
        "cutout_opaque_pct_in_region": round(pct, 2),
        "cutout_mean_rgb_opaque_px": [round(float(v), 1) for v in cut_mean],
        "source_mean_rgb_same_px": [round(float(v), 1) for v in src_mean],
        "fin_orange_candidate_px": fin_orange,
    }
    with open(OUT_JSON, "w") as fh:
        json.dump(report, fh, indent=2)
        fh.write("\n")
    print("FA09-DIAG OK region=%d,%d,%d,%d opaque=%.1f%%" % (x0, y0, x1, y1, pct))


if __name__ == "__main__":
    main()
