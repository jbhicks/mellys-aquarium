# PROVENANCE (archived 2026-11-27, MOORISH-IDOL-T04 recipe preservation task):
# Copy of the pre-pass (analysis tables) script used for the moorish idol t04 early-proof arc, from
# /tmp/opencode/moorish-t04/. Adapted from the archived Achilles t04 recipe
# (tools/fish-3d/rebuild/achilles_t04/): same shell/cap/UV-snap machinery, ALL
# species tables derived fresh from the moorish v2 loft NPZ + live
# moorish_idol_v3.glb (no Achilles constants). Verified against candidate GLB
# tools/fish-3d/build/gltf/moorish_idol_t04.glb md5 5bf2b13a7a005bc69647de93d5eeb2047cd1
# (topology gate PASS; early proof REJECTED: belly sliver + pectoral dark spike
# remain — see REPORT.md; one-correction cap consumed).
# Inputs: tools/fish-3d/build/skins/moorish_idol_v2_skin.loft.npz (aligned
# geometry/skin) + moorish_idol_v2_skin.png; v3 embedded texture = tone ref only.
#!/usr/bin/env python3
"""prep_t04.py — MOORISH IDOL t04 pre-pass (adapted from the archived Achilles
t04 recipe: tools/fish-3d/rebuild/achilles_t04/prep_t04.py; derived tables, not
sed edits).

Inputs (orchestrator ruling 2026-11-27):
  loft NPZ  tools/fish-3d/build/skins/moorish_idol_v2_skin.loft.npz
            aligned geometry/skin input: mask 695x886 nose RIGHT, aspect 0.7844
  live GLB  tools/fish-3d/build/gltf/moorish_idol_v3.glb — nose +Z,
            COLOR_0=(fin-flag, s); supplies half-thickness hx(s), pectoral
            placement. (v3 embedded texture = tone reference only.)
Tang-only head warp intentionally skipped. Facing = hue-geometry precedent
(pilot/archive/moorish_nose_wide.py): saturated orange must sit nose-right.
Writes t04_pre.npz + prep_report.json. Run: repo .venv python (numpy/scipy/PIL).
"""
import json
import struct
import numpy as np
from scipy import ndimage

ROOT = '/home/josh/mellys-aquarium'
NPZ = ROOT + '/tools/fish-3d/build/skins/moorish_idol_v2_skin.loft.npz'
GLB = ROOT + '/tools/fish-3d/build/gltf/moorish_idol_v3.glb'
OUT = '/tmp/opencode/moorish-t04/t04_pre.npz'
L = 1.0
ASPECT = 0.7844243792325056

d = np.load(NPZ)
mask = d['mask'].astype(bool)
assert (float(d['aspect']), str(d['nose']), mask.shape) == (ASPECT, 'right', (695, 886))
Hm, Wm = mask.shape
filled = ndimage.binary_fill_holes(mask)

def col_spans(mcol):
    out = []; r = 0
    while r < len(mcol):
        if mcol[r]:
            r0 = r
            while r < len(mcol) and mcol[r]: r += 1
            if r - r0 >= 2: out.append((r0, r - 1))
        else: r += 1
    return out

top_big = np.full(Wm, np.nan); bot_big = np.full(Wm, np.nan)
out_top = np.full(Wm, np.nan); out_bot = np.full(Wm, np.nan)
for c in range(Wm):
    sp = col_spans(filled[:, c])
    if not sp: continue
    big = max(sp, key=lambda x: x[1] - x[0])
    top_big[c], bot_big[c] = big[0], big[1]
    out_top[c], out_bot[c] = sp[0][0], sp[-1][1]

def fillnan(a):
    ok = ~np.isnan(a)
    return np.interp(np.arange(len(a)), np.nonzero(ok)[0], a[ok])

k = 12
_g = np.exp(-0.5 * (np.arange(-3 * k, 3 * k + 1) / 3.0) ** 2); _g /= _g.sum()
def gsm(a):
    p = 3 * k
    return np.convolve(np.concatenate([np.full(p, a[0]), a, np.full(p, a[-1])]), _g, 'valid')[:len(a)]

top_big_s = gsm(fillnan(top_big[::-1]))       # flipped frame: index = s*(Wm-1)
bot_big_s = gsm(fillnan(bot_big[::-1]))
out_top_s = gsm(fillnan(out_top[::-1]))
out_bot_s = gsm(fillnan(out_bot[::-1]))
sg = np.arange(Wm) / (Wm - 1.0)

