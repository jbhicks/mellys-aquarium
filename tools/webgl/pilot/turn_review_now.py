"""Looping review strip for the filmed turn sheets: one row per species,
ping-ponging side -> 58deg -> head-on -> back (mirrored for the left-facing
half), so the human can watch every flip the channel will play. Static sheets
are pilot/<stem>_turn_r.png."""
import os

import numpy as np
from PIL import Image, ImageDraw

PILOT = os.path.dirname(os.path.abspath(__file__))
STEMS = ['yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish',
         'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
         'anthias', 'stripebelly_puffer']
SCALE = 2


def checker(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    tile = ((xx // 16 + yy // 16) % 2).astype(bool)
    arr = np.where(tile[..., None], np.array([52, 66, 76], np.uint8),
                   np.array([40, 52, 60], np.uint8))
    return Image.fromarray(arr)


rows = {}
FISH = os.path.join(PILOT, '..', '..', '..', 'images', 'fish')  # pilot->webgl->tools->root
for stem in STEMS:
    # production bytes law: read the SHIPPED sheet, not the pilot candidate
    im = Image.open(os.path.join(FISH, f'turn_{stem}_r.png')).convert('RGBA')
    cw, chh = im.width // 3, im.height
    cells = []
    for k in (0, 1, 2, 1):                      # ping-pong through the flip
        c = im.crop((k * cw, 0, (k + 1) * cw, chh)).resize((cw * SCALE, chh * SCALE), Image.NEAREST)
        bg = checker(cw * SCALE, chh * SCALE).convert('RGBA')
        bg.alpha_composite(c)
        cells.append(bg.convert('RGB'))
    rows[stem] = cells

LABEL_W = 170
GAP = 6
W = LABEL_W + rows['yellow_tang'][0].width * 4 + 10
H = sum(rows[s][0].height for s in STEMS) + GAP * len(STEMS) + 12
frames = []
for k in range(4):
    canvas = Image.new('RGB', (W, H), (24, 32, 38))
    dr = ImageDraw.Draw(canvas)
    y = 6
    for stem in STEMS:
        canvas.paste(rows[stem][k], (LABEL_W, y))
        dr.text((12, y + rows[stem][k].height // 2 - 6), stem.replace('_', ' '),
                fill=(220, 230, 235))
        y += rows[stem][k].height + GAP
    frames.append(canvas)
out = os.path.join(PILOT, 'turn_batch_review.gif')
frames[0].save(out, save_all=True, append_images=frames[1:], duration=200, loop=0)
print('wrote', out, frames[0].size)
