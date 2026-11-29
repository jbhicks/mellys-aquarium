#!/usr/bin/env python3
"""FA09-T3c — tail-zone brown-rock measurement, baseline vs geometry-only candidate.

Brief: /tmp/opencode/brief-fa09-t3c.md (FISH-ART-09, re-cut bake of the
orchestrator-approved FINAL 14-vertex polygon #2). MEASURE ONLY: reads the
baseline shipped swim sheet and the gitignored candidate sheet, prints tail
zone mean RGB for each plus the delta. Bakes nothing, edits nothing.

Zone contract (brief step 5: "caudal third of the fish bounding box — the
content bbox, 30% of width, full height"), applied per sprite cell because
the swim sheet is a filmstrip, NOT one fish: for every frame, take the
alpha>0 content bbox, the caudal 30% of its width, full bbox height, and mean
the RGB of the OPAQUE pixels there; then average the per-frame means over the
sheet (the baseline is a 24-phase cycle, the candidate 6 phases, so
phase-aligned frame-by-frame comparison is invalid; the all-frames mean is the
only same-terms statistic available).

BRIEF ORIENTATION CORRECTION (measured, not tasted): the brief names the
"rightmost 30%", but in *_r the fish faces RIGHT (head at right, caudal fin at
left — visually verified from the sheet, and the source polygon #2 sits at the
left edge of the fish in the photo). The brief's own defect anchor, baseline
tail mean ~(138,83,74) brown, is reproduced only by the LEFT 30% per-frame zone
(137.0, 72.6, 73.9); the literal rightmost zone gives (216.1, 67.7, 54.5) —
bright head/dorsal orange, no rock. Both numbers are printed; the TAIL (left)
zone is the deliverable.

Also printed as the sharpest eviction test: pixels present in the BASELINE but
absent in the CANDIDATE per phase cell (alpha diff), and their mean RGB — these
are the literal pixels the tightened loop evicted; if they are brown, the rock
left the silhouette.

Outputs: stdout only. Reads: /tmp/opencode/fa09_baseline/flame_angel_r.png and
tools/fish-photo/out/flame_angel_r.png.
"""
import os
import sys

import numpy as np
from PIL import Image

BASE = "/tmp/opencode/fa09_baseline/flame_angel_r.png"   # shipped sheets (step 1)
CAND = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                    "out", "flame_angel_r.png")          # gitignored candidate
CELL_W = 105          # sprite cell width, both sheets (measured frame gaps)
TAIL_FRAC = 0.30      # caudal third of the content bbox, per the brief
TAIL_SIDE = "left"    # *_r faces right -> caudal fin occupies the LEFT third
MIN_ALPHA = 1         # opaque-pixel threshold for zone membership


def frames(sheet):
    """Yield one RGBA ndarray per sprite cell of a filmstrip sheet."""
    a = np.asarray(Image.open(sheet).convert("RGBA"))
    n = a.shape[1] // CELL_W
    return [a[:, i * CELL_W:(i + 1) * CELL_W] for i in range(n)]


def content_bbox(alpha):
    ys, xs = np.where(alpha > MIN_ALPHA)
    if len(xs) == 0:
        return None
    return int(xs.min()), int(xs.max()), int(ys.min()), int(ys.max())


def tail_zone_mean(frame, side=TAIL_SIDE):
    """Mean RGB over opaque pixels of the caudal-third zone of one cell."""
    x0, x1, y0, y1 = content_bbox(frame[..., 3])
    w3 = TAIL_FRAC * (x1 - x0 + 1)
    cols = np.arange(frame.shape[1])
    if side == "left":          # true tail for a right-facing fish
        zone = cols < x0 + w3
    else:                       # brief's literal "rightmost 30%"
        zone = cols > x1 - w3
    mask = (frame[..., 3] > MIN_ALPHA) & (np.arange(frame.shape[0])[:, None]
                                          <= y1)
    mask &= zone[None, :]
    px = frame[mask][:, :3]
    return tuple(px.mean(0)) if len(px) else None, int(mask.sum())


def sheet_tail_mean(sheet, side=TAIL_SIDE):
    """Average of per-frame tail-zone means (all frames, same-terms metric)."""
    means = [tail_zone_mean(f, side) for f in frames(sheet)]
    means = [m for m, n in means if m is not None]
    return tuple(np.mean(means, 0)), len(means)


def evicted_pixels():
    """Per phase cell, baseline-opaque & candidate-transparent pixels and their
    mean RGB = exactly what the tightened loop cut away."""
    b, c = frames(BASE), frames(CAND)
    n = min(len(b), len(c))          # candidate has 6 phases; compare shared 0..5
    tot, acc = 0, np.zeros(3)
    for i in range(n):
        gone = (b[i][..., 3] > MIN_ALPHA) & (c[i][..., 3] <= MIN_ALPHA)
        k = int(gone.sum())
        if k:
            acc += b[i][..., :3][gone].sum(0)
            tot += k
    return tot, tuple(acc / tot) if tot else None


def main():
    for p in (BASE, CAND):
        if not os.path.exists(p):
            raise SystemExit("FA09-T3c FAIL: missing input %s" % p)
    rb, nb = sheet_tail_mean(BASE)
    rc, nc = sheet_tail_mean(CAND)
    rb_lit, _ = sheet_tail_mean(BASE, side="right")
    rc_lit, _ = sheet_tail_mean(CAND, side="right")
    fmt = lambda t: "(%.1f, %.1f, %.1f)" % t
    print("FA09-T3c tail-zone mean RGB (caudal third of per-frame content bbox, "
          "opaque pixels, mean of all %d/%d frames)" % (nb, nc))
    print("  TAIL  baseline=%s candidate=%s delta=%s" %
          (fmt(rb), fmt(rc), fmt(tuple(c - b for c, b in zip(rc, rb)))))
    print("  literal-right(brief text; head zone) baseline=%s candidate=%s" %
          (fmt(rb_lit), fmt(rc_lit)))
    k, m = evicted_pixels()
    print("FA09-T3c evicted by tightening (shared phase cells 0..%d): %d px %s" %
          (min(len(frames(BASE)), len(frames(CAND))) - 1, k,
           fmt(m) if m else "-"))


if __name__ == "__main__":
    main()
