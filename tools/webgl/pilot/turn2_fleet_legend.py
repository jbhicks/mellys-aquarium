"""turn2_fleet_legend.py - fleet legend for the turn2 sheets (standard fidelity
gate, AGENTS.md): one labeled row per species from the ACTUAL shipped bytes:
cruise cell | pose0 (broadside) | pose2 (45deg) | pose4 (head-on), aspect-
preserving display boxes on a neutral background, plus the v1-fallback control
(milletseed). Review artifact: kept OUTSIDE git (/tmp/opencode) per legend rule."""
import os
import sys
import tempfile
from PIL import Image, ImageDraw

FISH = 'images/fish'
SP = ['yellow_tang', 'convict_tang', 'achilles_tang', 'humuhumu', 'parrotfish', 'spotfin',
      'moorish_idol', 'raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse', 'anthias',
      'stripebelly_puffer', 'cleaner_wrasse', 'garibaldi_damselfish', 'green_chromis',
      'hawaiian_sergeant', 'mandarin_fish', 'pacific_blue_tang', 'queen_angelfish',
      'pyramid_butterfly', 'flame_angel', 'clown_wrasse',
      'milletseed_butterfly']  # last row = v1-fallback control
BOX = 150
bg_col = (22, 52, 80)


def cell(im, i, n):
    cw = im.width // n
    return im.crop((i * cw, 0, (i + 1) * cw, im.height))


def fit(im):
    r = min((BOX - 8) / im.width, (BOX - 8) / im.height)
    c = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    out = Image.new('RGBA', (BOX, BOX), bg_col + (255,))
    out.paste(c, ((BOX - c.width) // 2, (BOX - c.height) // 2), c)
    return out


rows = []
for stem in SP:
    swim = Image.open(f'{FISH}/{stem}_r.png').convert('RGBA')
    try:
        t2 = Image.open(f'{FISH}/turn2_{stem}_r.png').convert('RGBA')
        cols = [fit(cell(swim, 6, 24)), fit(cell(t2, 0, 5)), fit(cell(t2, 2, 5)), fit(cell(t2, 4, 5))]
        label = stem
    except FileNotFoundError:
        v1 = Image.open(f'{FISH}/turn_{stem}_r.png').convert('RGBA')
        cols = [fit(cell(swim, 6, 24)), fit(cell(v1, 0, 3)), fit(cell(v1, 1, 3)), fit(cell(v1, 2, 3))]
        label = stem + '  [V1 FALLBACK - un-graded]'
    rows.append((label, cols))

gut = 6 + 4 * (BOX + 6)
w = gut + 220
canvas = Image.new('RGB', (w, 34 + (BOX + 8) * len(rows)), (24, 30, 44))
d = ImageDraw.Draw(canvas)
for j, head in enumerate(('CRUISE (swim cell)', 'turn2 pose0 0deg', 'turn2 pose2 45deg',
                          'turn2 pose4 90deg')):
    d.text((6 + j * (BOX + 6), 10), head, fill=(160, 220, 255))
for i, (label, cols) in enumerate(rows):
    y = 34 + i * (BOX + 8)
    for j, c in enumerate(cols):
        canvas.paste(c.convert('RGB'), (6 + j * (BOX + 6), y))
    d.text((gut + 8, y + BOX // 2 - 6), label, fill=(210, 225, 240))
out_path = None
i = 1
while i < len(sys.argv):
    if sys.argv[i] == '--out' and i + 1 < len(sys.argv):
        out_path = sys.argv[i + 1]
        i += 2
    else:
        i += 1

if not out_path:
    out_dir = '/tmp/opencode' if os.path.isdir('/tmp') else os.path.join(tempfile.gettempdir(), 'opencode')
    out_path = os.path.join(out_dir, 'FLEET-legend-turn2.png')

os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
canvas.save(out_path)
print('rows', len(rows), '->', out_path)
