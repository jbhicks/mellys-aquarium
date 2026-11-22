"""fleet_legend_sheets.py - FLEET-01 addition: the fleet contact sheet built
from the ACTUAL PRODUCTION BYTES in images/fish (standard fidelity gate,
AGENTS.md legend law). The studio legend (fleet_legend.py) covers the GLB
fleet's J-render frames; direct-2D photo-route species have no studio body, so
their legend rows can only come from the shipped sheets themselves. To keep ONE
sheet judging the whole roster, this legend draws every catalog species (plus
the cleaner) from sheet bytes only: same cruise frame (cell 6, phase ~0.25),
both facings, aspect-preserving display boxes on a neutral background, accurate
labels. Review artifact: keep OUTSIDE git (shots/ is git-ignored).

usage: fleet_legend_sheets.py [out.png]
"""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, 'tools', 'webgl', 'shots', 'LEGEND-sheets.png')
CELL = 6           # one representative cruise frame, same phase law as the turn2 legend
BOX, PAD = 240, 10
BG = (22, 52, 80)  # same neutral water tone as the turn2 legend


def fit(im):
    r = min((BOX - 8) / im.width, (BOX - 8) / im.height)
    c = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    out = Image.new('RGBA', (BOX, BOX), BG + (255,))
    out.paste(c, ((BOX - c.width) // 2, (BOX - c.height) // 2), c)
    return out


def cell(im, i, n):
    cw = im.width // n
    return im.crop((i * cw, 0, (i + 1) * cw, im.height))


def stems():
    brs = open(os.path.join(ROOT, 'source', 'fish_catalog.brs'), encoding='utf-8').read()
    fish_sec = brs.split('function fishCatalog')[1].split('end function')[0]  # not creatures
    cat = re.findall(r'file:\s*"([a-z0-9_]+)"', fish_sec)
    return cat + ['cleaner_wrasse']       # cleaner: runtime_special, sheet art


def main():
    sp = stems()
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 15)
        small = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
    except OSError:
        font = small = ImageFont.load_default()
    w = 190 + 2 * (BOX + PAD) + PAD
    canvas = Image.new('RGB', (w, 40 + len(sp) * (BOX + PAD)), (24, 30, 44))
    d = ImageDraw.Draw(canvas)
    d.text((198, 12), 'CRUISE cell %d, _r (faces RIGHT)' % CELL, fill=(160, 220, 255), font=small)
    d.text((198 + BOX + PAD, 12), 'CRUISE cell %d, _l (mirror)' % CELL, fill=(160, 220, 255), font=small)
    for i, stem in enumerate(sp):
        y = 40 + i * (BOX + PAD)
        swim = Image.open(os.path.join(FISH, stem + '_r.png')).convert('RGBA')
        n = 24 if swim.width % 24 == 0 else 12
        r_im = fit(cell(swim, CELL, n))
        lw = os.path.join(FISH, stem + '_l.png')
        if os.path.exists(lw):
            l_im = fit(cell(Image.open(lw).convert('RGBA'), CELL, n))
        else:
            l_im = fit(cell(swim, CELL, n).transpose(Image.FLIP_LEFT_RIGHT))
        canvas.paste(r_im.convert('RGB'), (198, y), r_im)
        canvas.paste(l_im.convert('RGB'), (198 + BOX + PAD, y), l_im)
        d.text((6, y + BOX // 2 - 8), stem.replace('_', ' '), fill=(210, 225, 240), font=font)
    canvas.save(OUT)
    print('wrote', OUT, len(sp), 'species rows')


if __name__ == '__main__':
    main()
