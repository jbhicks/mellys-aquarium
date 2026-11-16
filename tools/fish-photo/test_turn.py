"""Contract test for swim.py build_turn (minted 2026-11-15 with the direct-2D
turn sheet, where the first hand-measure found recede-shade tone below the
0.85 sheet law and post-warp specks the gate calls membrane dust).

Laws (the v1 turn sheet gate, measured on the baked bytes):
  1. 3 cells at exactly the swim cell size, widths shrink monotonically
     28 -> 58 -> 85 deg (foreshortening) and the head-on cell stays readable.
  2. No opaque pixel touches the cell border; every cell keeps >= 1 px margin.
  3. No enclosed transparent hole (alpha <= 8) in any cell.
  4. cell k of _l is the BYTE-EXACT mirror of cell k of _r (cell order kept).
  5. Tone of every cell stays in the sheet law [0.85, 1.07] vs cell 0.

Run:  python tools/fish-photo/test_turn.py
"""
import os
import sys
import tempfile
import types

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from swim import build_turn, FRAME, TURN_ANGLES  # noqa: E402
from scipy import ndimage  # noqa: E402

# A synthetic side-on fish: opaque ellipse body + thin tapered tail, so the
# test needs no git-ignored cutout artifact.
tw, fh = FRAME['spotfin']
pose = Image.new('RGBA', (tw, fh), (0, 0, 0, 0))
a = np.zeros((fh, tw, 4), np.uint8)
yy, xx = np.mgrid[0:fh, 0:tw]
body = ((xx - 45) / 34.0) ** 2 + ((yy - 35) / 24.0) ** 2 <= 1.0
tail = (xx >= 76) & (xx <= 92) & (np.abs(yy - 35) <= (92 - xx) * 0.9)
a[body | tail] = (200, 120, 40, 255)
pose = Image.fromarray(a, 'RGBA')

tmp = tempfile.mkdtemp(prefix='turn_test_')
args = types.SimpleNamespace(out=tmp, fill_holes=True)
build_turn('spotfin', args, (pose, (tw, fh)))

r = np.asarray(Image.open(os.path.join(tmp, 'turn_spotfin_r.png')).convert('RGBA'))
l = np.asarray(Image.open(os.path.join(tmp, 'turn_spotfin_l.png')).convert('RGBA'))
cells = len(TURN_ANGLES)
cw = r.shape[1] // cells
fails = 0


def law(name, ok, detail=''):
    global fails
    if not ok:
        fails += 1
    print('%-38s %s%s' % (name, 'PASS' if ok else 'FAIL', ('  ' + detail) if detail else ''))


law('1 cell size / cell count', (r.shape, l.shape) == ((fh, tw * cells, 4), (fh, tw * cells, 4)),
    '%dx%d x%d' % (tw, fh, cells))

widths, tones = [], []
for i in range(cells):
    cr = r[:, i * cw:(i + 1) * cw]
    m = cr[..., 3] > 64
    ys, xs = np.nonzero(m)
    widths.append(xs.max() - xs.min() + 1)
    tones.append(((cr[..., :3][m].astype(float) / 255) @ np.array([0.2126, 0.7152, 0.0722])).mean())

law('2 no border contact', not any(m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()
                                   for m in [r[:, i * cw:(i + 1) * cw, 3] > 64 for i in range(cells)]))
law('2 margins >= 1 px', all(0 < np.nonzero(r[:, i * cw:(i + 1) * cw, 3] > 64)[1].min() and
                             np.nonzero(r[:, i * cw:(i + 1) * cw, 3] > 64)[1].max() < cw - 1
                             for i in range(cells)))
law('1 widths monotonic 28>58>85', all(widths[i] > widths[i + 1] for i in range(cells - 1)),
    str(widths))
law('1 head-on width ratio', 0.15 <= widths[-1] / widths[0] <= 0.32,
    '%.2f of broadside (floor 0.22)' % (widths[-1] / widths[0]))
law('3 no enclosed holes (alpha<=8)', all(
    not (ndimage.binary_fill_holes(r[:, i * cw:(i + 1) * cw, 3] > 8) &
         ~(r[:, i * cw:(i + 1) * cw, 3] > 8)).any() for i in range(cells)))
law('4 L/R byte-exact mirror, order kept', all(
    np.array_equal(l[:, i * cw:(i + 1) * cw], r[:, i * cw:(i + 1) * cw][:, ::-1]) for i in range(cells)))
law('5 tone inside 0.85-1.07', all(0.85 <= t / tones[0] <= 1.07 for t in tones),
    ' / '.join('%.3f' % (t / tones[0]) for t in tones))

print('test_turn: %s' % ('ALL PASS' if fails == 0 else '%d FAIL' % fails))
sys.exit(1 if fails else 0)
