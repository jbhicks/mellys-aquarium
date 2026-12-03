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
import math
import os
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from frames_law import runtime_frames          # noqa: E402  the ONE cell-count law

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
# A stable path, like the still legend's own default: a date-stamped output dir in a permanent
# instrument silently becomes a pile of stale evidence (nobody knows which run the human is looking at).
# Override with --out DIR for a named comparison run.
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "GAIT")
BOX_W, BOX_H = 200, 150            # display box per frame, aspect preserved
DUR_MS = 100                       # 10 fps review loop (see docstring)
# CALIBRATED 2026-12-02 against the shipped fleet, not chosen by taste. Measured over all 24
# roster species x 12 cells (fleet_gait_strips.py --selftest re-measures this as its positive
# control): the worst CLEAN cell anywhere in the fleet keeps 0.918 of its own species' median
# opaque fraction (queen_angelfish) and deviates 8.1% from its species' median silhouette width
# (convict_tang). The first floors were far looser than the data required (0.35 / 0.22), so a
# cell that lost 60% of its body, or a frame squashed to 85% width, would have passed clean -
# i.e. the detector claimed a failure mode it could not see.
ALPHA_FLOOR = 0.75                 # a cell below this fraction of the SPECIES median opaque
#   fraction is named: 18% of margin below the worst clean value, and a true blank cell (ratio
#   ~0, the on-device flicker this exists to catch) is convicted with room to spare.
STRIDE_TOL = 0.12                  # max per-cell width deviation from the species median before
#   the cell is named: 1.5x the worst clean deviation. Report-only by design - a named cell is
#   for human eyes; the blocking gates are fish_gate and legend_gate.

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




def master_sheet(n, out_path):
    """FleetGait-1 - ONE animated sheet: every roster species x every cell.

    The per-species GIFs are the right granularity for a defect, but reviewing 24 of them is
    not a gate anyone will actually run. This composes the same cells, same law, same phase
    order, into a labelled grid so the whole fleet's gait can be watched in one loop: which
    is what the legend law means by "a single still is necessary, not sufficient".

    Frame count = the runtime cell law; each output frame is one cell index across all
    species, so a species that snaps between two poses shows up as a jump in its row.
    """
    stems = roster()
    tiles = {}
    for stem in stems:
        p = os.path.join(FISH, stem + "_r.png")
        if not os.path.exists(p):
            continue
        tiles[stem] = [fit(c) for c in cells_of(p, n)]
    order = [s for s in stems if s in tiles]
    if not order:
        return None
    head_font = panel_font.load(panel_font.SANS_BOLD, 16, "heading")
    label_font = panel_font.load(panel_font.SANS, 15, "label")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    headers = [
        "FLEET GAIT - shipped cells, runtime law = %d cells/frame, cell %d of %d" % (n, k, n)
        for k in range(n)
    ]
    max_head_w = max(int(math.ceil(probe.textlength(t, font=head_font))) for t in headers)
    hb = probe.textbbox((0, 0), headers[-1], font=head_font)
    head_h = hb[3] - hb[1]
    labels = [s.replace("_", " ") for s in order]
    max_label_w = max(int(math.ceil(probe.textlength(t, font=label_font))) for t in labels)
    lb = probe.textbbox((0, 0), "Ag", font=label_font)
    label_h = lb[3] - lb[1]
    PAD_X = 12
    HEAD_Y = 10
    ROW_GAP = 12
    # one cell per row, at a FIXED x, because the animation IS the cell index: sizing the
    # canvas for a concatenated strip left ~75% of every frame empty.
    x0 = max(190, PAD_X + max_label_w + 16)
    w = max(x0 + BOX_W + PAD_X, 2 * PAD_X + max_head_w)
    top_y = HEAD_Y + head_h + 14
    row_h = max(BOX_H, label_h)
    h = top_y + len(order) * (row_h + ROW_GAP) + 8
    frames = []
    for k in range(n):
        sheet = Image.new("RGB", (w, h), (16, 22, 28))
        d = ImageDraw.Draw(sheet)
        d.text((PAD_X - hb[0], HEAD_Y - hb[1]), headers[k], font=head_font, fill=(255, 226, 120))
        y = top_y
        for stem, label in zip(order, labels):
            ly = y + (row_h - label_h) // 2 - lb[1]
            d.text((PAD_X, ly), label, font=label_font, fill=(210, 225, 240))
            t_im = tiles[stem][k]
            ty = y + (row_h - t_im.height) // 2
            sheet.paste(t_im.convert("RGB"), (x0, ty), t_im)
            y += row_h + ROW_GAP
        frames.append(sheet.convert("P", palette=Image.ADAPTIVE))
    frames[0].save(out_path, save_all=True, append_images=frames[1:], duration=DUR_MS, loop=0)
    return {"path": out_path, "species": len(order), "cells": n}


