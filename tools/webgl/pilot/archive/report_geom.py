"""Dump per-entry bake geometry from REPORT.json so turn frames can be scaled
with the SAME px-per-cell factor as each species' swim bake (no size pop when a
flip starts). Prints: species, frames, union_bbox, cell_capture_px, cell, and
the studio12 swim sheet's on-disk size (cell width + sheet height)."""
import json
import os
from PIL import Image

PILOT = os.path.dirname(__file__)
FISH = os.path.abspath(os.path.join(PILOT, '..', '..', '..', 'images', 'fish'))
d = json.load(open(os.path.join(PILOT, 'REPORT.json')))
for i, e in enumerate(d):
    sp = e.get('species', '?')
    ub = e.get('union_bbox')
    cc = e.get('cell_capture_px')
    cell = (e.get('sheet6') or {}).get('cell')
    prod = f'{sp}_r.png'
    dims = None
    for cand in (prod, prod.replace('_r', '_r')):
        p = os.path.join(FISH, cand)
        if os.path.exists(p):
            dims = Image.open(p).size
            break
    print(f'[{i}] {sp:22s} frames={e.get("frames")} union={ub} capture={cc} '
          f'cell={cell} sheet_r={dims} '
          f'scale={round(cell[0] / (ub[2] - ub[0]), 4) if cell and ub else None}')
