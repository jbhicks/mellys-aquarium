"""Which sheet border carries the alpha flagged by the browser decode of the
promoted turn art? Length-axis (left/right) contact = clipping defect; top/bottom
contact = the tallest pose reaching the swim-union cell height — check the shape
(tapering = a fin tip touching is fine, a full vertical run = clipped content)."""
import os
import sys

import numpy as np
from PIL import Image

FISH = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', 'images', 'fish'))
for stem in sys.argv[1:]:
    a = np.asarray(Image.open(os.path.join(FISH, f'turn_{stem}_r.png')).convert('RGBA'))
    cw = a.shape[1] // 3
    for k in range(3):
        m = a[:, k * cw:(k + 1) * cw, 3] > 8
        L, R = int(m[:, 0].sum()), int(m[:, -1].sum())
        T, B = int(m[0, :].sum()), int(m[-1, :].sum())
        if L or R or T or B:
            top_runs = np.diff(np.where(m[0, :])[0]) if T else []
            bot_runs = np.diff(np.where(m[-1, :])[0]) if B else []
            print(f'{stem} cell{k}: L={L} R={R} T={T} B={B} '
                  f'top_spread={int(np.ptp(m[0, :].nonzero()[0])) if T else 0} '
                  f'bot_spread={int(np.ptp(m[-1, :].nonzero()[0])) if B else 0}')
    print(f'{stem}: done')
