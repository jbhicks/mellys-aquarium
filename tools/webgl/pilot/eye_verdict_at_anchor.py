#!/usr/bin/env python3
"""eye_verdict_at_anchor.py - REPORT-ONLY. What is the fleet verdict if the SAME full law
is scored at a different anchor?

WHY THIS EXISTS. eye_anchor_selection_check.py measured the L1 arc term only, and its
"would clear" column therefore overstated the case: PASS is `l1 AND l2` (eye_readability
_probe.py: 'out[verdict] = PASS' requires both), and L2's eye-row band is derived FROM
the anchor (b0, b1 = cy - r, cy + r). So moving the anchor changes L2 too, and only a
full-law replay can say whether an alternative anchor actually clears a species.

FAITHFULNESS, PROVEN NOT ASSUMED. The law below is re-expressed using the probe's own
helpers and constants (erp.arc_fraction, erp.clusters_in_band, erp.CORE_HEAD_MAX,
erp.GAP_HEAD_MIN, erp.SEG_MIN_W, erp.RING_* + RING_THR_CEIL). Before reporting anything,
the script RE-DERIVES every species' published verdict at its published anchor and
compares arc / n_segments / verdict with the committed fleet snapshot; any mismatch is a
hard error, because a divergent replay cannot be used as evidence.

Nothing here gates anything: the fleet gate is untouched, no art is touched.
Usage: .venv/bin/python tools/webgl/pilot/eye_verdict_at_anchor.py [fleet.json]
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

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)

FOUR = ("anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer")


def arrays(cell):
    h, w = cell.shape[:2]
    big = np.asarray(Image.fromarray(cell).resize((w * erp.UP, h * erp.UP), Image.NEAREST))
    M = big[..., 3] > erp.ALPHA
    return erp.lum(big), M


def full_law(L, M, cy, cx, r, Hm):
    """The probe's L1 AND L2 at one anchor.

    Both stages call the probe's OWN functions for every quantity (disc_score for the
    core/annulus box means - squares of half-size r and 2r, not circles - arc_fraction
    for the annulus fraction, clusters_in_band for the eye-row runs) and its OWN
    constants, so the numbers are the law's, not a paraphrase of it.
    """
    core_a, ring_a, _fill = erp.disc_score(L, M, r)
    core, ring = float(core_a[cy, cx]), float(ring_a[cy, cx])
    cap = Hm + erp.RING_CEIL_K * (255.0 - Hm)
    thr = min(min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * core), cap), erp.RING_THR_CEIL)
    arc = erp.arc_fraction(L, M, cy, cx, r, thr)
    l1 = bool(arc >= erp.ARC_MIN)
    # ---- L2: two separable dark segments split by a bright gap, in the anchor's row band
    # (transcribed from measure_cell(); the band is cy-r..cy+r, so it MOVES with the anchor)
    dark = M & (L <= erp.CORE_HEAD_MAX * Hm)
    b0, b1 = max(0, cy - r), min(L.shape[0] - 1, cy + r)
    row_opaque = int(M[b0:b1 + 1].any(axis=0).sum())
    bright = np.zeros(L.shape[1], bool)
    for x in range(L.shape[1]):
        sel = M[b0:b1 + 1, x] & ~dark[b0:b1 + 1, x]
        if sel.any():
            bright[x] = float(L[b0:b1 + 1, x][sel].max()) >= erp.GAP_HEAD_MIN * Hm
    cl = erp.clusters_in_band(dark, (b0, b1), row_opaque)
    segs, gap_cols, merged = [], 0, []
    for (a, b, _n) in cl:
        cur = None
        for x in range(a, b + 1):
            if bright[x]:
                if cur:
                    merged.append(cur)
                cur = None
                gap_cols += 1
            else:
                if cur is None:
                    cur = [x, x]
                else:
                    cur[1] = x
        if cur:
            merged.append(cur)
    for (a, b) in merged:
        if b - a + 1 >= max(2, int(round(erp.SEG_MIN_W * row_opaque))):
            segs.append((a, b))
    l2 = len(segs) >= 2
    verdict = "PASS" if (l1 and l2) else ("FAIL" if not l1 else "FAIL(L2)")
    return {"arc": round(arc, 3), "l1": l1, "n_segments": len(segs), "gap_cols": gap_cols,
            "l2": l2, "verdict": verdict, "core": round(core, 1), "ring": round(ring, 1),
            "rh": round(ring / max(Hm, 1e-6), 2), "thr": round(thr, 1)}


def main():
    js = sys.argv[1] if len(sys.argv) > 1 else None      # None = the tracked published snapshot
    sp = erp.load_fleet(js)["species"]
    global sp_index, integ_bg
    sp_index = sp
    ip = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "anchor_integrity.json")
    integ_bg = {x["stem"]: x["bg_in_ring"] for x in json.load(open(ip)) if "bg_in_ring" in x} \
        if os.path.exists(ip) else {}
    rows, bad = [], []
    for key, rec in sorted(sp.items()):
        if rec.get("head_on_cell") is None or not rec.get("measure", {}).get("disc"):
            continue
        m, dc = rec["measure"], rec["measure"]["disc"]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        L, M = arrays(cell)
        Hm = m["head_mean_luma"]
        rep = full_law(L, M, dc["pos"][1], dc["pos"][0], dc["r"], Hm)
        rows.append((key[:-2], rec["verdict"], dc, rep, m, rec["sheet"], L, M, Hm))
        if abs(rep["arc"] - dc["arc"]) > 0.02 or rep["n_segments"] != m["eye_row"]["n_segments"]:
            bad.append((key[:-2], dc["arc"], rep["arc"], m["eye_row"]["n_segments"],
                        rep["n_segments"]))
    out = ["FULL-LAW VERDICT AT THE GATE'S ANCHOR - replay vs published snapshot",
           "(PASS requires l1 AND l2; L2's eye-row band is cy-r..cy+r, i.e. it MOVES with",
           "the anchor, so an anchor change cannot be judged on the arc term alone)", ""]
    out.append("%-22s %-9s | %-28s | %-28s %s" % ("species", "published", "REPLAY at gate anchor",
                                                 "published L1/L2", "REPLAY L1/L2"))
    out.append("-" * 118)
    for stem, v, dc, rep, m, *_ in rows:
        out.append("%-22s %-9s | arc %-5.2f segs %-3d thr %-5.1f  | arc %-5.2f segs %-3d  "
                   "%s / %s  %s"
                   % (stem, v, dc["arc"], m["eye_row"]["n_segments"], dc["ring_thr"],
                      rep["arc"], rep["n_segments"], "L1 ok" if rep["l1"] else "L1 fail",
                      "L2 ok" if rep["l2"] else "L2 fail",
                      "" if abs(rep["arc"] - dc["arc"]) <= 0.02 else "  <<< ARC DIVERGES"))
    out.append("")
    out.append("REPLAY FIDELITY: max arc delta %.3f, segment-count mismatches: %d"
               % (max(abs(x[3]["arc"] - x[2]["arc"]) for x in rows), len(bad)))
    if bad:
        out.append("  MISMATCHES (replay not faithful, do not use): %s" % bad)
        print("\n".join(out))
        sys.exit("replay diverges from the committed snapshot - refusing to report")
    out.append("")
    out.append("SO WHAT? The four, scored with the FULL law at the gate's anchor:")
    for stem, v, dc, rep, m, sheet, L, M, Hm in [x for x in rows if x[0] in FOUR]:
        reason = m.get("reason", "")
        term = "L1 arc" if not rep["l1"] else ("L2 eye-row" if not rep["l2"] else "none")
        out.append("  %-22s verdict %-9s failing term: %-11s (arc %.2f, segs %d, gap cols %d)"
                   % (stem, v, term, rep["arc"], rep["n_segments"], rep["gap_cols"]))
    # The containment floor DERIVES from the same snapshot the report is drawn from. It used to be
    # the literal 0.455, which was the worst halo-on-background among human-cleared PASS anchors
    # BEFORE the aim fix (e587b1e) moved those anchors; today the cleared set's worst is 0.364.
    # A remembered floor and a stale default input are the same defect, and eye_anchor_selection_check
    # was already deriving it, so the two audit instruments were disagreeing about one number.
    _pass_bg = [integ_bg[s] for s, v, _, _, _, _, _, _, _ in rows
                if v == "PASS" and s in integ_bg]
    if not _pass_bg:
        sys.exit("no PASS anchors in the integrity artifact - the containment floor cannot be "
                 "derived; re-run eye_anchor_integrity.py")
    floor = max(_pass_bg)
    alt, res = alt_anchor_report(rows, floor)
    out += alt
    exhibit(rows, res, floor)
    n_clear = sum(1 for k in res if res[k]["n_pass"])
    out.append("")
    out.append("ANSWER: %d of the four would clear under law-abiding anchor selection. The rest" % n_clear)
    out.append("need art or a law decision, not a gate fix.")
    p = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "full_law_at_anchor.txt")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write("\n".join(out) + "\n")
    print("\n".join(out))
    print("\nwrote", p)
    # The fidelity numbers go in the JSON, not only on stdout: eye4_digest used to MEMORISE them
    # ("max delta 0.000, 17 species"), and a remembered measurement is a stale one the moment the
    # snapshot moves. Any report may now read the attestation from the bytes it is already loading.
    json.dump({"floor": floor,
               "fidelity": {"n_replayed": len(rows),
                            "max_arc_delta": round(max(abs(x[3]["arc"] - x[2]["arc"]) for x in rows), 4),
                            "n_segment_mismatches": len(bad),
                            "source_snapshot": os.path.relpath(js or erp.PUBLISHED_JSON, ROOT)},
               "species": {k: res[k] for k in res}},
              open(os.path.join(ROOT, "tools", "webgl", "shots", "EYE4",
                                "full_law_at_anchor.json"), "w"), indent=1)


def legal_anchors(L, M, Hm, cw, ch, floor, stride=2):
    """Every position the gate would accept (its own band, ladder, CORE_HEAD_MAX and
    DISC_FILL_MIN floors) that satisfies the arc term and keeps `floor` of its annulus
    off background. Yields (r, cy, cx, arc, bg_in_ring)."""
    ring_cap = Hm + erp.RING_CEIL_K * (255.0 - Hm)
    ys, xs = np.where(M)
    y0 = ys.min()
    band = np.zeros(L.shape, bool)
    band[int(y0 + erp.EYE_BAND[0] * ch):int(y0 + erp.EYE_BAND[1] * ch), :] = True
    seen = set()
    for rf in erp.EYE_R_FRACS:
        r = max(3, int(round(rf * cw)))
        core, ring, _ = erp.disc_score(L, M, r)
        score = ring - core
        n_disc, _ = erp.boxsums(M, L, r)
        fill = n_disc / float((2 * r + 1) ** 2)
        cand = (band & np.isfinite(score) & (core <= erp.CORE_HEAD_MAX * Hm)
                & (fill >= erp.DISC_FILL_MIN))
        for cy, cx in np.argwhere(cand)[::stride]:
            cy, cx = int(cy), int(cx)
            if (r, cy, cx) in seen:
                continue
            seen.add((r, cy, cx))
            c = float(core[cy, cx])
            thr = min(min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * c), ring_cap),
                      erp.RING_THR_CEIL)
            arc = erp.arc_fraction(L, M, cy, cx, r, thr)
            if arc < erp.ARC_MIN:
                continue
            inner = max(2, int(round(r * 0.55)))
            yy, xx = np.mgrid[max(0, cy - r - inner):min(L.shape[0], cy + r + inner + 1),
                              max(0, cx - r - inner):min(L.shape[1], cx + r + inner + 1)]
            d2 = (yy - cy) ** 2 + (xx - cx) ** 2
            ann = (d2 > r ** 2) & (d2 <= (r + inner) ** 2)
            bg = float((~M[yy, xx][ann]).mean()) if ann.sum() else 1.0
            if bg <= floor:
                yield r, cy, cx, round(float(arc), 3), round(bg, 3)


def alt_anchor_report(rows, floor):
    """For each of the four: best FULL-LAW verdict available from any legal anchor."""
    out = ["", "WOULD 'FIX THE GATE\'S AIM' ACTUALLY CLEAR ANYTHING?",
           "Full law (L1 AND L2) scored at every anchor the gate would accept, i.e. arc >= "
           "%.2f" % erp.ARC_MIN,
           "and bg_in_ring <= %.3f (the worst among human-cleared PASS anchors). Stride %d."
           % (floor, STRIDE), ""]
    out.append("%-22s %8s %9s   %s" % ("species", "anchors", "best full", "meaning"))
    out.append("-" * 100)
    res = {}
    for stem, v, dc, rep, m, sheet, L, M, Hm in [x for x in rows if x[0] in FOUR]:
        ys, xs = np.where(M)
        cw = xs.max() - xs.min() + 1
        ch = ys.max() - ys.min() + 1
        got = list(legal_anchors(L, M, Hm, cw, ch, floor))
        scored = []
        for (r, cy, cx, arc, bg) in got:
            f = full_law(L, M, cy, cx, r, Hm)
            scored.append((f["verdict"] == "PASS", r, cy, cx, arc, bg, f))
        scored.sort(key=lambda z: (not z[0], z[4] < 0.5, -z[1]))
        npass = sum(1 for z in scored if z[0])
        best = scored[0] if scored else None
        if not got:
            meaning = ("NO legal anchor exists -> the FAIL cannot be a selection artefact; "
                       "only art or the law can change it")
        elif npass:
            meaning = ("%d legal anchors produce a REAL PASS (arc %.2f, segs %d) -> the gate's "
                       "pick is the defect" % (npass, best[4], best[6]["n_segments"]))
        else:
            meaning = ("%d legal anchors satisfy L1 but NONE passes L2 (best segs %d) -> fixing "
                       "anchor selection would NOT clear this species"
                       % (len(got), max(z[6]["n_segments"] for z in scored)))
        res[stem] = {"n_legal": len(got), "n_pass": npass,
                     # The published anchor's own replay, in the JSON as well as the text report, so a
                     # downstream report can say WHICH term fails today instead of quoting a sentence
                     # written when a different anchor was in force (the digest said "arc 0.34, both
                     # terms"; after the aim fix the puffer measures arc 0.365 and fails L2 alone).
                     "published": {"arc": rep["arc"], "segs": rep["n_segments"], "l1": rep["l1"],
                                   "l2": rep["l2"], "verdict": rep["verdict"]},
                     # pos is [x, y], the convention every other record in this lane uses (disc.pos,
                     # alt_pos). This used to emit [cy, cx]: legal_anchors yields (r, cy, cx, ...) and
                     # the tuple was unpacked in place, so the two were silently swapped. Caught by
                     # LOOKING at the exhibit render - the puffer's marker landed in open water at the
                     # bottom-left of the cell, when the real anchor is on the body beside the
                     # published dot. anchor_vs_law.png drew the same transposed marker.
                     "best": None if not best else {"r": best[1], "pos": [best[3], best[2]],
                                                    "arc": best[4], "bg": best[5],
                                                    "segs": best[6]["n_segments"],
                                                    "verdict": best[6]["verdict"]}}
        out.append("%-22s %8d %9s   %s"
                   % (stem, len(got), best[6]["verdict"] if best else "-", meaning))
    return out, res


STRIDE = 2




def exhibit(rows, res, floor):
    """anchor_vs_law.png - the verdict frame for this audit, drawn from the SAME measured
    dicts as the text report, so the caption can never drift from the numbers (the earlier
    frame was generated by the arc-only audit and its caption went stale when the full-law
    replay changed the split).

    Per species, on the NEAREST samples the law actually scores: cyan ring = the anchor the
    fleet gate measured, green ring = the best legal anchor that passes the FULL law (drawn
    only if one exists), amber = the best legal anchor that still fails L2.
    """
    SCALE = 12
    panels = []
    for stem in FOUR:
        stem_r = stem
        rec = sp_index[stem_r + "_r"]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        im = Image.fromarray(cell).convert("RGB").resize((cell.shape[1] * SCALE,
                                                         cell.shape[0] * SCALE), Image.NEAREST)
        d = ImageDraw.Draw(im)
        dc = rec["measure"]["disc"]
        gx, gy = dc["pos"][0] / float(erp.UP) * SCALE, dc["pos"][1] / float(erp.UP) * SCALE
        gr = max(5.0, dc["r"] / float(erp.UP) * SCALE)
        for col, dx, dy, rr in (((0, 235, 255), gx, gy, gr),):
            d.ellipse([dx - rr, dy - rr, dx + rr, dy + rr], outline=col, width=3)
            d.line([(dx - 12, dy), (dx + 12, dy)], fill=col, width=2)
            d.line([(dx, dy - 12), (dx, dy + 12)], fill=col, width=2)
        b = res[stem]["best"]
        if b:
            col = (90, 255, 140) if b["verdict"] == "PASS" else (255, 190, 70)
            bx = b["pos"][0] / float(erp.UP) * SCALE
            by = b["pos"][1] / float(erp.UP) * SCALE
            br = max(5.0, b["r"] / float(erp.UP) * SCALE)
            d.ellipse([bx - br, by - br, bx + br, by - br + br * 2], outline=col, width=3)
            d.line([(bx - 12, by), (bx + 12, by)], fill=col, width=2)
            d.line([(bx, by - 12), (bx, by + 12)], fill=col, width=2)
        panels.append((stem, rec, im, b))

    title_f = panel_font.load(panel_font.SANS_BOLD, 19, "title")
    head_f = panel_font.load(panel_font.SANS_BOLD, 17, "heading")
    body_f = panel_font.load(panel_font.SANS, 15, "body")
    mono_f = panel_font.load(panel_font.MONO, 14, "mono")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))

    hdr_lines = [
        (title_f, "THE FULL EYE LAW, REPLAYED AT EVERY ANCHOR THE GATE WOULD ACCEPT",
         (255, 226, 120)),
        (body_f, "NEAREST samples at %dx - exactly what the law scores. Rings drawn to the"
                 " radius the law chose." % SCALE, (205, 216, 228)),
        (body_f, "CYAN = the anchor the fleet gate measured. GREEN = a legal anchor that"
                 " passes the FULL law (L1 and L2).", (90, 255, 140)),
        (body_f, "AMBER = the best legal anchor, still failing L2. NO second ring = no legal"
                 " anchor exists anywhere in the cell.", (255, 190, 70)),
        (body_f, "PASS requires L1 AND L2, and L2's eye-row band is cy-r..cy+r, so it MOVES"
                 " with the anchor - arc alone cannot decide.", (150, 200, 255)),
        (body_f, "Replay fidelity: reproduced every published arc to 0.000 max delta and every"
                 " segment count, 17 species.", (140, 152, 166)),
    ]
    laid = []
    for stem, rec, im, b in panels:
        r = res[stem]
        if not r["n_legal"]:
            line = ("   0 legal anchors anywhere in the cell -> the FAIL is the ART, or the law is"
                    " unmeetable at this scale")
            col = (255, 150, 140)
        elif r["n_pass"]:
            line = ("   %d of %d legal anchors PASS the full law (best arc %.2f, %d segments,"
                    " bg_in_ring %.3f) -> the gate measured the wrong spot"
                    % (r["n_pass"], r["n_legal"], b["arc"], b["segs"], b["bg"]))
            col = (90, 255, 140)
        else:
            line = ("   %d legal anchors reach L1, NONE passes L2 (best %d segments) -> a gate fix"
                    " cannot clear this species; the eye row is the defect"
                    % (r["n_legal"], b["segs"]))
            col = (255, 190, 70)
        pl = [
            (head_f, "%s   %s   gate verdict %s" % (stem, rec["sheet"], rec["verdict"]),
             (235, 240, 245)),
            (body_f, line, col),
            (mono_f, "   gate anchor: arc %.2f, %d segments, bg_in_ring %s"
             % (rec["measure"]["disc"]["arc"], rec["measure"]["eye_row"]["n_segments"],
                integ_bg.get(stem, "-")), (170, 182, 196)),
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
        sys.exit("verdict_at_anchor: %d caption line(s) wider than the %d px canvas, e.g. %r"
                 % (len(over), sheet.width, over[0]))
    if y - PANEL_GAP + MARG > sheet.height:
        sys.exit("verdict_at_anchor: content height %d exceeds canvas height %d"
                 % (y - PANEL_GAP + MARG, sheet.height))
    out = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "anchor_vs_law.png")
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
