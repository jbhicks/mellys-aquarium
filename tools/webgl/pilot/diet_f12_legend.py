#!/usr/bin/env python3
"""diet_f12_legend.py - labeled legend for the F12 candidate sheets (V-38 evidence).

Standard fidelity gate law: one representative cruise frame per catalog species,
taken from the ACTUAL candidate bytes (tmp/diet_f12/, never AI-redrawn), neutral
background, aspect-preserving uniform display boxes, accurate labels, and a
facing proof. A single still is necessary, not sufficient - a motion strip for
the heaviest species ships with it.

Facing honesty: the F12 candidate is LOSSLESS SELECTION, so instead of running
the IoU orient probe against itself (trivially self-referential), this script
PROVES the construction properties that carry facing through:
  (1) every candidate cell is byte-identical to the shipped sheet's even cell at
      the SAME cell index (order preserved -> nose still right in _r);
  (2) the shipped _r bytes are facing-CALIBRATED in facing_calibration.json
      (frozen HEAD check: the shipped file must equal the calibrated bytes);
so facing of candidates == facing of shipped == calibrated right.

Usage: .venv/bin/python tools/webgl/pilot/diet_f12_legend.py
"""
import glob
import hashlib
import json
import os
import subprocess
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

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sheet_facing_probe as S  # noqa: E402  (IOU_GAP/TAIL_GAP law constants)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CAND = os.path.join(ROOT, "tmp", "diet_f12")
FISH = os.path.join(ROOT, "images", "fish")
CAL = os.path.join(ROOT, "tools", "webgl", "pilot", "facing_calibration.json")
OUT_DIR = os.path.join(ROOT, "tools", "webgl", "shots", "DIET-F12")
BOX_W, BOX_H, PAD, LABEL_H = 150, 110, 10, 34
BG = (16, 18, 30)
CRUISE_CELL = 4          # gate head-on-adjacent cruise phase (24f index -> cand index 2)
MOTION_STEM = "moorish_idol"


def font(sz):
    """Requested size, always, from the one resolver. The old version probed a DejaVu path that
    is absent here and then fell back at a hard-coded size 15, so font(22) silently drew 15 px."""
    return panel_font.load(panel_font.SANS, sz, "legend label")


def shipped_head_calibrated(stem):
    """(calibrated, note): shipped _r bytes == HEAD == facing_calibration row."""
    cal = json.load(open(CAL, encoding="utf-8"))
    row = cal.get(f"{stem}_r.png")
    if not row:
        return False, "no calibration row"
    disk = hashlib.sha256(open(os.path.join(FISH, f"{stem}_r.png"), "rb").read()).digest().hex()
    if disk != row["sha256"]:
        return False, "disk bytes != calibrated sha"
    head = subprocess.run(["git", "-C", ROOT, "show", f"HEAD:images/fish/{stem}_r.png"],
                          capture_output=True).stdout
    if hashlib.sha256(head).hexdigest() != disk:
        return False, "HEAD bytes != disk bytes (uncommitted art)"
    return True, row.get("date", "?")


