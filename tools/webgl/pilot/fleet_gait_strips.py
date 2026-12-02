#!/usr/bin/env python3
"""fleet_gait_strips.py - the motion half of the fleet legend gate, from SHIPPED bytes.

WHY. The legend law says a single still is necessary, not sufficient: "follow with motion
strips/GIFs". The F12 promotion (`images/fish/` 2026-12-01 04:32) losslessly selected 12 of
24 swim cells, and the F12 witness's own reasoning is that the only thing that lever can
cost is GAIT SMOOTHNESS. Nothing since has replayed the whole roster's motion from the
promoted bytes, so this script does exactly that and adds the mechanical teeth a still
cannot have:

  cells      every cell the runtime law selects (frames_law.runtime_frames(), i.e.
             fishFrames() in source/main.brs - the same derivation the still legend uses)
  alpha      per-cell opaque fraction: a near-empty cell is an on-device FLICKER, and at
             12 cells one blank cell is 1/12 of the loop, which no single-frame legend shows
  stride     per-cell silhouette width and centroid x, so a cell that jumped out of step is
             named numerically instead of being spotted by eye
  loop       a GIF at 100 ms/frame (10 fps: readable gait; the device floor is ~33 fps, this
             is a review artifact, not a device pacing claim)

Report-only. Touches no art, gates nothing. Outputs land in gitignored shots/ (the numbers
that matter go into a commit message or the decision log, per the durable-evidence law).

Usage: .venv/bin/python tools/webgl/pilot/fleet_gait_strips.py [STEM ...]
       (no args = the whole catalog roster)
"""
import hashlib
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from frames_law import runtime_frames          # noqa: E402  the ONE cell-count law

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "LEGEND-20261202")
BOX_W, BOX_H = 200, 150            # display box per frame, aspect preserved
DUR_MS = 100                       # 10 fps review loop (see docstring)
ALPHA_FLOOR = 0.35                 # a cell below this opaque fraction of the roster median
#   is a flicker candidate. Set from the roster's own distribution, reported per species;
#   the law's floor for the still legend is DISC_FILL-style containment, this is gait space.
STRIDE_TOL = 0.22                  # max per-cell width deviation from the species median
#   before the cell is named. Generous on purpose: it flags for human eyes, it does not
#   convict (a turning pose legitimately narrows the silhouette).

# ONE roster law, imported, never re-derived: fleet_legend_sheets.stems() reads the shipped
# art table (source/fish_catalog.brs fishCatalog + the cleaner), which is what the device
# actually loads. Re-implementing it here would let the still legend and the motion strips
# disagree about who is in the fleet.
from fleet_legend_sheets import stems as roster   # noqa: E402



def cells_of(path, n):
    im = Image.open(path).convert("RGBA")
    w = im.width // n
    return [im.crop((i * w, 0, (i + 1) * w, im.height)) for i in range(n)]


def cell_stats(crops):
    """Per-cell opaque fraction, silhouette width and centroid x, in native px."""
    rows = []
    for i, c in enumerate(crops):
        a = np.asarray(c)[..., 3]
        op = a > 8
        n_op = int(op.sum())
        cols = np.where(op.any(axis=0))[0]
        ys, xs = np.where(op)
        rows.append({
            "cell": i,
            "opaque_frac": round(float(n_op) / a.size, 4),
            "width": int(cols.max() - cols.min() + 1) if len(cols) else 0,
            "cx": int(round(float(xs.mean()))) if n_op else -1,
            "cy": int(round(float(ys.mean()))) if n_op else -1,
        })
    return rows


def fit(im, box_w=BOX_W, box_h=BOX_H):
    s = min(box_w / im.width, box_h / im.height)
    return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.NEAREST)


def main():
    only = sys.argv[1:]
    n = runtime_frames()
    os.makedirs(os.path.join(OUT_DIR, "strips"), exist_ok=True)
    rows, missing = [], []
    for stem in (only or roster()):
        p = os.path.join(FISH, stem + "_r.png")
        if not os.path.exists(p):
            missing.append(stem)
            continue
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
        crops = cells_of(p, n)
        st = cell_stats(crops)
        med_w = float(np.median([s["width"] for s in st])) or 1.0
        med_a = float(np.median([s["opaque_frac"] for s in st])) or 1e-9
        flags = []
        for s in st:
            if s["opaque_frac"] < ALPHA_FLOOR * med_a:
                flags.append("cell %d near-empty (%.3f vs median %.3f)"
                             % (s["cell"], s["opaque_frac"], med_a))
            if abs(s["width"] - med_w) / med_w > STRIDE_TOL:
                flags.append("cell %d width %d vs median %.0f (%+.0f%%)"
                             % (s["cell"], s["width"], med_w,
                                100.0 * (s["width"] - med_w) / med_w))
        # the still filmstrip: all cells, index-labelled, aspect-preserved
        tiles = [fit(c) for c in crops]
        strip = Image.new("RGB", (sum(t.width for t in tiles) + 4 * len(tiles),
                                  max(t.height for t in tiles) + 20), (24, 30, 44))
        d = ImageDraw.Draw(strip)
        x = 2
        for t, s in zip(tiles, st):
            strip.paste(t.convert("RGB"), (x, 18), t)
            d.text((x + 2, 2), str(s["cell"]), fill=(160, 220, 255))
            x += t.width + 4
        sp = os.path.join(OUT_DIR, "strips", stem + "_r_strip.png")
        strip.save(sp)
        # the loop
        frames = [c.convert("P", palette=Image.ADAPTIVE) for c in tiles]
        gp = os.path.join(OUT_DIR, "strips", stem + "_r.gif")
        frames[0].save(gp, save_all=True, append_images=frames[1:], duration=DUR_MS, loop=0)
        rows.append({"stem": stem, "sha256_16": sha, "cells": n, "flags": flags,
                     "min_opaque": round(min(s["opaque_frac"] for s in st), 4),
                     "widths": [s["width"] for s in st]})
        print("%-24s %s cells=%d min_alpha=%.3f %s"
              % (stem, sha, n, rows[-1]["min_opaque"],
                 ("| " + "; ".join(flags)) if flags else "| stride clean"))
    tsv = os.path.join(OUT_DIR, "gait_digest.tsv")
    with open(tsv, "w") as fh:
        fh.write("stem\tsha256_16\tcells\tmin_opaque\tflags\twidths\n")
        for r in rows:
            fh.write("%s\t%s\t%d\t%.4f\t%s\t%s\n"
                     % (r["stem"], r["sha256_16"], r["cells"], r["min_opaque"],
                        "; ".join(r["flags"]) or "-", ",".join(map(str, r["widths"]))))
    json.dump({"runtime_frames_law": n, "rows": rows, "missing": missing,
               "alpha_floor_frac": ALPHA_FLOOR, "stride_tol": STRIDE_TOL,
               "dur_ms": DUR_MS},
              open(os.path.join(OUT_DIR, "gait_digest.json"), "w"), indent=1)
    nflag = sum(1 for r in rows if r["flags"])
    print("GAIT OK %d species, %d gifs, %d with stride/alpha flags, %d missing -> %s"
          % (len(rows), len(rows), nflag, len(missing), tsv))
    if missing:
        print("MISSING:", ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
