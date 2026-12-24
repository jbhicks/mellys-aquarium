#!/usr/bin/env python3
"""eye_anchor_integrity.py — is the fleet gate looking at EYES?

WHY. FISH-ART-10 E1 already ruled once that a single-species-calibrated pixel
detector is not a fleet gate (15 of 21 "fails" were the probe, not the fish). The
four in-domain eye defects (anthias, garibaldi, mandarin_fish, stripebelly_puffer)
have never been individually human-anchored, and on the head-on turn2 cells a
high-contrast silhouette edge or fin ray can outscore a real pupil. So before any
art is edited to satisfy the law, measure whether the anchor is an eye.

WHAT IT MEASURES, in the probe's OWN coordinate space (same cell splitter, same
upscale, same alpha floor, same ring/arc functions - no re-implementation):
  bg_in_ring   fraction of the law's ring annulus that is BACKGROUND (alpha below
               the gate's floor). An eye sits inside the head; an anchor whose ring
               eats background is sitting on the silhouette edge.
  edge_dist    distance from the anchor centre to the silhouette boundary, in radii.
  interior_alt the most pupil-like FULLY INTERIOR dark disc (eroded by one radius, so
               edge and fin-tip candidates are structurally excluded), and the law's
               OWN numbers re-scored on that candidate. If an interior candidate
               passes the ring/arc law that the chosen anchor fails, the gate picked
               wrong - that is the finding, in the gate's own units.

Usage: .venv/bin/python tools/webgl/pilot/eye_anchor_integrity.py
       (--json PATH replays a deliberate candidate; with no argument this reads the TRACKED
       published snapshot, tools/webgl/pilot/eye_readability_probe.json)
"""
import argparse
import importlib.util
import json
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")

_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)


