"""Touch vs clip: for every baked species, recompute the scaled turn content
bbox height from the negatives (same ACES-free math as the audit — alpha only)
and compare with the cell height used by turn_bake. ch > cell_h would mean the
composite clipped fin rows at the sheet border; ch == cell_h means the tallest
pose exactly fills the cell (the design, same as swim art filling its union
crop). Prints margin = cell_h - ch (>=1 required to be untouching)."""
import json
import os

import numpy as np
from PIL import Image

PILOT = os.path.dirname(os.path.abspath(__file__))
FISH = os.path.abspath(os.path.join(PILOT, '..', '..', '..', 'images', 'fish'))
PAIRS = [('yellow', 'yellow_tang'), ('convict', 'convict_tang'),
         ('achilles', 'achilles_tang'), ('humuhumu', 'humuhumu'), ('parrot', 'parrotfish'),
         ('moorish', 'moorish_idol'), ('raccoon', 'raccoon_butterfly'),
         ('ornate', 'ornate_butterfly'), ('saddle', 'saddle_wrasse'),
         ('anthias', 'anthias'), ('puffer', 'stripebelly_puffer')]
rep = {e['species']: e for e in json.load(open(os.path.join(PILOT, 'REPORT.json')))
       if e.get('species')}
for bid, stem in PAIRS:
    swim = Image.open(os.path.join(FISH, f'{stem}_r.png'))
    cell_w, cell_h = swim.width // 12, swim.height
    box = rep[stem]['union_bbox']
    scale = cell_w / (box[2] - box[0])
    ys = []
    for k in range(3):
        a = np.asarray(Image.open(os.path.join(PILOT, '..', 'shots', f'B-turn-{bid}-f{k}.png'))
                       .convert('RGBA'))[..., 3] > 8
        rows = np.where(a.any(1))[0]
        ys.append(rows)
    # per-frame content height in cell px, after scale (frames sit in own cells)
    hs = [int(round((r.max() - r.min() + 1) * scale)) for r in ys]
    margin = cell_h - max(hs)
    print(f'{stem:20s} cell_h={cell_h:3d} pose_hs={hs} margin={margin:+d} '
          + ('CLIP!' if margin < 0 else ('touch' if margin == 0 else 'ok')))
