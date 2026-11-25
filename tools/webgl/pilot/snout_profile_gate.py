"""snout_profile_gate.py - generalized head/snout fidelity gate for GLB species.

THE LAW (approved 2026-11-14, yellow_tang snout review):
  A. profile: the model's broadside silhouette column height at f in
     {6,10,15,22}% of body length behind the nose tip must sit within
     [0.7, 1.3] x the segmented source photo's column height at the SAME f.
     An f-point whose photo column is below 3% of length (open mouth notch,
     translucent fin sliver) is dropped as unreliable; at least 3 must score.
  B. convexity: the head's smoothed dorsal curve must not dip more (below its
     own running maximum, head-only f in [0.02,0.20]) than the photo's dorsal
     curve does, +0.015*L margin - the "horn with a dip behind it" signature.
  C. closed face: head-on projection of the front 30% must have <= 3% void
     inside its hull (the pancake-canyon law, same as turn_check).
  D-G. FACE LAWS (added 2026-11-15 whole-head diagnosis, yellow_tang negative
     control = the shipped v0.25.21 morph must FAIL D/E/F until morph v2):
     D tip-flatness: tip column height H(f~0.005)/Lb <= FACE['tip_max']
       (photo 0.026, humuhumu 0.020; shipped tang 0.057 = blunt wall).
     E eye: painted-eye core (dark skin patch, both flanks) center f must sit
       within FACE['eyef_tol'] of the photo pupil f, and core/photo extent
       ratio <= FACE['eyesize_max'] (the v0.25.21 morph pushed the eye 0.04 L
       forward and stretched it +18% - neither is visible to laws A-C).
     F mouth cleft: mid-sagittal vertical void between snout tab and jaw, f in
       [0.02,0.08], <= FACE['void_max']. In the SIDE silhouette the cheeks fill
       this (union-over-x is solid), so it is NOT a visible open mouth; it is
       the anatomical cleft the v0.25.21 morph deepened +37% (source 0.081 ->
       shipped 0.111) when vo pinned at its floor and pushed the jaw down.
       The photo is a flat mask (always solid) so this is a 3D-only guard law:
       v2 must not deepen the source sculpt's own cleft. Threshold sits above
       the source value (0.09) and below the shipped value (0.111).
     G head GM: geometric mean of H_model/H_photo over f in [0.015,0.25]
       >= FACE['gm_min'] (keeps a head fix from re-thinning mid-head).
     H silhouette judder (added 2026-11-15, moorish head diagnosis): max
       |second difference| of the broadside column height H(f) over the snout
       window f in [0.005,0.15] (bin width 0.000375, >=4 verts/bin,
       differenced between consecutive occupied columns) <= FACE['judder_max'].
       Laws
       A-G are ratio/mean measures and are blind to a stepped outline; the
       moorish wall at f=0.145 and its snout-tip prongs read 0.043 here
       against the shipped tang's 0.012 (the gate also prints the full-head
       f<=0.25 read as info: shipped tang 0.0325 - a real forehead step that
       law H catches ahead of the queued tang head loft). Species with no
       measurable eye
       (moorish: pupil inside the black band) get an H-only FACE entry.
     I rim color (added 2026-11-15, moorish face re-projection round): for
      each mid-sagittal model rim sample (f 0.005..0.12) the GLB texture a few
      texels INSIDE the model rim (located through the GLB's fitted planar UV
      affine) must match the prep skin a few px INSIDE the animal's leveled
      mask rim at the same u, within an RGB distance limit, on
      >= 1-FACE['land_max'] of samples. Catches the class A-H are blind to:
      geometry right, FACE content printed off the sculpt's own mouth. Needs
      the loft sidecar (skin png + .loft.npz); missing sidecar = blocker fail.
     Species without a FACE entry skip D-I (reported face='n/a'), so the
     fleet default behaviour is byte-identical.

METHOD. At rest pose (uAmp=0) the rendered broadside silhouette equals the
orthographic (axis -> height) vertex-column envelope, so the model side is
measured analytically from the GLB - no browser, reproducible anywhere.
The photo side is segmented from the studio background (border-color
distance), largest component; nose end = the end whose 3%-of-length column
is thinner (snout tapers, caudal membrane is broad). Body axis = longest
extent; height axis = second extent.

KNOWN LIMITS (report honestly, do not hide):
  * a photo that is not a true broadside (yaw/pitch) foreshortens L mildly
    and skews the dorsal/ventral split against the fitted axis line; law A
    (total column H) is robust, law B compares model slope-growth against
    the SAME photo so the comparison stays fair, but the absolute f-scale
    of a pitched photo is what it is.
  * translucent/dark fins near the background may segment short.
  * species without a COLOR_0 integer s-channel fall back to the thickness
    law for nose orientation and the method is reported per species.

Negative control: the current (un-morphed) yellow_tang must FAIL law A.
Usage:
  python snout_profile_gate.py                  # all default species
  python snout_profile_gate.py yellow_tang moorish
  python snout_profile_gate.py --glb name=path  (extra/override GLB files)
  python snout_profile_gate.py --report         # informational: law FAILs are
    reported but not blocking (for check_all's quick suite, which must stay
    green while the designed negative controls below are outstanding). A
    harness error (missing GLB, segmentation crash) still exits 1.
Exit 0 iff every run species passes all laws (or --report and no errors).
"""
import argparse
import io
import json
import os
import struct
import sys

