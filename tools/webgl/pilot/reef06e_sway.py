#!/usr/bin/env python3
"""REEF-06e L3 — per-instance sway candidates for the two seagrass colonies
beside the hero corals (staged manifest rows, A/B frames from the runtime law).

The device clock (source/main.brs updateScenery, v0.25.19):
    tt = nowS * ctx.swayFps            (ctx.swayFps = manifest sway.fps = 4.8)
    frame = (int(tt * rate + ph) + offset) mod 16      [pp list is 1:1 for n=16]
Both seagrass instances run rate 1.0, so their 5-frame offset is LOCKED forever
— one plant, pasted twice, is what reads as dead beside the static hero corals.

Candidate (manifest-level only, no geometry, no re-bake):
    {"sprite":"seagrass","x":421,"y":613,"frame_offset":0, "rate":0.96,  "slot":"front_mid"}
    {"sprite":"seagrass","x":483,"y":619,"frame_offset":5, "rate":1.045, "slot":"front_mid"}
0.96/1.045 are inside the v0.25.19 identity band documented in swayRate()
(0.92-1.08, "<±8%"); rate-only, no phase, so at t=0 every instance shows
exactly the shipped frame (identical-phase A/B) and divergence is purely the
differential clock: full beat period 16/(4.8*(1.045-0.96)) = 39.2 s.

This script measures the decorrelation and renders the A/B strip by compositing
the REAL shipped sheet frames at the runtime positions through the same
floor_gate day composite the art was judged on.

usage: tools/fish-render/.venv/bin/python tools/webgl/pilot/reef06e_sway.py
"""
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
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
SCEN = os.path.join(REPO, 'images', 'scenery')
SHOTS = os.path.join(REPO, 'tools', 'webgl', 'shots')
sys.path.insert(0, os.path.join(REPO, 'tools', 'fish-render', 'scenery'))
import floor_gate as FG                       # noqa: E402

FPS = 4.8                                      # manifest sway.fps
N = 16
BASE = [{'x': 421, 'y': 613, 'off': 0, 'rate': 1.0},
        {'x': 483, 'y': 619, 'off': 5, 'rate': 1.0}]
CAND = [{'x': 421, 'y': 613, 'off': 0, 'rate': 0.96},
        {'x': 483, 'y': 619, 'off': 5, 'rate': 1.045}]
ZONE = (380, 540, 720, 720)                   # crop: both colonies + wall base


def frames(ins, t):
    return (int(t * FPS * ins['rate'] + 0.0) + ins['off']) % N


def decorrelate(rows):
    sep = []
    for i in range(600):                       # 60 s at 0.1 s steps
        a = frames(rows[0], i / 10)
        b = frames(rows[1], i / 10)
        sep.append(min(abs(a - b), N - abs(a - b)))
    sep = np.array(sep)
    first3 = int(np.argmax(sep >= 3) / 10) if (sep >= 3).any() else None
    return dict(max_sep=int(sep.max()), distinct_seps=int(len(set(sep.tolist()))),
                first_sep_ge3_s=first3,
                sep_at=[int(sep[int(t * 10)]) for t in (0, 4, 8, 12, 16, 20, 30, 39)])


def main():
    sheet = Image.open(os.path.join(SCEN, 'seagrass_sheet.png'))
    fw, fh = 114, 91
    day = np.clip(FG.compose(SCEN, SCEN, 137.0, 0), 0, 255).astype(np.uint8)
    day = Image.fromarray(day)

    def stage(rows, t):
        img = day.copy()
        for ins in sorted(rows, key=lambda r: r['y']):   # draw lower one last
            fi = frames(ins, t)
            fr = sheet.crop((fi * fw, 0, (fi + 1) * fw, fh))
            img.paste(fr, (ins['x'], ins['y']), fr)
        return img

    res = {'runtime_law': 'frame = int(tt*rate + ph) + offset mod 16 (main.brs updateScenery)',
           'base_rows': BASE, 'candidate_rows': CAND,
           'beat_period_s': round(16 / (FPS * (CAND[1]['rate'] - CAND[0]['rate'])), 1),
           'base': decorrelate(BASE), 'candidate': decorrelate(CAND)}
    res['t0_identical'] = all(frames(b, 0) == frames(c, 0) for b, c in zip(BASE, CAND))

    # A/B strip: crops at t = 0,2,4,6,8 s, shipped vs candidate
    ts = (0.0, 2.0, 4.0, 6.0, 8.0)
    crops = {'base': [stage(BASE, t).crop(ZONE) for t in ts],
             'cand': [stage(CAND, t).crop(ZONE) for t in ts]}
    cw, ch = crops['base'][0].size
    grid = Image.new('RGB', (cw * len(ts) + 4 * (len(ts) - 1) + 90, ch * 2 + 64),
                     (16, 22, 28))
    from PIL import ImageDraw, ImageFont
    dr = ImageDraw.Draw(grid)
    try:
        f12 = ImageFont.truetype('/usr/share/fonts/noto/NotoSans-Regular.ttf', 15)
        f14 = ImageFont.truetype('/usr/share/fonts/noto/NotoSans-Bold.ttf', 17)
    except Exception:
        f12 = f14 = panel_font.load(panel_font.SANS, 15, "label")
    dr.text((4, 4), 'SHIPPED v0.25.31 — both rate 1.0: locked 5-frame offset forever',
            font=f14, fill=(240, 200, 160))
    for i, t in enumerate(ts):
        grid.paste(crops['base'][i], (90 + i * (cw + 4), 26))
        dr.text((90 + i * (cw + 4), ch + 28), 't=%ds' % t, font=f12, fill=(150, 190, 205))
    dr.text((4, ch + 44), 'CANDIDATE — rate 0.96 / 1.045 (in the v0.25.19 identity band): '
            'clocks drift, sep sweeps all offsets, beat 39.2 s', font=f14, fill=(160, 240, 200))
    y2 = ch + 66
    for i, t in enumerate(ts):
        grid.paste(crops['cand'][i], (90 + i * (cw + 4), y2))
        # mark current frame index of each instance
    grid = grid.resize((grid.width, grid.height))
    grid.save(os.path.join(SHOTS, 'REEF-06e-L3-SWAY.png'))
    res['strip'] = os.path.join(SHOTS, 'REEF-06e-L3-SWAY.png')
    # full device-scale frame with candidate instances (verdict frame)
    full = stage(CAND, 6.0)
    full.save(os.path.join(SHOTS, 'REEF-06e-L3-TANK.png'))
    print(json.dumps(res, indent=1))
    json.dump(res, open('/tmp/opencode/reef06e/sway_candidates.json', 'w'), indent=1)


if __name__ == '__main__':
    main()
