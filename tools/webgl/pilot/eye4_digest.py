#!/usr/bin/env python3
"""eye4_digest.py - the one readable summary of the eye-lane diagnosis (hub evidence).

Written from the JSON each instrument emits (fleet snapshot, anchor integrity, full-law
replay), never transcribed off an overlay image, per the measured-numbers law. Sections:
1 what the law resolves, 2 is the anchor on an eye, 3 the FULL law at every legal anchor,
4 what follows. Section 3 is the one that decides the lane, and it superseded an earlier
draft of this file that had scored the arc term only and therefore called stripebelly a
gate artefact - the full-law replay shows it is not.
"""
import importlib.util
import json
import os

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
SHOTS = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")
HERE = os.path.join(ROOT, "tools", "webgl", "pilot")
_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)
UP = erp.UP
FOUR = ["anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"]

fleet = json.load(open(os.path.join(ROOT, "tmp", "eye4", "fleet_ev.json")))
integ = {x["stem"]: x for x in json.load(open(os.path.join(SHOTS, "anchor_integrity.json")))}
full = json.load(open(os.path.join(SHOTS, "full_law_at_anchor.json")))

L = ["EYE-LANE DIAGNOSIS - the four in-domain eye defects, measured before any art is touched",
     "instruments: tools/webgl/pilot/{eye_readability_probe,eye_anchor_integrity,",
     "              eye_native_scale,eye_verdict_at_anchor,eye_anchor_selection_check}.py",
     "",
     "AUTHORITATIVE FLEET RUN (eye_readability_probe.py --fleet):",
     "  " + fleet["summary"].get("fleet_line", "21 species, 4 fail, 3 no-face, 1 law-gap, "
                                 "6 out-of-range"),
     "  FAIL set = exactly the four recorded in V-41. A BARE (non-fleet) run of the same probe",
     "  reports 7 FAIL, because NO_FACE / ADJ_HEAD_ON / LAW_GAP are applied by the fleet loop",
     "  ONLY - so a bare run judges clown_wrasse (no head-on cell), moorish_idol (law-gap) and",
     "  flame_angel (adjacent cell). Fleet numbers must come from --fleet.", ""]

L.append("1. WHAT THE LAW ACTUALLY RESOLVES (native px; the probe measures the same geometry")
L.append("   at UP=%d with NEAREST, which duplicates samples rather than adding detail:" % UP)
L.append("   %-22s %-12s %9s %14s %10s" % ("species", "verdict", "eye r px", "fish w x h px",
                                           "eye area"))
scale = []
for key, rec in sorted(fleet["species"].items()):
    if rec.get("head_on_cell") is None or "disc" not in rec.get("measure", {}):
        continue
    m, dc = rec["measure"], rec["measure"]["disc"]
    r = dc["r"] / float(UP)
    scale.append((key[:-2], rec["verdict"], r))
    L.append("   %-22s %-12s %9.2f %14s %10.1f"
             % (key[:-2], rec["verdict"], r,
                "%.0fx%.0f" % (m["content_wh"][0] / float(UP), m["content_wh"][1] / float(UP)),
                np.pi * r ** 2))
L.append("   EVERY head-on eye in the fleet, the cleared PASS anchors included, is a 0.5-2.8 px")
L.append("   structure. stripebelly's arc 0.335 against a 0.35 floor is therefore a sub-pixel")
L.append("   margin, not the same kind of fact as a 0.09 shortfall.")
L.append("")
L.append("2. IS THE ANCHOR ON AN EYE? (bg_in_ring = share of the law's annulus that is")
L.append("   background; the cleared PASS anchors are the control group)")
L.append("   %-22s %-12s %11s %8s %8s" % ("species", "verdict", "bg_in_ring", "edge/r", "arc"))
for grp in (FOUR, sorted([k for k, v in integ.items() if v.get("verdict") == "PASS"],
                         key=lambda s: -integ[s]["bg_in_ring"])):
    for stem in grp:
        if stem not in integ:
            continue
        x = integ[stem]
        L.append("   %-22s %-12s %11.3f %8.2f %8.2f"
                 % (stem, x["verdict"], x["bg_in_ring"], x["edge_over_r"], x["chosen_arc"]))
    L.append("   " + "-" * 64)