import numpy as np
from PIL import Image

try:
    from scipy import ndimage
except ImportError:
    raise SystemExit("scipy required")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
GLB_DIR = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf')
PHOTO_DIR = os.path.join(ROOT, 'tools', 'fish-photo', 'src')

SPECIES = {
    # name: (glb path rel repo, photo file, photo nose side after inspection)
    # Orientation facts are data, verified per species 2026-11-14 by comparing
    # column-profile shape (head ramp-in vs caudal collapse) from BOTH ends
    # against the independently s-law-oriented model. 'auto' = the generic law.
    'yellow_tang': ('tools/fish-3d/build/gltf/yellow_tang.glb', 'yellow_tang.jpg', 'R'),
    # 2026-11-14 tang round: the thin-end auto law flips on these two - convict
    # has a tall protruding mouth tube, achilles a lunate tail whose fork reads
    # thin at 3%. Nose side visually verified (segmentation overlays, nose right).
    'convict_tang': ('tools/fish-3d/build/gltf/yellow_tang.glb', 'convict_tang.jpg', 'R'),
    'achilles_tang': ('tools/fish-3d/build/gltf/yellow_tang.glb', 'achilles_tang.jpg', 'R'),
    'yellow_tang_snoutv1': ('tools/fish-3d/build/gltf/yellow_tang_snoutv1.glb', 'yellow_tang.jpg', 'R'),
    'humuhumu': ('tools/fish-3d/build/gltf/humuhumu.glb', 'humuhumu.jpg', 'R'),
    'parrotfish': ('tools/fish-3d/build/gltf/parrotfish.glb', 'parrotfish.jpg', 'R'),
    'spotfin': ('tools/fish-3d/build/gltf/spotfin.glb', 'spotfin_butterflyfish.jpg', 'L'),
    'moorish': ('tools/fish-3d/build/gltf/moorish_idol.glb', 'moorish_idol.jpg', 'R'),
    'anthias': ('tools/fish-3d/build/gltf/anthias.glb', 'anthias.jpg', 'R'),
    'cleaner_wrasse': ('tools/fish-3d/build/gltf/cleaner_wrasse.glb', 'cleaner_wrasse.jpg', 'R'),
    'saddle_wrasse': ('tools/fish-3d/build/gltf/saddle_wrasse.glb', 'saddle_wrasse.jpg', 'R'),
    'ornate_butterfly': ('tools/fish-3d/build/gltf/ornate_butterfly.glb', 'ornate_butterfly.jpg', 'R'),
    'raccoon_butterfly': ('tools/fish-3d/build/gltf/raccoon_butterfly.glb', 'raccoon_butterfly.jpg', 'R'),
    'stripebelly_puffer': ('tools/fish-3d/build/gltf/stripebelly_puffer.glb', 'stripebelly_puffer.jpg', 'R'),
}
DEFAULT_SET = ['yellow_tang', 'yellow_tang_snoutv1', 'humuhumu', 'parrotfish',
               'spotfin', 'moorish', 'anthias', 'cleaner_wrasse', 'saddle_wrasse',
               'ornate_butterfly', 'raccoon_butterfly', 'stripebelly_puffer']
GATE_F = (0.06, 0.10, 0.15, 0.22)
LB_FRAC = 0.810          # peduncle convention: Lb = 0.810 * total length

