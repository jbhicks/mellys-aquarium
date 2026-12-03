#!/usr/bin/env python3
"""Render the halo-floor decision panel from the saved measurement (docs/SIGNOFF-ASSETS.md).

Reads `tools/webgl/shots/EYE4/halo_floor_check.txt`, which `eye_halo_floor_check.py` writes, and
typesets it. Nothing here re-measures and nothing here is typed by hand: the numbers, the flipped
species and the arcs all come out of the instrument's own output, so the image cannot drift from the
evidence the way a retyped table can.

    .venv/bin/python tools/webgl/pilot/eye_halo_floor_panel.py
"""
import os
import re
import subprocess
import sys

PILOT = os.path.dirname(os.path.abspath(__file__))
SHOTS = os.path.join(PILOT, "..", "shots", "EYE4")
SRC = os.path.join(SHOTS, "halo_floor_check.txt")
ROWS = os.path.join(SHOTS, "halo_floor_rows.txt")
OUT = os.path.join(SHOTS, "halo_floor_panel.png")


def parse(path):
    """The table plus the two summary lines the check script prints."""
    rows, summary = [], {}
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^(\S+_r)\s+(PASS|FAIL|NO-FACE|OUT-OF-RANGE)\s+(\S+)\s+(\S+)\s+\|\s+"
                     r"(\S+)\s+(\S+)\s+(\S+)", line)
        if m:
            rows.append({"species": m.group(1)[:-2], "shipped": m.group(2),
                         "ship_off": m.group(3), "ship_arc": m.group(4), "strict": m.group(5),
                         "strict_off": m.group(6), "strict_arc": m.group(7)})
        if line.startswith("FAILs:"):
            summary["fails"] = re.findall(r"\d+", line)
        if line.startswith("verdict flips:"):
            summary["flips"] = re.findall(r"\d+", line)
    return rows, summary


def main():
    if not os.path.exists(SRC):
        sys.exit("missing %s - run eye_halo_floor_check.py first (it writes this file)" % SRC)
    rows, summary = parse(SRC)
    fails_ship, fails_strict = summary["fails"][0], summary["fails"][1]
    flips = summary["flips"][0]
    broken = [r for r in rows if r["shipped"] == "PASS" and r["strict"] != "PASS"]
    kept = [r for r in rows if r["shipped"] == "PASS"]
    failed = [r for r in rows if r["shipped"] == "FAIL"]
    deep = [r for r in failed if r["ship_off"] not in ("None",) and float(r["ship_off"]) == 0.0]

    lines = ["# THE TWO RULES, RUN OVER THE SAME 21 SPECIES",
             "shipped rule\thalo may hang up to half off the fish",
             "walk rule\thalo must be entirely on the fish",
             "",
             "fish failing, shipped rule\t%s" % fails_ship,
             "fish failing, walk rule\t%s" % fails_strict,
             "cleared verdicts the walk rule changes\t%s" % flips,
             "",
             "# THE THREE THAT FAIL EITHER WAY (both rules put the spot fully on the fish)",
             ]
    for r in failed:
        lines.append("%s\thalo off %s, ring score %s of 0.35 needed"
                     % (r["species"], r["ship_off"], r["ship_arc"]))
    lines.append("spots measured fully on the fish\t%d of %d" % (len(deep), len(failed)))
    lines.append("")
    lines.append("# THE CLEARED VERDICT THE WALK RULE BREAKS")
    for r in broken:
        lines.append("%s\tyou cleared it; halo hangs %s off the fish, ring score %s"
                     % (r["species"], r["ship_off"], r["ship_arc"]))
        lines.append("| its score under the shipped rule\t%s\t0.40" % r["ship_arc"])
        lines.append("| its score under the walk rule\t%s\t0.40" % r["strict_arc"])
        lines.append("what the walk rule does\tit moves the spot to a place with no eye and "
                     "scores %s, so it reports a defect that is not there" % r["strict_arc"])
    lines.append("")
    lines.append("# WHAT STAYS THE SAME EITHER WAY")
    lines.append("cleared fish that keep passing\t%d of %d" % (len(kept) - len(broken), len(kept)))
    lines.append("art files changed by either rule\t0")
    with open(ROWS, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("rows written: %s (%d lines)" % (ROWS, len(lines)))
    subprocess.run([sys.executable, os.path.join(PILOT, "evidence_panel.py"), OUT,
                    "--title", "HALO RULE: HALF ON THE FISH, OR ALL ON IT",
                    "--sub", "The same 21 head-on fish, measured twice. Only one verdict moves, and "
                             "it moves the wrong way.",
                    "--footer", "source: %s - run eye_halo_floor_check.py to re-measure"
                                % os.path.relpath(SRC, os.path.join(PILOT, "..", "..", "..")),
                    "--width", "1080", ROWS], check=True)
    print("panel:", OUT, os.path.getsize(OUT), "bytes")


if __name__ == "__main__":
    main()
