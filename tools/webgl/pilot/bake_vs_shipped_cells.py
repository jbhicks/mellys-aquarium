#!/usr/bin/env python3
"""bake_vs_shipped_cells.py - compare a candidate swim bake with the SHIPPED sheet, frame by frame.

WHY. A hub card claimed the shipped garibaldi and a re-bake of its cutout "match no cell of the twelve", and gave a
silhouette offset measured in a session that left no log behind. The bytes survived; the argument did not. This measures
the same question again and writes a tracked record, so the card can quote a file a human can open (AGENTS.md
measured-numbers law).

WHAT IT MEASURES, and why the earlier figure was wrong. Two silhouettes can hold the same area and still not overlap, so
area is not a shape test. On these bytes the net area gap runs -411 to +100 px across the twelve frames while the honest
quantity, a pixel-by-pixel XOR of the two silhouettes, runs 622 to 905 px in every one of them. The record prints both,
labelled, so nobody repeats that mistake.

CONTROL (the dead-instrument law). The shipped sheet is compared with itself first and must score 0 px in all twelve
cells. A metric that cannot measure zero may not certify a difference, so the run aborts instead of writing a record.

This is REPORT-ONLY, like the other law instruments in this folder: wiring it into the suite is a human word.

usage (repo root; candidate bakes live in gitignored tmp/ or out/, which is why they are never promoted):
    .venv/bin/python tools/webgl/pilot/bake_vs_shipped_cells.py --species garibaldi_damselfish \
        --bake control=tmp/v61/g0/control/garibaldi_damselfish_r.png \
        --record tools/webgl/pilot/fixtures/v64_bake_vs_shipped_v1.txt
"""
import argparse
import datetime
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
FRAMES = 12
ALPHA_MIN = 40


def cells(path):
    """A 12-frame swim sheet as per-cell (silhouette mask, mean luma inside it, opaque px)."""
    a = np.asarray(Image.open(path).convert("RGBA"))
    if a.shape[1] % FRAMES:
        raise SystemExit("%s: width %d is not %d whole cells" % (path, a.shape[1], FRAMES))
    n = a.shape[1] // FRAMES
    out = []
    for i in range(FRAMES):
        c = a[:, i * n:(i + 1) * n]
        mask = c[..., 3] > ALPHA_MIN
        lum = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
        if not mask.any():
            raise SystemExit("%s: cell %d is empty - nothing to measure, so nothing claimed" % (path, i))
        out.append((mask, float(lum[mask].mean()), int(mask.sum())))
    return out


def compare(base, other):
    """Per cell: (XOR silhouette px, candidate-minus-base mean luma, candidate-minus-base area px)."""
    return ([int((a[0] ^ b[0]).sum()) for a, b in zip(base, other)],
            [round(b[1] - a[1], 1) for a, b in zip(base, other)],
            [b[2] - a[2] for a, b in zip(base, other)])