# face-law data (measured 2026-11-15, tang whole-head diagnosis). Per species:
# uv_eye: (cx, cy, r) dark-core UV box in px on the EMBEDDED skin (1666x1114
# production resolution; scaled per file); photo_pupil_*: blob search params;
# bands: law thresholds. Values are the diagnosis measurements; the shipped
# yellow_tang GLB must FAIL D/E/F (negative control) and morph v2 must pass.
#
# uv_eye calibration round (2026-11-15, gate-only, no asset change):
#   EMBEDDED SKIN: largest dark blob = pupil+iris fused painted disc, centroid
#   (1389.9, 499.3), bbox 61x58 px, n~2800; centroid stable across luma 30-90
#   (core_luma=60 sits inside the plateau) -> box centre was already the painted
#   eye to 0.5 px; r 55->45 EXCLUDES the mouth-line blob at (1371,555) whose 13
#   dark verts the old box harvested (all other counts unchanged, 1827 vs 1840).
#   PHOTO (raw columns, fill-holes body mask): pupil disc largest blob at lum 80,
#   centroid (849,382) = 31x30 px, stable plateau lum 45-80 (photo_luma=80 ok);
#   raw column f 0.1751 -> pupil_f 0.2162 Lb, pupil_ext 0.0441. iris ring adds
#   ~30 px dia below/around (lum 95-110 blobs) and cannot be threshold-fused
#   symmetrically (lower arc shadows -> centroid drifts 20 px) - but it need not
#   be: the lum<60 texel subset on the mesh is the BLACK PUPIL (~40 px dia), so
#   BOTH sides measure pupil-only: ext reads 0.0456 shipped / 0.0436 on a
#   skin-identity mesh vs photo 0.0441 (ratio ~1.0, like-for-like, honest).
#   Honest bias: on a skin-anchored (identity) head the box core reads f=0.1998
#   (painted-eye texture anchor 0.2046 + forward vertex-density bias 0.0045):
#   |eye_f - pupil_f| = 0.0162 vs tol 0.015 -> E FAILS HONESTLY on this legacy
#   skin; the 0.0116 part is paint offset (eye baked too near the snout, same
#   defect the human sees), not fixable by geometry without stretching skin.
#   A rebake (rebake_fish_skin.py pose path) is what lets E pass. Do not widen
#   the band; a true iris-vs-iris extent law needs a two-region ring fit
#   (proposed, not calibrated, not added).
FACE = {
    'yellow_tang': dict(uv_eye=(1389.9, 499.3, 45.0), core_luma=60,
                        photo_luma=80, photo_band=(0.08, 0.32),
                        tip_max=0.040, eyef_tol=0.015, eyesize_max=1.80,
                        void_max=0.090, gm_min=0.90, judder_max=0.020),
    # moorish: eye sits inside the black band -> luma laws D-G cannot be
    # measured there; H+I entry (control: shipped moorish FAILS H 0.043,
    # tang passes at 0.012 with the identical measurement code). Law I sidecar:
    # regenerate with `python tools/fish-3d/prep_fish_skin.py
    # tools/fish-photo/src/moorish_idol.jpg tools/fish-3d/build/skins/
    # moorish_idol_skin.png` (2026-11-15 pose-sidecar prep). Separation
    # measured same day: shipped 0.72 / rebake candidate 0.20 mismatch.
    'moorish': dict(judder_max=0.020, land_max=0.45,
                    land=dict(skin='tools/fish-3d/build/skins/moorish_idol_skin.png')),
}



# ------------------------------------------------------------------ glb
def glb_positions(path):
    raw = open(path, 'rb').read()
    clen = struct.unpack('<I', raw[12:16])[0]
    j = json.loads(raw[20:20 + clen])
    bin0 = 28 + clen
    pts, svals, smode = [], [], None
    for m in j.get('models', j.get('meshes', [])):
        for pr in m['primitives']:
            a = j['accessors'][pr['attributes']['POSITION']]
            bv = j['bufferViews'][a['bufferView']]
            off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            assert a['componentType'] == 5126 and a['type'] == 'VEC3'
            pts.append(np.frombuffer(raw[off:off + a['count'] * 12], dtype=np.float32).reshape(a['count'], 3))
            if 'COLOR_0' in pr['attributes'] and smode is None:
                ac = j['accessors'][pr['attributes']['COLOR_0']]
                bc = j['bufferViews'][ac['bufferView']]
                oc = bin0 + bc.get('byteOffset', 0) + ac.get('byteOffset', 0)
                if ac['componentType'] in (5123, 5121):     # integer -> aFish s channel
                    dt = np.uint16 if ac['componentType'] == 5123 else np.uint8
                    nch = {'VEC4': 4, 'VEC3': 3}[ac['type']]
                    arr = np.frombuffer(raw[oc:oc + ac['count'] * nch * np.dtype(dt).itemsize],
                                        dtype=dt).reshape(ac['count'], nch)
                    svals.append(arr[:, 0].astype(np.float64) / np.iinfo(dt).max)
                    smode = 's-channel'
    p = np.vstack(pts) if len(pts) > 1 else pts[0]
    s = np.concatenate(svals) if svals else None
    return p, s, smode or 'none'


# ------------------------------------------------------------------ model side
NB = 120


