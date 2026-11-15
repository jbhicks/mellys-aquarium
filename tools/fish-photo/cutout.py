#!/usr/bin/env python3
"""Key a fish photo off a uniform solid background (any key colour: green, magenta, blue...).

usage: cutout.py src.jpg out.png [--flip] [--fix-green 0.97] [--pad 6]

Matte = projection of each pixel onto the line between the background colour B and the
nearby solid fish colour F (estimated from surrounding opaque pixels):
    a = dot(I - B, F - B) / |F - B|^2
so soft edges and translucent fins get fractional alpha.  Colour is then decontaminated
(F = (I - (1-a) B) / a), edge pixels are pulled toward the fish's own nearby colour
(spill suppression), islands of noise are dropped, pinholes filled, the matte feathered
~1 px, and the result cropped tight.  Output: straight-alpha RGBA PNG at full resolution."""
import argparse
import numpy as np
from PIL import Image
from scipy import ndimage

def bg_model(img):
    """Quadratic-in-(x,y) fit of the background colour over pixels near the border median."""
    h, w, _ = img.shape
    b = np.concatenate([img[:6].reshape(-1, 3), img[-6:].reshape(-1, 3), img[:, :6].reshape(-1, 3), img[:, -6:].reshape(-1, 3)])
    med = np.median(b, 0)
    Y, X = np.mgrid[0:h, 0:w]; X = X / w; Y = Y / h
    AA = np.stack([np.ones_like(X), X, Y, X * X, Y * Y, X * Y], -1)
    fit = np.broadcast_to(med, img.shape)
    for thr in (0.12, 0.06, 0.05):   # iterate: classify bg against the current fit, refit
        m = np.linalg.norm(img - fit, axis=-1) < thr
        m = ndimage.binary_erosion(m, iterations=4)
        ys, xs = np.nonzero(m)
        sel = np.random.default_rng(0).choice(len(ys), min(len(ys), 40000), replace=False)
        ys, xs = ys[sel], xs[sel]
        coef, *_ = np.linalg.lstsq(AA[ys, xs], img[ys, xs], rcond=None)
        fit = AA @ coef
    return fit, med

def nblur(v, m, s):
    w = ndimage.gaussian_filter(m, s)
    return np.dstack([ndimage.gaussian_filter(v[..., c] * m, s) for c in range(v.shape[-1])]) / (w[..., None] + 1e-6), w

def key_dominance(c, bgc):
    """How much a colour leans toward the key: min(key channels) - max(other channels).
    Returns 0 where the background is not separable into key vs non-key channels
    (warm/neutral border colour: ALL channels qualify, or - black bg - none do;
    there is no single-channel spill to measure, and the old code crashed here
    on np.max over an empty channel set - belize/gratwicke class, 2026-11-14)."""
    k = bgc > 0.45 * bgc.max(); o = ~k
    if not k.any() or not o.any():
        return np.zeros(c.shape[:2])
    return np.min(c[..., k], -1) - np.max(c[..., o], -1)

