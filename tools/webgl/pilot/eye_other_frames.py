#!/usr/bin/env python3
"""eye_other_frames.py - the other-frame re-look for the nine species the eye law never judged.

WHY. V-44's verdict was "fix the checker's aim, THEN COUNT THE WORK", and the walk word added a
precondition: look at the other frames before any art is cut. Nine species sit outside the judged set -
three recorded NO-FACE (`yaw-arc slivers`) and six recorded OUT-OF-RANGE (head brighter than the
calibrated domain). None of them has ever had an eye verdict, so the art lane could not be sized. This
file measures what the OTHER cells of their sheets say, so the ticket is written from pixels.

WHAT IT RUNS. Not a new checker. The gate itself (`erp.measure_cell`, the amended law including the
2026-12-02 halo legality) at every cell, and the V-44 replay (`eye_verdict_at_anchor.legal_anchors` +
`full_law`, with the containment floor DERIVED from the cleared PASS anchors) for the "could a better
anchor read an eye here" question. Numbers are read, never typed: the species set comes from the
snapshot's own `law` block.

WHAT IT REFUSES TO DO, which is the whole reason to trust it. A frame is CLAIMABLE only where this lane
already has standing: the recorded head-on cell, inside the calibrated luminance domain. Anywhere else the
numbers are printed with the reason they cannot carry a verdict. Two measured disasters sit behind that
rule, both found on 2026-12-03 while building this file:

  1. THE PROBE READS A FIN AS AN EYE. `clown_wrasse`, cell 0, head 61.5 (in domain): the gate's own pick
     returns arc 0.358 with 2 eye-row segments, i.e. a PASS, and the replay adds 2 more passing anchors at
     legal halos. Zooming the measured disc ([123, 97], r 28) shows the truth: the bright yellow tail meets
     the blue speckled body. No eye. This is the V-44 fault class again, on a fish the law never judged.
  2. THE ANCHOR COUNTS ARE NOISE OUT OF DOMAIN. `humuhumu`, head 129.3, a fish the law explicitly refuses
     to judge, returns hundreds of "legal" anchors and hundreds of full-law PASSes per cell. No fish has
     that many eyes. Out of the domain the thresholds are head-relative, so they measure nothing.

And a third, which is why this file invents no new face test: head-on frame WIDTH cannot classify the
no-face species either. Measured across the fleet, the 3 NO-FACE head-on frames are 21.0/22.0/28.0 native
px wide, while `anthias` at 27.0 px is a cleared PASS. A width rule would have called a judged fish a
sliver. Face presence stays with the yaw probe, which is calibrated for it.

    .venv/bin/python tools/webgl/pilot/eye_other_frames.py      # reads the TRACKED fleet snapshot
    .venv/bin/python tools/webgl/pilot/eye_other_frames.py --selftest
"""
import importlib.util
import json
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "EYE-OTHER")


def _load(name, fname):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, fname))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


sys.path.insert(0, HERE)
import panel_font  # noqa: E402  one legible font resolver; raises instead of drawing unreadably

erp = _load("erp", "eye_readability_probe.py")
va = _load("va", "eye_verdict_at_anchor.py")


def arrays(cell):
    """The probe's own upscale-and-split, so these pixels are the ones the law measures."""
    h, w = cell.shape[:2]
    big = np.asarray(Image.fromarray(cell).resize((w * erp.UP, h * erp.UP), Image.NEAREST))
    return erp.lum(big), big[..., 3] > erp.ALPHA


def darkest_legal(L, M, legal):
    """The most eye-like spot the law is willing to look at: the legal anchor with the darkest core.

    The ring floor is head-relative (ring >= RING_HEAD_MIN x head mean), so a brighter head is asked for
    a brighter ring. Putting the darkest legal core and its ring beside that floor is what shows the gap
    in the law's own arithmetic, which is why this report prints it: a card that says "the rule wants 225
    and the fish has 139" has to be checkable by the command the card tells you to run.
    """
    best = None
    for r in sorted({a[0] for a in legal}):
        core_a, ring_a, _fill = erp.disc_score(L, M, r)
        for (rr, cy, cx, _arc, _bg) in legal:
            if rr != r:
                continue
            c = float(core_a[cy, cx])
            if not np.isfinite(c) or (best is not None and c >= best["core"]):
                continue
            best = {"r": int(r), "pos": [int(cx), int(cy)], "core": round(c, 1),
                    "ring": round(float(ring_a[cy, cx]), 1)}
    return best


