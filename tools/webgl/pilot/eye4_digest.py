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
# The candidate set is read from full_law_at_anchor.json (eye_verdict_at_anchor.py's own scope).
# This used to be a hard-coded FOUR list, which is how the digest kept reporting a fish the amended
# gate had already cleared.

fleet = erp.load_fleet()
integ = {x["stem"]: x for x in json.load(open(os.path.join(SHOTS, "anchor_integrity.json")))}
full = json.load(open(os.path.join(SHOTS, "full_law_at_anchor.json")))

_s = fleet["summary"]
_gated = {k[:-2]: v for k, v in fleet["species"].items() if (v.get("class") or "") == "gated"}
_fails = sorted(k for k, v in _gated.items() if v["verdict"] == "FAIL")
L = ["EYE-LANE DIAGNOSIS - the in-domain eye defects, measured before any art is touched",
     "instruments: tools/webgl/pilot/{eye_readability_probe,eye_anchor_integrity,",
     "              eye_native_scale,eye_verdict_at_anchor,eye_anchor_selection_check}.py",
     "",
     "AUTHORITATIVE FLEET RUN (eye_readability_probe.py --fleet, snapshot generated %s):"
     % fleet.get("generated"),
     "  %d species, %d judged, %d PASS, %d FAIL%s."
     % (_s["species"], len(_gated), sum(1 for v in _gated.values() if v["verdict"] == "PASS"),
        len(_fails), ": " + ", ".join(x.replace("_", " ") for x in _fails) if _fails else ""),
     "  %d get no verdict upstream of the eye: %d no usable head-on face, %d head-on cell outside the"
     % (_s["species"] - len(_gated), _s.get("no_face", 0), _s.get("out_of_range", 0)),
     "  searchable range, %d bright-head calibration gap." % _s.get("law_gap", 0),
     "  Every count on this sheet is READ from that snapshot. None of them is remembered here,",
     "  because this file used to carry a hard-coded fleet line and it went stale twice.",
     "  A BARE (non-fleet) run of the same probe reports MORE fails, because NO_FACE / ADJ_HEAD_ON /",
     "  LAW_GAP are applied by the fleet loop ONLY, so a bare run judges fish the fleet does not judge.",
     "  Fleet numbers must come from --fleet.", ""]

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
_diam = {x[0]: 2.0 * x[2] for x in scale}
_short = sorted((abs(rec["measure"]["disc"]["arc"] - erp.ARC_MIN), key[:-2],
                 rec["measure"]["disc"]["arc"])
                for key, rec in fleet["species"].items()
                if rec.get("verdict") == "FAIL" and "disc" in rec.get("measure", {}))
L.append("   Every head-on eye in the fleet, the cleared PASS anchors included, measures %.1f to %.1f"
         % (min(_diam.values()), max(_diam.values())))
L.append("   native px across (%d species measured). The same arc shortfall is therefore a different"
         % len(_diam))
L.append("   physical distance on different fish, so each FAIL is shown with its OWN eye size:")
for _d, _stem, _arc in _short:
    L.append("     %-22s arc %.3f  %+.3f off the %.2f floor  - a %.1f px eye"
             % (_stem, _arc, _arc - erp.ARC_MIN, erp.ARC_MIN, _diam.get(_stem, float("nan"))))
L.append("")
L.append("2. IS THE ANCHOR ON AN EYE? (bg_in_ring = share of the law's annulus that is")
L.append("   background; the cleared PASS anchors are the control group)")
L.append("   %-22s %-12s %11s %8s %8s" % ("species", "verdict", "bg_in_ring", "edge/r", "arc"))
# Groups come from the snapshot's own verdicts. This used to be a hard-coded species list, which is
# how a fish the amended gate had already cleared kept being printed as a defect.
for grp in (_fails, sorted([k for k, v in integ.items() if v.get("verdict") == "PASS"],
                           key=lambda s: -integ[s]["bg_in_ring"])):
    for stem in grp:
        if stem not in integ:
            continue
        x = integ[stem]
        L.append("   %-22s %-12s %11.3f %8.2f %8.2f"
                 % (stem, x["verdict"], x["bg_in_ring"], x["edge_over_r"], x["chosen_arc"]))
    L.append("   " + "-" * 64)
_fi = sorted(integ[s]["bg_in_ring"] for s in _fails if s in integ)
_pi_rows = sorted((integ[s]["bg_in_ring"], s) for s in integ
                  if integ[s].get("verdict") == "PASS")
_pi = [v for v, _ in _pi_rows]
_overlap = bool(_fi and _pi) and max(_fi) <= max(_pi)
L.append("   The %d FAIL anchors: median %.3f, worst %.3f. The %d PASS controls: median %.3f, worst"
         % (len(_fi), float(np.median(_fi)) if _fi else float("nan"), max(_fi) if _fi else -1.0,
            len(_pi), float(np.median(_pi)) if _pi else float("nan")))