def _stats(opaque, widths):
    """Build per-cell stats the way cell_stats() does, for synthetic faults."""
    return [{"cell": i, "opaque_frac": o, "width": w, "cx": 0, "cy": 0}
            for i, (o, w) in enumerate(zip(opaque, widths))]


def selftest():
    """Prove the detector can see what it claims to see (the pigment_controls precedent).

    Positive control = the shipped fleet itself, re-measured live. Negative controls = synthetic
    faults pushed through the SAME predicate, including two that the pre-calibration floors
    (0.35 / 0.22) would have passed.
    """
    n = runtime_frames()
    worst_a, worst_w, bad_species = 9.0, 0.0, []
    for stem in roster():
        path = os.path.join(FISH, stem + "_r.png")
        if not os.path.exists(path):
            continue
        st = cell_stats(cells_of(path, n))
        med_a = float(np.median([s["opaque_frac"] for s in st])) or 1e-9
        med_w = float(np.median([s["width"] for s in st])) or 1.0
        # the fleet's WORST cell is the LOWEST per-species ratio, not the highest
        worst_a = min(worst_a, min(s["opaque_frac"] for s in st) / med_a)
        worst_w = max(worst_w, max(abs(s["width"] - med_w) for s in st) / med_w)
        if flag_cells(st):
            bad_species.append(stem)
    print("clean fleet     : worst cell keeps %.3f of its species median opacity "
          "(floor %.2f), worst width deviation %.1f%% (tol %.0f%%)"
          % (worst_a, ALPHA_FLOOR, 100 * worst_w, 100 * STRIDE_TOL))
    # every case is (label, flagged?, should_be_flagged?) - one semantic, no inversions to misread
    blank = [0.5] * 12
    blank[7] = 0.5 * 0.02
    half = [0.5] * 12
    half[7] = 0.5 * 0.60
    sq = [100] * 12
    sq[7] = 85
    cases = [
        ("shipped fleet raises no flags (positive control)", bool(bad_species), False),
        ("a truly blank cell (0.02x median) is convicted",
         bool(flag_cells(_stats(blank, [100] * 12))), True),
        ("a cell missing 40% of its body is convicted (the old 0.35 floor passed it)",
         bool(flag_cells(_stats(half, [100] * 12))), True),
        ("a frame squashed to 85% width is convicted (the old 0.22 tol passed it)",
         bool(flag_cells(_stats([0.5] * 12, sq))), True),
        ("a uniform gait is not flagged",
         bool(flag_cells(_stats([0.5] * 12, [100] * 12))), False),
    ]
    nfail = 0
    for label, got, want in cases:
        ok = got == want
        nfail += 0 if ok else 1
        print("%-72s want=%-5s got=%-5s %s"
              % (label, str(want), str(got), "OK" if ok else "WRONG"))
    if nfail or bad_species:
        print("GAIT SELFTEST FAILED: %d case(s) mishandled%s"
              % (nfail, "; flagged species: " + ", ".join(bad_species) if bad_species else ""))
        return 1
    print("GAIT SELFTEST PASS: clean fleet silent, every injected fault named, margins measured "
          "not assumed")
    return 0


def flag_cells(st):
    """The whole detector: name any cell whose opaque fraction or silhouette width is out of
    step with its own species. Kept as a function of the per-cell stats so --selftest can push
    synthetic faults through the SAME predicate that judges the fleet."""
    med_a = float(np.median([s["opaque_frac"] for s in st])) or 1e-9
    med_w = float(np.median([s["width"] for s in st])) or 1.0
    flags = []
    for s in st:
        if s["opaque_frac"] < ALPHA_FLOOR * med_a:
            flags.append("cell %d near-empty (%.3f vs median %.3f)"
                         % (s["cell"], s["opaque_frac"], med_a))
        if abs(s["width"] - med_w) / med_w > STRIDE_TOL:
            flags.append("cell %d width %d vs median %.0f (%+.0f%%)"
                         % (s["cell"], s["width"], med_w,
                            100.0 * (s["width"] - med_w) / med_w))
    return flags


