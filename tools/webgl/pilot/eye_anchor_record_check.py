#!/usr/bin/env python3
"""Re-check the human-verified eye anchor record against the shipped bytes (report-only).

Why this exists: VERIFY-53 (signed 2026-12-04) recorded one human-verified anchor, and the E1 ruling makes
that anchor the precondition for any fleet-wide verdict out of a pixel heuristic. While writing the record
down I nearly attested a wrong pixel: the probe prints its disc position in the upscaled CELL, and dividing
by the upscale factor without the cell offset lands on a bright flank three cells away (luma 143 where the
pupil reads 3.3). A human anchor with the wrong coordinate is worse than none, so the arithmetic is checked
rather than trusted.

Also, as everywhere in this lane: plant a fake for every instrument. `--selftest` corrupts the record three
different ways and requires each to be caught.

Exit 0 = every recorded claim matches the bytes. Exit 1 = the record has drifted from the art.
"""
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
RECORD = os.path.join(HERE, "eye_anchors_human_verified.json")
LUMA_TOL = 0.5


def load():
    with open(RECORD, encoding="utf-8") as fh:
        return json.load(fh)


def probe_to_sheet(rec, probe_xy):
    """The documented mapping, in code, so the prose in the record cannot drift from the check."""
    up = rec["upscale"]
    cx = int(round(probe_xy[0] / float(up)))
    cy = int(round(probe_xy[1] / float(up)))
    w = rec["sheet_wh"][0]
    cell_w = int(round(w / float(rec["cells"])))
    return [rec["cell"] * cell_w + cx, cy]


def check(name, rec, fails, luma_tol=LUMA_TOL, force_xy=None):
    path = os.path.join(REPO, rec["sheet"])
    if not os.path.exists(path):
        fails.append("%s: sheet %s is not in this tree" % (name, rec["sheet"]))
        return
    a = np.array(Image.open(path).convert("RGBA")).astype(float)
    lum, alpha = a[..., :3].mean(2), a[..., 3] > 8
    if [a.shape[1], a.shape[0]] != list(rec["sheet_wh"]):
        fails.append("%s: record says %s x %s, bytes are %d x %d - re-derive the anchor"
                     % (name, rec["sheet_wh"][0], rec["sheet_wh"][1], a.shape[1], a.shape[0]))
        return
    derived = probe_to_sheet(rec, rec["probe_upscaled_cell_xy"])
    want = list(force_xy) if force_xy else list(rec["native_sheet_xy"])
    if derived != want:
        fails.append("%s: recorded native xy %s, the documented mapping gives %s"
                     % (name, want, derived))
    x, y = want
    if not (0 <= x < a.shape[1] and 0 <= y < a.shape[0]):
        fails.append("%s: anchor %s is off the sheet" % (name, want))
        return
    if not alpha[y, x]:
        fails.append("%s: anchor %s is on a transparent pixel - not an eye on this sheet" % (name, want))
        return
    got = float(lum[y, x])
    if abs(got - rec["measured"]["native_luma_at_anchor"]) > luma_tol:
        fails.append("%s: anchor luma is %.1f, record says %.1f (tol %.1f)"
                     % (name, got, rec["measured"]["native_luma_at_anchor"], luma_tol))
    cw = int(round(rec["sheet_wh"][0] / float(rec["cells"])))
    sub = lum[:, rec["cell"] * cw:rec["cell"] * cw + cw]
    sm = alpha[:, rec["cell"] * cw:rec["cell"] * cw + cw]
    cmin = float(sub[sm].min())
    if got > cmin + luma_tol:
        fails.append("%s: anchor reads %.1f but the head-on cell has %.1f - the anchor is not the dark of "
                     "the eye" % (name, got, cmin))
    if abs(cmin - rec["measured"]["cell_min_luma"]) > luma_tol:
        fails.append("%s: cell minimum is %.1f, record says %.1f - art moved under the record"
                     % (name, cmin, rec["measured"]["cell_min_luma"]))
    if not fails:
        # an instrument that prints OK next to its own failure is how a suite learns to lie
        # ring/disc is ECHOED, not verified: it lives in the probe's 6x resample and cannot be re-derived
        # from native pixels, so printing it bare would imply a check that does not happen.
        print("  %-14s xy %-10s luma %-6.1f cell min %-6.1f ring/disc %.3f (recorded, not re-derived)  OK"
              % (name, want, got, cmin, rec["measured"]["ring_over_disc"]))


def main():
    rec = load()
    if "--selftest" in sys.argv:
        return selftest()
    fails = []
    print("eye anchor record: %s" % RECORD)
    for name, one in sorted(rec["anchors"].items()):
        check(name, one, fails)
    if fails:
        for f in fails:
            print("  FAIL " + f)
        raise SystemExit(1)
    print("anchor-record check: PASS (%d anchor(s) match the shipped bytes)" % len(rec["anchors"]))


def selftest():
    """Three planted fakes: each corruption must be named, or the checker is decorative."""
    rec = load()
    cases = [
        ("wrong native xy (the off-by-cell trap I nearly attested)",
         lambda r: r.update({"native_sheet_xy": [r["native_sheet_xy"][0] - 440, r["native_sheet_xy"][1]]})),
        ("wrong recorded luma (art moved under the record)",
         lambda r: r["measured"].update({"native_luma_at_anchor": 90.0})),
        ("wrong cell minimum (the strip is not what was measured)",
         lambda r: r["measured"].update({"cell_min_luma": 60.0})),
    ]
    bad = 0
    for label, mutate in cases:
        import copy
        one = copy.deepcopy(rec["anchors"]["yellow_tang"])
        mutate(one)
        fails = []
        check("yellow_tang", one, fails)
        if fails:
            print("  PLANTED %-58s caught: %s" % (label, fails[0][:96]))
        else:
            print("  PLANTED %-58s MISSED - checker is decorative" % label)
            bad += 1
    fails = []
    check("yellow_tang", rec["anchors"]["yellow_tang"], fails)
    if fails:
        print("  CONTROL clean record reported %s" % fails[0][:80])
        bad += 1
    else:
        print("  CONTROL clean record passes")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
