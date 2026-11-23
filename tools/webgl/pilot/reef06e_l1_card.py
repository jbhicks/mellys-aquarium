#!/usr/bin/env python3
"""REEF-06e L1: 4x zoom A/B card — shipped sand vs scoped-AO candidate
(sandC2), cropped at the measured contact rims with rim numbers.

The judged pixels are the same static-day floor_gate.compose bucket the audit
and the G-laws run on (bucket 2, no caustic term), so what the eye sees here is
literally what the gates scored. Crops come from the audit's persisted exposed
edge geometry (exposed_cols/rows/deltas); the aggregate wall (mid_rock) is
cropped at its WORST measured window, not its full span.

usage: python tools/webgl/pilot/reef06e_l1_card.py [AUD.json AUD2.json] [OUT.png]
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools" / "fish-render" / "scenery"))
from floor_gate import W, H, compose                       # noqa: E402

AUD_PATH = sys.argv[1] if len(sys.argv) > 1 else "/tmp/opencode/reef06e/contact_audit.json"
AUD2_PATH = sys.argv[2] if len(sys.argv) > 2 else "/tmp/opencode/reef06e/contact_audit_sandC2.json"
OUT = Path(sys.argv[3] if len(sys.argv) > 3
           else "/tmp/opencode/reef06e/REEF-06e-L1-GROUNDING-zoom4x.png")
CAND2_DIR = sys.argv[4] if len(sys.argv) > 4 else "/tmp/opencode/reef06e/sandC2"
AUD = json.load(open(AUD_PATH))
AUD2 = json.load(open(AUD2_PATH))
SHIPPED = np.clip(compose("/tmp/opencode/reef06c/v2",
                          str(REPO / "images" / "scenery"), 137.0, 2),
                  0, 255).astype(np.uint8)
C2 = np.clip(compose(CAND2_DIR,
                     str(REPO / "images" / "scenery"), 137.0, 2),
             0, 255).astype(np.uint8)


def window(aud, name):
    """(x0,x1,ytop,ybot) around the measured exposed edge of one body."""
    r = aud["bodies"][name]
    cols, rows = r["exposed_cols"], r["exposed_rows"]
    d = r.get("exposed_deltas") or [None] * len(cols)
    if name == "mid_rock" and d and any(v is not None for v in d):
        pairs = [(c, rr, v) for c, rr, v in zip(cols, rows, d) if v is not None]
        pairs.sort(key=lambda t: -t[2])
        top = pairs[:max(1, len(pairs) // 10)]        # the worst decile columns
        cs, rs = [t[0] for t in top], [t[1] for t in top]
    else:
        cs, rs = cols, rows
    pad = 16 if len(cs) < 24 else 12
    return (max(0, min(cs) - pad), min(W, max(cs) + 1 + pad),
            max(0, max(rs) - 44), min(H, max(rs) + 17))


CROPS = []
for name in ("mid_rock_b01", "mid_rock_r07", "mid_rock"):
    if not AUD["bodies"][name].get("exposed_cols"):
        continue
    w1, w2 = window(AUD, name), window(AUD2, name)
    box = (min(w1[0], w2[0]), min(w1[1], w2[1]), min(w1[2], w2[2]), min(w1[3], w2[3]))
    CROPS.append((name, box))

zoom, pad, labelh = 4, 6, 20
tiles = []
for ri, (base, tag, data) in enumerate((
        (SHIPPED, "SHIPPED v0.25.31 (deployed bytes)", AUD),
        (C2, f"{Path(CAND2_DIR).name} candidate (scoped contact AO)", AUD2))):
    cells = []
    for name, c in CROPS:
        crop = Image.fromarray(base[c[2]:c[3], c[0]:c[1]]).resize(
            ((c[1] - c[0]) * zoom, (c[3] - c[2]) * zoom), Image.NEAREST)
        rim = data["bodies"][name].get("rim_vs_row_sand")
        cells.append((f"{name.replace('mid_rock', 'rock')}  rim {rim:+.1f}", crop))
    tiles.append((tag, cells))

wmax = max(cell[1].width for _, cs in tiles for cell in cs)
hmax = max(cell[1].height for _, cs in tiles for cell in cs)
cellh = hmax + labelh
card = Image.new("RGB", (wmax * len(CROPS) + pad * (len(CROPS) + 1),
                         (cellh + pad * 3) * 2 + pad), (16, 22, 26))
dr = ImageDraw.Draw(card)
for ri, (tag, cells) in enumerate(tiles):
    y = pad + ri * (cellh + pad * 3)
    dr.text((pad + 2, y), tag + "   (4x zoom, judged static-day pixels)",
            fill=(255, 255, 255))
    x = pad
    for label, crop in cells:
        dr.text((x + 2, y + labelh - 15), label, fill=(255, 220, 0))
        card.paste(crop.resize((wmax, hmax)), (x, y + labelh))
        dr.rectangle([x, y + labelh, x + wmax - 1, y + labelh + hmax - 1],
                     outline=(255, 220, 0), width=1)
        x += wmax + pad
card.save(OUT)
print(f"card {card.size} -> {OUT}")
