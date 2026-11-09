"""Which end of the moorish negative is the nose? Independent of the tang
heuristic: moorish idol has a yellow caudal fin + white trailing dorsal
streamer at the BACK, and a white tube snout with black eye-bar at the FRONT.
Compare mean hue of the leftmost/rightmost 5% body columns and save edge crops."""
import os
import numpy as np
from PIL import Image


def srgb(lin):
    """Approximate the baker's encode (ACES+tone+gamma ~ x**(1/2.2)) so hue
    stats on the linear negatives read like the final art."""
    return 255.0 * np.clip(lin / 255.0, 0, 1) ** (1 / 2.2)

SHOTS = os.path.join(os.path.dirname(__file__), '..', 'shots')
PILOT = os.path.dirname(__file__)

for k in (0, 6):
    p = os.path.join(SHOTS, f'B-pilot-moorish-f{k}.png')
    a = np.asarray(Image.open(p).convert('RGBA'))
    m = a[..., 3] > 8
    ys, xs = np.where(m)
    x0, x1 = xs.min(), xs.max()
    L = x1 - x0 + 1

    def stats(lo, hi, tag):
        sel = (xs >= lo) & (xs < hi)
        rgb = srgb(a[ys[sel], xs[sel], :3].astype(float))
        mean = rgb.mean(axis=0)
        yellow = ((rgb[:, 0] > 150) & (rgb[:, 1] > 120) & (rgb[:, 2] < 110)).mean()
        white = ((rgb[:, 0] > 200) & (rgb[:, 1] > 200) & (rgb[:, 2] > 190)).mean()
        dark = (rgb.mean(axis=1) < 70).mean()
        print(f'f{k} {tag} x[{lo:.0f},{hi:.0f}): rgb=({mean[0]:.0f},{mean[1]:.0f},{mean[2]:.0f}) '
              f'yellow={yellow:.2f} white={white:.2f} dark={dark:.2f}')
        return yellow

    yl = stats(x0, x0 + 0.05 * L, 'LEFT ')
    yr = stats(x1 - 0.05 * L, x1, 'RIGHT')
    print(f'  -> yellow fraction left-right = {yl - yr:+.2f} '
          f'({"tail LEFT, nose RIGHT" if yl > yr else "tail RIGHT, nose LEFT?"})')
    # crops for human eye (gamma-encoded: the raw negatives are linear-dark)
    enc = Image.fromarray(srgb(a[..., :3].astype(float)).astype(np.uint8))
    enc.putalpha(Image.fromarray(a[..., 3]))
    h0, h1 = ys.min(), ys.max()
    pad = int(0.03 * L)
    enc.crop((max(0, x0 - pad), max(0, h0 - pad), int(x0 + 0.18 * L), h1 + pad)
             ).save(os.path.join(PILOT, f'moorish_edgeL_f{k}.png'))
    enc.crop((int(x1 - 0.18 * L), max(0, h0 - pad), min(a.shape[1], x1 + pad), h1 + pad)
             ).save(os.path.join(PILOT, f'moorish_edgeR_f{k}.png'))
print('crops saved: pilot/moorish_edge{L,R}_f{0,6}.png')
