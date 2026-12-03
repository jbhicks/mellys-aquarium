#!/usr/bin/env python3
"""eye_anchor_selection_check.py - REPORT-ONLY. What would the fleet verdicts be if
the law chose its anchor by "does an anchor satisfy the law" instead of "which blob
has the most contrast"?

THE MEASURED PROBLEM. measure_cell() searches for the eye by taking, at each ladder
radius, the single highest-contrast dark disc (argmax of ring-core inside the eye band,
subject to the containment floor) and THEN measures the ring/arc law on whatever that
picks. It never looks for an anchor that satisfies the law. eye_search_audit showed the
consequence on the failing four: for stripebelly_puffer 11 admissible positions satisfy
arc >= 0.35 (best 0.40) while the published pick scores 0.34, and anthias has 71 - so
"FAIL" for those two is at least partly a selection artefact, not an eye.

CONTAINMENT FLOOR, not a guess: eye_anchor_integrity measured that a ring partly over
background is normal for a head-on eye (two CLEARED PASS anchors sit at 0.455 and 0.370),
so the floor used here is the worst value observed among human-cleared PASS anchors
(max bg_in_ring = 0.455). It is reported so the number is auditable, not hidden in code.

Nothing here gates anything: the fleet gate is unchanged. This is the evidence for a
law-change verdict.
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
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)

FLEET_JSON = sys.argv[1] if len(sys.argv) > 1 else None   # None = the tracked published snapshot


def best_law_anchor(cell):
    """Every admissible position, at every ladder radius, scored by the gate's own law.
    Returns (published_pick, best_law_abiding_anchor_with_containment_floor)."""
    h, w = cell.shape[:2]
    big = np.asarray(Image.fromarray(cell).resize((w * erp.UP, h * erp.UP), Image.NEAREST))
    M = big[..., 3] > erp.ALPHA
    L = erp.lum(big)
    ys, xs = np.where(M)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    Hm = float(L[M].mean())
    cw, ch = x1 - x0 + 1, y1 - y0 + 1
    ring_cap = Hm + erp.RING_CEIL_K * (255.0 - Hm)
    band = np.zeros(L.shape, bool)
    band[int(y0 + erp.EYE_BAND[0] * ch):int(y0 + erp.EYE_BAND[1] * ch), :] = True
    published, pool = None, []
    for rf in erp.EYE_R_FRACS:
        r = max(3, int(round(rf * cw)))
        core, ring, _ = erp.disc_score(L, M, r)
        score = ring - core
        n_disc, _ = erp.boxsums(M, L, r)
        fill = n_disc / float((2 * r + 1) ** 2)
        cand = (band & np.isfinite(score) & (core <= erp.CORE_HEAD_MAX * Hm)
                & (fill >= erp.DISC_FILL_MIN))
        if not cand.any():
            continue
        gy, gx = np.unravel_index(np.nanargmax(np.where(cand, score, -np.inf)), L.shape)
        c = float(core[gy, gx])
        t = min(min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * c), ring_cap), erp.RING_THR_CEIL)
        pub = erp.arc_fraction(L, M, int(gy), int(gx), r, t)
        if published is None or (pub >= erp.ARC_MIN and published[2] < erp.ARC_MIN) \
                or (pub >= erp.ARC_MIN == published[2] >= erp.ARC_MIN and r < published[1]):
            published = (pub, r, float(pub))
        pts = np.argwhere(cand)
        for cy, cx in pts:
            cc = float(core[cy, cx])
            thr = min(min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * cc), ring_cap),
                      erp.RING_THR_CEIL)
            arc = erp.arc_fraction(L, M, int(cy), int(cx), r, thr)
            if arc < erp.ARC_MIN:
                continue
            inner = max(2, int(round(r * 0.55)))
            yy, xx = np.ogrid[:L.shape[0], :L.shape[1]]
            d2 = (yy - cy) ** 2 + (xx - cx) ** 2
            ann = (d2 > r ** 2) & (d2 <= (r + inner) ** 2)
            bg = float((~M[ann]).mean()) if ann.sum() else 1.0
            pool.append((int(r), float(arc), bg, int(cx), int(cy)))
    keep = [p for p in pool if p[2] <= FLOOR]
    keep.sort(key=lambda p: (p[0], -p[1]))          # smallest passing radius, like the law
    return published, (keep[0] if keep else None), len(pool), len(keep)


def main():
    d = erp.load_fleet(FLEET_JSON)
    sp = d["species"]
    integ = {x["stem"]: x for x in json.load(open(os.path.join(
        ROOT, "tools", "webgl", "shots", "EYE4", "anchor_integrity.json")))}
    global marks, gate_arcs, audit_class
    marks = {}
    gate_arcs = {}
    audit_class = {}
    passes = [x for x in integ.values() if x.get("verdict") == "PASS" and "bg_in_ring" in x]
    globals()["FLOOR"] = max(x["bg_in_ring"] for x in passes)
    lines = ["REPORT-ONLY: fleet verdicts under law-abiding anchor selection (gate unchanged)",
             "containment floor = worst bg_in_ring among human-cleared PASS anchors = %.3f"
             % FLOOR,
             "law: arc >= %.2f, ring/head >= %.2f, ring/disc >= %.1f" % (erp.ARC_MIN,
                                                                         erp.RING_HEAD_MIN, 2.5),
             "", "%-22s %-12s %9s %8s %8s %7s %6s %6s  %s"
             % ("species", "class", "GATE arc", "replay", "best arc", "bg_in_r", "r", "n pass",
                "would be"),
             "-" * 118]
    flips = []
    for key, rec in sorted(sp.items()):
        if rec.get("head_on_cell") is None or "disc" not in rec.get("measure", {}):
            lines.append("%-22s %-12s %8s %8s %7s %6s %6s  %s"
                         % (key[:-2], rec.get("class") or rec.get("verdict"), "-", "-", "-", "-", "-",
                            "not measured (no head-on cell / out of domain)"))
            continue
        stem = key[:-2]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        pub, best, n_pass, n_keep = best_law_anchor(cell)
        cur = rec["verdict"]
        reason = rec["measure"].get("reason", "")
        l1_term = reason.startswith("ring edge")
        if cur != "FAIL":
            would = cur
        elif not l1_term:
            would = ("unchanged by this audit (failing term is the L2 eye-row law, not arc:"
                     " %s)" % reason[:44])
        elif best is not None:
            would = "PASS (arc %.2f, r=%d)" % (best[1], best[0])
        elif n_pass:
            would = "still FAIL (anchors satisfy arc but all exceed the containment floor)"
        else:
            would = "still FAIL (no admissible anchor anywhere satisfies the arc law)"
        if cur == "FAIL":      # only actual FAIL verdicts are triaged here; PASS /
                               # OUT-OF-RANGE / no-face rows would pollute the buckets
            audit_class[stem] = ("not-arc" if not l1_term
                                 else "gate-selection" if best is not None
                                 else "containment-only" if n_pass else "no-legal-anchor")
        lines.append("%-22s %-12s %9.2f %8s %8s %7s %6s %6d  %s"
                     % (stem, cur, rec["measure"]["disc"]["arc"],
                        "%.2f" % pub[0] if pub else "-",
                        "%.2f" % best[1] if best else "-", "%.3f" % best[2] if best else "-",
                        best[0] if best else "-", n_pass, would))
        marks[stem] = (rec["measure"]["disc"]["pos"], rec["measure"]["disc"]["r"],
                       (best[3], best[4], best[0], best[1], best[2]) if best else None)
        gate_arcs[stem] = rec["measure"]["disc"]["arc"]
        if cur == "FAIL" and best is not None and l1_term:
            flips.append((stem, rec["measure"]["disc"]["arc"], best[1], best[0], best[2]))
    lines += ["", "GATE arc = the published verdict's measurement. replay = this script's own",
              "re-run of the gate's pick rule, which can land on a different ladder radius",
              "(mandarin: gate 0.04 vs replay 0.33) - reported so the two are never confused.", ""]
    lines += ["", "SUMMARY - split by WHICH law term the FAIL rests on (this audit can only"
              " speak to L1 arc):", ""]
    for cls, desc in (("gate-selection", "ART IS LIKELY FINE - a containment-legal anchor"
                       " elsewhere in the cell satisfies the arc law, so the published FAIL is"
                       " the gate's anchor SELECTION (it maximises contrast, never law"
                       " satisfaction)"),
                      ("no-legal-anchor", "ART DEFECT IS REAL (or the law is unmeetable at this"
                       " scale) - NO admissible position anywhere in the cell satisfies the arc"
                       " law"),
                      ("containment-only", "arc-satisfying anchors exist but every one puts too"
                       " much of its annulus on background"),
                      ("not-arc", "NOT AN ARC PROBLEM - the failing term is the L2 eye-row law;"
                       " anchor selection cannot change this verdict")):
        got = [s for s in audit_class if audit_class[s] == cls]
        if not got:
            continue
        lines.append("  %s:" % desc)
        for s in got:
            f = [x for x in flips if x[0] == s]
            det = ("published arc %.2f -> legal anchor arc %.2f at r=%d px, bg_in_ring %.3f"
                   % (f[0][1], f[0][2], f[0][3], f[0][4])) if f else \
                  ("published arc %.2f, zero admissible anchors"
                   % [x for x in rows_detail if x[0] == s][0][1]) if False else \
                  "published arc %.2f, zero admissible anchors" % gate_arcs[s]
            lines.append("     %-22s %s" % (s, det))
    lines.append("")
    lines.append("  Lanes this opens: gate fix (selection) is a CODE change needing a verdict;")
    lines.append("  the no-legal-anchor species are the only ones where editing eye ART can")
    lines.append("  change the outcome; the L2 species needs the eye-row law examined separately.")
    _exhibit(sp, marks)
    txt = "\n".join(lines) + "\n"
    out = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "anchor_selection.txt")
    open(out, "w").write(txt)
    print(txt)
    print("wrote", out)


def _exhibit(sp, marks):
    """Gate pick (cyan) vs the best law-legal anchor this audit found (green), radii to
    scale, on the NEAREST samples the law actually scores. The two artefact species show a
    green ring sitting on the eye while the cyan ring is on background; the two genuine
    ones show no green ring at all."""
    from PIL import Image, ImageDraw
    SCALE = 12
    panels = []
    for stem in ("anthias", "stripebelly_puffer", "garibaldi_damselfish", "mandarin_fish"):
        rec = sp[stem + "_r"]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        im = Image.fromarray(cell).convert("RGB").resize((cell.shape[1] * SCALE,
                                                         cell.shape[0] * SCALE), Image.NEAREST)
        d = ImageDraw.Draw(im)
        gp, gr, best = marks[stem]
        gx, gy = gp[0] / float(erp.UP) * SCALE, gp[1] / float(erp.UP) * SCALE
        rr = max(5.0, gr / float(erp.UP) * SCALE)
        d.ellipse([gx - rr, gy - rr, gx + rr, gy + rr], outline=(0, 235, 255), width=3)
        d.line([(gx - 12, gy), (gx + 12, gy)], fill=(0, 235, 255), width=2)
        d.line([(gx, gy - 12), (gx, gy + 12)], fill=(0, 235, 255), width=2)
        if best:
            bx, by = best[0] / float(erp.UP) * SCALE, best[1] / float(erp.UP) * SCALE
            br = max(5.0, best[2] / float(erp.UP) * SCALE)
            d.ellipse([bx - br, by - br, bx + br, by + br], outline=(90, 255, 140), width=3)
            d.line([(bx - 12, by), (bx + 12, by)], fill=(90, 255, 140), width=2)
            d.line([(bx, by - 12), (bx, by + 12)], fill=(90, 255, 140), width=2)
        panels.append((stem, rec, im))
    title_f = panel_font.load(panel_font.SANS_BOLD, 19, "title")
    head_f = panel_font.load(panel_font.SANS_BOLD, 17, "heading")
    body_f = panel_font.load(panel_font.SANS, 15, "body")
    mono_f = panel_font.load(panel_font.MONO, 14, "mono")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))

    hdr_lines = [
        (title_f, "GATE PICK (cyan) vs THE BEST ANCHOR THAT ACTUALLY SATISFIES THE LAW (green)",
         (255, 226, 120)),
        (body_f, "NEAREST samples at %dx - exactly what the law scores. Rings drawn to the"
                 " radius the law chose." % SCALE, (205, 216, 228)),
        (body_f, "Top two: a legal, fully-interior anchor EXISTS, so their FAIL is the gate's",
         (90, 255, 140)),
        (body_f, "anchor SELECTION, not the eye. Bottom two: no anchor anywhere in the cell",
         (255, 226, 120)),
        (body_f, "satisfies the law (0 admissible positions) - that one IS the art.",
         (255, 150, 140)),
    ]
    laid = []
    for stem, rec, im in panels:
        gp, gr, best = marks[stem]
        pl = [
            (head_f, "%s   %s" % (stem, rec["sheet"]), (235, 240, 245)),
            (mono_f, "   gate arc %.2f at r=%d   |   %s"
             % (rec["measure"]["disc"]["arc"], gr,
                ("legal anchor arc %.2f at r=%d, bg_in_ring %.3f" % (best[3], best[2], best[4]))
                if best else "NO legal anchor exists in this cell"),
             (90, 255, 140) if best else (255, 150, 140)),
        ]
        laid.append((im, pl))

    LEAD, IMG_PAD, PANEL_GAP, HDR_GAP, MARG = 6, 10, 26, 18, 16
    all_text = list(hdr_lines) + [ln for _, pl in laid for ln in pl]
    widest_txt = max(probe.textlength(t, font=f) for f, t, _ in all_text)
    widest_img = max(im.width for im, _ in laid)
    w = int(max(widest_img, widest_txt) + 2 * MARG)
    total_h = MARG + sum(f.size + LEAD for f, _, _ in hdr_lines) + HDR_GAP
    for im, pl in laid:
        total_h += sum(f.size + LEAD for f, _, _ in pl) + IMG_PAD + im.height + PANEL_GAP
    total_h += MARG - PANEL_GAP
    sheet = Image.new("RGB", (w, int(total_h)), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    y = MARG
    for f, t, col in hdr_lines:
        d.text((MARG, y), t, font=f, fill=col)
        y += f.size + LEAD
    y += HDR_GAP
    for im, pl in laid:
        for f, t, col in pl:
            d.text((MARG, y), t, font=f, fill=col)
            y += f.size + LEAD
        y += IMG_PAD
        sheet.paste(im, (MARG, y))
        y += im.height + PANEL_GAP
    over = [t[:42] for f, t, _ in all_text if probe.textlength(t, font=f) + MARG > sheet.width]
    if over:
        sys.exit("anchor_selection_check: %d caption line(s) wider than the %d px canvas, e.g. %r"
                 % (len(over), sheet.width, over[0]))
    if y - PANEL_GAP + MARG > sheet.height:
        sys.exit("anchor_selection_check: content height %d exceeds canvas height %d"
                 % (y - PANEL_GAP + MARG, sheet.height))
    out = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "anchor_vs_law.png")
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