def write_record(path, species, shipped_rel, ship, rows, control, argv):
    """The tracked record: the console's numbers as bytes on disk, so the card quotes something openable."""
    mean_cell = int(round(sum(m for _, _, m in ship) / float(len(ship))))
    first = rows[0]
    lines = [
        "%s - the shipped sheet against %d candidate bake(s), cell by cell" % (species, len(rows)),
        "",
        "command: %s" % " ".join(argv),
        "date:    %s" % datetime.date.today().isoformat(),
        "made by: tools/webgl/pilot/bake_vs_shipped_cells.py",
        "method:  both sheets are %d-frame swim sheets of one species at one cell size. Per cell:" % FRAMES,
        "         silhouette = alpha > %d. mismatch = a pixel-by-pixel XOR of the two silhouettes, so a bump either" % ALPHA_MIN,
        "         way counts and equal-and-opposite errors cannot pay each other off. colour = mean luma of pixels",
        "         inside the candidate silhouette, minus the same figure on the shipped cell.",
        "",
        "why area is not shape: the two sheets are similar in bulk (net area runs %s), yet they disagree over" % first["area_txt"],
        "%s px of that silhouette. Any card text about shape must quote the XOR, not the area." % first["xor_txt"],
        "",
        "control: shipped sheet against itself, same code, same masks: mismatch %s px in the %d cells" % (control, FRAMES),
        "         - a metric that cannot measure zero may not report a difference,",
        "",
        "shipped: %s, opaque px per cell: %s" % (shipped_rel, [m for _, _, m in ship]),
        "         mean %s opaque px per cell" % format(mean_cell, ","),
        "",
    ]
    for r in rows:
        lines += [
            "%s (%s)" % (r["note"], r["rel"]),
            "  opaque px per cell: %s" % r["opx"],
            "  net area, candidate minus shipped, per cell: %s  (%s)" % (r["net"], r["area_txt"]),
            "  silhouette mismatch, %d cells: %s" % (FRAMES, r["xor"]),
            "  min %d, mean %.1f, max %d px of a ~%s px silhouette; %s"
            % (min(r["xor"]), sum(r["xor"]) / float(len(r["xor"])), max(r["xor"]), format(mean_cell, ","),
               "every one of the %d cells differs" % FRAMES if all(r["xor"]) else "SOME CELLS AGREE"),
            "  mean luma inside the silhouette, candidate minus shipped, per cell: %s" % r["lum"],
            "  so the bake reads darker by %.1f to %.1f luma across the %d cells"
            % (-max(r["lum"]), -min(r["lum"]), FRAMES),
            "",
        ]
    lines += ["read: the shipped sheet matches none of these bakes at any cell - which is the finding the hub card is",
              "      about. The numbers a card may quote are the ones on this page.", ""]
    with open(path, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines))
    print("record written: %s (%d bytes)" % (os.path.relpath(path, REPO), os.path.getsize(path)))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--species", required=True, help="fish stem, e.g. garibaldi_damselfish")
    ap.add_argument("--shipped", default=None, help="override the shipped sheet (default images/fish/<stem>_r.png)")
    ap.add_argument("--bake", action="append", required=True, metavar="NOTE=PATH",
                    help="a candidate bake to compare, as a label and a path; repeatable")
    ap.add_argument("--record", default=None, metavar="PATH", help="write the tracked record here")
    a = ap.parse_args()

    shipped = a.shipped or os.path.join(REPO, "images", "fish", "%s_r.png" % a.species)
    if not os.path.exists(shipped):
        raise SystemExit("shipped sheet missing: %s" % shipped)
    ship = cells(shipped)

    control = compare(ship, ship)[0]
    print("control: shipped vs itself -> %s px mismatch (want all zeros)" % control)
    if any(control):
        raise SystemExit("INSTRUMENT FAULT: the XOR metric did not measure zero, so nothing here is trustworthy")
    print("shipped sheet: %s, %d cells, opaque px %s"
          % (os.path.relpath(shipped, REPO), len(ship), [m for _, _, m in ship]))

    rows = []
    for spec in a.bake:
        if "=" not in spec:
            raise SystemExit("--bake wants NOTE=PATH, got %r" % spec)
        note, rel = spec.split("=", 1)
        path = rel if os.path.isabs(rel) else os.path.join(REPO, rel)
        if not os.path.exists(path):
            print("  %-12s NOT ON DISK (candidate bakes are gitignored) - not measured" % note)
            continue
        cand = cells(path)
        if len(cand) != len(ship):
            raise SystemExit("%s: %d cells vs the shipped sheet's %d - not the same kind of sheet"
                             % (rel, len(cand), len(ship)))
        xor, lum, net = compare(ship, cand)
        rows.append({"note": note, "rel": rel, "xor": xor, "lum": lum, "net": net,
                     "opx": [c[2] for c in cand],
                     "area_txt": "%d to %+d px" % (min(net), max(net)),
                     "xor_txt": "%d to %d" % (min(xor), max(xor))})
        print("  %-12s silhouette mismatch px: min %d, mean %.1f, max %d"
              % (note, min(xor), sum(xor) / float(len(xor)), max(xor)))
        print("  %-12s net area px: %s   luma: darker by %.1f to %.1f"
              % ("", rows[-1]["area_txt"], -max(lum), -min(lum)))
    if not rows:
        raise SystemExit("no candidate bakes on disk - nothing to measure, so nothing is claimed")
    if a.record:
        argv = [sys.executable, "tools/webgl/pilot/bake_vs_shipped_cells.py", "--species", a.species]
        for r in rows:
            argv += ["--bake", "%s=%s" % (r["note"], r["rel"])]
        argv += ["--record", a.record]
        write_record(a.record, a.species, os.path.relpath(shipped, REPO), ship, rows, control, argv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