def model_curves(p, s, smode):
    ext = np.ptp(p, axis=0)
    ax = int(np.argmax(ext))                       # body axis
    rest = [i for i in range(3) if i != ax]
    up = rest[0] if ext[rest[0]] >= ext[rest[1]] else rest[1]
    thk = [i for i in rest if i != up][0]
    z = p[:, ax].astype(np.float64)
    # nose end: s-channel low end; fallback: thicker 8-15% block (head is a body)
    f1 = np.percentile(z, [18, 27])
    f2 = np.percentile(z, [73, 82])
    lo_thk = np.ptp(p[(z >= f1[0]) & (z <= f1[1])][:, thk])
    hi_thk = np.ptp(p[(z >= f2[0]) & (z <= f2[1])][:, thk])
    if smode == 's-channel':
        nose_hi = np.mean(s[z >= np.percentile(z, 75)]) > np.mean(s[z <= np.percentile(z, 25)])
        nose_hi = not nose_hi                      # s low at nose
        method = 's-channel'
    else:
        nose_hi = hi_thk > lo_thk
        method = 'thickness'
    y = p[:, up].astype(np.float64)
    x = p[:, thk].astype(np.float64)
    zz = z if nose_hi else -z
    yy = y if nose_hi else y                        # up axis is sign-symmetric enough
    # head-on projection uses (thk, up) of front 30%
    L = zz.max() - zz.min()
    edges = np.linspace(zz.min(), zz.max(), NB + 1)
    idx = np.clip(np.digitize(zz, edges) - 1, 0, NB - 1)
    order = np.argsort(idx, kind='stable')
    si = idx[order]
    bnds = np.searchsorted(si, np.arange(NB + 1))
    ya = yy[order]
    D = np.full(NB, np.nan)
    V = np.full(NB, np.nan)
    for b in range(NB):
        a, c = bnds[b], bnds[b + 1]
        if c - a >= 3:
            D[b] = ya[a:c].max()
            V[b] = ya[a:c].min()
    ok = ~np.isnan(D)
    fb = (NB - 0.5 - np.arange(NB)) / NB
    H = D - V
    # axis line fit through deep midline
    axsel = ok & (fb >= 0.26) & (fb <= 0.60)
    pa = np.polyfit(fb[axsel], (0.5 * (D + V))[axsel], 1)
    Dout = (D - np.polyval(pa, fb)) / L
    Vout = (np.polyval(pa, fb) - V) / L
    # head-on canyon (front 30%)
    m30 = zz > zz.max() - 0.30 * L
    gsz = 60
    gx = np.clip(((x[m30] - x[m30].min()) / max(1e-6, np.ptp(x[m30])) * (gsz - 1)).astype(int), 0, gsz - 1)
    gy = np.clip(((yy[m30] - yy[m30].min()) / max(1e-6, np.ptp(yy[m30])) * (gsz - 1)).astype(int), 0, gsz - 1)
    gr = np.zeros((gsz, gsz), bool)
    gr[gy, gx] = True
    closed = ndimage.binary_closing(gr, structure=np.ones((3, 3), bool))
    hull = ndimage.binary_fill_holes(closed)
    void = (hull & ~closed).sum() / max(1, hull.sum())
    return dict(fb=fb, H=H / L, D=Dout, V=Vout, ok=ok, L=L, method=method,
                canyon=float(void), axis=ax, up=up, zz=zz, thk=thk, D_raw=D, V_raw=V)


def at_f(cur, f, key='H'):
    a = cur[key][cur['ok']]
    fb = cur['fb'][cur['ok']]
    i = np.argmin(np.abs(fb - f))
    return float(a[i])


# ------------------------------------------------------------------ face laws
def glb_rgb(path):
    """Embedded GLB texture as float RGB [H,W,3]."""
    raw = open(path, 'rb').read()
    clen = struct.unpack('<I', raw[12:16])[0]
    j = json.loads(raw[20:20 + clen]); bin0 = 28 + clen
    bv = j['bufferViews'][j['images'][0]['bufferView']]
    off = bin0 + bv.get('byteOffset', 0)
    return np.asarray(Image.open(io.BytesIO(raw[off:off + bv['byteLength']]))
                      .convert('RGB')).astype(float)


def face_land_law(p, cur, glb, skin_png, dthr=90.0, kdepth=6, fmax=0.12):
    """Law I (added 2026-11-15, moorish face re-projection round): rim-band
    COLOR agreement. For each mid-sagittal model rim point (D/V, f 0.005..fmax)
    compare the GLB texture a few texels INSIDE the model rim (located through
    the GLB's own fitted UV affine) against the prep skin a few px INSIDE the
    animal's leveled-mask rim at the same u. A pose-registered bake matches; the
    moorish's shipped planar bake carries face content 60-80 px off the sculpt
    snout and mismatches. Needs the loft sidecar (<skin>.png + .loft.npz);
    without it the law is unmeasurable -> blocker, never a silent green.
    Returns (mismatch_frac, n) or None."""
    npz = skin_png.replace('.png', '.loft.npz')
    if not (os.path.isfile(skin_png) and os.path.isfile(npz)):
        return None
    mask = np.load(npz)['mask'].astype(bool)
    chh, cww = mask.shape
    skin = np.asarray(Image.open(skin_png).convert('RGB')).astype(float)
    ksh, ksw = skin.shape[:2]
    uv, _ = glb_face(glb)
    if uv is None:
        return None
    za = cur['zz']                                   # nose-high axis column
    ya = p[:, cur['up']].astype(float)
    thk = p[:, cur['thk']].astype(float)
    L = np.ptp(za)
    tip = za.max()
    f = (tip - za) / L
    Az, A0 = np.polyfit(za, uv[:, 0], 1)
    By, B0 = np.polyfit(ya, uv[:, 1], 1)
    slab = np.abs(thk - np.median(thk)) < 0.02 * L
    T = glb_rgb(glb)
    SH2, SW2 = T.shape[:2]
    n = miss = 0
    for fq in np.arange(0.005, fmax + 1e-9, 0.005):
        m = slab & (f > fq - 0.004) & (f < fq + 0.004)
        if m.sum() < 6:
            continue
        yq = ya[m]
        u = Az * (tip - fq * L) + A0
        col = int(round(u * SW2))
        if not 0 <= col < SW2:
            continue
        mc = int(round(min(max(u, 0.0), 1.0) * cww))
        rows = np.where(mask[:, mc])[0]
        if len(rows) < 8:
            continue
        vD, vV = By * yq.min() + B0, By * yq.max() + B0
        vmid = 0.5 * (vD + vV)
        for vm, mr in ((vD, rows.min()), (vV, rows.max())):
            row = int(round(vm * SH2))
            if not kdepth + 2 <= row < SH2 - kdepth - 2:
                continue
            st = -1 if vm > vmid else 1
            band_t = T[row + st * np.arange(2, kdepth + 2), col].mean(0)
            srow = int(round(mr / chh * ksh))
            sc = int(round(min(max(u, 0.0), 1.0) * ksw))
            ss = 1 if mr == rows.min() else -1
            band_s = skin[srow + ss * np.arange(2, kdepth + 2), sc].mean(0)
            n += 1
            miss += np.linalg.norm(band_t - band_s) > dthr
    return (miss / n, n) if n >= 12 else None


