# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the prep_t04.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: analysis pre-pass: silhouette/span/notch tables + >=2px UV snap from the loft NPZ
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
#!/usr/bin/env python3
"""T04 pre-pass: analyse achilles_tang_t01c1 skin loft npz, build silhouette /
span tables and the >=2px-inside-mask UV snap table. Pure numpy+scipy, no Blender.
Writes /tmp/opencode/achilles-t04/t04_pre.npz and prints a report dict."""
import json
import numpy as np
from scipy import ndimage

NPZ = '/home/josh/mellys-aquarium/tools/fish-3d/build/skins/achilles_tang_t01c1_skin.loft.npz'
OUT = '/tmp/opencode/achilles-t04/t04_pre.npz'
L = 11.84
ASPECT = 0.5077972709551657

d = np.load(NPZ)
mask = d['mask'].astype(bool)          # (521,1026) nose RIGHT (skin frame)
aspect = float(d['aspect']); nose = str(d['nose'])
Hm, Wm = mask.shape
assert (Hm, Wm) == (521, 1026), (Hm, Wm)
assert abs(aspect - ASPECT) < 1e-9 and nose == 'right'

# ---- clean: fill interior holes (glare lines) so spans don't false-split ----
filled = ndimage.binary_fill_holes(mask)

# ---- per-column spans in ORIGINAL frame (nose right) ----
def col_spans(mcol):
    out = []
    r = 0
    while r < len(mcol):
        if mcol[r]:
            r0 = r
            while r < len(mcol) and mcol[r]:
                r += 1
            if r - r0 >= 2:            # ignore 1px noise slivers
                out.append((r0, r - 1))
        else:
            r += 1
    return out

nsp = np.zeros(Wm, int)
spans = np.full((Wm, 6), np.nan)       # (r_top, r_bot) pairs, nose-right frame
for c in range(Wm):
    sp = col_spans(filled[:, c])
    nsp[c] = len(sp)
    for k, (a, b) in enumerate(sp[:3]):
        spans[c, 2 * k] = a
        spans[c, 2 * k + 1] = b

# outer envelope per column (top = first, bottom = last span edge)
rows_top = np.where(nsp > 0, spans[:, 0], np.nan)
bot_i = np.where(nsp == 1, 2, np.where(nsp == 2, 4, 6))
rows_bot = np.array([spans[c, int(bot_i[c]) - 1] for c in range(Wm)])
# forward/back fill nan columns
def fillnan(a):
    ok = ~np.isnan(a)
    if ok.all(): return a
    idx = np.arange(len(a))
    return np.interp(idx, idx[ok], a[ok])
rows_top = fillnan(rows_top); rows_bot = fillnan(rows_bot)

# ---- flipped frame: s increases nose->tail (col 0 = nose) ----
top_f = rows_top[::-1].copy()
bot_f = rows_bot[::-1].copy()
nsp_f = nsp[::-1].copy()
# light smoothing sigma=3px (zero staircase judder)
k = 12
g = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / 3.0) ** 2)
g /= g.sum()
def gsm(a):
    p = 3 * k
    ap = np.concatenate([np.full(p, a[0]), a, np.full(p, a[-1])])
    return np.convolve(ap, g, 'valid')[:len(a)]
top_fs = gsm(top_f); bot_fs = gsm(bot_f)

# notch fork: scan from peduncle (c ~ 0.22*Wm, s~0.78) toward tail tip (c=0)
# for the first persistent 2-span run (real crescent tail notch starts at s~0.888).
c = int(0.22 * Wm)
while c > 10 and not (nsp[c] >= 2 and nsp[c - 1] >= 2 and nsp[c - 2] >= 2):
    c -= 1
assert c > 10, 'no forked column near tail'
s_fork = Wm - 1 - c                   # flipped-frame column index of fork start
# small nose-region tab run (informational)
nose_run = int((nsp[Wm - int(0.05 * Wm):] >= 2).sum())
# notch edges per column (flipped frame): gap between span0.bottom and span1.top
notch_hi = np.full(Wm, np.nan)   # z-space: upper edge of notch (bottom edge of upper span)
notch_lo = np.full(Wm, np.nan)   # lower edge of notch (top edge of lower span)
for c in range(Wm):
    cf = Wm - 1 - c
    if nsp_f[cf] >= 2:
        notch_hi[cf] = spans[c, 1]      # bottom row of upper span
        notch_lo[cf] = spans[c, 2]      # top row of lower span
ok = ~np.isnan(notch_hi)
notch_hi = np.where(ok, notch_hi, np.nan)
# fill forward from first fork for pre-fork (set to bottom edge of sil = no notch)
notch_hi = np.where(ok, notch_hi, bot_fs)
notch_lo = np.where(np.isnan(notch_lo), top_fs, notch_lo)  # pre-fork: no gap
notch_hi = gsm(notch_hi); notch_lo = gsm(notch_lo)

