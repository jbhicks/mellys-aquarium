"""Moorish nose-side gate, exposure-robust. Raw negatives are linear-dark, so
absolute RGB thresholds fail; use channel RATIOS instead. Species facts: the
caudal fin and rear body carry the yellow (R,G >> B), the face is a neutral
white/black tube snout (R~G). Compare the two 5%-column ends at strong alpha.
Independent cross-check: geometry - the loft pipeline's nose convention is
object +Z; projecting it through the film matrix lands at world +X = screen
right (probed live on the page)."""
import os
import numpy as np
from PIL import Image

SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
P = 'B-pilot-moorish-f'

for k in (0, 3, 6, 9):
    a = np.asarray(Image.open(os.path.join(SHOTS, f'{P}{k}.png')).convert('RGBA'))
    strong = a[..., 3] > 128
    ys, xs = np.where(strong)
    x0, x1 = xs.min(), xs.max()
    L = x1 - x0 + 1
    rgb = a[ys, xs, :3].astype(float)

    def ends(lo_sel, tag):
        r, g, b = rgb[lo_sel, 0], rgb[lo_sel, 1], rgb[lo_sel, 2]
        tot = r + g + b + 1e-6
        # yellowness: share of light in R+G vs B, and R-B dominance
        yel = float(((r + g) / 2 / (b + 1e-6)).mean())
        rb = float(((r - b) / (r + b + 1e-6)).mean())
        rg = float(((r - g) / (r + g + 1e-6)).mean())
        lum = rgb[lo_sel].mean()
        print(f'f{k} {tag} n={lo_sel.sum():6d} lum={lum:5.1f} '
              f'YG=(RG)/B={yel:.2f} RB=(R-B)/(R+B)={rb:+.3f} RG={rg:+.3f}')
        return yel, rb

    lsel = xs < x0 + 0.05 * L
    rsel = xs > x1 - 0.05 * L
    yl = ends(lsel, 'LEFT ')
    yr = ends(rsel, 'RIGHT')
    verdict = 'tail LEFT / nose RIGHT' if yl[0] > yr[0] else 'tail RIGHT / nose LEFT'
    print(f'  -> yellowness L-R = {yl[0] - yr[0]:+.2f}  => {verdict}')
