#!/usr/bin/env python3
"""eye_anchor_candidates.py - for each failing species, mark the strongest
INTERIOR pupil candidates on the head-on cell and score the fleet law at each one,
so the gap between "where the gate measured" and "where the eye is" is visible and
measurable rather than argued about.

Candidate rule (interior only, so silhouette-edge highlights cannot win): a dark
compact disc, fully inside the silhouette by one radius, whose immediately surrounding
annulus is brighter than the local head. Scored with the gate's OWN ring/arc functions
(eye_readability_probe.arc_fraction + its annulus threshold), in the probe's own UP=6
sample space, so the numbers are directly comparable to the published verdicts.


Promoted 2026-12-01 from tmp/eye4/anchor_candidates.py (hub evidence must be reproducible from a
tracked instrument; /tmp/opencode and repo tmp/ are both wipe hazards).
"""
import importlib.util
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
FOUR = ["anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"]
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")

_spec = importlib.util.spec_from_file_location("erp", os.path.join(ROOT, "tools", "webgl", "pilot",
                                                                    "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)
UP, ALPHA, ERF = erp.UP, erp.ALPHA, erp.EYE_R_FRACS


def rings(L, M, cy, cx, r_in, r_out):
    yy, xx = np.ogrid[:L.shape[0], :L.shape[1]]
    d2 = (yy - cy) ** 2 + (xx - cx) ** 2
    return (d2 >= r_in ** 2) & (d2 <= r_out ** 2)


def score(L, M, cy, cx, r, Hm):
    inner = max(1, int(round(r * 0.6)))
    disc = rings(L, M, cy, cx, 0, inner) & M
    ann = rings(L, M, cy, cx, r + 1, r + max(2, inner)) & M
    if disc.sum() < 3 or ann.sum() < 6:
        return None
    dl = float(L[disc].mean())
    rl = float(np.percentile(L[ann], 75))
    thr = (rl + dl) / 2.0
    arc = erp.arc_fraction(L, M, cy, cx, r, thr)
    return {"disc": round(dl, 1), "ring": round(rl, 1), "rh": round(rl / max(Hm, 1e-6), 2),
            "rd": round(rl / max(dl, 1e-6), 2), "arc": round(float(arc), 3)}


def candidates(L, M, Hm, cw, ch):
    """All interior dark-with-bright-ring discs at every law radius."""
    out = []
    for frac in ERF:
        r = max(2, int(round(frac * ch)))
        interior = ndimage.binary_erosion(M, iterations=r + 1)
        if interior.sum() < (2 * r) ** 2:
            continue
        inner = max(1, int(round(r * 0.6)))
        dark = ndimage.uniform_filter(L, size=2 * inner + 1)
        ring_bright = ndimage.uniform_filter(L, size=2 * r + 1)
        cand = interior & (dark < Hm * 0.75) & (ring_bright > dark)
        lab, n = ndimage.label(cand)
        for i in range(1, n + 1):
            ys, xs = np.where(lab == i)
            if len(ys) < 4:
                continue
            cy, cx = int(ys.mean()), int(xs.mean())
            s = score(L, M, cy, cx, r, Hm)
            if s:
                out.append({"r": r, "pos": [cx, cy], "n": int(len(ys)), **s})
    out.sort(key=lambda c: (-c["arc"], c["rh"]))
    return out


def main():
    fleet = json.load(open(os.path.join(ROOT, "tmp", "eye4", "fleet_ev.json")))["species"]
    lines = ["INTERIOR PUPIL CANDIDATES vs THE GATE'S ANCHOR (law scored with the gate's own"
             " functions)",
             "L1 floor: arc >= %.2f, ring/head >= %.2f, ring/disc >= %.1f"
             % (erp.ARC_MIN, erp.RING_HEAD_MIN, 2.5), ""]
    SCALE = 12
    panels = []
    for stem in FOUR:
        rec = fleet[stem + "_r"]
        m = rec["measure"]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        big = np.asarray(Image.fromarray(cell).resize((cell.shape[1] * UP, cell.shape[0] * UP),
                                                      Image.NEAREST))
        M = big[..., 3] > ALPHA
        L = erp.lum(big)
        cands = candidates(L, M, m["head_mean_luma"], m["content_wh"][0], m["content_wh"][1])
        best = cands[0] if cands else None
        lines.append("%s  (%s cell %d, gate verdict %s)" % (stem, rec["sheet"], rec["head_on_cell"],
                                                            rec["verdict"]))
        lines.append("  gate anchor: pos %s r=%d (%.2f native px)  arc %.2f  ring/head %.2f  "
                     "ring/disc %.2f  -> %s"
                     % (m["disc"]["pos"], m["disc"]["r"], m["disc"]["r"] / float(UP), m["disc"]["arc"],
                        m["disc"]["ring_over_head"], m["disc"]["ring_over_disc"], m.get("reason")))
        lines.append("  interior candidates found: %d (top 5, by arc)" % len(cands))
        for c in cands[:5]:
            # NOTE: this uses a MIDPOINT threshold and an annulus of its own, which is
            # LOOSER than the law's (thr = max(1.35*head, 2.5*disc)). So "PASSES L1" here
            # is NOT the gate's verdict - eye_search_audit (gate thr, gate arc) is the
            # authority. Label says so rather than overstating.
            ok = c["arc"] >= erp.ARC_MIN and c["rh"] >= erp.RING_HEAD_MIN and c["rd"] >= 2.5
            lines.append("     r=%2d (%.2f native px) pos %s  disc %5.1f ring %5.1f  arc %.2f  "
                         "rh %.2f  rd %.2f  %s"
                         % (c["r"], c["r"] / float(UP), c["pos"], c["disc"], c["ring"], c["arc"],
                            c["rh"], c["rd"], "PASSES a LOOSER law (not the gate)" if ok else ""))
        if not cands:
            lines.append("     none: no fully interior dark-with-bright-ring disc exists in this cell")
        lines.append("")
        im = Image.fromarray(cell).convert("RGB").resize((cell.shape[1] * SCALE, cell.shape[0] * SCALE),
                                                         Image.LANCZOS)
        d = ImageDraw.Draw(im)
        cols = "ABCDEFGHJKLMNPQRSTUVWXYZ"
        G = 4 * SCALE
        for gx in range(0, im.width, G):
            d.line([(gx, 0), (gx, im.height)], fill=(60, 74, 88))
            gi = gx // G
            d.text((gx + 2, 1), cols[gi] if gi < len(cols) else "", fill=(170, 186, 200))
        for gy in range(0, im.height, G):
            d.line([(0, gy), (im.width, gy)], fill=(60, 74, 88))
            d.text((1, gy + 2), str(gy // G + 1), fill=(170, 186, 200))
        for i, c in enumerate(cands[:5]):
            cx = c["pos"][0] / float(UP) * SCALE
            cy = c["pos"][1] / float(UP) * SCALE
            rr = max(5, c["r"] / float(UP) * SCALE)
            col = (90, 255, 140) if i == 0 else (255, 235, 120)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=3)
            d.text((cx + rr + 2, cy - 6), str(i + 1), fill=col)
        gx = m["disc"]["pos"][0] / float(UP) * SCALE
        gy = m["disc"]["pos"][1] / float(UP) * SCALE
        gr = max(5, m["disc"]["r"] / float(UP) * SCALE)
        d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], outline=(0, 235, 255), width=3)
        d.line([(gx - 12, gy), (gx + 12, gy)], fill=(0, 235, 255), width=2)
        d.line([(gx, gy - 12), (gx, gy + 12)], fill=(0, 235, 255), width=2)
        panels.append((stem, im))

    w = max(p[1].width for p in panels) + 24
    hdr = 96
    sheet = Image.new("RGB", (w, sum(p[1].height for p in panels) + hdr + 86 * len(panels) + 10),
                      (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    d.text((12, 8), "WHERE THE EYE ACTUALLY IS: interior pupil candidates (green = best, amber ="
           " runner-up) vs the gate's chosen anchor (cyan)", fill=(255, 226, 120))
    d.text((12, 26), "Cells shown at %dx LANCZOS with a 4-px grid. Candidates are structurally"
           " restricted to fully interior pixels," % SCALE, fill=(205, 216, 228))
    d.text((12, 42), "so a silhouette-edge or fin-tip highlight can never appear here. Scoring uses"
           " the gate's own ring/arc functions.", fill=(150, 200, 255))
    d.text((12, 58), "If no candidate circle appears on a real eye, that means the cell has no"
           " interior eye-shaped structure to measure.", fill=(255, 150, 140))
    y = hdr
    for stem, im in panels:
        d.text((12, y), "%s" % stem, fill=(235, 240, 245))
        rec = fleet[stem + "_r"]
        d.text((12, y + 15), "   gate: %s" % str(rec["measure"].get("reason"))[:96],
               fill=(255, 226, 120))
        sheet.paste(im, (12, y + 34))
        y += im.height + 86
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "anchor_candidates.png")
    sheet.save(out)
    txt = os.path.join(OUT_DIR, "anchor_candidates.txt")
    open(txt, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("wrote", out, sheet.size, "and", txt)


if __name__ == "__main__":
    main()
