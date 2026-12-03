#!/usr/bin/env python3
"""eye_four_defects.py - labelled contact sheet for the four in-domain eye defects.

Draws the PROBE'S OWN anchor overlay (eye_readability_probe.evidence_png: red = the disc
it measured, amber = the law's annulus, green = the eye-row band it searched) on each
head-on cell, upscaled for the human eye, with the measured numbers under each panel.
This is the "what did the detector actually look at" frame required before any art is
touched: a verdict measured on the wrong pixels is not a verdict on the fish
(FISH-ART-10 E1: a single-species-calibrated detector is not a fleet gate).

Numbers come from the authoritative --fleet snapshot, never re-derived here.
Usage: .venv/bin/python tools/webgl/pilot/eye_four_defects.py
       (a PATH argument replays a deliberate candidate; with no argument this reads the TRACKED
       published snapshot, tools/webgl/pilot/eye_readability_probe.json)
"""
import importlib.util
import json
import os
import sys

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FOUR = ["anthias", "garibaldi_damselfish", "mandarin_fish", "stripebelly_puffer"]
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
    tiles = []
    for stem in FOUR:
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
            "%s   %s   verdict %s" % (stem, rec["sheet"], rec["verdict"]),
            "   %s" % str(m.get("reason", ""))[:104],
            "   head %.1f   disc %.1f   ring %.1f (%.2fx head, %.2fx disc)   arc %.2f   "
            "floor arc %.2f" % (m["head_mean_luma"], dc["disc_luma"], dc["ring_luma"],
                                dc["ring_over_head"], dc["ring_over_disc"], dc["arc"], erp.ARC_MIN),
            "   eye-row segments %d (law wants >=2)   gap columns %d   native eye radius "
            "%.2f px" % (er["n_segments"], er["gap_columns"], dc["r"] / float(erp.UP)),
            "   red = the disc the gate measured   amber = the law's annulus   "
            "green = the eye-row band",
        ]
        tiles.append((im, lines))
    w = max(t[0].width for t in tiles) + 24
    pad_t = 92
    sheet = Image.new("RGB", (w, sum(t[0].height + pad_t for t in tiles) + 26), (16, 22, 28))
    d = ImageDraw.Draw(sheet)
    y = 8
    for im, lines in tiles:
        for i, ln in enumerate(lines):
            d.text((12, y + i * 16), ln, fill=(255, 226, 120) if i == 0 else
                   ((255, 150, 140) if i == 1 else (178, 192, 206)))
        sheet.paste(im, (12, y + pad_t - 8))
        y += im.height + pad_t
    out = os.path.join(OUT_DIR, "four_defects.png")
    sheet.save(out)
    print("wrote", out, sheet.size)


if __name__ == "__main__":
    main()