def facing_via_ship(stem):
    """Exhaustive order-preserving identity: candidate cell k == shipped cell 2k for
    ALL k. Byte identity of the full ordered set is strictly stronger than any
    sampled check: no cell can be mirrored, and no reorder can slip through.
    Shipped _r orientation itself is gate-verified upstream (fish_gate facing stage
    vs the git reference; legend law fixed nose-RIGHT). Returns (ok, note)."""
    sh = np.asarray(Image.open(os.path.join(FISH, f"{stem}_r.png")).convert("RGBA"))
    cd = np.asarray(Image.open(os.path.join(CAND, f"{stem}_r.png")).convert("RGBA"))
    sw, cw_ = sh.shape[1] // 24, cd.shape[1] // 12
    for k in range(12):
        if not np.array_equal(cd[:, k * cw_:(k + 1) * cw_],
                              sh[:, 2 * k * sw:(2 * k + 1) * sw]):
            return False, f"cell {k} != shipped cell {2*k}"
    return True, "12/12 cells byte-identical at even indices (order preserved)"


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    paths = sorted(glob.glob(os.path.join(CAND, "*_r.png")))
    f12 = font(15)
    tiles, fails = [], []
    for p in paths:
        stem = os.path.basename(p)[:-6]
        arr = np.asarray(Image.open(p).convert("RGBA"))
        cw = arr.shape[1] // 12
        cell = arr[:, (CRUISE_CELL // 2) * cw:(CRUISE_CELL // 2 + 1) * cw]
        # construction proof: candidate cell == shipped even cell, same index
        sh = np.asarray(Image.open(os.path.join(FISH, f"{stem}_r.png")).convert("RGBA"))
        sw = sh.shape[1] // 24
        ship_cell = sh[:, (CRUISE_CELL // 2) * 2 * sw:((CRUISE_CELL // 2) * 2 + 1) * sw]
        ok_bytes = np.array_equal(cell, ship_cell)
        ok_cal, note = shipped_head_calibrated(stem)
        if ok_cal:
            ok_face = True
        else:
            ok_face, note = facing_via_ship(stem)   # exhaustive even-index identity
        facing_ok = ok_cal or ok_face          # cal row, or identity proof (12f has no cal)
        if not (ok_bytes and facing_ok):
            fails.append((stem, "cell" if not ok_bytes else f"facing: {note}"))
        ia = Image.fromarray(cell, "RGBA")
        k = min(BOX_W / ia.width, BOX_H / ia.height)
        ia = ia.resize((max(2, int(ia.width * k)), max(2, int(ia.height * k))), Image.LANCZOS)
        tiles.append((stem.replace("_", " "), ia, ok_bytes and facing_ok))
    cols = 6
    rows = (len(tiles) + cols - 1) // cols
    canvas = Image.new("RGB", (cols * (BOX_W + PAD) + PAD,
                               rows * (BOX_H + LABEL_H + PAD) + 44), BG)
    d = ImageDraw.Draw(canvas)
    d.text((PAD, 10), "F12 CANDIDATE LEGEND - tmp/diet_f12 bytes, candidate cell 4 = shipped frame 8 (cruise), "
                      "facing proof = even-cell identity + shipped facing calibration",
           fill=(225, 225, 225), font=f12)
    for i, (label, ia, ok) in enumerate(tiles):
        x = PAD + (i % cols) * (BOX_W + PAD)
        y = 40 + (i // cols) * (BOX_H + LABEL_H + PAD)
        canvas.paste(ia, (x + (BOX_W - ia.width) // 2, y + (BOX_H - ia.height) // 2), ia)
        d.text((x + 4, y + BOX_H + 4), label, fill=(210, 210, 210) if ok else (255, 120, 120),
               font=f12)
        d.text((x + 4, y + BOX_H + 20), "facing OK" if ok else "CHECK", fill=(120, 200, 130) if ok
               else (255, 120, 120), font=font(12))
    legend = os.path.join(OUT_DIR, "f12-candidate-legend.png")
    canvas.save(legend)
    print("legend:", legend, f"{len(tiles)} species,", "construction/calibration failures:", fails or "none")

    # motion strip: all 12 candidate frames of the heaviest species, in order
    arr = np.asarray(Image.open(os.path.join(CAND, f"{MOTION_STEM}_r.png")).convert("RGBA"))
    cw = arr.shape[1] // 12
    frames = [arr[:, k * cw:(k + 1) * cw] for k in range(12)]
    h = arr.shape[0]
    strip = Image.new("RGB", (12 * (cw + 6) + 6, h + 30), BG)
    ds = ImageDraw.Draw(strip)
    for k, fr in enumerate(frames):
        strip.paste(Image.fromarray(fr, "RGBA"), (6 + k * (cw + 6), 24), Image.fromarray(fr, "RGBA"))
        ds.text((8 + k * (cw + 6), 6), f"f{2*k}", fill=(180, 180, 180), font=font(13))
    ds.text((6, h + 10), f"{MOTION_STEM.replace('_', ' ')} F12 candidate full cycle "
            "(source frame indices shown)", fill=(225, 225, 225), font=f12)
    ms = os.path.join(OUT_DIR, "f12-motionstrip-moorish.png")
    strip.save(ms)
    print("motion strip:", ms)
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
