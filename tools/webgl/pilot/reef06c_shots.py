#!/usr/bin/env python3
"""REEF-06c verdict frames for the review hub.

Two frames, composed through the SAME floor_gate.compose the G-laws measure so
the picture is literally the judged bytes:

  REEF-06c-DAY.png   full day composite of the corrected candidate (v2) — the
                     human art-verdict frame for the whole right wall.
  REEF-06c-HERO.png  before/after of the right wall: honest 06b baseline (corrC,
                     the standing rock_09 clone wall, worst mid pair 0.943) over
                     the corrected table (v2, mid clean, worst 0.829), each with
                     a 1.5x zoom of the wall zone.

usage (scenery venv has PIL):
  tools/fish-render/.venv/bin/python tools/webgl/pilot/reef06c_shots.py
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
SHOTS = os.path.join(REPO, 'tools', 'webgl', 'shots')
BASE = '/tmp/opencode/reef06b/corrC'          # honest 06b baseline (pinned split)
CAND = '/tmp/opencode/reef06c/v2'             # corrected candidate (pinned split)
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_gate as FG                        # noqa: E402

W, H = 1280, 720
sys.path.insert(0, HERE)
import panel_font  # noqa: E402


def font(sz, bold=False):
    paths = panel_font.SANS_BOLD if bold else panel_font.SANS
    return panel_font.load(paths, sz, "reef06c bold" if bold else "reef06c body")


def composite(d, bucket=0):
    return Image.fromarray(np.clip(FG.compose(d, SCEN, 137.0, bucket), 0, 255).astype(np.uint8))


def wall_zoom(img, box=(700, 360, 1280, 700), scale=1.5):
    z = img.crop(box)
    return z.resize((int(z.width * scale), int(z.height * scale)), Image.LANCZOS)


def card(w, h, title, sub):
    c = Image.new('RGB', (w, h), (16, 22, 28))
    dr = ImageDraw.Draw(c)
    dr.text((12, 8), title, font=font(19, True), fill=(228, 240, 246))
    dr.text((12, 30), sub, font=font(13), fill=(150, 190, 205))
    return c, dr


def main():
    base, cand = composite(BASE), composite(CAND)

    # --- DAY: full-frame art-verdict composite -------------------------------
    sc = 0.92
    fw, fh = int(W * sc), int(H * sc)
    day, _ = card(fw + 24, fh + 50,
                  'REEF-06c DAY — corrected candidate v2 (hero boulder_04 + de-cloned wall + landed corals)',
                  'C1 mid clean (worst pair 0.829, baseline 0.943) | C2 PASS 0.648/0.109 | G2 p50 155.43 (in law)')
    day.paste(cand.resize((fw, fh), Image.LANCZOS), (12, 46))
    day.save(os.path.join(SHOTS, 'REEF-06c-DAY.png'))
    print('wrote', os.path.join(SHOTS, 'REEF-06c-DAY.png'), day.size)

    # --- HERO: before/after right-wall panels --------------------------------
    sc2, zsc = 0.72, 1.5
    lw, lh = int(W * sc2), int(H * sc2)
    rows = []
    for img, ttl, sub in [
            (base, 'BEFORE — REEF-06b honest baseline (corrC): rock_09 clone wall',
             'mid pairs 0.919 / 0.932 / 0.943 + 5-member cluster'),
            (cand, 'AFTER — REEF-06c corrected table (v2)',
             'boulder_01 / boulder_06 / rock_07 + hero boulder_04; mid clean, worst 0.829')]:
        z = wall_zoom(img, scale=zsc)
        cw = lw + z.width + 30
        r = Image.new('RGB', (cw, lh + 46), (16, 22, 28))
        dr = ImageDraw.Draw(r)
        dr.text((12, 6), ttl, font=font(17, True), fill=(228, 240, 246))
        dr.text((12, 27), sub, font=font(12), fill=(150, 190, 205))
        r.paste(img.resize((lw, lh), Image.LANCZOS), (12, 46))
        r.paste(z, (lw + 24, 46))
        dr.text((lw + 26, lh + 26), 'right wall, 1.5x', font=font(12), fill=(150, 190, 205))
        rows.append(r)
    cw = max(r.width for r in rows)
    strip, _ = card(cw, sum(r.height for r in rows) + 16,
                    'REEF-06c HERO — right wall before/after (same corrected instrument, day bucket)',
                    'same camera/light; only the candidate table differs')
    yy = 48
    for r in rows:
        strip.paste(r, (0, yy))
        yy += r.height + 10
    strip.save(os.path.join(SHOTS, 'REEF-06c-HERO.png'))
    print('wrote', os.path.join(SHOTS, 'REEF-06c-HERO.png'), strip.size)


if __name__ == '__main__':
    main()