# ---- trailing dorsal filament: thin span with >=3px gap ABOVE the big span,
# restricted to the rear (s>0.55) where it is the streamer, not jaw slivers ----
fil_t = np.full(Wm, np.nan); fil_b = np.full(Wm, np.nan)
for c in range(Wm):
    if (1 - c / (Wm - 1.0)) < 0.55: continue          # s<0.55 near nose: skip
    sp = col_spans(filled[:, c])
    if len(sp) < 2: continue
    big = max(sp, key=lambda x: x[1] - x[0])
    above = [x for x in sp if big[0] - x[1] >= 3 and (x[1] - x[0]) <= 16]
    if above:
        t = max(above, key=lambda x: x[1])
        fil_t[c], fil_b[c] = t[0], t[1]
fil_ok = ~np.isnan(fil_t)
fil_s = np.nonzero(fil_ok[::-1])[0]
fil_t_s = gsm(fillnan(np.where(fil_ok, fil_t, np.nan)[::-1]))
fil_b_s = gsm(fillnan(np.where(fil_ok, fil_b, np.nan)[::-1]))

# ---- caudal forensics: largest-span envelope in the tail quarter -------------
caud_top = np.full(Wm, np.nan); caud_bot = np.full(Wm, np.nan)
for c in range(Wm):
    if (1 - c / (Wm - 1.0)) < 0.78: continue
    sp = col_spans(filled[:, c])
    if sp:
        big = max(sp, key=lambda x: x[1] - x[0])
        caud_top[c], caud_bot[c] = big[0], big[1]
ca_ok = ~np.isnan(caud_top)
ca_s = np.nonzero(ca_ok[::-1])[0] / (Wm - 1.0)

# ---- UV snap: >=2px inside opaque (same law as the archived recipe) ----------
edt = ndimage.distance_transform_edt(filled)
target = filled & (edt >= 2.0)
nn = ndimage.distance_transform_edt(~target, return_distances=False, return_indices=True)
nn_r, nn_c = nn[0].astype(np.int32), nn[1].astype(np.int32)

# ---- v3 GLB tables (pure-struct parse, like the topology probe) --------------
COMP = {5126: '<f4', 5125: '<u4', 5123: '<u2', 5122: '<i2', 5121: '<u1', 5120: '<i1'}
raw = open(GLB, 'rb').read(); off = 12; gj = None; braw = None
while off < len(raw):
    clen, ctype = struct.unpack('<II', raw[off:off + 8]); ch = raw[off + 8:off + 8 + clen]
    if ctype == 0x4E4F534A: gj = json.loads(ch)
    elif ctype == 0x004E4942: braw = ch
    off += 8 + clen
def acc(i):
    a = gj['accessors'][i]; bv = gj['bufferViews'][a['bufferView']]
    nc = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]
    dt = np.dtype(COMP[a['componentType']])
    o = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    out = np.frombuffer(braw, dtype=np.dtype((dt, nc)), count=a['count'], offset=o).astype(np.float64)
    return out / np.iinfo(dt).max if (a.get('normalized') and dt.kind in 'iu') else out
pr = gj['meshes'][0]['primitives'][0]
pos = acc(pr['attributes']['POSITION']); c0 = acc(pr['attributes']['COLOR_0'])
s_v3 = (pos[:, 2].max() - pos[:, 2]) / np.ptp(pos[:, 2])          # nose +Z
assert np.corrcoef(s_v3, c0[:, 1])[0, 1] > 0.999, 'v3 COLOR_0 green is not s'
finf = c0[:, 0] > 0.5
NB = 48
bi = np.clip((s_v3 * NB).astype(int), 0, NB - 1)
hx = np.full(NB, np.nan)
for q in range(NB):
    m = (bi == q) & ~finf
    if m.sum() > 150:
        hx[q] = np.percentile(np.abs(pos[m, 0]), 97)
hx = np.maximum(fillnan(hx), 0.015)
pec = finf & (np.abs(pos[:, 0]) > 0.11) & (s_v3 > 0.10) & (s_v3 < 0.55) & (pos[:, 1] < 0.05)
pec_c = [float(np.median(s_v3[pec])), float(np.median(pos[pec, 1])),
         float(np.percentile(np.abs(pos[pec, 0]), 92))] if pec.sum() > 500 else [0.33, -0.03, 0.18]
z_v3_full = [float(pos[:, 1].min()), float(pos[:, 1].max())]