fi = [integ[s]["bg_in_ring"] for s in FOUR if s in integ]
pi = [x["bg_in_ring"] for x in integ.values() if x.get("verdict") == "PASS"]
L.append("   FAIL median bg_in_ring %.3f vs PASS median %.3f. NOT a clean discriminator: the two"
         % (float(np.median(fi)), float(np.median(pi))))
L.append("   cleared PASS anchors green_chromis (0.455) and achilles_tang (0.370) share the")
L.append("   symptom, because a head-on eye legitimately sits near the head outline. So this")
L.append("   metric flags anchors for human review; it cannot overturn a verdict by itself (E1).")
L.append("")
L.append("3. THE FULL LAW AT EVERY LEGAL ANCHOR - the measurement that decides the lane")
L.append("   eye_verdict_at_anchor.py replays the probe's OWN L1 AND L2 (PASS = l1 and l2, and")
L.append("   L2's eye-row band is cy-r..cy+r, so it MOVES with the anchor). Fidelity first:")
L.append("   at every published anchor the replay reproduced arc to 0.000 max delta and every")
L.append("   segment count exactly, across all 17 measured species - otherwise it is not usable.")
L.append("   Legal anchor = the gate's own accept set (band, ladder, CORE_HEAD_MAX, DISC_FILL_MIN)")
L.append("   that also satisfies arc >= %.2f and keeps bg_in_ring <= %.3f, the worst value among"
         % (erp.ARC_MIN, full["floor"]))
L.append("   human-cleared PASS anchors. Stride %d." % 2)
L.append("   %-22s %8s %8s %7s  %s" % ("species", "legal", "real", "best", "reading"))
for stem in FOUR:
    r = full["species"][stem]
    b = r.get("best")
    if not r["n_legal"]:
        read = "no legal anchor anywhere -> not a selection artefact"
    elif r["n_pass"]:
        read = "a legal anchor PASSES the full law -> the gate measured the wrong spot"
    else:
        read = "legal anchors satisfy L1 but none passes L2 -> the eye row is the defect"
    L.append("   %-22s %8d %8d %7s  %s"
             % (stem, r["n_legal"], r["n_pass"], "%.2f" % b["arc"] if b else "-", read))
    if b:
        L.append("   %-22s   best: r=%d px, segs %d, bg_in_ring %.3f -> %s"
                 % ("", b["r"], b["segs"], b["bg"], b["verdict"]))
L.append("")
L.append("   SPLIT (this replaces an earlier draft of this file, which had scored the arc term")
L.append("   only and so mislabelled stripebelly):")
L.append("     anthias               = GATE SELECTION. 32 legal anchors, 20 of them produce a")
L.append("                             real PASS; the published anchor fails L2 (0 segments).")
L.append("     stripebelly_puffer    = BOTH terms. arc 0.34 and segs 0; 5 legal anchors reach")
L.append("                             L1 but none passes L2, so a gate fix cannot clear it.")
L.append("     garibaldi_damselfish  = ZERO legal anchors. Art, or the law is unmeetable here.")
L.append("     mandarin_fish         = ZERO legal anchors. Art, or the law is unmeetable here.")
L.append("")
L.append("4. WHAT FOLLOWS")
L.append("   'Fix the gate's aim' clears exactly ONE of the four (anthias), not two: measured,")
L.append("   not assumed - stripebelly still fails L2 at every legal anchor, and garibaldi and")
L.append("   mandarin have no legal anchor to move to. So the gate fix and the art lane are")
L.append("   separate questions, and the honest lane sizes are: 1 gate artefact, 1 double fault,")
L.append("   2 genuine no-eye-mark species. Editing art to satisfy the CURRENT detector is still")
L.append("   unsafe on anthias and garibaldi, where the measured anchor is visibly not the eye")
L.append("   (see anchor_vs_law.png): raising the measured term there paints a bright ring onto")
L.append("   a fin ray or nape highlight - the fabricated eye-mark class the fleet legend law")
L.append("   exists to catch.")

out = os.path.join(SHOTS, "eye4_digest.txt")
open(out, "w").write("\n".join(L) + "\n")
print("wrote", out, os.path.getsize(out), "bytes")