def main():
    argv = sys.argv[1:]
    global OUT_DIR
    if "--out" in argv:
        i = argv.index("--out")
        OUT_DIR = os.path.abspath(argv[i + 1])
        del argv[i:i + 2]
    if "--selftest" in argv:
        return selftest()
    only = argv
    n = runtime_frames()
    os.makedirs(os.path.join(OUT_DIR, "strips"), exist_ok=True)
    cell_font = panel_font.load(panel_font.MONO, 15, "cell")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    cb = probe.textbbox((0, 0), "00", font=cell_font)
    band_h = (cb[3] - cb[1]) + 10
    label_y = 4 - cb[1]
    rows, missing = [], []
    for stem in (only or roster()):
        p = os.path.join(FISH, stem + "_r.png")
        if not os.path.exists(p):
            missing.append(stem)
            continue
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()[:16]
        crops = cells_of(p, n)
        st = cell_stats(crops)
        flags = flag_cells(st)
        # the still filmstrip: all cells, index-labelled, aspect-preserved
        tiles = [fit(c) for c in crops]
        slot_ws = [max(t.width, int(math.ceil(probe.textlength(str(s["cell"]), font=cell_font))) + 4)
                   for t, s in zip(tiles, st)]
        strip = Image.new("RGB", (sum(slot_ws) + 4 * len(tiles),
                                  band_h + max(t.height for t in tiles) + 4), (24, 30, 44))
        d = ImageDraw.Draw(strip)
        x = 2
        for t, s, sw in zip(tiles, st, slot_ws):
            strip.paste(t.convert("RGB"), (x, band_h), t)
            d.text((x + 2, label_y), str(s["cell"]), font=cell_font, fill=(160, 220, 255))
            x += sw + 4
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
    txt = os.path.join(OUT_DIR, "gait_digest.txt")
    with open(txt, "w") as fh:
        fh.write("FLEET GAIT - shipped 12-cell fleet, one row per roster species\n")
        fh.write("runtime cell law = %d cells/frame (frames_law <- fishFrames in "
                 "source/main.brs)\n" % n)
        fh.write("alpha flag floor: cell opaque fraction < %.2f x the species median; "
                 "stride flag: |width - median| > %.0f%%\n" % (ALPHA_FLOOR, 100 * STRIDE_TOL))
        fh.write("loop: %d ms/frame (review artifact, not a device pacing claim)\n\n" % DUR_MS)
        fh.write("%-24s %-17s %5s %11s  %s\n" % ("species", "sheet sha256[:16]", "cells",
                                                 "min_alpha", "flags"))
        for r in rows:
            fh.write("%-24s %-17s %5d %11.4f  %s\n"
                     % (r["stem"], r["sha256_16"], r["cells"], r["min_opaque"],
                        "; ".join(r["flags"]) or "clean"))
        fh.write("\n%d species, %d flagged, %d missing.\n"
                 % (len(rows), sum(1 for r in rows if r["flags"]), len(missing)))
    json.dump({"runtime_frames_law": n, "rows": rows, "missing": missing,
               "alpha_floor_frac": ALPHA_FLOOR, "stride_tol": STRIDE_TOL,
               "dur_ms": DUR_MS},
              open(os.path.join(OUT_DIR, "gait_digest.json"), "w"), indent=1)
    ms = None
    if not only:
        ms = master_sheet(n, os.path.join(OUT_DIR, "fleet_gait_master.gif"))
    nflag = sum(1 for r in rows if r["flags"])
    print("GAIT TEXT", txt)
    print("GAIT OK %d species, %d gifs, %d with stride/alpha flags, %d missing -> %s"
          % (len(rows), len(rows), nflag, len(missing), tsv))
    if ms:
        print("GAIT MASTER %s (%d species x %d cells)" % (ms["path"], ms["species"], ms["cells"]))
    if missing:
        print("MISSING:", ", ".join(missing))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
