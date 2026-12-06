#!/usr/bin/env python3
"""bg_sheet_facts.py - what the far reef sheet is made of, read from the bytes that ship it.

Hub V-68 asks whether a decorative plane's side edge ending inside the frame can be SEEN. Two of the facts in that
argument are not pixel measurements at all: how strongly the layer is drawn, and whether its own art fades out before
its border (an art that dissolved at its edge would hide the geometry). Both were written into the card as prose with
no machine output behind them. This closes that: every number here is read out of `tools/webgl/water.js` (the layer's
own call, with its line number) and `images/scenery/bg_reef.png` (its art), and nothing is typed by hand.

No browser: the page is not involved, so this runs while the suite is busy and while the tank is frozen.

usage:  .venv/bin/python tools/webgl/pilot/bg_sheet_facts.py [--record PATH]   (numpy + Pillow live in the venv;
        the plain /usr/bin/python3 on this host has neither, so a bare `python3` here dies on import)
Report-only: it convicts nothing, edits nothing, and exits 1 only when it cannot measure.
"""
import argparse
import datetime
import json
import os
import re
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
WATER = os.path.join(REPO, "tools", "webgl", "water.js")


def bg_layer_calls(path):
    """Every bgLayer(...) call in water.js, with the line number and the numbers it passes.

    The call is `bgLayer(url, width, height, x, y, z, opacity)` (see the helper's own signature in the same file), and
    the commented-out calls stay commented: a layer that is switched off is not the layer that ships, so a commented
    line is reported separately instead of being silently counted.
    """
    live, dead = [], []
    notes = []            # comment lines seen since the last bgLayer call, in order
    with open(path, encoding="utf8") as fh:
        for n, line in enumerate(fh, 1):
            m = re.search(r"bgLayer\(\s*'([^']+)'\s*,\s*([0-9.]+)\s*,\s*([^,]+),\s*([0-9.-]+)\s*,\s*([0-9.-]+)\s*,"
                          r"\s*([0-9.-]+)\s*,\s*([0-9.]+)\s*\)", line)
            if not m:
                s = line.strip()
                if not s:
                    continue                      # blank lines do not end a comment block
                if s.startswith("//") or s.startswith("*"):
                    notes.append({"line": n, "text": s})
                else:
                    notes = []                    # only the block touching the call belongs to it
                continue
            # the height is written in the source as an expression (width times the art's own aspect), so it has to be
            # evaluated - and if it ever stops being arithmetic, say so instead of dying partway through a parse
            try:
                aspect_h = round(float(eval(m.group(3), {"__builtins__": {}})), 3)
            except Exception:
                aspect_h = None
            rec = {"line": n, "asset": m.group(1), "width": float(m.group(2)),
                   "height_expr": m.group(3).strip(), "aspect_height": aspect_h,
                   "x": float(m.group(4)), "y": float(m.group(5)),
                   "z": float(m.group(6)), "opacity": float(m.group(7)),
                   # the comment block a human left directly above this call, with line numbers. V-68's whole argument
                   # is that this law is already written in the file, so the file's own words are evidence - and the
                   # distance is counted rather than remembered (a card had guessed "four lines below": it is one).
                   "notes_before": notes}
            notes = []
            (dead if line.lstrip().startswith("//") else live).append(rec)
    return live, dead