# ---- snap table in ORIGINAL (skin/PNG) frame, >=2px inside opaque ----
edt_bg = ndimage.distance_transform_edt(filled)            # dist of opaque px to bg
target = filled & (edt_bg >= 2.0)
nn = ndimage.distance_transform_edt(~target, return_distances=False, return_indices=True)
nn_r = nn[0].astype(np.int32); nn_c = nn[1].astype(np.int32)

# ---- pectoral box check (skin frame, v from bottom) ----
from PIL import Image
png = np.asarray(Image.open(NPZ.replace('.loft.npz', '.png')).convert('RGB')).astype(float)
ph, pw = png.shape[:2]
def box_mask_u(u0, u1, v0, v1):
    c0, c1 = int(u0 * (Wm - 1)), int(u1 * (Wm - 1))
    r0, r1 = int((1 - v1) * (Hm - 1)), int((1 - v0) * (Hm - 1))
    return r0, r1, c0, c1
r0, r1, c0, c1 = box_mask_u(0.68, 0.78, 0.35, 0.50)
frac = filled[r0:r1 + 1, c0:c1 + 1].mean()
pr0, pr1 = int(r0 / Hm * ph), int(r1 / Hm * ph)
pc0, pc1 = int(c0 / Wm * pw), int(c1 / Wm * pw)
pc = png[pr0:pr1 + 1, pc0:pc1 + 1].reshape(-1, 3).mean(0)

# ---- eye position check: darkest compact blob near u~0.905 ----
def lumz(sub): return sub[..., 0] * 0.2126 + sub[..., 1] * 0.7152 + sub[..., 2] * 0.0722
sub = png[ph // 4: 3 * ph // 4, int(0.86 * pw):int(0.95 * pw)]
lm = lumz(sub)
ys, xs = np.where(lm < np.percentile(lm, 1.5))
eyec = (int(xs.mean()) + int(0.86 * pw)) / pw if len(xs) else None
eyerv = 1 - ((int(ys.mean()) + ph // 4) / ph) if len(ys) else None
# eye probe in the head window only (v 0.55..0.92 from bottom), blob of darkest px
win = lumz(png[int((1 - 0.92) * ph):int((1 - 0.55) * ph), int(0.845 * pw):int(0.945 * pw)])
m_r0, m_r1 = int((1 - 0.92) * Hm), int((1 - 0.55) * Hm)
m_c0, m_c1 = int(0.845 * Wm), int(0.945 * Wm)
mw = filled[m_r0:m_r1, m_c0:m_c1]
ri = np.round((np.arange(win.shape[0]) / win.shape[0]) * mw.shape[0]).astype(int).clip(0, mw.shape[0] - 1)
ci = np.round((np.arange(win.shape[1]) / win.shape[1]) * mw.shape[1]).astype(int).clip(0, mw.shape[1] - 1)
mwin = mw[np.ix_(ri, ci)]
winm = np.where(mwin, win, np.inf)
thr = np.percentile(winm, 3)
yy, xx = np.where(winm < thr + 1e-9)
eye_u = (xx.mean() + 0.845 * pw) / pw
eye_v = 1 - (yy.mean() + (1 - 0.92) * ph) / ph
eye_s = 1 - eye_u
eye_z = (eye_v - 0.5) * (L * ASPECT)

np.savez(OUT,
         filled=filled.astype(np.uint8),
         sil_top_fs=top_fs.astype(np.float32), sil_bot_fs=bot_fs.astype(np.float32),
         notch_hi=notch_hi.astype(np.float32), notch_lo=notch_lo.astype(np.float32),
         nsp_f=nsp_f.astype(np.int8), spans_f=np.roll(spans[::-1], -0, axis=0).astype(np.float32),
         nn_r=nn_r, nn_c=nn_c,
         s_fork=np.float32(s_fork / (Wm - 1)),
         eye=np.float32([eye_s, eye_z]),
         Hm=np.int32(Hm), Wm=np.int32(Wm), L=np.float32(L), H=np.float32(L * ASPECT))
print(json.dumps({
    'mask': [Hm, Wm], 'aspect': aspect,
    's_fork': float(s_fork / (Wm - 1)),
    'fork_cols_total': int((nsp_f >= 2).sum()), 'nose_run2': nose_run,
    'sil_top_min_row': float(top_fs.min()), 'sil_bot_max_row': float(bot_fs.max()),
    'head_col_h_px': [float(bot_fs[int(0.06 * Wm)] - top_fs[int(0.06 * Wm)]),
                      float(bot_fs[int(0.22 * Wm)] - top_fs[int(0.22 * Wm)])],
    'pec_box_mask_frac': float(frac), 'pec_box_mean_rgb': pc.round(1).tolist(),
    'eye_u': eyec, 'eye_v': eyerv, 'eye_s': float(eye_s), 'eye_z': float(eye_z),
    'png': [pw, ph], 'target_frac': float(target.mean()),
}, indent=1))
