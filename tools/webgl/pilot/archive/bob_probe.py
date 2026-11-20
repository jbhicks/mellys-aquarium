"""Where does the tang's vertical motion live? Measure the BAKED runtime
sheet frame-by-frame: per frame, find the nose (max-x column), the spine
(row centroid restricted to the body envelope) and the tail tip. If the
head y moves across frames -> alignment/bake problem; if head fixed but
spine tilts -> shader heave/pitch baked into poses; both => film bad."""
import os
import numpy as np
from PIL import Image

sheet = os.path.join(os.path.dirname(__file__), 'tang_studio12_r.png')
K = 12
a = np.asarray(Image.open(sheet).convert('RGBA'))
fw = a.shape[1] // K
print(f'sheet {a.shape[1]}x{a.shape[0]}, cell {fw}px')

rows = []
for k in range(K):
    m = a[:, k * fw:(k + 1) * fw, 3] > 60
    ys, xs = np.where(m)
    if len(xs) < 50:
        rows.append(None); continue
    x0, x1 = xs.min(), xs.max()
    L = x1 - x0 + 1
    # nose: centroid y of the 4% widest-x columns  (head is right-facing)
    headc = xs > x1 - 0.05 * L
    nose_y = ys[headc].mean()
    # tail tip
    tailc = xs < x0 + 0.05 * L
    tail_y = ys[tailc].mean()
    # spine: per-column body-envelope centroid, only body core columns
    sp = []
    for x in range(int(x0 + 0.15 * L), int(x1 - 0.08 * L)):
        col = np.nonzero(m[:, x])[0]
        if len(col) < 3:
            continue
        c0 = np.median(col)
        band = col[np.abs(col - c0) < 0.18 * (col.max() - col.min() + 1)]
        sp.append(band.mean() if len(band) >= 2 else c0)
    sp = np.array(sp)
    # spine line: linear fit vs column x -> vertical tilt (pitch), px over body
    xi = np.arange(x0 + 0.15 * L, x0 + 0.15 * L + len(sp))
    slope = np.polyfit(xi, sp, 1)[0]
    tilt_px = slope * L
    cy = ys.mean()
    rows.append((k, nose_y, tail_y, cy, tilt_px, sp))

ny = np.array([r[1] for r in rows]); ty = np.array([r[2] for r in rows])
cy = np.array([r[3] for r in rows]); tl = np.array([r[4] for r in rows])
print(f'nose_y   spread={ny.max()-ny.min():6.1f}px  (want <2: alignment anchor)')
print(f'body cy  spread={cy.max()-cy.min():6.1f}px  (want <2: no heave)')
print(f'tail_y   spread={ty.max()-ty.min():6.1f}px  (expect swing, that is the wave)')
print(f'spine tilt spread={tl.max()-tl.min():6.1f}px over body  (want <2: no pitch)')
print()
print(' per frame (0..11):')
for r in rows:
    k, n, t, c, tlk, sp = r
    print(f'  f{k:02d} nose={n:6.1f} cy={c:6.1f} tail={t:6.1f} tilt={tlk:+5.1f}')
# vertical phase: does nose/cy oscillate at 1x body frequency?
t = np.arange(K); w = 2 * np.pi / K
M = np.stack([np.sin(w * t), np.cos(w * t)], 1)
for name, v in (('nose', ny - ny.mean()), ('cy', cy - cy.mean()), ('tilt', tl - tl.mean())):
    co, *_ = np.linalg.lstsq(M, v, rcond=None)
    amp = np.hypot(*co)
    fit = M @ co
    r2 = 1 - np.var(v - fit) / max(np.var(v), 1e-9)
    print(f'{name}: 1x-cycle amp={amp:5.1f}px R2={r2:.2f}')