def key(img, feather=0.9, transl=0.0, fill=True):
    img = img.astype(np.float32) / 255.0
    B, med = bg_model(img)
    d = np.linalg.norm(img - B, axis=-1)
    coarse = d > 0.22
    lab, n = ndimage.label(coarse)
    if n > 1:   # keep the fish (largest blob) + anything close to it (fin tips, streamer)
        sizes = ndimage.sum(coarse, lab, range(1, n + 1)); keep = 1 + int(np.argmax(sizes))
        near = ndimage.binary_dilation(lab == keep, iterations=12)
        keepl = np.unique(lab[near & coarse]); coarse = np.isin(lab, keepl[keepl > 0])
    if fill:   # fish: fill enclosed holes; plants (--no-fill): gaps between fronds stay open
        coarse = ndimage.binary_fill_holes(coarse)
    solid = ndimage.binary_erosion(coarse, iterations=3).astype(np.float32)
    # nearby solid fish colour (multi-scale so thin fins / streamers still get an estimate)
    F1, w1 = nblur(img, solid, 3); F2, w2 = nblur(img, solid, 10); F3, w3 = nblur(img, solid, 30)
    Fn = np.where((w1 > 0.02)[..., None], F1, np.where((w2 > 0.01)[..., None], F2, F3))
    FB = Fn - B
    den = np.maximum((FB * FB).sum(-1), 1e-4)
    a = ((img - B) * FB).sum(-1) / den
    sep = np.sqrt(den)
    # where fish colour is close to the key (poorly separated) fall back to the coarse matte
    a = np.where(sep > 0.18, a, np.maximum(a, coarse * 1.0))
    a = np.clip((a - 0.06) / 0.88, 0, 1)
    if transl > 0:
        # translucent fins: key colour showing through => lower alpha (classic dominance matte)
        bgc = med / 255.0
        s = key_dominance(img, bgc) / max(key_dominance(bgc[None, None], bgc)[0, 0], 1e-3)
        a = np.minimum(a, 1 - transl * np.clip((s - 0.04) / 0.96, 0, 1))
    a = a * ndimage.binary_dilation(coarse, iterations=4)            # no stray bg noise
    a = np.maximum(a, ndimage.binary_erosion(coarse, iterations=2) * 1.0)  # solid interior
    a = ndimage.gaussian_filter(a, feather)
    a = np.clip((a - 0.04) / 0.96, 0, 1)
    ae = np.maximum(a, 0.1)[..., None]
    F = np.clip((img - (1 - ae) * B) / ae, 0, 1)
    # spill suppression: soft-edge pixels lean toward the nearby fish colour
    t = np.clip((0.97 - a) / 0.7, 0, 1)[..., None]
    F = F * (1 - 0.6 * t) + Fn * 0.6 * t
    # residual spill: remove any remaining lean toward the key colour
    bgc = med / 255.0; k = bgc > 0.45 * bgc.max()
    sp = np.clip(key_dominance(F, bgc), 0, None)
    F[..., k] -= sp[..., None] * (1.0 if transl > 0 else 0.5)
    # project out the key's chroma direction (handles off-primary keys like crimson-magenta)
    bgc = med / 255.0; kc = bgc - bgc.mean(); kn = kc / (np.linalg.norm(kc) + 1e-6)
    # NOTE med is already 0..1 here (legacy double-scale quirk: bgc ~1/255 of nominal -
    # harmless for the scale-invariant k/normals below, but any threshold on it must be
    # RELATIVE. Guard = same degenerate-channel test as key_dominance: a border median
    # with no key-vs-non-key split has no chroma direction, and projecting along the
    # fit's noise would shave fish colour (warm-bg crash class, 2026-11-14).
    kk = bgc > 0.45 * bgc.max()
    if kk.any() and (~kk).any():
        Fc = F - F.mean(-1, keepdims=True)
        proj = np.clip((Fc * kn).sum(-1), 0, None)
        edge = np.clip((0.995 - a) / 0.3, 0, 1)
        w = edge * np.clip(proj / 0.03, 0, 1)
        F = F - (w * proj)[..., None] * kn
    return np.clip(F, 0, 1), a, med

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('src'); ap.add_argument('out')
    ap.add_argument('--pad', type=int, default=6); ap.add_argument('--flip', action='store_true')
    ap.add_argument('--transl', type=float, default=0.0, help='alpha from key showing through translucent fins (0..1)')
    ap.add_argument('--no-fill', action='store_true', help='keep enclosed background gaps (plants)')
    ap.add_argument('--fix-green', type=float, default=0.0, help='clamp G <= k*R (removes a green cast on yellow fish)')
    o = ap.parse_args()
    img = np.asarray(Image.open(o.src).convert('RGB'))
    if o.flip: img = img[:, ::-1]
    F, a, med = key(img, transl=o.transl, fill=not o.no_fill)
    if o.fix_green > 0:
        F[..., 1] = np.minimum(F[..., 1], F[..., 0] * o.fix_green)
    ys, xs = np.nonzero(a > 0.01)
    y0, y1, x0, x1 = max(ys.min() - o.pad, 0), ys.max() + o.pad + 1, max(xs.min() - o.pad, 0), xs.max() + o.pad + 1
    out = np.dstack([F, a])[y0:y1, x0:x1]
    Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA').save(o.out)
    print(f'{o.src}: bg {med * 255}, crop x0={x0} y0={y0} {x1 - x0}x{y1 - y0}')
