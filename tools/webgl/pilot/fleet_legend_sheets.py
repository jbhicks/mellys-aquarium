"""fleet_legend_sheets.py - FLEET-01 addition: the fleet contact sheet built
from the ACTUAL PRODUCTION BYTES in images/fish (standard fidelity gate,
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably

AGENTS.md legend law). The studio legend (fleet_legend.py) covers the GLB
fleet's J-render frames; direct-2D photo-route species have no studio body, so
their legend rows can only come from the shipped sheets themselves. To keep ONE
sheet judging the whole roster, this legend draws every catalog species (plus
the cleaner) from sheet bytes only: same cruise frame (phase 0.25, cell = round(0.25*n)),
both facings, aspect-preserving display boxes on a neutral background, accurate
labels. Review artifact: keep OUTSIDE git (shots/ is git-ignored).

usage: fleet_legend_sheets.py [out.png]
"""
import os
import re
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)                 # sibling pilot modules (frames_law)
from frames_law import runtime_frames    # V-38: the swim cell count IS fishFrames()

SWIM_FRAMES = runtime_frames()
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    ROOT, 'tools', 'webgl', 'shots', 'LEGEND-sheets.png')
PHASE = 0.25         # one representative cruise frame, same phase law as the turn2 legend
# V-38 promotion contract: the phase, not the index, is the law - a literal cell 6
# reads 0.25 on a 24f sheet but 0.5 on a 12f one.


def cell_index(n):
    return int(round(PHASE * n))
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
    # The legend is a fidelity gate artifact, so its labels come from the resolver that raises rather
    # than drawing at the wrong size: the old except-arm collapsed 15 and 12 into a single 15.
    font = panel_font.load(panel_font.SANS_BOLD, 15, "legend heading")
    small = panel_font.load(panel_font.SANS, 12, "legend caption")
    w = 190 + 2 * (BOX + PAD) + PAD
    canvas = Image.new('RGB', (w, 40 + len(sp) * (BOX + PAD)), (24, 30, 44))
    d = ImageDraw.Draw(canvas)
    d.text((198, 12), 'CRUISE phase %.2f, _r (faces RIGHT)' % PHASE, fill=(160, 220, 255), font=small)
    d.text((198 + BOX + PAD, 12), 'CRUISE phase %.2f, _l (mirror)' % PHASE, fill=(160, 220, 255), font=small)
    for i, stem in enumerate(sp):
        y = 40 + i * (BOX + PAD)
        swim = Image.open(os.path.join(FISH, stem + '_r.png')).convert('RGBA')
        n = SWIM_FRAMES          # the runtime law: 1320 % 24 == 0 made a literal read half-cells
        r_im = fit(cell(swim, cell_index(n), n))
        lw = os.path.join(FISH, stem + '_l.png')
        if os.path.exists(lw):
            l_im = fit(cell(Image.open(lw).convert('RGBA'), cell_index(n), n))
        else:
            l_im = fit(cell(swim, cell_index(n), n).transpose(Image.FLIP_LEFT_RIGHT))
        canvas.paste(r_im.convert('RGB'), (198, y), r_im)
        canvas.paste(l_im.convert('RGB'), (198 + BOX + PAD, y), l_im)
        d.text((6, y + BOX // 2 - 8), stem.replace('_', ' '), fill=(210, 225, 240), font=font)
    canvas.save(OUT)
    print('wrote', OUT, len(sp), 'species rows')
    # The legend is a LAW, and on 2026-12-02 the law was found to have no teeth: 49 shipped
    # sheets were promoted 19 h after the last legend and every gate stayed green. So building
    # the legend also records WHICH bytes it drew (legend_gate.py), and that gate fails the
    # suite when shipped sheets are no longer the ones the fleet was reviewed as.
    import legend_gate
    print(legend_gate.write_attestation(OUT))


if __name__ == '__main__':
    main()
