"""eye_anchor_proof.py - FISH-ART-10-E2b1 anchor crosshair proof sheet.

Renders the E2a head-on cell montage (tile law imported from
eye_anchor_grid.py: same cell-4 extraction, 6x NEAREST upscale, s=2, grid
overlay, 4-column layout, labels) with the draft eye anchors from
eye_anchors_draft.json drawn on every tile so the orchestrator can verify
each anchor lands on a real eye BEFORE the probe consumes them.

Per anchor (cell-px coords of the cell the probe loads): a magenta crosshair
(arm 12 montage px, 2 px wide) plus a magenta circle of radius 20 cell-px
scaled to montage px (UP/s = 3 at s=2, so 60 px) - the circle shows the
future search window.

Coverage law: JSON keys must exactly match the sheet species list (21,
cleaner skipped); on mismatch the diff is printed and exit is 1.

Pure render: edits no art, no probe, no gate. PIL-only, deterministic.
Output: tools/webgl/shots/EYE10/anchor_proof.png.
Last line: "EYE-PROOF OK <N> tiles".
"""

import json
import os
import sys

from PIL import Image, ImageDraw

import eye_anchor_grid as g  # same dir on sys.path when run as a script

HERE = os.path.dirname(os.path.abspath(__file__))
ANCHORS_PATH = os.path.join(HERE, 'eye_anchors_draft.json')
OUT_PATH = os.path.join(g.OUT_DIR, 'anchor_proof.png')

S = 2                     # fixed downscale of the 6x image (brief E2b1)
MAGENTA = (255, 0, 255, 255)
ARM = 12                  # crosshair arm, montage px
ARM_W = 2                 # crosshair line width, montage px
R_CELL = 20               # search-window radius, cell px
RING_W = 3                # ring width, montage px (make the window visible)


def sheet_species():
    """Sheet species list - same law as eye_anchor_grid.main()."""
    out = []
    for fn in sorted(os.listdir(g.FISH)):
        if not (fn.startswith('turn2_') and fn.endswith('_r.png')
                and 'cleaner' not in fn):
            continue
        p = os.path.join(g.FISH, fn)
        if not os.path.isfile(p):
            continue
        out.append((fn[len('turn2_'):-len('_r.png')],
                    g.upscale6(g.load_cell(p))))
    return out


def main():
    with open(ANCHORS_PATH) as fh:
        anchors = json.load(fh)

    sheets = sheet_species()
    if not sheets:
        sys.stderr.write('EYE-PROOF FAIL: no turn2_*_r.png sheets under %s\n'
                         % g.FISH)
        return 1

    # coverage law: JSON keys == sheet species list exactly
    on_sheet = set(name for (name, _) in sheets)
    missing = sorted(on_sheet - set(anchors))       # on sheet, no anchor
    extra = sorted(set(anchors) - on_sheet)         # anchor, no sheet species
    if missing or extra:
        sys.stderr.write('EYE-PROOF FAIL: anchor/sheet key mismatch\n')
        sys.stderr.write('  missing from JSON: %s\n' % (missing or 'none'))
        sys.stderr.write('  not on sheet:      %s\n' % (extra or 'none'))
        return 1
    print('EYE-PROOF coverage: JSON keys == sheet species list, %d species '
          '(cleaner skipped)' % len(sheets))

    ax = g.UP / float(S)                # montage px per cell px (= 3 at s=2)
    sheet_imgs = []
    for (name, big) in sheets:
        sheet = g.make_sheet(name, big, S)
        d = ImageDraw.Draw(sheet)
        for (ex, ey) in anchors[name]:
            x = g.LM + ex * ax          # cell-px -> sheet px (tile at LM, NM+TM)
            y = g.NM + g.TM + ey * ax
            r = R_CELL * ax
            d.ellipse([x - r, y - r, x + r, y + r], outline=MAGENTA,
                      width=RING_W)
            d.line([(x - ARM, y), (x + ARM, y)], fill=MAGENTA, width=ARM_W)
            d.line([(x, y - ARM), (x, y + ARM)], fill=MAGENTA, width=ARM_W)
        sheet_imgs.append(sheet)

    slot_w = max(im.width for im in sheet_imgs) + g.GAP
    w = g.COLS * slot_w + g.GAP
    slot_h = max(im.height for im in sheet_imgs) + g.GAP
    rows = (len(sheet_imgs) + g.COLS - 1) // g.COLS
    montage = Image.new('RGB', (w, rows * slot_h + g.GAP), g.BG)
    for i, im in enumerate(sheet_imgs):
        montage.paste(im, (g.GAP + (i % g.COLS) * slot_w,
                           g.GAP + (i // g.COLS) * slot_h), im)

    os.makedirs(g.OUT_DIR, exist_ok=True)
    montage.save(OUT_PATH)
    print('EYE-PROOF %d x %d px, cell 6x /%d (s=%d), crosshair %d px arm + '
          '%d cell-px ring, out %s'
          % (montage.width, montage.height, S, S, ARM, R_CELL,
             os.path.relpath(OUT_PATH, g.ROOT)))
    print('EYE-PROOF OK %d tiles' % len(sheet_imgs))
    return 0


if __name__ == '__main__':
    sys.exit(main())
