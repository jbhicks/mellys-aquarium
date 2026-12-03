"""eye_anchor_grid.py - FISH-ART-10-E2a grid-lined head-on cell montage.

Renders every fleet species' head-on cell (images/fish/turn2_<species>_r.png)
on a CELL-coordinate grid so the orchestrator can record true eye positions
into eye_anchors.json (replaces the probe's blind ring search in E2b).

The cell extraction + 6x NEAREST upscale math are copied verbatim from
eye_readability_probe.py (load_cell L326-330 crop law, measure_cell L202 6x
law, constants CELLS/HEAD_ON_CELL/UP L97-100) so these images are pixel-
identical to what the probe measures. PIL-only (no numpy), deterministic.

Grid in CELL coordinates (1 cell-px = UP/s montage px):
  thin line every 20 cell-px  (#00e5ff50, 1 px), bold every 100 cell-px
  (#00e5ff, 2 px), white cell-coordinate labels every 100 px top + left.
Montage: 4 columns, species name in white 14 px above each tile, background
(12,26,32); tiles scaled DOWN by a global integer factor only if needed so
montage width <= 2400.

Output: tools/webgl/shots/EYE10/anchor_grid.png. Writes no art, changes no
gate. Last line: "EYE-GRID OK <N> tiles".
"""

import os
import sys
import os as _pf_os, sys as _pf_sys
_pf_d = _pf_os.path.dirname(_pf_os.path.abspath(__file__))
while _pf_d != _pf_os.path.dirname(_pf_d) and not _pf_os.path.exists(
        _pf_os.path.join(_pf_d, "tools", "webgl", "pilot", "panel_font.py")):
    _pf_d = _pf_os.path.dirname(_pf_d)          # walk to the repo root, wherever this file sits
_pf_sys.path.insert(0, _pf_os.path.join(_pf_d, "tools", "webgl", "pilot"))
import panel_font  # one legible font resolver; raises instead of drawing unreadably


from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
FISH = os.path.join(ROOT, 'images', 'fish')
OUT_DIR = os.path.join(ROOT, 'tools', 'webgl', 'shots', 'EYE10')
OUT_PATH = os.path.join(OUT_DIR, 'anchor_grid.png')

# ---- copied from eye_readability_probe.py (keep in sync) --------------------
CELLS = 5            # turn2 contract (turn2_check.py G1)
HEAD_ON_CELL = 4     # yaw-90 cell; citation in the probe module docstring
UP = 6               # 6x eye-line scale (fish_face_yaw_probe.py header law)

# ---- montage law (brief FISH-ART-10-E2a) ------------------------------------
COLS = 4
MAX_W = 2400
BG = (12, 26, 32)
GRID_THIN = (0, 229, 255, 0x50)   # #00e5ff50
GRID_BOLD = (0, 229, 255, 255)    # #00e5ff
MINOR = 20                         # thin line every 20 cell-px
MAJOR = 100                        # bold line + label every 100 cell-px
LM, TM, NM = 42, 16, 22            # left / top-label / name strip px
GAP = 10                           # montage gutter px


def load_cell(path):
    """Head-on cell of a turn2 sheet - same crop law as the probe's load_cell
    (probe uses numpy `[:, HEAD_ON_CELL*cw:(HEAD_ON_CELL+1)*cw]`); PIL crop of
    the full-height cell box yields identical pixels."""
    im = Image.open(path).convert('RGBA')
    cw = im.width // CELLS
    return im.crop((HEAD_ON_CELL * cw, 0, (HEAD_ON_CELL + 1) * cw, im.height))


def upscale6(cell):
    """6x NEAREST upscale - same as probe measure_cell L202."""
    return cell.resize((cell.width * UP, cell.height * UP), Image.NEAREST)