def law_on(L, M, cy, cx, r, Hm, x0, x1, y0, y1):
    """The gate's own ring/arc measurement at one candidate centre."""
    thr = erp.ring_threshold(L, M, cy, cx, r, Hm) if hasattr(erp, "ring_threshold") else None
    if thr is None:
        # same expression the module uses for the annulus threshold
        inner = max(2, int(round(r * 0.55)))
        yy, xx = np.ogrid[:L.shape[0], :L.shape[1]]
        d2 = (yy - cy) ** 2 + (xx - cx) ** 2
        ann = (d2 >= (r + 1) ** 2) & (d2 <= (r + max(2, inner)) ** 2) & M
        thr = float(np.percentile(L[ann], 75)) if ann.sum() else 0.0
    arc = erp.arc_fraction(L, M, cy, cx, r, thr)
    inner = max(2, int(round(r * 0.55)))
    yy, xx = np.ogrid[:L.shape[0], :L.shape[1]]
    d2 = (yy - cy) ** 2 + (xx - cx) ** 2
    disc = d2 <= inner ** 2
    ring = (d2 >= (r + 1) ** 2) & (d2 <= (r + max(2, inner)) ** 2)
    return {"thr": round(float(thr), 1), "arc": round(float(arc), 3),
            "disc": round(float(L[disc & M].mean()), 1) if (disc & M).sum() else -1.0,
            "ring": round(float(L[ring & M].mean()), 1) if (ring & M).sum() else -1.0}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", default=os.path.join(ROOT, "tools", "webgl", "pilot",
                                                    "eye_readability_probe.json"))
    ap.add_argument("--out", default=os.path.join(ROOT, "tools", "webgl", "shots", "EYE4"))
    a = ap.parse_args()
    d = json.load(open(a.json))
    sp = d["species"]
    if not any(str(k).endswith("_r") for k in sp):
        sys.exit("%s is not the --fleet snapshot (species keys must be <stem>_r). "
                 "Run: eye_readability_probe.py --fleet --json <path>" % a.json)
    os.makedirs(a.out, exist_ok=True)
    UP, ALPHA, ERF = erp.UP, erp.ALPHA, erp.EYE_R_FRACS

    rows = []
    for key, rec in sorted(sp.items()):
        if rec.get("head_on_cell") is None or "disc" not in rec.get("measure", {}):
            rows.append({"stem": key[:-2], "verdict": rec.get("verdict"), "skipped": rec.get("class")})
            continue
        m = rec["measure"]
        dc = m["disc"]
        if not dc or dc.get("pos") is None:
            rows.append({"stem": key[:-2], "verdict": rec.get("verdict"), "skipped": "no_disc_pos"})
            continue
        sheet = os.path.join(FISH, rec["sheet"])
        cell = erp.split_cells(sheet)[rec["head_on_cell"]]
        h, w = cell.shape[:2]
        big = np.asarray(Image.fromarray(cell).resize((w * UP, h * UP), Image.NEAREST))
        M = big[..., 3] > ALPHA
        L = erp.lum(big)
        cy, cx = dc["pos"][1], dc["pos"][0]
        r = dc["r"]
        # 1. how much of the law's annulus is background?
        inner = max(2, int(round(r * 0.55)))
        yy, xx = np.ogrid[:L.shape[0], :L.shape[1]]
        d2 = (yy - cy) ** 2 + (xx - cx) ** 2
        ring = (d2 >= (r + 1) ** 2) & (d2 <= (r + max(2, inner)) ** 2)
        bg = float((~M[ring]).mean()) if ring.sum() else 1.0
        # 2. distance from the anchor to the silhouette boundary
        bnd = M & ~ndimage.binary_erosion(M, iterations=1)
        if bnd.any():
            by, bx = np.where(bnd)
            edge = float(np.hypot(by - cy, bx - cx).min()) / max(r, 1)
        else:
            edge = float("nan")
        # 3. the most pupil-like FULLY INTERIOR dark disc
        interior = ndimage.binary_erosion(M, iterations=int(round(r)))
        k = 2 * inner + 1
        sm = ndimage.uniform_filter(L, size=k)
        sm_masked = np.where(interior, sm, 1e9)
        rows_out = {"stem": key[:-2], "verdict": rec.get("verdict"), "cell": rec["head_on_cell"],
                    "bg_in_ring": round(bg, 3), "edge_over_r": round(edge, 2),
                    "chosen_arc": dc["arc"], "chosen_rh": dc["ring_over_head"],
                    "chosen_rd": dc["ring_over_disc"]}
        if interior.sum() > (2 * inner) ** 2:
            iy, ix = np.unravel_index(np.argmin(sm_masked), sm.shape)
            alt = law_on(L, M, iy, ix, r, m["head_mean_luma"], 0, 0, 0, 0)
            rows_out["alt_pos"] = [int(ix), int(iy)]      # UP=6 space, same as disc.pos
            rows_out["alt_arc"] = alt["arc"]
            rows_out["alt_rh"] = round(alt["ring"] / max(m["head_mean_luma"], 1e-6), 2)
            rows_out["alt_rd"] = round(alt["ring"] / max(alt["disc"], 1e-6), 2)
            rows_out["alt_dist_over_headw"] = round(float(np.hypot(iy - cy, ix - cx)) / UP
                                                    / max(m["content_wh"][0] / UP, 1), 3)
            rows_out["alt_passes_l1"] = bool(alt["arc"] >= erp.ARC_MIN
                                             and rows_out["alt_rh"] >= erp.RING_HEAD_MIN)
        rows.append(rows_out)

    fails = [x for x in rows if x.get("verdict") == "FAIL"]
    passes = [x for x in rows if x.get("verdict") == "PASS"]
    hdr = ("%-22s %-8s %5s %8s %8s | %8s %7s %7s %6s | %7s %7s %7s" %
           ("species", "verdict", "cell", "bg_in_r", "edge/r", "arc", "ring/h", "ring/d", "r",
            "alt arc", "alt r/h", "alt r/d"))
    lines = ["EYE ANCHOR INTEGRITY - is the fleet gate's anchor an eye, or a silhouette edge?",
             "(bg_in_ring = share of the law's annulus that is background; edge/r = anchor",
             "distance to the silhouette boundary in radii; alt_* = the same law re-scored",
             "on the most pupil-like FULLY INTERIOR dark disc)", "", hdr, "-" * len(hdr)]
    for grp, name in ((fails, "FAILS (the four in-domain defects)"),
                      (passes, "PASS anchors (control group)")):
        lines.append("\n%s:" % name)
        for x in sorted(grp, key=lambda y: -y.get("bg_in_ring", 0)):
            if "alt_arc" not in x:
                lines.append("%-22s %-8s  (skipped: %s)" % (x["stem"], x["verdict"], x.get("skipped")))
                continue
            lines.append("%-22s %-8s %5s %8.3f %8.2f | %8.2f %7.2f %7.2f %6s | %7.2f %7.2f %7.2f%s"
                         % (x["stem"], x["verdict"], x["cell"], x["bg_in_ring"], x["edge_over_r"],
                            x["chosen_arc"], x["chosen_rh"], x["chosen_rd"], "",
                            x["alt_arc"], x["alt_rh"], x["alt_rd"],
                            "  <- interior candidate PASSES L1" if x.get("alt_passes_l1") else ""))
    def med(g, k):
        v = [x[k] for x in g if k in x and x[k] == x[k]]
        return round(float(np.median(v)), 3) if v else float("nan")
    lines += ["", "GROUP MEDIANS (the discriminator):",
              "  bg_in_ring  FAILs %.3f   PASSes %.3f" % (med(fails, "bg_in_ring"), med(passes, "bg_in_ring")),
              "  edge/r      FAILs %.2f   PASSes %.2f" % (med(fails, "edge_over_r"), med(passes, "edge_over_r")),
              "  chosen arc  FAILs %.2f   PASSes %.2f" % (med(fails, "chosen_arc"), med(passes, "chosen_arc")),
              "  alt arc     FAILs %.2f   PASSes %.2f" % (med(fails, "alt_arc"), med(passes, "alt_arc"))]
    n_edge = sum(1 for x in fails if x.get("bg_in_ring", 0) > 0.25)
    lines.append("  FAILs whose ring eats >25%% background: %d of %d" % (n_edge, len(fails)))
    lines.append("  FAILs where a fully interior candidate passes L1: %d of %d"
                 % (sum(1 for x in fails if x.get("alt_passes_l1")), len(fails)))
    out = os.path.join(a.out, "anchor_integrity.txt")
    open(out, "w").write("\n".join(lines) + "\n")
    json.dump(rows, open(os.path.join(a.out, "anchor_integrity.json"), "w"), indent=1)
    print("\n".join(lines))
    print("\nwrote", out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