def measure_cell_frames(sheet_path, floor, hoc):
    """Every cell of one sheet, judged by the gate and then replayed at every legal anchor.

    `hoc` is the cell this lane actually judges for this species (None for the no-face class, whose
    head-on cell was never recorded). CLAIMABLE means "this row may be quoted as an eye statement":
    only the judged frame, and only inside the calibrated domain. Everything else is reported with the
    reason it is not, because both ways of misreading this data have now been measured (module docstring).
    """
    out = []
    for i, cell in enumerate(erp.split_cells(sheet_path)):
        L, M = arrays(cell)
        m = erp.measure_cell(cell)
        ys, xs = np.where(M)
        if len(xs) == 0:
            out.append({"cell": i, "empty": True, "verdict": "EMPTY", "claimable": False})
            continue
        cw = int(xs.max() - xs.min() + 1)
        ch = int(ys.max() - ys.min() + 1)
        Hm = float(L[M].mean())
        in_domain = Hm <= erp.SUNLIT_HEAD_MAX
        legal = list(va.legal_anchors(L, M, Hm, cw, ch, floor))
        scored = [va.full_law(L, M, cy, cx, r, Hm) for (r, cy, cx, arc, bg) in legal]
        passes = [f for f in scored if f["verdict"] == "PASS"]
        dc = m.get("disc") or {}
        reasons = []
        if hoc is None:
            reasons.append("no frame of this sheet is the judged frame (no-face class)")
        elif i != hoc:
            reasons.append("not the judged frame (cell %d is)" % hoc)
        if not in_domain:
            reasons.append("head %.1f is outside the calibrated domain %.1f" % (Hm,
                                                                               erp.SUNLIT_HEAD_MAX))
        rec = {
            "cell": i,
            "head_mean_luma": round(Hm, 1),
            "content_native": [round(cw / float(erp.UP), 1), round(ch / float(erp.UP), 1)],
            "in_domain": in_domain,
            "claimable": not reasons,
            "not_claimable_because": "; ".join(reasons) or "the judged frame, in domain",
            "gate_verdict": m.get("verdict"),
            "gate_arc": dc.get("arc"),
            "gate_disc": dc.get("pos"),
            "gate_r": dc.get("r"),
            "gate_segs": (m.get("eye_row") or {}).get("n_segments"),
            "gate_reason": (m.get("reason") or "")[:96],
            "n_legal": len(legal),
            "n_pass": len(passes),
            "best_legal_arc": max((f["arc"] for f in scored), default=None),
            "best_pass_arc": max((f["arc"] for f in passes), default=None),
        }
        if passes:
            best = max(passes, key=lambda f: f["arc"])
            rec["best_pass"] = {"arc": best["arc"], "segs": best["n_segments"],
                                "gap_cols": best["gap_cols"]}
        dk = darkest_legal(L, M, legal) if legal else None
        if dk:
            rec["darkest_legal"] = dk
            rec["ring_floor"] = round(erp.RING_HEAD_MIN * Hm, 1)
        out.append(rec)
    return out


def build(floor):
    snap = erp.load_fleet()                          # no argument = the TRACKED published snapshot
    law = snap["law"]
    sp = snap["species"]
    groups = [("NO-FACE", list(law["no_face"])), ("OUT-OF-RANGE", list(law["eye_out_of_range"]))]
    rows = []
    for cls, stems in groups:
        for stem in sorted(stems):
            rec = sp.get(stem + "_r")
            if not rec or not rec.get("sheet"):
                sys.exit("snapshot has no _r sheet record for %s - cannot re-look" % stem)
            path = os.path.join(FISH, rec["sheet"])
            if not os.path.isfile(path):
                sys.exit("sheet missing on disk: %s" % path)
            t0 = time.time()
            frames = measure_cell_frames(path, floor, rec.get("head_on_cell"))
            rows.append({"stem": stem, "class": cls, "sheet": rec["sheet"],
                         "recorded_verdict": rec.get("verdict"),
                         "recorded_head_luma": law["eye_out_of_range"].get(stem),
                         "judged_cell": rec.get("head_on_cell"),
                         "frames": frames, "seconds": round(time.time() - t0, 1)})
            print("  %-19s %d cells replayed (%.1fs)" % (stem, len(frames), time.time() - t0))
    return snap, law, rows