def glb_face(path):
    """(uv [N,2], skin luma uint8 [H,W]) from the same GLB; raise if absent."""
    raw = open(path, 'rb').read()
    clen = struct.unpack('<I', raw[12:16])[0]
    j = json.loads(raw[20:20 + clen]); bin0 = 28 + clen
    uvs = []
    for m in j.get('models', j.get('meshes', [])):
        for pr in m['primitives']:
            if 'TEXCOORD_0' not in pr['attributes']:
                return None, None
            a = j['accessors'][pr['attributes']['TEXCOORD_0']]
            bv = j['bufferViews'][a['bufferView']]
            off = bin0 + bv.get('byteOffset', 0) + a.get('byteOffset', 0)
            assert a['componentType'] == 5126 and a['type'] == 'VEC2'
            uvs.append(np.frombuffer(raw[off:off + a['count'] * 8], dtype=np.float32).reshape(a['count'], 2))
    uv = np.vstack(uvs) if len(uvs) > 1 else uvs[0]
    img_bv = None
    for im in j.get('images', []):
        if 'bufferView' in im:
            img_bv = j['bufferViews'][im['bufferView']]
            break
    if img_bv is None:
        return uv, None
    off = bin0 + img_bv.get('byteOffset', 0)
    png = raw[off:off + img_bv['byteLength']]
    luma = np.asarray(Image.open(io.BytesIO(png)).convert('L'))
    return uv, luma


def model_eye(p, uv, luma, eye_box, core_luma):
    """Dark painted-eye core, both flanks: (f, vertical extent)/Lb."""
    if uv is None or luma is None:
        return None
    SH, SW = luma.shape
    cx, cy, r = eye_box
    cx, cy, r = cx * SW / 1666.0, cy * SH / 1114.0, r * SW / 1666.0
    ax = int(np.argmax(np.ptp(p, axis=0)))
    tip = p[:, ax].max()
    Lb = LB_FRAC * np.ptp(p[:, ax])
    up = [i for i in range(3) if i != ax]
    up = up[0] if np.ptp(p[:, up[0]]) >= np.ptp(p[:, up[1]]) else up[1]
    upx = uv[:, 0] * SW; vpx = (1.0 - uv[:, 1]) * SH
    box = (np.abs(upx - cx) < r) & (np.abs(vpx - cy) < r)
    sel = np.where(box)[0]
    if len(sel) < 30:
        return None
    core = sel[luma[np.clip(vpx[sel].astype(int), 0, SH - 1),
                    np.clip(upx[sel].astype(int), 0, SW - 1)] < core_luma]
    if len(core) < 30:
        return None
    pe = p[core]
    return dict(f=float((tip - pe[:, ax].mean()) / Lb),
                ext=float(np.ptp(pe[:, up])) / Lb, n=int(len(core)))


def model_void(p, cur, frange=(0.02, 0.08), step=0.01):
    """Largest mid-sagittal vertical void (open mouth cleft) over f in frange."""
    zz, L, thk = cur['zz'], cur['L'], cur['thk']
    x = p[:, thk]
    tipz, zb = zz.max(), zz.min()
    xmid = np.median(x)
    slab = np.abs(x - xmid) < 0.014 * L
    best = 0.0
    fq = frange[0]
    while fq <= frange[1] + 1e-9:
        m = slab & (zz > tipz - (fq + step / 2) * L) & (zz < tipz - (fq - step / 2) * L)
        ys = np.sort(p[m, cur['up']])
        if len(ys) >= 12:
            d = np.diff(ys)
            if len(d) and d.max() > best:
                best = float(d.max())
        fq += step
    return best / (LB_FRAC * L)


