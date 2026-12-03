#!/usr/bin/env python3
"""eye_search_audit.py - does a law-PASSING anchor exist anywhere in the gate's own
search space, or does none exist at all?

WHY THIS DECIDES THE LANE. The fleet gate does not search for an anchor that passes
the law: it takes the single highest-contrast dark disc (argmax of ring-core over the
eye band, subject to the containment floor) and then measures arc/ring/law on THAT.
So "FAIL" currently means "the best-contrast blob fails the ring law", which is not
the same statement as "no eye-like structure in this cell satisfies the law". Before
editing art, know which of the two you have - editing to raise a number at an anchor
the law was never aiming at is how you paint a bright ring onto a fin highlight.

This replays the gate's OWN pipeline (disc_score, boxsums, EYE_R_FRACS ladder on
content WIDTH, the same band, the same CORE_HEAD_MAX / DISC_FILL_MIN floors, the same
ring_cap and thr formula, the same arc_fraction) but enumerates EVERY admissible
position at every ladder radius instead of the argmax, and reports the best law result.


Promoted 2026-12-01 from tmp/eye4/search_audit.py (hub evidence must be reproducible from a
tracked instrument; /tmp/opencode and repo tmp/ are both wipe hazards).
"""
import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
from PIL import Image  # noqa: E402

_spec = importlib.util.spec_from_file_location("erp", os.path.join(ROOT, "tools", "webgl", "pilot",
                                                                    "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)

FOUR = ["anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"]


def audit(cell):
    """Replay measure_cell()'s L1 stage over the FULL admissible candidate set."""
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
    n_pass, best, rows = 0, None, []
    for rf in erp.EYE_R_FRACS:
        r = max(3, int(round(rf * cw)))
        core, ring, _ = erp.disc_score(L, M, r)
        score = ring - core
        n_disc, _ = erp.boxsums(M, L, r)
        fill = n_disc / float((2 * r + 1) ** 2)
        cand = (band & np.isfinite(score) & (core <= erp.CORE_HEAD_MAX * Hm)
                & (fill >= erp.DISC_FILL_MIN))
        if not cand.any():
            rows.append("    r=%d (=%.2f native px): no admissible position (containment/core floor)"
                        % (r, r / float(erp.UP)))
            continue
        pts = np.argwhere(cand)
        arcs = np.empty(len(pts))
        thrs = np.empty(len(pts))
        for i, (cy, cx) in enumerate(pts):
            c = float(core[cy, cx])
            thr = min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * c), ring_cap)
            thr = min(thr, erp.RING_THR_CEIL)
            arcs[i] = erp.arc_fraction(L, M, int(cy), int(cx), r, thr)
            thrs[i] = thr
        ok = arcs >= erp.ARC_MIN
        n_pass += int(ok.sum())
        j = int(np.argmax(arcs))
        # what the GATE actually picks at this radius, for comparison
        gy, gx = np.unravel_index(np.nanargmax(np.where(cand, score, -np.inf)), L.shape)
        c = float(core[gy, gx])
        t = min(min(max(erp.RING_HEAD_MIN * Hm, erp.RING_DISC_MIN * c), ring_cap), erp.RING_THR_CEIL)
        gate_arc = erp.arc_fraction(L, M, int(gy), int(gx), r, t)
        rows.append("    r=%2d (=%.2f native px): %6d admissible positions, %4d pass arc>=%.2f | "
                    "best arc %.2f at (%d,%d) | gate's argmax-contrast pick arc %.2f at (%d,%d)"
                    % (r, r / float(erp.UP), len(pts), int(ok.sum()), erp.ARC_MIN, arcs[j],
                       pts[j][1], pts[j][0], gate_arc, gx, gy))
        if best is None or arcs[j] > best["arc"]:
            best = {"arc": float(arcs[j]), "r": r, "pos": [int(pts[j][1]), int(pts[j][0])],
                    "n_pass": int(ok.sum()), "gate_arc": float(gate_arc)}
    return Hm, cw, ch, n_pass, best, rows