def report(snap, law, rows, floor):
    L = ["OTHER-FRAME RE-LOOK - the %d species the fleet law has never judged" % len(rows),
         "gate: measure_cell as amended (halo legality bg_in_ring <= %.2f, arc >= %.2f)"
         % (erp.RING_BG_MAX, erp.ARC_MIN),
         "replay: legal anchors = arc >= %.2f AND bg_in_ring <= %.3f, that floor DERIVED from the"
         % (erp.ARC_MIN, floor),
         "worst halo among the human-cleared PASS anchors (eye_anchor_integrity.json). Stride %d."
         % va.STRIDE,
         "calibrated domain: head_mean_luma <= %.1f (the brightest human-cleared PASS head)."
         % erp.SUNLIT_HEAD_MAX,
         "cell %d is the head-on cell the law judges; the others are the same sheet's yaw arc."
         % law["head_on_cell"],
         ""]
    for r in rows:
        L.append("%s  %s  (%s, recorded %s)" % (r["stem"], r["class"], r["sheet"],
                                               r["recorded_verdict"]))
        for f in r["frames"]:
            if f.get("empty"):
                L.append("   c%d  EMPTY CELL" % f["cell"])
                continue
            tag = "CLAIMABLE" if f["claimable"] else "NOT CLAIMABLE"
            L.append("   c%d  head %6.1f  content %5.1fx%-5.1f native  gate: %s arc %s segs %s"
                     % (f["cell"], f["head_mean_luma"], f["content_native"][0],
                        f["content_native"][1], f["gate_verdict"], f["gate_arc"], f["gate_segs"]))
            L.append("       legal anchors %4d   full-law PASSes %4d   best legal arc %s   [%s: %s]"
                     % (f["n_legal"], f["n_pass"], f["best_legal_arc"], tag,
                        f["not_claimable_because"]))
            if f.get("darkest_legal"):
                d = f["darkest_legal"]
                L.append("       darkest legal spot: core %5.1f ring %5.1f at %s r%d, ring floor %5.1f"
                         % (d["core"], d["ring"], d["pos"], d["r"], f["ring_floor"]))
            if f["gate_reason"]:
                L.append("       the law's own words: %s" % f["gate_reason"])
        L.append("")
    L.append("READ THIS BEFORE USING ANY NUMBER ABOVE")
    worst = None
    for r in rows:
        for f in r["frames"]:
            if not f.get("in_domain", True) and (worst is None or f.get("n_pass", 0) > worst[2]):
                worst = (r["stem"], f["cell"], f["n_pass"], f["n_legal"], f["head_mean_luma"])
    if worst:
        L.append("Out of the calibrated domain the law's thresholds are head-relative, so they stop")
        L.append("measuring anything. Measured proof from this run, on a fish the law itself refuses")
        L.append("to judge: %s, cell %d, head %6.1f - %d 'legal' anchors and %d full-law PASSes."
                 % (worst[0], worst[1], worst[4], worst[3], worst[2]))
        L.append("No fish has %d eyes. That count is a statement about the detector, not the fish."
                 % worst[2])
    dim = None
    for r in rows:
        for f in r["frames"]:
            d = f.get("darkest_legal")
            if not d or f.get("ring_floor") is None:
                continue
            short = f["ring_floor"] - d["ring"]
            if short > 0 and (dim is None or short > dim[4]):
                dim = (r["stem"], f["cell"], f["head_mean_luma"], d["ring"], short, f["ring_floor"])
    if dim:
        L.append("")
        L.append("And the floor the other way. %s, cell %d, head %.1f: the darkest spot the law will even"
                 % (dim[0], dim[1], dim[2]))
        L.append("look at has a ring of %.1f, while a head that bright is asked for %.1f (RING_HEAD_MIN"
                 % (dim[3], dim[5]))
        L.append("1.35 x head). The fish would have to be nearly white to pass, so a FAIL here says nothing")
        L.append("about whether it has an eye. That is the six OUT-OF-RANGE species in one measurement.")
    fake = None
    for r in rows:
        for f in r["frames"]:
            if f.get("gate_verdict") == "PASS" and not f["claimable"]:
                if fake is None or (f.get("gate_arc") or 0) > (fake[2] or 0):
                    fake = (r["stem"], f["cell"], f["gate_arc"], f["gate_disc"], f["gate_r"],
                            f["n_pass"])
    if fake:
        L.append("")
        L.append("And the gate's own PASS is not an eye. Measured: %s cell %d reads arc %s with 2"
                 % (fake[0], fake[1], fake[2]))
        L.append("segments and %d extra full-law PASSes, and the disc it chose (%s, r %d) zooms to"
                 % (fake[5], fake[3], fake[4]))
        L.append("the yellow tail meeting the blue speckled body: no eye there (looked at 2026-12-03,")
        L.append("tmp copy of the crop; the V-44 fin-ray fault on a new sheet).")
    L.append("")
    L.append("So: CLAIMABLE rows are the judged frame inside the domain, and only those. Everything")
    L.append("else on this sheet is geometry and context for a human deciding what to do next, never a")
    L.append("PASS, a clear, or an art verdict.")
    return L