def model_judder(p, cur, fmax=0.25, binw=0.000375):
    """Law H: max |second difference| of the broadside column height H(f) over
    the head, between CONSECUTIVE OCCUPIED columns (mesh sampling may not fill
    every micro-bin on scan-derived meshes). Fixed bin width 0.000375 over
    [0, fmax] (667 bins at the full 0.25 window). A stepped wall or prong edge
    shows as a |d2H| spike that the ratio laws A-G cannot see."""
    nf = int(round(fmax / binw))
    zz, L, up = cur['zz'], cur['L'], cur['up']
    f = (zz.max() - zz) / L
    m = f <= fmax
    bi = np.clip((f[m] / fmax * nf).astype(int), 0, nf - 1)
    y = p[m, up].astype(np.float64)
    top = np.full(nf, -np.inf)
    bot = np.full(nf, np.inf)
    cnt = np.bincount(bi, minlength=nf)
    np.maximum.at(top, bi, y)
    np.minimum.at(bot, bi, y)
    idx = np.where(cnt >= 4)[0]
    if len(idx) < 30:
        return None
    Hs = (top[idx] - bot[idx]) / L
    d2 = Hs[:-2] - 2.0 * Hs[1:-1] + Hs[2:]
    return float(np.abs(d2).max())


def head_gm(cur, ph):
    """Geometric mean of model/photo column-height ratio over f 0.015..0.25.
    Both sides in total-length units (scale cancels)."""
    rs = []
    for fv in np.arange(0.015, 0.2501, 0.005):
        ph_h = photo_at(ph, fv)
        if ph_h >= 0.02:      # drop unsegmented notch columns (photo total-len units)
            rs.append(at_f(cur, fv) / max(1e-6, ph_h))
    if len(rs) < 20:
        return None
    return float(np.exp(np.mean(np.log(np.array(rs)))))



def dorsal_dip(D, fb, ok):
    """Concavity check, 'dip behind a bump': head-only range f in [0.02,0.20];
    the drop (normalized by L) of the smoothed dorsal curve below its own
    running maximum. A snout that humps then necks down before the forehead
    (the horn-plus-scoop signature) scores positive; a monotone rising head
    scores ~0. Reported against the SAME photo's dip so the law is a
    comparison, not an absolute."""
    m = ok & (fb >= 0.02) & (fb <= 0.20)
    fs, ds = fb[m], D[m]
    order = np.argsort(fs)
    fs, ds = fs[order], ds[order]          # ascending f (tip -> back)
    if len(fs) < 10:
        return 0.0
    k = np.ones(5) / 5
    dsm = np.convolve(np.pad(ds, 2, mode='edge'), k, 'same')
    L = 1.0  # D already normalized by L
    return float(np.max(np.maximum.accumulate(dsm) - dsm))


# ------------------------------------------------------------------ photo side
def photo_curves(path, prefer='auto', pupil=None):
    im = np.asarray(Image.open(path).convert('RGB')).astype(int)
    lum = im.mean(-1)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    border = np.median(np.concatenate([im[0, ::7], im[-1, ::7], im[::7, 0], im[::7, -1]]), axis=0)
    d = np.sqrt(((im - border) ** 2).sum(-1))
    body = d > 60
    lab, n = ndimage.label(body)
    if n == 0 or body.sum() < 500:
        return None
    body = lab == (np.argmax(ndimage.sum(body, lab, range(1, n + 1))) + 1)
    ys, xs = np.where(body)
    x0, x1 = xs.min(), xs.max()
    Lp = x1 - x0
    def colh(side, f):
        xc = int(x1 - f * Lp) if side == 'R' else int(x0 + f * Lp)
        return body[:, max(0, min(body.shape[1] - 1, xc))].sum()
    auto_right = colh('R', 0.03) < colh('L', 0.03)
    nose_right = auto_right if prefer == 'auto' else (prefer == 'R')
    fsg = np.arange(0.005, 0.601, 0.005)
    tops, bots = [], []
    for fv in fsg:
        xc = int(round(x1 - fv * Lp)) if nose_right else int(round(x0 + fv * Lp))
        xc = max(0, min(body.shape[1] - 1, xc))
        col = np.where(body[:, xc])[0]
        if len(col) < 2:
            col = np.where(body[:, max(0, xc - 2):xc + 3].any(axis=1))[0]
        tops.append(col.min() if len(col) else np.nan)
        bots.append(col.max() if len(col) else np.nan)
    tops, bots = np.array(tops, float), np.array(bots, float)
    mids = 0.5 * (tops + bots)
    a2 = (fsg >= 0.26) & (fsg <= 0.60) & ~np.isnan(mids)
    pa = np.polyfit(fsg[a2], mids[a2], 1)
    axg = np.polyval(pa, fsg)
    H = (bots - tops) / Lp
    D = (axg - tops) / Lp
    V = (bots - axg) / Lp
    out = dict(f=fsg, H=H, D=D, V=V, nose_right=bool(nose_right), Lp=int(Lp),
               auto_nose_right=bool(auto_right))
    # pupil blob for the FACE eye laws: darkest compact blob in the head band,
    # inside the (hole-filled) body; f and extent in Lb units
    if pupil:
        pl, (blo, bhi) = pupil
        from scipy.ndimage import binary_fill_holes
        bd = binary_fill_holes(body)
        xa = int(x1 - bhi * Lp) if nose_right else int(x0 + blo * Lp)
        xb = int(x1 - blo * Lp) if nose_right else int(x0 + bhi * Lp)
        xa, xb = max(0, xa), min(im.shape[1], xb)
        band = np.full(im.shape[:2], np.inf)
        band[:, xa:xb] = lum[:, xa:xb]
        pm = (band < pl) & bd
        lab2, n2 = ndimage.label(pm)
        if n2:
            szs = ndimage.sum(pm, lab2, range(1, n2 + 1))
            pm = lab2 == (int(np.argmax(szs)) + 1)
            pys, pxs = np.where(pm)
            if len(pys) >= 20:
                out['pupil'] = dict(f=float((x1 - pxs.mean()) / Lp / LB_FRAC) if nose_right
                                    else float((pxs.mean() - x0) / Lp / LB_FRAC),
                                    ext=float(np.ptp(pys) + 1) / (Lp * LB_FRAC),
                                    n_px=int(len(pys)))
    return out