L.append("   %.3f (%s). %s So this metric flags anchors for human review; it cannot overturn a"
         % (_pi[-1] if _pi else float("nan"), _pi_rows[-1][1] if _pi_rows else "-",
            "The two ranges overlap, so the halo test carries no verdict of its own."
            if _overlap else "The FAIL anchors sit worse than every PASS control on this measure."))
L.append("   verdict by itself (the E1 ruling).")
L.append("")
L.append("3. THE FULL LAW AT EVERY LEGAL ANCHOR - the measurement that decides the lane")
L.append("   eye_verdict_at_anchor.py replays the probe's OWN L1 AND L2 (PASS = l1 and l2, and")
L.append("   L2's eye-row band is cy-r..cy+r, so it MOVES with the anchor). Fidelity first, read")
_fid = full.get("fidelity") or {}
if _fid:
    L.append("   from the instrument's own attestation: across %d replayed species the max arc delta"
             % _fid.get("n_replayed", -1))
    L.append("   was %.4f and segment-count mismatches were %d, so the replay is the law and not a"
             % (_fid.get("max_arc_delta", -1.0), _fid.get("n_segment_mismatches", -1)))
    L.append("   paraphrase of it. Source snapshot: %s." % _fid.get("source_snapshot", "?"))
else:
    L.append("   THE INSTRUMENT RECORDS NO FIDELITY ATTESTATION - re-run eye_verdict_at_anchor.py;")
    L.append("   without it this report cannot claim the replay matches the gate.")
L.append("   Legal anchor = the gate's own accept set (band, ladder, CORE_HEAD_MAX, DISC_FILL_MIN)")
L.append("   that also satisfies arc >= %.2f and keeps bg_in_ring <= %.3f, the worst value among"
         % (erp.ARC_MIN, full["floor"]))
L.append("   human-cleared PASS anchors. Stride %d." % 2)
L.append("   %-22s %8s %8s %7s  %s" % ("species", "legal", "real", "best", "reading"))
for stem in sorted(full["species"]):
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
L.append("   SPLIT - every line below is computed from the replay's own attestation at the published")
L.append("   anchor. This replaces a hand-written block that had gone stale twice: it asserted that")
L.append("   the anthias published anchor failed L2, and today that anchor scores a real PASS.")
_rep = full["species"]
_cleared = []
for stem in sorted(_rep):
    r = _rep[stem]
    pub = r.get("published") or {}
    now = _gated.get(stem, {}).get("verdict", "?")
    if not r["n_legal"]:
        way = "no legal anchor anywhere -> only art or a law decision can change this"
    elif r["n_pass"]:
        way = "%d legal anchors produce a real PASS -> re-aiming the checker would clear it" % r["n_pass"]
    else:
        way = "%d legal anchors satisfy L1, none passes L2 -> a gate fix cannot clear this" % r["n_legal"]
    if now != "FAIL":
        _cleared.append(stem)
        L.append("     %-22s %s: arc %.3f, %d segment(s). %s"
                 % (stem, now, pub.get("arc", float("nan")), pub.get("segs", -1), way))
    else:
        terms = [t for t, bad in (("L1 arc", pub.get("l1") is False),
                                  ("L2 eye-row", pub.get("l2") is False)) if bad] or ["no term"]
        L.append("     %-22s FAIL on %s (arc %.3f, %d segment(s)). %s"
                 % (stem, " + ".join(terms), pub.get("arc", float("nan")), pub.get("segs", -1), way))
_gate_artefacts = sorted(s for s in _rep if _rep[s]["n_pass"])
_art_lane = sorted(s for s in _rep if _gated.get(s, {}).get("verdict") == "FAIL" and not _rep[s]["n_pass"])
L.append("")
L.append("4. WHAT FOLLOWS")
L.append("   Anchor selection would clear %d of the candidates (%s). The other %d stay FAIL at"
         % (len(_gate_artefacts), ", ".join(_gate_artefacts) or "none", len(_art_lane)))
L.append("   every anchor the law itself admits, so they are art questions, not checker questions.")
if _cleared:
    L.append("   %s %s now cleared by the amended gate, which is why this lane's tickets must be"
             % (", ".join(_cleared), "is" if len(_cleared) == 1 else "are"))
    L.append("   re-read against current bytes before any art is cut for them.")
_bg_now = [integ[s]["bg_in_ring"] for s in _rep if s in integ]
L.append("   After the aim fix the published dots are interior: the worst measured bg_in_ring among")
L.append("   them is %.3f, so none of these FAILs is a halo-placement artefact any more." % max(_bg_now))
L.append("   Editing art to satisfy the CURRENT detector is still unsafe wherever the measured")
L.append("   anchor is visibly not the eye (see anchor_vs_law.png): raising the measured term there")
L.append("   paints a bright ring onto a fin ray or nape highlight - the fabricated eye-mark class the")
L.append("   fleet legend law exists to catch.")

out = os.path.join(SHOTS, "eye4_digest.txt")
open(out, "w").write("\n".join(L) + "\n")
print("wrote", out, os.path.getsize(out), "bytes")