def sheet(snap, law, rows, floor, path):
    """One row per species: every cell, NEAREST-upscaled, labelled with the measured numbers."""
    head, body, mono = (panel_font.load(panel_font.SANS_BOLD, 20, "heading"),
                        panel_font.load(panel_font.SANS, 15, "body"),
                        panel_font.load(panel_font.MONO, 13, "mono"))
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    DISPLAY = 3
    BG = (16, 22, 28)
    tiles = []
    for r in rows:
        cells = erp.split_cells(os.path.join(FISH, r["sheet"]))
        ims = []
        for f in r["frames"]:
            if f.get("empty"):
                ims.append(None)
                continue
            im = cells[f["cell"]]
            im = Image.fromarray(im, "RGBA")
            im = im.resize((im.width * DISPLAY, im.height * DISPLAY), Image.NEAREST)
            bg = Image.new("RGB", im.size, (30, 38, 48))
            bg.paste(im, (0, 0), im)
            ims.append(bg)
        labels = ["%s   %s   recorded: %s" % (r["stem"], r["class"], r["recorded_verdict"])]
        for f in r["frames"]:
            if f.get("empty"):
                labels.append("   c%d empty" % f["cell"])
                continue
            flag = "CLAIMABLE" if f["claimable"] else "not claimable"
            labels.append("   c%d head %5.1f  %4.0fx%-4.0f  gate %s arc %s segs %s  legal %d pass "
                          "%d  [%s]" % (f["cell"], f["head_mean_luma"], f["content_native"][0],
                                        f["content_native"][1], f["gate_verdict"], f["gate_arc"],
                                        f["gate_segs"], f["n_legal"], f["n_pass"], flag))
        tiles.append((ims, labels, r))
    LEAD, MARG, GAP = 5, 14, 12
    label_h = {}
    widest = 0
    for ims, labels, r in tiles:
        h = sum((head if i == 0 else body).size + LEAD for i, _ in enumerate(labels))
        label_h[id(r)] = h
        widest = max([widest] + [probe.textlength(t, font=head if i == 0 else body)
                                 for i, t in enumerate(labels)])
        widest = max(widest, sum((im.width if im else 0) for im in ims) + len(ims) * GAP)
    foot = ("Cells of the %d sheets this lane has never judged. Frame: green = the judged frame in "
            "domain (claimable), amber = context only, red = outside the calibrated domain. Numbers are "
            "the gate's own, never a verdict here." % len(rows))
    widest = max(widest, probe.textlength(foot, font=body))
    W = int(widest + 2 * MARG)
    heights = []
    for ims, labels, r in tiles:
        ih = max((im.height if im else 1) for im in ims)
        heights.append(label_h[id(r)] + ih + GAP * 2)
    H = int(MARG * 2 + sum(heights) + body.size + LEAD)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    y = MARG
    for (ims, labels, r), rowh in zip(tiles, heights):
        for i, t in enumerate(labels):
            d.text((MARG, y), t, font=head if i == 0 else body,
                   fill=(255, 226, 120) if i == 0 else (178, 192, 206))
            y += (head if i == 0 else body).size + LEAD
        x = MARG
        im_h = max((im.height if im else 1) for im in ims)
        for j, im in enumerate(ims):
            if im is None:
                x += GAP
                continue
            img.paste(im, (x, y))
            f = r["frames"][j]
            box = ((110, 220, 150) if f["claimable"] else
                   (240, 190, 90) if f["in_domain"] else (255, 120, 110))
            d.rectangle([x - 1, y - 1, x + im.width, y + im.height], outline=box)
            x += im.width + GAP
        y += im_h + GAP * 2
    d.text((MARG, y + 2), foot, font=body, fill=(214, 228, 244))
    over = [t[:40] for _, labels, _ in tiles for i, t in enumerate(labels)
            if probe.textlength(t, font=head if i == 0 else body) + MARG > W]
    if over:
        sys.exit("other_frames: %d label(s) wider than the %d px canvas, e.g. %r"
                 % (len(over), W, over[0]))
    img.save(path)
    return img.size


