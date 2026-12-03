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
    fleet = erp.load_fleet()["species"]
    lines = ["INTERIOR PUPIL CANDIDATES vs THE GATE'S ANCHOR (law scored with the gate's own"
             " functions)",
             "L1 floor: arc >= %.2f, ring/head >= %.2f, ring/disc >= %.1f"
             % (erp.ARC_MIN, erp.RING_HEAD_MIN, 2.5), ""]
    title_f = panel_font.load(panel_font.SANS_BOLD, 19, "title")
    head_f = panel_font.load(panel_font.SANS_BOLD, 17, "heading")
    body_f = panel_font.load(panel_font.SANS, 15, "body")
    mono_f = panel_font.load(panel_font.MONO, 14, "mono")
    grid_f = panel_font.load(panel_font.MONO, 13, "grid")
    badge_f = panel_font.load(panel_font.SANS_BOLD, 14, "badge")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))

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
        col_box = d.textbbox((0, 0), "A", font=grid_f)
        col_h = col_box[3] - col_box[1]
        for gx in range(0, im.width, G):
            d.line([(gx, 0), (gx, im.height)], fill=(60, 74, 88))
            gi = gx // G
            lbl = cols[gi] if gi < len(cols) else ""
            if lbl and gx + 4 + d.textlength(lbl, font=grid_f) <= im.width - 2:
                d.text((gx + 4, 2), lbl, font=grid_f, fill=(170, 186, 200))
        for gy in range(0, im.height, G):
            d.line([(0, gy), (im.width, gy)], fill=(60, 74, 88))
            lbl = str(gy // G + 1)
            ry = gy + col_h + 6
            if ry + col_h <= im.height - 2:
                d.text((3, ry), lbl, font=grid_f, fill=(170, 186, 200))
        placed_badges = []
        for i, c in enumerate(cands[:5]):
            cx = c["pos"][0] / float(UP) * SCALE
            cy = c["pos"][1] / float(UP) * SCALE
            rr = max(5, c["r"] / float(UP) * SCALE)
            col = (90, 255, 140) if i == 0 else (255, 235, 120)
            d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=col, width=3)
            lbl = str(i + 1)
            tb = d.textbbox((0, 0), lbl, font=badge_f)
            tw, th = tb[2] - tb[0], tb[3] - tb[1]
            slots = [
                (cx + rr + 4, cy - th / 2.0),
                (cx - rr - tw - 4, cy - th / 2.0),
                (cx - tw / 2.0, cy - rr - th - 4),
                (cx - tw / 2.0, cy + rr + 4),
                (cx + rr + 4, cy + rr + 2),
                (cx - rr - tw - 4, cy - rr - th - 2),
            ]
            tx, ty = slots[0]
            for sx, sy in slots:
                sx = min(max(2.0, sx), im.width - tw - 2.0)
                sy = min(max(2.0, sy), im.height - th - 2.0)
                box = (sx - 2, sy - 2, sx + tw + 2, sy + th + 2)
                if not any(box[0] < p[2] and box[2] > p[0] and box[1] < p[3] and box[3] > p[1]
                           for p in placed_badges):
                    tx, ty = sx, sy
                    break
            else:
                tx = min(max(2.0, tx), im.width - tw - 2.0)
                ty = min(max(2.0, ty), im.height - th - 2.0)
            placed_badges.append((tx - 2, ty - 2, tx + tw + 2, ty + th + 2))
            d.text((tx, ty), lbl, font=badge_f, fill=col)
        gx = m["disc"]["pos"][0] / float(UP) * SCALE
        gy = m["disc"]["pos"][1] / float(UP) * SCALE
        gr = max(5, m["disc"]["r"] / float(UP) * SCALE)
        d.ellipse([gx - gr, gy - gr, gx + gr, gy + gr], outline=(0, 235, 255), width=3)
        d.line([(gx - 12, gy), (gx + 12, gy)], fill=(0, 235, 255), width=2)
        d.line([(gx, gy - 12), (gx, gy + 12)], fill=(0, 235, 255), width=2)
        panel_lines = [
            (head_f, "%s" % stem, (235, 240, 245)),
            (mono_f, "   gate: %s" % str(rec["measure"].get("reason"))[:96], (255, 226, 120)),
        ]
        panels.append((stem, im, panel_lines))

    hdr_lines = [
        (title_f, "WHERE THE EYE ACTUALLY IS: interior pupil candidates (green = best, amber ="
                  " runner-up) vs the gate's chosen anchor (cyan)", (255, 226, 120)),
        (body_f, "Cells shown at %dx LANCZOS with a 4-px grid. Candidates are structurally"
                 " restricted to fully interior pixels," % SCALE, (205, 216, 228)),
        (body_f, "so a silhouette-edge or fin-tip highlight can never appear here. Scoring uses"
                 " the gate's own ring/arc functions.", (150, 200, 255)),
        (body_f, "If no candidate circle appears on a real eye, that means the cell has no"
                 " interior eye-shaped structure to measure.", (255, 150, 140)),
    ]
    LEAD, IMG_PAD, PANEL_GAP, HDR_GAP, MARG = 6, 10, 26, 18, 16
    all_text = list(hdr_lines) + [ln for _, _, pl in panels for ln in pl]
    widest_txt = max(probe.textlength(t, font=f) for f, t, _ in all_text)
    widest_img = max(im.width for _, im, _ in panels)
    w = int(max(widest_img, widest_txt) + 2 * MARG)
    hdr_h = sum(f.size + LEAD for f, _, _ in hdr_lines)
    total_h = MARG + hdr_h + HDR_GAP
    for _, im, pl in panels:
        total_h += sum(f.size + LEAD for f, _, _ in pl) + IMG_PAD + im.height + PANEL_GAP
    total_h += MARG - PANEL_GAP
    sheet = Image.new("RGB", (w, int(total_h)), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    y = MARG
    for f, t, col in hdr_lines:
        d.text((MARG, y), t, font=f, fill=col)
        y += f.size + LEAD
    y += HDR_GAP
    for _, im, pl in panels:
        for f, t, col in pl:
            d.text((MARG, y), t, font=f, fill=col)
            y += f.size + LEAD
        y += IMG_PAD
        sheet.paste(im, (MARG, y))
        y += im.height + PANEL_GAP
    over = [t[:42] for f, t, _ in all_text if probe.textlength(t, font=f) + MARG > sheet.width]
    if over:
        sys.exit("anchor_candidates: %d caption line(s) wider than the %d px canvas, e.g. %r"
                 % (len(over), sheet.width, over[0]))
    if y - PANEL_GAP + MARG > sheet.height:
        sys.exit("anchor_candidates: content height %d exceeds canvas height %d"
                 % (y - PANEL_GAP + MARG, sheet.height))
    os.makedirs(OUT_DIR, exist_ok=True)
    out = os.path.join(OUT_DIR, "anchor_candidates.png")
    sheet.save(out)
    txt = os.path.join(OUT_DIR, "anchor_candidates.txt")
    open(txt, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    print("wrote", out, sheet.size, "and", txt)


if __name__ == "__main__":
    main()