# ---- facing: nose end tapers to a thin snout, tail end spans the big caudal
# fan. Geometric law in the hue-geometry spirit of pilot/archive/moorish_nose_wide.py
# (warm-hue centroids are confounded here by the yellow flank band + orange
# pelvic; recorded as reference). -----------------------------------------------
crop = d['crop'].astype(float)
r_, b_ = crop[..., 0], crop[..., 2]
sat = ((r_ - b_) > 70) & (r_ > 140)
cols = np.arange(Wm)[None, :]
snout_w = int((sat & (cols > 0.82 * Wm)).sum())
tail_w = int((sat & (cols < 0.18 * Wm)).sum())
def _spread(c0, c1):
    tops, bots = [], []
    for c in range(c0, c1, 20):
        rows = np.nonzero(filled[:, c])[0]
        if len(rows): tops.append(rows.min()); bots.append(rows.max())
    return float(np.median(np.array(bots) - np.array(tops)))
spread_tail_end = _spread(0, int(0.18 * Wm))
spread_snout_end = _spread(int(0.82 * Wm), Wm)
facing_ok = spread_tail_end > 2.0 * spread_snout_end

lum = 0.2126 * crop[..., 0] + 0.7152 * crop[..., 1] + 0.0722 * crop[..., 2]
# skin-frame z origin: mid of mask rows at the mid-body column (s=0.5). The PNG
# crop is packed around the fins, not z-centered on the body axis -> UV v law.
_c5 = int(round(0.5 * (Wm - 1)))
_rows5 = np.nonzero(filled[:, _c5])[0]
Z0 = float(L * ASPECT / 2.0 - (_rows5.mean() + 0.5) / Hm * (L * ASPECT)) if len(_rows5) else 0.0
def sil_h(q):
    return round(float(np.interp(q, sg, bot_big_s - top_big_s) / Hm), 3)
report = {
    'species': 'moorish_idol', 'mask': [Hm, Wm], 'aspect': ASPECT, 'nose': 'right',
    'L': L, 'H': L * ASPECT,
    'sil_h_at_s': {str(q): sil_h(q) for q in (0.1, 0.3, 0.5, 0.7, 0.76)},
    'filament_s_range': [round(float(ca_s.min() if False else fil_s.min() / (Wm - 1)), 3),
                         round(float(fil_s.max() / (Wm - 1)), 3)],
    'filament_thk_px_med': round(float(np.median(fil_b[fil_ok] - fil_t[fil_ok] + 1)), 1),
    'caudal_s_range': [round(float(ca_s.min()), 3), round(float(ca_s.max()), 3)],
    'v3': {'verts': int(len(pos)), 'fin_frac': round(float(finf.mean()), 3),
           'z_full': [round(z, 3) for z in z_v3_full],
           'hx_at_s': {str(q): round(float(np.interp(q, (np.arange(NB) + 0.5) / NB, hx)), 3)
                       for q in (0.15, 0.3, 0.45, 0.6, 0.75)},
           'pec_centroid_s_z_xtip': [round(x, 3) for x in pec_c]},
    'facing': {'spread_tail_end_px': spread_tail_end, 'spread_snout_end_px': spread_snout_end,
               'warm_px_snout_window': snout_w, 'warm_px_tail_window': tail_w,
               'nose_right_confirmed': bool(facing_ok)},
    'ink_median_masked': round(float(np.median(lum[filled])), 1),
    'target_frac': round(float(target.mean()), 4)}
assert facing_ok, 'facing check failed: saturated orange not nose-right %r' % report['facing']

np.savez(OUT, filled=filled.astype(np.uint8), nn_r=nn_r, nn_c=nn_c,
         top_big_s=top_big_s.astype(np.float32), bot_big_s=bot_big_s.astype(np.float32),
         out_top_s=out_top_s.astype(np.float32), out_bot_s=out_bot_s.astype(np.float32),
         fil_t_s=fil_t_s.astype(np.float32), fil_b_s=fil_b_s.astype(np.float32),
         caud_top=gsm(fillnan(np.where(ca_ok, caud_top, np.nan)[::-1])).astype(np.float32),
         caud_bot=gsm(fillnan(np.where(ca_ok, caud_bot, np.nan)[::-1])).astype(np.float32),
         hx=hx.astype(np.float32), hx_g=((np.arange(NB) + 0.5) / NB).astype(np.float32),
         pec_c=np.float32(pec_c),
         Hm=np.int32(Hm), Wm=np.int32(Wm), L=np.float32(L), H=np.float32(L * ASPECT))
print(json.dumps(report, indent=1))
json.dump(report, open('/tmp/opencode/moorish-t04/prep_report.json', 'w'), indent=1)
print('PREP DONE')
