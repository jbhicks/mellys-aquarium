#!/usr/bin/env python3
"""eye_four_defects.py - labelled contact sheet for the in-domain eye defects.

Draws the PROBE'S OWN anchor overlay (eye_readability_probe.evidence_png: red = the disc
it measured, amber = the law's annulus, green = the eye-row band it searched) on each
head-on cell, upscaled for the human eye, with the measured numbers under each panel.
This is the "what did the detector actually look at" frame required before any art is
touched: a verdict measured on the wrong pixels is not a verdict on the fish
(FISH-ART-10 E1: a single-species-calibrated detector is not a fleet gate).

The panels are the V-44 candidate set, ordered FAIL-first, and the footer counts are READ
from the snapshot: this file used to announce "the four defects" from a hard-coded list, and
after the aim fix (e587b1e) one of the four measures PASS.

Numbers come from the authoritative --fleet snapshot, never re-derived here.
Usage: .venv/bin/python tools/webgl/pilot/eye_four_defects.py
       (a PATH argument replays a deliberate candidate; with no argument this reads the TRACKED
       published snapshot, tools/webgl/pilot/eye_readability_probe.json)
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

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
# The V-44 candidate set. Which of these are defects TODAY is a measurement, not a memory: the
# panels are drawn in the snapshot's FAIL-then-cleared order and the header counts come from it, so
# the sheet cannot keep announcing a fourth defect after the aim fix (e587b1e) cleared one.
V44_CANDIDATES = ["anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"]
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "EYE4")
_spec = importlib.util.spec_from_file_location("erp", os.path.join(HERE, "eye_readability_probe.py"))
erp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(erp)


def main():
    js = sys.argv[1] if len(sys.argv) > 1 else None      # None = the tracked published snapshot
    sp = erp.load_fleet(js)["species"]
    os.makedirs(OUT_DIR, exist_ok=True)
    raw = os.path.join(OUT_DIR, "probe_overlays")
    os.makedirs(raw, exist_ok=True)
    head, body, mono = panel_font.load(panel_font.SANS_BOLD, 20, "heading"), \
        panel_font.load(panel_font.SANS, 16, "body"), panel_font.load(panel_font.MONO, 15, "mono")
    probe = ImageDraw.Draw(Image.new("RGB", (4, 4)))     # measure first, then draw

    tiles = []
    # FAIL-first, and the counts are READ from the snapshot: this sheet's filename and its tile list
    # used to assert four defects unconditionally, and after the aim fix (e587b1e) one of the four
    # measures PASS. A human comparing the sheet against the digest would have found them disagreeing.
    fails = [s for s in V44_CANDIDATES if sp[s + "_r"]["verdict"] == "FAIL"]
    cleared = [s for s in V44_CANDIDATES if s not in fails]
    for stem in fails + cleared:
        rec = sp[stem + "_r"]
        m = rec["measure"]
        p = erp.evidence_png(stem, "r", m, raw)
        if not p:
            sys.exit("probe emitted no overlay for %s" % stem)
        im = Image.open(p).convert("RGB")
        scale = max(2, 420 // max(im.width, im.height))
        im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
        dc, er = m["disc"], m["eye_row"]
        lines = [
            (head, "%s   %s   verdict %s" % (stem, rec["sheet"], rec["verdict"])),
            (body, "   %s" % str(m.get("reason", ""))[:104]),
            (mono, "   head %.1f   disc %.1f   ring %.1f (%.2fx head, %.2fx disc)   arc %.2f   "
                   "floor arc %.2f" % (m["head_mean_luma"], dc["disc_luma"], dc["ring_luma"],
                                       dc["ring_over_head"], dc["ring_over_disc"], dc["arc"],
                                       erp.ARC_MIN)),
            (mono, "   eye-row segments %d (law wants >=2)   gap columns %d   native eye radius "
                   "%.2f px" % (er["n_segments"], er["gap_columns"], dc["r"] / float(erp.UP))),
            (body, "   red = the disc the gate measured   amber = the law's annulus   "
                   "green = the eye-row band"),
        ]
        tiles.append((im, lines))

    LEAD, GAP, MARG = 6, 14, 16
    foot_txt = ("MEASURED on the tracked fleet snapshot: %d of the %d defects named here still FAIL "
                "(%s). %s"
                % (len(fails), len(V44_CANDIDATES), ", ".join(x.replace("_", " ") for x in fails),
                   ("%s now PASSES, cleared by the aim fix in e587b1e."
                    % ", ".join(x.replace("_", " ") for x in cleared)) if cleared else
                   "None of the named defects has been cleared."))
    laid, block, widest = [], [], 0
    for im, lines in tiles:                       # heights come from the fonts, never a magic pad
        h = sum(f.size + LEAD for f, _ in lines)
        laid.append(h)
        block.append(h)
        widest = max([widest, im.width] + [probe.textlength(t, font=f) for f, t in lines])
    foot_w = probe.textlength(foot_txt, font=body)
    w = int(max(widest, foot_w) + 2 * MARG)
    y0 = MARG + sum(h + im.height + GAP + 22 for h, (im, _) in zip(laid, tiles)) + MARG
    sheet = Image.new("RGB", (w, int(y0 + body.size + MARG)), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    y = MARG
    for (im, lines), h in zip(tiles, laid):
        for i, (f, t) in enumerate(lines):
            d.text((MARG, y), t, font=f, fill=(255, 226, 120) if i == 0 else
                   ((255, 150, 140) if i == 1 else (178, 192, 206)))
            y += f.size + LEAD
        y += 8
        sheet.paste(im, (MARG, y))
        y += im.height + GAP
    d.text((MARG, y + 4), foot_txt, font=body, fill=(214, 228, 244))

    # The layout promise, checked against the bytes: nothing may leave the canvas. This is the same
    # audit law eye_anchor_plain_exhibit.py runs, because a caption clipped off the sheet is a
    # promise the evidence does not keep.
    over = [t[:38] for _, lines in tiles for f, t in lines
            if probe.textlength(t, font=f) + MARG > sheet.width]
    if over:
        sys.exit("four_defects: %d caption line(s) wider than the %d px canvas, e.g. %r"
                 % (len(over), sheet.width, over[0]))
    out = os.path.join(OUT_DIR, "four_defects.png")
    sheet.save(out)
    print("wrote", out, sheet.size)
    print("footer:", foot_txt)


if __name__ == "__main__":
    main()
