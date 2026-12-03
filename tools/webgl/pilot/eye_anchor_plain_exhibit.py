#!/usr/bin/env python3
"""eye_anchor_plain_exhibit.py - explain the eye-law evidence to a reader who has never seen it.

WHY THIS EXISTS. The V-44 card shipped anchor_vs_law.png / anchor_exhibit.png / four_defects.png,
and the honest response was "are the circles supposed to be showing where the eyes are supposed to
be? I don't understand what I'm being told here." That is a defect in MY exhibit: same-sized circles
on a tiny fish under a one-line caption is not self-explanatory, and a reviewer who cannot tell which
ring is which cannot give a verdict at all.

So this sheet says the whole thing in words on the image and, per species, shows:

  1. the probe's OWN published overlay (eye_readability_probe.evidence_png - red = the disc it
     measured, amber = the law's annulus, green = the eye-row band), reused rather than redrawn, so
     the geometry on this sheet is by construction the geometry the finding was measured with;
  2. a blow-up of exactly the measured spot, so a reader can judge pupil vs fin ray vs background;
  3. a green cross at the best spot the checker's own law would accept (full_law_at_anchor.json),
     which is the entire basis of the "the aim, not the art" finding.

Both drafts of this file first drew the circles from raw `disc.pos` at a scale of my choosing and put
them in the wrong place; the fix is to composite the probe's own overlay, and to PRINT the geometry
it used rather than trust the thumbnail. Coordinates: `pos`/`r` live in the probe's UP=6 space.

usage: eye_anchor_plain_exhibit.py [OUT.png]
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
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
EYE4 = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")

SPECIES = ["anthias", "stripebelly_puffer", "garibaldi_damselfish", "mandarin_fish"]
UP = 6      # the probe's NEAREST scale: pos/r are in this space
DISPLAY = 1  # the published overlay is already 6x; scaling it further pushed the close-up
# panel off the canvas, and 6x is what the close-up exists to make unnecessary
BLOW = 8    # extra zoom on the close-up (so it is 48x native)

PLAIN = {
    "anthias": (
        "VERDICT: the CHECKER IS WRONG, not the fish. It measured a dot out on a thin fin, not the",
        "head. Re-running the checker's own law at every spot it is allowed to pick: {n_legal} spots",
        "qualify and {n_pass} score a genuine PASS (arc {best_arc} with {best_segs} eye segments -",
        "what a pupil and a light ring look like). The art may be fine; the aim is not."),
    "stripebelly_puffer": (
        "VERDICT: a REAL DEFECT, and not about aim. Yes, the circle sits near the body edge - but",
        "the law was re-run at all {n_legal} spots it would accept, and the best of them still finds",
        "{best_segs} eye segment where 2 are wanted, so none passes. No choice of spot clears this",
        "fish: it needs an eye painted, or the law changed."),
    "garibaldi_damselfish": (
        "VERDICT: the checker had NO legal place to look. It measured out on the nose/fin at the",
        "left, far from the dark eye you can see on the body, scoring arc {gate_arc} against the",
        "0.35 floor. This fish has {n_legal} spots the law would accept at all, so \"it merely aimed",
        "badly\" cannot explain it - the art gives no measurable eye, or the law is too strict."),
    "mandarin_fish": (
        "VERDICT: same shape as garibaldi. It measured the muzzle between the two dark eyes, arc",
        "{gate_arc} against the 0.35 floor, and {n_legal} legal spots exist. The eye marks are visible",
        "to a human; they just do not form a pupil-plus-ring the law can measure at this pixel size."),
}

RED = (255, 92, 74)
AMBER = (255, 208, 92)
CYAN = (110, 226, 255)
GREEN = (150, 240, 170)
FG = (228, 240, 248)
DIM = (158, 182, 200)
BG = (13, 19, 25)

HEADER = [
    "Every shipped fish has a head-on view, and the law says a viewer must be able to see its eye.",
    "A checker hunts for a dark pupil ringed by something lighter. This sheet shows where it looked.",
    "",
    "The RED ring is the dot the checker measured, and the AMBER ring is the halo it demanded",
    "around it. Green lines bracket the band of rows it was allowed to search. The red dot's choice",
    "is not a claim about where the eye is - that choice is precisely what is being reviewed.",
    "",
    "\"arc\" = how much of the amber ring is genuinely lighter than the dot inside it; 0.35 is the",
    "floor. A real eye scores high; a fin ray or background scores whatever it happens to score.",
    "",
    "HOW DEEP THE DOT SITS, measured in multiples of the dot's own radius, is the giveaway: all",
    "four FAILING dots sit 0.67-0.76 radii from the fish's outline - the checker was measuring with",
    "most of its halo hanging off the silhouette. The seven human-cleared PASS anchors sit a median",
    "4.3 radii deep. Note the honest exception, because it constrains any fix: 2 of those 7",
    "(achilles_tang, green_chromis) also have a third of their halo off the fish and still pass.",
    "",
    "SIZE: every head-on eye in this fleet is 0.5-2.8 pixels across at native resolution. The",
    "blocks you see are single pixels magnified, not a low-quality image - which is the real issue.",
]


def fonts():
    """The four roles from the one resolver. The DejaVu probe loop above it was dead code on
    every run this host ever made: the path does not exist, so it always fell through."""
    return panel_font.fonts()


def wrap(draw, text, font, max_w):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    lines.append(cur)
    return lines


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(EYE4, "anchor_plain_exhibit.png")
    spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
    erp = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(erp)

    ev_path = os.path.join(ROOT, "tmp", "eye4", "fleet_ev.json")
    if not os.path.exists(ev_path):  # tmp/ is gitignored, so say how to rebuild it
        sys.exit("missing %s - regenerate it with `python3 tools/webgl/pilot/eye_readability_probe.py"
                 " --fleet` (this exhibit reads the published measurement, it does not re-derive it)"
                 % ev_path)
    ev = json.load(open(ev_path))["species"]
    law = json.load(open(os.path.join(EYE4, "full_law_at_anchor.json")))["species"]
    integ = {x["stem"]: x for x in
             json.load(open(os.path.join(EYE4, "anchor_integrity.json")))}
    raw = os.path.join(EYE4, "probe_overlays")
    os.makedirs(raw, exist_ok=True)

    big, h2, body, mono = fonts()
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))
    W = 1240
    PAD = 44
    inner = W - 2 * PAD

    rows = []
    for stem in SPECIES:
        rec = ev[stem + "_r"]
        m = rec["measure"]
        dc = m["disc"]
        overlay_path = erp.evidence_png(stem, "r", m, raw)
        if not overlay_path:
            sys.exit("probe emitted no overlay for %s" % stem)
        overlay = Image.open(overlay_path).convert("RGB")
        disp = overlay.resize((overlay.width * DISPLAY, overlay.height * DISPLAY), Image.NEAREST)

        # close-up of the measured dot, from the probe's own 6x samples (the ones the law scores)
        cell = erp.load_cell(os.path.join(FISH, rec["sheet"]))
        arr = np.asarray(Image.fromarray(cell).convert("RGB").resize(
            (cell.shape[1] * UP, cell.shape[0] * UP), Image.NEAREST))
        px, py = int(dc["pos"][0]), int(dc["pos"][1])
        half = 12
        x0, x1 = max(0, px - half), min(arr.shape[1], px + half)
        y0, y1 = max(0, py - half), min(arr.shape[0], py + half)
        crop = Image.fromarray(arr[y0:y1, x0:x1]).resize(((x1 - x0) * BLOW, (y1 - y0) * BLOW),
                                                        Image.NEAREST)
        L = law[stem]
        best = L.get("best") or {}
        bp = [int(v) for v in best["pos"]] if best.get("pos") else None
        inbounds = bool(bp) and 0 <= bp[0] < disp.width and 0 <= bp[1] < disp.height
        rows.append(dict(stem=stem, disp=disp, crop=crop, px=px, py=py, r=int(dc["r"]),
                         bp=bp, inbounds=inbounds, arc=dc["arc"], segs=m["eye_row"]["n_segments"],
                         reason=m["reason"], n_legal=L["n_legal"], n_pass=L.get("n_pass") or 0,
                         best=best, ov_size=overlay.size,
                         bg=integ[stem]["bg_in_ring"], edge=integ[stem]["edge_over_r"]))
        print("GEO %-22s overlay=%dx%d  dot=(%d,%d) r=%d  best=%s %s"
              % (stem, overlay.size[0], overlay.size[1], px, py, dc["r"], bp,
                 "IN-FRAME" if inbounds else "none"))

    caps_all = []
    for r in rows:
        txt = [s.format(n_legal=r["n_legal"], n_pass=r["n_pass"],
                        best_arc="%.2f" % r["best"].get("arc", 0.0),
                        best_segs=r["best"].get("segs", 0), gate_arc="%.2f" % r["arc"])
               for s in PLAIN[r["stem"]]]
        lines = []
        for s in txt:
            lines.extend(wrap(probe, s, body, inner))
        caps_all.append(lines)

    head_h = 40 + 22 * len(HEADER) + 34
    img_h = max(max(r["disp"].size[1] for r in rows), max(r["crop"].size[1] for r in rows))
    cap_h = max(len(c) for c in caps_all) * 22
    row_h = 32 + img_h + 26 + cap_h + 34
    canvas = Image.new("RGB", (W, int(head_h + row_h * len(rows) + PAD)), BG)
    d = ImageDraw.Draw(canvas)

    d.text((PAD, 22), "WHERE THE EYE CHECKER LOOKED, IN PLAIN TERMS", font=big, fill=(255, 226, 120))
    y = 22 + 40
    for line in HEADER:
        y += 22
        if line:
            d.text((PAD, y), line, font=body, fill=FG)
    d.line([(PAD, y + 16), (W - PAD, y + 16)], fill=(56, 76, 94))
    y = 22 + head_h

    for r, caps in zip(rows, caps_all):
        d.text((PAD, y), "%s   -   the checker's verdict: FAIL" % r["stem"].replace("_", " "),
               font=h2, fill=CYAN)
        base = y + 32
        canvas.paste(r["disp"], (PAD, base))
        ox, oy = PAD, base
        d.rectangle((ox - 2, oy - 2, ox + r["disp"].size[0] + 2, oy + r["disp"].size[1] + 2),
                    outline=(74, 96, 112), width=2)
        if r["inbounds"]:
            # fish-relative, not canvas-relative: the first version omitted ox/oy and drew this
            # marker up in the header paragraph, where the colour check below still "passed"
            # because it sampled the marker's own pixels. Position is what has to be asserted.
            bx, by = ox + r["bp"][0] * DISPLAY, oy + r["bp"][1] * DISPLAY
            d.ellipse((bx - 15, by - 15, bx + 15, by + 15), outline=GREEN, width=3)
            d.text((bx + 20, by - 8), "a spot its own law accepts", font=mono, fill=GREEN)
            r["marker_in_fish"] = (ox <= bx <= ox + r["disp"].size[0]
                                   and oy <= by <= oy + r["disp"].size[1])
        d.text((ox, base + r["disp"].size[1] + 6),
               "green cross = where the checker would pass the very same test",
               font=mono, fill=DIM)

        bxp = PAD + r["disp"].size[0] + 78
        canvas.paste(r["crop"], (bxp, base))
        cw, ch = r["crop"].size
        d.rectangle((bxp - 3, base - 3, bxp + cw + 3, base + ch + 3), outline=AMBER, width=3)
        cy = base + ch + 18
        for txt, col in (("this is the dot it chose, magnified", AMBER),
                         ("arc %.2f  (needs 0.35)" % r["arc"], FG),
                         ("eye segments %d  (wants 2)" % r["segs"], FG),
                         ("legal spots on this fish: %d" % r["n_legal"], FG),
                         ("%.0f%% of that halo is open water" % (100 * r["bg"]), FG),
                         ("dot sits %.2f radii from the body edge" % r["edge"], FG),
                         ("its own words: %s" % " ".join(r["reason"].split()[:8]), DIM)):
            d.text((bxp, cy), txt, font=mono, fill=col)
            cy += 20

        if r["inbounds"]:
            # sample where the marker is SUPPOSED to be, in canvas space. Asserting only "some
            # green exists" is worthless: the draw call is its own evidence and always passes.
            bx, by = ox + r["bp"][0] * DISPLAY, oy + r["bp"][1] * DISPLAY
            ring = {canvas.getpixel((bx + dx, by - 15)) for dx in (-2, 0, 2)}
            r["marker_px"] = sorted(ring)
        ty = base + img_h + 26
        for i, line in enumerate(caps):
            d.text((PAD, ty + i * 22), line, font=body, fill=FG)
        d.line([(PAD, base + row_h - 30), (W - PAD, base + row_h - 30)], fill=(38, 54, 68))
        y = base + row_h

    canvas.save(out_path)
    bad = []
    for r in rows:
        if "marker_px" in r:
            hit = any(sum(c) > sum(GREEN) - 90 and c[1] >= GREEN[1] - 60 for c in r["marker_px"])
            pos_ok = bool(r.get("marker_in_fish"))
            if not (hit and pos_ok):
                bad.append(r["stem"])
            print("MARKER %-20s green-at-marker=%s inside-fish=%s" % (r["stem"], hit, pos_ok))
    n_marked = sum(1 for r in rows if r["inbounds"])
    print("EXHIBIT %s  markers on the fish: %d of %d (the other %d have no legal spot at all)"
          % (out_path, n_marked - len(bad), n_marked, len(rows) - n_marked))
    print(json.dumps({"path": out_path, "px": list(canvas.size)}))


if __name__ == "__main__":
    main()