def main():
    fleet = erp.load_fleet()["species"]
    # The full-law instrument's own output, so this sheet cannot quote an anchor count or a floor
    # that a later measurement has moved. Both used to be literals here (0.455, "32 legal, 20 PASS"),
    # and the aim fix plus the derived containment floor moved both of them.
    full = json.load(open(os.path.join(ROOT, "tools", "webgl", "shots", "EYE4",
                                       "full_law_at_anchor.json")))
    out = ["SEARCH AUDIT - is there ANY anchor in the gate's own search space that satisfies"
           " arc >= %.2f?" % erp.ARC_MIN,
           "(positions also obey the gate's floors: core <= %.2f x head, containment >= %.2f, inside"
           " the eye band)" % (erp.CORE_HEAD_MAX, erp.DISC_FILL_MIN), ""]
    summary = []
    for stem in FOUR:
        rec = fleet[stem + "_r"]
        m = rec["measure"]
        cell = erp.split_cells(os.path.join(FISH, rec["sheet"]))[rec["head_on_cell"]]
        Hm, cw, ch, n_pass, best, rows = audit(cell)
        out.append("%s  (%s cell %d)" % (stem, rec["sheet"], rec["head_on_cell"]))
        out.append("  head %.1f, content %dx%d native px, ladder radii from content WIDTH %d"
                   % (Hm, cw / erp.UP, ch / erp.UP, cw))
        out.append("  gate published: pos %s r=%d arc %.2f ring/head %.2f -> %s"
                   % (m["disc"]["pos"], m["disc"]["r"], m["disc"]["arc"], m["disc"]["ring_over_head"],
                      m.get("reason")))
        out += rows
        out.append("  => %d admissible positions satisfy the arc law anywhere in the cell" % n_pass)
        out.append("")
        summary.append((stem, n_pass, best, rec["verdict"], m["disc"]["arc"]))
    out.append("VERDICT-SAFETY SUMMARY")
    for stem, n_pass, best, verdict, pub_arc in summary:
        if verdict == "PASS":
            # Branch on the gate's own published verdict, not on a number re-scored at a search
            # radius. The clearest cleared PASS anchor sits at arc 0.70 in the snapshot; what this
            # audit re-scores at a ladder radius is a different quantity and must not be printed as
            # "the published arc". An earlier draft of this line called every fish with admissible
            # anchors a gate artefact, which told a human the checker was still wrong on the anthias
            # after the aim fix (e587b1e) had already cleared it.
            out.append("  %-22s the gate publishes %s at arc %.2f -> this audit found %d admissible"
                       " anchors, consistent, no artefact claimed here" % (stem, verdict, pub_arc,
                                                                          n_pass))
        elif n_pass == 0:
            out.append("  %-22s NO passing anchor exists -> the FAIL is about the ART (or the law is"
                       " unmeetable at this scale)" % stem)
        else:
            out.append("  %-22s publishes FAIL at arc %.2f while %d admissible anchors score higher"
                       " (best arc %.2f, r=%d, at %s) -> the gate's argmax-contrast pick is not"
                       " looking at them"
                       % (stem, pub_arc, n_pass, best["arc"], best["r"], best["pos"]))
    out.append("")
    out.append("SCOPE: this file scores the L1 ARC term only. The fleet verdict is L1 AND L2, and")
    out.append("L2's eye-row band (cy-r..cy+r) moves with the anchor, so an arc-passing anchor is")
    out.append("not necessarily a PASSing one. eye_verdict_at_anchor.py replays the FULL law (its")
    out.append("replay reproduces every published arc to 0.000 and every segment count) and is the")
    out.append("authority for which FAILs are anchor-selection artefacts; full_law_at_anchor.txt is")
    out.append("its output, under a stricter anchor test: the arc count here is every arc-passing")
    out.append("position, while the full-law run also requires the annulus to stay on the fish")
    out.append("(bg_in_ring <= %.3f, the worst cleared PASS anchor, DERIVED by that instrument from"
               % full["floor"])
    out.append("its own integrity artifact), so its anchor counts are smaller by construction.")
    out.append("Measured there, read from full_law_at_anchor.json: %s"
               % "; ".join("%s %d legal, %d a real PASS" % (s, full["species"][s]["n_legal"],
                                                           full["species"][s]["n_pass"])
                           for s in sorted(full["species"])))
    _fid = full.get("fidelity") or {}
    if _fid:
        out.append("Replay fidelity attested by that instrument: %d species, max arc delta %.4f,"
                   " %d segment mismatches."
                   % (_fid.get("n_replayed", -1), _fid.get("max_arc_delta", -1.0),
                      _fid.get("n_segment_mismatches", -1)))
    txt = "\n".join(out) + "\n"
    p = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "search_audit.txt")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").write(txt)
    print(txt)
    print("wrote", p)


if __name__ == "__main__":
    main()