def photo_at(ph, f, key='H'):
    i = np.argmin(np.abs(ph['f'] - f))
    return float(ph[key][i])


# ------------------------------------------------------------------ run
def run(name, verbose=True):
    glb_rel, photo, prefer = SPECIES[name]
    glb = glb_rel if os.path.isabs(glb_rel) else os.path.join(ROOT, glb_rel.replace('/', os.sep))
    if not os.path.exists(glb):
        return {'species': name, 'error': 'glb missing ' + glb_rel}
    p, s, smode = glb_positions(glb)
    cur = model_curves(p, s, smode)
    ph = photo_curves(os.path.join(PHOTO_DIR, photo), prefer=prefer,
                      pupil=(FACE[name]['photo_luma'], FACE[name]['photo_band'])
                      if 'photo_luma' in FACE.get(name, {}) else None)
    if ph is None:
        return {'species': name, 'error': 'photo segmentation failed'}
    ratios, valid = {}, {}
    for f in GATE_F:
        ph_h = photo_at(ph, f)
        valid[f] = ph_h >= 0.03          # guard: unsegmented mouth notch / fin sliver
        ratios[f] = at_f(cur, f) / max(1e-6, ph_h)
    lawA = all(0.7 <= ratios[f] <= 1.3 for f in GATE_F if valid[f]) and sum(valid.values()) >= 3
    md = dorsal_dip(cur['D'], cur['fb'], cur['ok'])
    pd = dorsal_dip(ph['D'], ph['f'], np.isfinite(ph['D']))
    lawB = md <= pd + 0.015             # model must not scoop deeper than the animal does
    lawC = cur['canyon'] <= 0.03
    res = dict(species=name, nose_method=cur['method'], canyon=round(cur['canyon'], 3),
               photo_nose=('R' if ph['nose_right'] else 'L'),
               photo_nose_auto=('R' if ph['auto_nose_right'] else 'L'),
               orient_mismatch=(prefer != 'auto' and prefer != ('R' if ph['auto_nose_right'] else 'L')),
               dip_model=round(md, 4), dip_photo=round(pd, 4),
               lawA_valid_f=[f for f in GATE_F if valid[f]],
               ratios={('f%d%%' % round(f * 100)): round(ratios[f], 3) for f in GATE_F},
               lawA_profile=bool(lawA), lawB_convex=bool(lawB), lawC_closed=bool(lawC),
               pass_all=bool(lawA and lawB and lawC))
    face = FACE.get(name)
    face_res = None
    if face is not None:
        all_ok = lawA and lawB and lawC
        face_res = {}
        if 'tip_max' in face:                       # laws D-G (need FACE skin/pupil data)
            FACE_CORE_LUMA = face['core_luma']
            uv, luma = glb_face(glb)
            eye = model_eye(p, uv, luma, face['uv_eye'], FACE_CORE_LUMA)
            tip_h = at_f(cur, 0.005) / LB_FRAC
            void = model_void(p, cur)
            gm = head_gm(cur, ph)
            lawD = tip_h <= face['tip_max']
            lawF = void <= face['void_max']
            lawG = gm is not None and gm >= face['gm_min']
            if eye and 'pupil' in ph:
                lawE = (abs(eye['f'] - ph['pupil']['f']) <= face['eyef_tol']
                        and eye['ext'] / max(1e-6, ph['pupil']['ext']) <= face['eyesize_max'])
            else:
                lawE = False      # unmeasurable eye = blocker, never silent green
            face_res.update(tip_h=round(tip_h, 3), tip_max=face['tip_max'],
                            lawD=bool(lawD), eye_f=round(eye['f'], 3) if eye else None,
                            eye_ext=round(eye['ext'], 4) if eye else None,
                            pupil_f=round(ph['pupil']['f'], 3) if 'pupil' in ph else None,
                            pupil_ext=round(ph['pupil']['ext'], 4) if 'pupil' in ph else None,
                            lawE=bool(lawE), void=round(void, 3), void_max=face['void_max'],
                            lawF=bool(lawF), gm=round(gm, 3) if gm is not None else None,
                            gm_min=face['gm_min'], lawG=bool(lawG))
            all_ok = all_ok and lawD and lawE and lawF and lawG
        if 'judder_max' in face:                    # law H (geometric, no skin needed)
            jd = model_judder(p, cur, fmax=0.15)    # decision window (see docstring)
            jd25 = model_judder(p, cur, fmax=0.25)  # full-head read (info only)
            lawH = jd is not None and jd <= face['judder_max']
            face_res.update(judder=round(jd, 4) if jd is not None else None,
                            judder_head=round(jd25, 4) if jd25 is not None else None,
                            judder_max=face['judder_max'], lawH=bool(lawH))
            all_ok = all_ok and lawH
        if 'land_max' in face:                       # law I (rim color vs prep skin)
            land = face['land']
            r = face_land_law(p, cur, glb, os.path.join(ROOT, land['skin']))
            if r is None:
                lawI = False                          # blocker, never silent green
                face_res.update(land_frac=None, land_max=face['land_max'], lawI=False)
            else:
                lawI = r[0] <= face['land_max']
                face_res.update(land_frac=round(r[0], 3), land_n=r[1],
                                land_max=face['land_max'], lawI=bool(lawI))
            all_ok = all_ok and lawI
        res['pass_all'] = bool(all_ok)
    res['face'] = face_res
    if verbose:
        base = '%-20s %s  A=%s B=%s C=%s  ratios=%s dip m/ph=%.3f/%.3f canyon=%.3f nose=%s%s' % (
            name, 'PASS' if res['pass_all'] else 'FAIL', lawA, lawB, lawC,
            res['ratios'], md, pd, cur['canyon'], cur['method'],
            '  ORIENT-MISMATCH(auto)' if res['orient_mismatch'] else '')
        print(base)
        if face_res and 'lawD' in face_res:
            print('%-20s    D=%s tip=%.3f/%.3f  E=%s eye_f %s vs pup %s, ext %s vs %s  '
                  'F=%s void=%.3f/%.3f  G=%s gm=%.3f/%.2f' %
                  ('', face_res['lawD'], face_res['tip_h'], face_res['tip_max'],
                   face_res['lawE'], face_res['eye_f'], face_res['pupil_f'],
                   face_res['eye_ext'], face_res['pupil_ext'],
                   face_res['lawF'], face_res['void'], face_res['void_max'],
                   face_res['lawG'], face_res['gm'] if face_res['gm'] is not None else -1,
                   face_res['gm_min']))
        if face_res and 'lawH' in face_res:
            print('%-20s    H=%s judder=%.4f/%.3f (full-head %.4f)%s' %
                  ('', face_res['lawH'],
                   face_res['judder'] if face_res['judder'] is not None else -1,
                   face_res['judder_max'],
                   face_res['judder_head'] if face_res['judder_head'] is not None else -1,
                   '  D=%s tip=%.3f/%.3f  E=%s eye_f %s vs pup %s, ext %s vs %s  '
                   'F=%s void=%.3f/%.3f  G=%s gm=%.3f/%.2f' %
                   (face_res['lawD'], face_res['tip_h'], face_res['tip_max'],
                    face_res['lawE'], face_res['eye_f'], face_res['pupil_f'],
                    face_res['eye_ext'], face_res['pupil_ext'],
                    face_res['lawF'], face_res['void'], face_res['void_max'],
                    face_res['lawG'], face_res['gm'] if face_res['gm'] is not None else -1,
                    face_res['gm_min']) if 'lawD' in face_res else ''))
        if face_res and 'lawI' in face_res:
            print('%-20s    I=%s rim-color mismatch %s <= %.2f (n=%s)' %
                  ('', face_res['lawI'], face_res['land_frac'], face_res['land_max'],
                   face_res.get('land_n')))
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('species', nargs='*', default=None)
    ap.add_argument('--glb', action='append', default=[], help='name=path override')
    ap.add_argument('--json', default=None)
    ap.add_argument('--report', action='store_true',
                    help="report FAILs but exit 0 (non-blocking); errors still exit 1")
    args = ap.parse_args()
    for kv in args.glb:
        parts = kv.split('=')
        nm, path = parts[0], parts[1]
        photo = parts[2] if len(parts) > 2 else None
        if nm in SPECIES:                       # staged candidate for a known species:
            rel = os.path.relpath(os.path.abspath(path), ROOT).replace('\\', '/')
            SPECIES[nm] = (rel, photo or SPECIES[nm][1], SPECIES[nm][2])
        else:                                   # brand-new name: photo must be given
            if photo is None:
                raise SystemExit('--glb new name %r needs name=path=photo.jpg' % nm)
            SPECIES[nm] = (os.path.relpath(os.path.abspath(path), ROOT).replace('\\', '/'),
                           photo, 'auto')
    names = args.species or DEFAULT_SET
    out = []
    for nm in names:
        try:
            out.append(run(nm))
        except Exception as e:
            out.append({'species': nm, 'error': repr(e)})
            print('%-20s ERROR %r' % (nm, e))
    if args.json:
        json.dump(out, open(args.json, 'w'), indent=1, default=float)
    bad = [r['species'] for r in out if not r.get('pass_all')]
    print('failing species:', bad or 'none')
    if args.report:
        # non-blocking by design; but a harness error is never a silent green
        if any('error' in r for r in out):
            print('--report: harness errors present -> exit 1')
            sys.exit(1)
        print('--report mode: failures informational, exit 0')
        sys.exit(0)
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