def selftest():
    """Prove the claim rule refuses the two false results this file was built on.

    Without this, the rule is a paragraph someone could delete and `check_all` would never notice.
    Both controls are the real artifacts, not fixtures: control 1 recomputes the clown_wrasse fin-as-eye
    from the shipped sheet (~3 s), control 2 reads the recorded humuhumu over-count from the last run.
    """
    msgs = []
    integ_p = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "anchor_integrity.json")
    if not os.path.isfile(integ_p):
        return "FAIL  no anchor_integrity.json - run eye_anchor_integrity.py first"
    passed = [x["bg_in_ring"] for x in json.load(open(integ_p))
              if x.get("verdict") == "PASS" and "bg_in_ring" in x]
    if not passed:
        return "FAIL  no PASS anchors in the integrity artifact, floor cannot be derived"
    floor = max(passed)
    snap = erp.load_fleet()
    sp = snap["species"]
    rec = sp.get("clown_wrasse_r")
    if not rec:
        return "FAIL  clown_wrasse absent from the tracked snapshot"
    frames = measure_cell_frames(os.path.join(FISH, rec["sheet"]), floor, rec.get("head_on_cell"))
    fin = frames[0]
    if fin["gate_verdict"] != "PASS":
        msgs.append("SKIP  control 1 has nothing to convict: the gate no longer PASSes clown_wrasse "
                    "cell 0 (it reads %s) - if the art changed, re-look and retire this control"
                    % fin["gate_verdict"])
    elif fin["claimable"]:
        msgs.append("FAIL  the claim rule accepted the fin-as-eye PASS as a verdict")
    else:
        msgs.append("PASS  control 1: gate PASSes a tail at arc %s on %s, the rule prints it NOT "
                    "claimable (%s)" % (fin["gate_arc"], "clown_wrasse c0",
                                        fin["not_claimable_because"]))
    art_p = os.path.join(OUT_DIR, "other_frames.json")
    if os.path.isfile(art_p):
        art = json.load(open(art_p))
        over = [(r["stem"], f["cell"], f["n_pass"]) for r in art["species"] for f in r["frames"]
                if f.get("n_pass", 0) > 100]
        claim = [(r["stem"], f["cell"]) for r in art["species"] for f in r["frames"]
                 if f.get("n_pass", 0) > 100 and f.get("claimable")]
        if not over:
            msgs.append("SKIP  control 2: no recorded frame returns >100 passes any more")
        elif claim:
            msgs.append("FAIL  %s frame(s) with absurd anchor counts marked claimable: %s"
                        % (len(claim), claim[:3]))
        else:
            msgs.append("PASS  control 2: %d frame(s) with >100 anchor PASSes (e.g. %s c%d = %d) all "
                        "marked not claimable" % (len(over), over[0][0], over[0][1], over[0][2]))
    else:
        msgs.append("FAIL  no other_frames.json recorded, so control 2 could not run - run the tool")
    print("other-frames selftest: " + " | ".join(msgs))
    return 0 if all(m.startswith("PASS") or m.startswith("SKIP") for m in msgs) and any(
        m.startswith("PASS") for m in msgs) else 1


def main():
    integ_path = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4", "anchor_integrity.json")
    integ = json.load(open(integ_path))
    passed = [x["bg_in_ring"] for x in integ if x.get("verdict") == "PASS" and "bg_in_ring" in x]
    if not passed:
        sys.exit("no PASS anchors in the integrity artifact - the containment floor cannot be "
                 "derived; re-run eye_anchor_integrity.py")
    floor = max(passed)
    os.makedirs(OUT_DIR, exist_ok=True)
    snap, law, rows = build(floor)
    lines = report(snap, law, rows, floor)
    open(os.path.join(OUT_DIR, "other_frames.txt"), "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    png = os.path.join(OUT_DIR, "other_frames.png")
    size = sheet(snap, law, rows, floor, png)
    js = {"generated": time.strftime("%Y-%m-%dT%H:%M:%S"), "floor": round(floor, 3),
          "arc_min": erp.ARC_MIN, "ring_bg_max": erp.RING_BG_MAX,
          "sunlit_head_max": erp.SUNLIT_HEAD_MAX, "head_on_cell": law["head_on_cell"],
          "species": rows}
    open(os.path.join(OUT_DIR, "other_frames.json"), "w").write(json.dumps(js, indent=1) + "\n")
    print("\nwrote", os.path.join(OUT_DIR, "other_frames.txt"), "and", png, size)


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        res = selftest()
        if isinstance(res, str):                            # a precondition failed, not a control
            print("other-frames selftest: " + res)
            sys.exit(1)
        sys.exit(res)
    sys.exit(main())