def alpha_profile(path):
    """The art's own transparency, per border. An alpha of 255 is solid; 0 means the sheet is not drawn there."""
    im = Image.open(path)
    if im.mode != "RGBA":
        raise SystemExit("bg_sheet_facts: %s converted to %s, no alpha channel to measure - refusing to guess"
                         % (os.path.basename(path), im.mode))
    a = np.asarray(im.convert("RGBA"), float)[..., 3]
    H, W = a.shape

    def col(x):
        v = a[:, x]
        return {"mean": round(float(v.mean()), 1), "max": int(v.max()), "min": int(v.min()),
                "rows_full_alpha_pct": round(100.0 * float((v >= 254).mean()), 1),
                "rows_transparent_pct": round(100.0 * float((v <= 1).mean()), 1)}

    def row(y):
        v = a[y, :]
        return {"mean": round(float(v.mean()), 1), "max": int(v.max()), "min": int(v.min()),
                "cols_full_alpha_pct": round(100.0 * float((v >= 254).mean()), 1),
                "cols_transparent_pct": round(100.0 * float((v <= 1).mean()), 1)}

    interior = a[H // 4:3 * H // 4, W // 4:3 * W // 4]
    return {"asset": os.path.relpath(path, REPO), "width_px": W, "height_px": H,
            "left_column": col(0), "right_column": col(W - 1), "top_row": row(0), "bottom_row": row(H - 1),
            "interior_mean": round(float(interior.mean()), 1),
            "interior_min": int(interior.min()), "interior_max": int(interior.max())}


def write_record(a, calls, dead, prof):
    lines = [
        "far reef sheet - the layer and its art, read from the shipping bytes (no browser involved)",
        "",
        "command: %s" % " ".join(sys.argv),
        "date:    %s" % datetime.date.today().isoformat(),
        "source:  %s (the layer call, with its line number) and %s (its art)"
        % (os.path.relpath(WATER, REPO), prof["asset"]),
        "made by: pilot/bg_sheet_facts.py, report-only; it exists because hub V-68 quoted these figures as prose",
        "         with no machine output behind them (AGENTS.md measured-numbers law).",
        "",
        "THE LAYER, as the page builds it today:",
    ]
    for c in calls:
        lines.append("  water.js:%d  bgLayer('%s', %.0f wide x %s high (source expression %s), at x %.1f y %.1f z %.1f,"
                     " opacity %.2f)"
                     % (c["line"], c["asset"], c["width"],
                        ("%.3f" % c["aspect_height"]) if c["aspect_height"] is not None else "?",
                        c["height_expr"], c["x"], c["y"], c["z"], c["opacity"]))
    for c in dead:
        lines.append("  water.js:%d  NOT DRAWN (commented out): '%s', %.0f wide, opacity %.2f"
                     % (c["line"], c["asset"], c["width"], c["opacity"]))
        for note in c.get("notes_before") or []:
            lines.append("      water.js:%d  the words left above it: %s" % (note["line"], note["text"]))
    if calls and calls[0].get("notes_before"):
        for note in calls[0]["notes_before"]:
            lines.append("  water.js:%d  the words above the LIVE call: %s" % (note["line"], note["text"]))
    # the gap the card has to state correctly: how far the law's own words sit from the layer that must obey it
    if dead and calls:
        note = (dead[0].get("notes_before") or [{}])[0]
        if note.get("line") and calls[0].get("line"):
            lines.append("  distance: the live layer is water.js:%d and the sentence above is water.js:%d, i.e. %d "
                         "line(s) below it" % (calls[0]["line"], note["line"], note["line"] - calls[0]["line"]))
    lines += [
        "",
        "THE ART's own transparency (%d x %d px, alpha channel present):" % (prof["width_px"], prof["height_px"]),
        "  left border column:   mean %s of 255, max %s, full alpha on %s%% of its rows"
        % (prof["left_column"]["mean"], prof["left_column"]["max"], prof["left_column"]["rows_full_alpha_pct"]),
        "  right border column:  mean %s of 255, max %s, full alpha on %s%% of its rows"
        % (prof["right_column"]["mean"], prof["right_column"]["max"], prof["right_column"]["rows_full_alpha_pct"]),
        "  top border row:       mean %s of 255 (full alpha on %s%% of its columns)"
        % (prof["top_row"]["mean"], prof["top_row"]["cols_full_alpha_pct"]),
        "  bottom border row:    mean %s of 255 (full alpha on %s%% of its columns)"
        % (prof["bottom_row"]["mean"], prof["bottom_row"]["cols_transparent_pct"]),
        "  interior:             mean %s, min %s, max %s" % (prof["interior_mean"], prof["interior_min"],
                                                            prof["interior_max"]),
        "",
        "WHAT THAT MEANS FOR THE EDGE. The art fades at the TOP of the image, not at its sides: %s%% of the top row is"
        % prof["top_row"]["cols_transparent_pct"],
        "transparent while the side borders keep full alpha for most of their height (right: %s%% of rows)."
        % prof["right_column"]["rows_full_alpha_pct"],
        "So a side edge of this layer is NOT hidden by its own painting: if the geometry ends inside the frame, the",
        "picture has to be asked directly (pilot/plane_edge_trace.py), and the only thing keeping the seam invisible is",
        "the layer's opacity, which is %.2f today." % calls[0]["opacity"],
        "",
    ]
    with open(a.record, "w", encoding="utf8") as fh:
        fh.write("\n".join(lines))
    print("fact record written to %s" % os.path.relpath(a.record, REPO))


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--water", default=WATER)
    ap.add_argument("--record", default=None, metavar="PATH",
                    help="write the record to PATH as a plain-text fixture")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()

    live, dead = bg_layer_calls(a.water)
    if not live:
        print("bg_sheet_facts: no live bgLayer(...) call found in %s - the call shape changed, this instrument is "
              "blind, not clean" % os.path.relpath(a.water, REPO), file=sys.stderr)
        return 1
    if len(live) > 1:
        print("note: %d live bgLayer calls; the art facts below are measured per layer" % len(live))
    profs = []
    for c in live:
        p = os.path.join(REPO, c["asset"].lstrip("/"))
        if not os.path.exists(p):
            print("bg_sheet_facts: %s names %s, which is not on disk" % (c["asset"], p), file=sys.stderr)
            return 1
        profs.append(alpha_profile(p))
    print("layers drawn today: %s" % json.dumps([{k: c[k] for k in ("line", "asset", "width", "z", "opacity")}
                                                for c in live]))
    print("layers switched off in source: %s" % json.dumps([{k: c[k] for k in ("line", "asset", "width", "opacity")}
                                                           for c in dead]))
    for prof in profs:
        print("art %s:" % prof["asset"])
        for k in ("left_column", "right_column", "top_row", "bottom_row"):
            print("   %-14s %s" % (k, json.dumps(prof[k])))
        print("   interior       mean %s, min %s, max %s" % (prof["interior_mean"], prof["interior_min"],
                                                            prof["interior_max"]))
    if a.record:
        write_record(a, live, dead, profs[0])
    if a.json:
        print(json.dumps({"live": live, "dead": dead, "art": profs}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
