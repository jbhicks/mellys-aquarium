"""Animated review strip for the loft-batch species: rows = species, columns =
the 12 channel swim frames looping, so the human can judge smoothness and
forward direction of the promoted art at a glance. Per-species static contact
sheets already exist (<name>_contact.png from pilot_bake)."""
import os
import numpy as np
from PIL import Image, ImageDraw

PILOT = os.path.dirname(__file__)
SPECIES = [('raccoon_butterfly', 105), ('ornate_butterfly', 100), ('saddle_wrasse', 130),
           ('anthias', 75), ('stripebelly_puffer', 120)]   # puffer cell = v0.25.25 round
LABEL = {'raccoon_butterfly': 'raccoon butterfly', 'ornate_butterfly': 'ornate butterfly',
         'saddle_wrasse': 'saddle wrasse', 'anthias': 'anthias',
         'stripebelly_puffer': 'stripebelly puffer'}


def checker(w, h):
    yy, xx = np.mgrid[0:h, 0:w]
    tile = ((xx // 16 + yy // 16) % 2).astype(bool)
    arr = np.where(tile[..., None], np.array([52, 66, 76], np.uint8),
                   np.array([40, 52, 60], np.uint8))
    return Image.fromarray(arr, 'RGB')


rows = []
for name, cw in SPECIES:
    # production bytes law: the SHIPPED sheet (images/fish), not the pilot candidate
    im = Image.open(os.path.join(PILOT, '..', '..', '..', 'images', 'fish',
                                 f'{name}_r.png')).convert('RGBA')
    scale = 2 if im.height <= 80 else 1
    cells = []
    for k in range(im.width // cw):
        cell = im.crop((k * cw, 0, (k + 1) * cw, im.height))
        if scale != 1:
            cell = cell.resize((cell.width * scale, cell.height * scale), Image.NEAREST)
        pad = 10
        bg = checker(cell.width + pad, cell.height + pad)
        bg_rgba = bg.convert('RGBA')
        bg_rgba.alpha_composite(cell, (pad // 2, pad // 2))
        cells.append(bg_rgba.convert('RGB'))
    rows.append((name, cells))

LABEL_W = 190
gap = 6
width = LABEL_W + max(c[0].width for _, c in rows) + 12
height = sum(c[0].height for _, c in rows) + gap * len(rows) + 12
frames = []
for k in range(max(len(c) for _, c in rows)):
    canvas = Image.new('RGB', (width, height), (24, 32, 38))
    dr = ImageDraw.Draw(canvas)
    y = 6
    for name, cells in rows:
        canvas.paste(cells[k], (LABEL_W, y))
        dr.text((12, y + cells[k].height // 2 - 6), LABEL[name], fill=(220, 230, 235))
        y += cells[k].height + gap
    frames.append(canvas)
out = os.path.join(PILOT, 'loft_batch_review.gif')
frames[0].save(out, save_all=True, append_images=frames[1:], duration=140, loop=0)
print('wrote', out, frames[0].size)