def make_sheet(name, big, s):
    """Labelled, grid-lined tile sheet. s = integer downscale of the 6x image."""
    tw, th = big.width // s, big.height // s
    tile = big if s == 1 else big.resize((tw, th), Image.NEAREST)
    cw = tile.width * s // UP          # cell width in CELL px (exact: tw=6cw/s)
    sheet = Image.new('RGBA', (LM + tw, NM + TM + th), (0, 0, 0, 0))
    sheet.paste(tile, (LM, NM + TM))   # tile is RGBA; paste carries its alpha

    ax = int(round(tw / float(cw)))    # montage px per cell px (UP/s)
    d = ImageDraw.Draw(sheet)
    # Hand-finished: the sweep's flat size 15 would have grown labels this grid lays out for a
    # ~11 px face. Real faces at the sizes the layout was built around, so nothing collides.
    font = panel_font.load(panel_font.SANS, 11, "axis label")
    font14 = panel_font.load(panel_font.SANS, 14, "species name")  # 14 px white
    d.text((LM, 3), name, fill=(255, 255, 255, 255), font=font14)

    # grid overlay so the thin lines keep their #00e5ff50 alpha over the fish
    grid = Image.new('RGBA', sheet.size, (0, 0, 0, 0))
    g = ImageDraw.Draw(grid)
    for c in range(0, cw + 1, MINOR):                       # vertical lines
        x = LM + c * ax
        bold = c % MAJOR == 0
        g.line([(x, NM + TM), (x, NM + TM + th - 1)],
               fill=GRID_BOLD if bold else GRID_THIN, width=2 if bold else 1)
        if bold:
            d.text((x, NM + TM - 2), str(c), fill=(255, 255, 255, 255),
                   font=font, anchor='mb')
    ch = tile.height * s // UP
    for c in range(0, ch + 1, MINOR):                       # horizontal lines
        y = NM + TM + c * ax
        bold = c % MAJOR == 0
        g.line([(LM, y), (LM + tw - 1, y)],
               fill=GRID_BOLD if bold else GRID_THIN, width=2 if bold else 1)
        if bold:
            d.text((LM - 4, y), str(c), fill=(255, 255, 255, 255),
                   font=font, anchor='rm')
    sheet.alpha_composite(grid)
    return sheet


def main():
    sheets = []
    for fn in sorted(os.listdir(FISH)):
        if not (fn.startswith('turn2_') and fn.endswith('_r.png')
                and 'cleaner' not in fn):
            continue
        p = os.path.join(FISH, fn)
        if not os.path.isfile(p):
            continue
        name = fn[len('turn2_'):-len('_r.png')]
        sheets.append((name, upscale6(load_cell(p))))
    if not sheets:
        sys.stderr.write('EYE-GRID FAIL: no turn2_*_r.png sheets under %s\n' % FISH)
        return 1

    s = 1
    while True:  # smallest integer downscale that fits the montage width
        sheet_imgs = [make_sheet(n, big, s) for (n, big) in sheets]
        slot_w = max(im.width for im in sheet_imgs) + GAP
        w = COLS * slot_w + GAP
        if w <= MAX_W or s >= UP:
            break
        s += 1

    slot_h = max(im.height for im in sheet_imgs) + GAP
    rows = (len(sheet_imgs) + COLS - 1) // COLS
    montage = Image.new('RGB', (w, rows * slot_h + GAP), BG)
    for i, im in enumerate(sheet_imgs):
        x = GAP + (i % COLS) * slot_w
        y = GAP + (i // COLS) * slot_h
        montage.paste(im, (x, y), im)

    os.makedirs(OUT_DIR, exist_ok=True)
    montage.save(OUT_PATH)
    tws = [im.width - LM for im in sheet_imgs]
    print('EYE-GRID %d x %d px, tiles %d-%d px wide, cell 6x /%d (s=%d), '
          'out %s' % (montage.width, montage.height, min(tws), max(tws), s, s,
                      os.path.relpath(OUT_PATH, ROOT)))
    print('EYE-GRID OK %d tiles' % len(sheet_imgs))
    return 0


if __name__ == '__main__':
    sys.exit(main())
