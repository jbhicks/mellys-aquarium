# PROVENANCE (archived 2026-11-27, MOORISH-IDOL-T04 recipe preservation task):
# Copy of the Blender mesh build script used for the moorish idol t04 early-proof arc, from
# /tmp/opencode/moorish-t04/. Adapted from the archived Achilles t04 recipe
# (tools/fish-3d/rebuild/achilles_t04/): same shell/cap/UV-snap machinery, ALL
# species tables derived fresh from the moorish v2 loft NPZ + live
# moorish_idol_v3.glb (no Achilles constants). Verified against candidate GLB
# tools/fish-3d/build/gltf/moorish_idol_t04.glb md5 5bf2b13a7a005bc69647de93d5eeb2047cd1
# (topology gate PASS; early proof REJECTED: belly sliver + pectoral dark spike
# remain — see REPORT.md; one-correction cap consumed).
# Inputs: tools/fish-3d/build/skins/moorish_idol_v2_skin.loft.npz (aligned
# geometry/skin) + moorish_idol_v2_skin.png; v3 embedded texture = tone ref only.
# build_t04.py — watertight multi-part MOORISH IDOL candidate t04.
# Adapted 2026-11-27 from the archived Achilles t04 builder
# (tools/fish-3d/rebuild/achilles_t04/build_t04.py): same shell/cap/UV-snap/
# fin-flag machinery; ALL silhouette, span, fin-placement, thickness and UV
# tables are derived from the moorish loft NPZ + live v3 GLB by prep_t04.py
# (no Achilles constants; tang-only head warp intentionally skipped).
# Design (ruling 2026-11-27): trunk follows the photo body-disc envelope;
# dorsal+filament, anal, caudal are SEPARATE closed edge tubes; pectoral blades
# separate shells; L=1.0; exported nose +Z, up +Y (family/loft convention).
# Run: /usr/bin/blender -b -P /tmp/opencode/moorish-t04/build_t04.py
import json
import numpy as np
import bpy

BASE = '/tmp/opencode/moorish-t04/'
SKIN = '/home/josh/mellys-aquarium/tools/fish-3d/build/skins/moorish_idol_v2_skin.png'
OUT_GLB = '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/moorish_idol_t04.glb'

P = np.load(BASE + 't04_pre.npz')
Hm, Wm = int(P['Hm']), int(P['Wm'])
L, H = float(P['L']), float(P['H'])
sg = np.arange(Wm) / (Wm - 1.0)
z_of_row = lambda r: H / 2.0 - (r + 0.5) / Hm * H
Z_TOPB = z_of_row(P['top_big_s'].astype(float))     # body-disc envelope (largest span)
Z_BOTB = z_of_row(P['bot_big_s'].astype(float))
Z_TOPE = z_of_row(P['out_top_s'].astype(float))     # outer envelope (fin/streamer edge)
Z_BOTE = z_of_row(P['out_bot_s'].astype(float))
Z_FILT = z_of_row(P['fil_t_s'].astype(float))       # trailing filament strip
Z_FILB = z_of_row(P['fil_b_s'].astype(float))
Z_CAT = z_of_row(P['caud_top'].astype(float))       # caudal envelope (largest span, s>=0.78)
Z_CAB = z_of_row(P['caud_bot'].astype(float))
NN_R, NN_C = P['nn_r'], P['nn_c']
FILLED = P['filled'].astype(bool)
HX, HXG = P['hx'].astype(float), P['hx_g'].astype(float)
PEC_S, PEC_Z, PEC_X = [float(v) for v in P['pec_c']]
S_END = 0.80
Y0 = -L / 2.0

y_of_s = lambda s: Y0 + s * L
ilerp = lambda a, s: np.interp(s, sg, a)
def smoothstep(a, b, x):
    t = np.clip((np.asarray(x) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

V, F, FIN_R, S_VAL = [], [], [], []

def add_shell(rings):
    """Closed tube: ring-to-ring quads + fan caps at both ends."""
    first = len(V)
    nst, K = len(rings), len(rings[0])
    for rg in rings:
        for (x, y, z) in rg:
            V.append((x, y, z))
            FIN_R.append(1.0)
            S_VAL.append(float(np.clip((y - Y0) / L, 0.0, 1.0)))
    for i in range(nst - 1):
        a0, b0 = first + i * K, first + (i + 1) * K
        for k in range(K):
            k2 = (k + 1) % K
            F.append((a0 + k, a0 + k2, b0 + k2, b0 + k))
    for base in (first, first + (nst - 1) * K):
        for k in range(1, K - 1):
            F.append((base, base + k + 1, base + k))
    return first

# ---------------- trunk: body-disc envelope, pole caps, cosine clustering -----
NY, NT = 140, 52
tt = np.linspace(0, 1, NY)
S_TR = 0.002 + (S_END - 0.002) * (1 - np.cos(np.pi * tt)) / 2
TH = np.linspace(0, 2 * np.pi, NT, endpoint=False)

def bulge(s, z):
    z_m = 0.5 * (ilerp(Z_TOPB, 0.012) + ilerp(Z_BOTB, 0.012))
    return (0.026 * np.exp(-((s - 0.010) / 0.028) ** 2) * np.exp(-((z - z_m) / 0.07) ** 2)
            + 0.016 * np.exp(-((s - 0.048) / 0.030) ** 2) * np.exp(-((z - z_m - 0.02) / 0.05) ** 2))

def trunk_zt(si):
    return ilerp(Z_TOPB, si)
def trunk_zb(si):
    return ilerp(Z_BOTB, si)

pole0 = len(V)
V.append((0.0, y_of_s(S_TR[0]), 0.5 * (trunk_zt(S_TR[0]) + trunk_zb(S_TR[0]))))
FIN_R.append(0.0); S_VAL.append(0.0)
tr_first = len(V)
for si in S_TR:
    zt, zb = trunk_zt(si), trunk_zb(si)
    taper = 1.0 - 0.55 * smoothstep(0.70, S_END, si)
    zc, az = 0.5 * (zt + zb), 0.5 * (zt - zb) * taper
    hx = np.interp(si, HXG, HX) * (1.0 - 0.45 * smoothstep(0.66, S_END, si))
    for a in TH:
        z = zc + az * np.cos(a)
        V.append(((hx + bulge(si, z)) * np.sin(a), y_of_s(si), z))
        FIN_R.append(0.0); S_VAL.append(float(si))
pole1 = len(V)
V.append((0.0, y_of_s(S_TR[-1]), 0.5 * (trunk_zt(S_TR[-1]) + trunk_zb(S_TR[-1]))))
FIN_R.append(0.0); S_VAL.append(float(S_TR[-1]))
for k in range(NT):
    k2 = (k + 1) % NT
    F.append((pole0, tr_first + k, tr_first + k2))
    F.append((pole1, tr_first + (NY - 1) * NT + k2, tr_first + (NY - 1) * NT + k))
for j in range(NY - 1):
    a0, b0 = tr_first + j * NT, tr_first + (j + 1) * NT
    for k in range(NT):
        k2 = (k + 1) % NT
        F.append((a0 + k, b0 + k, b0 + k2, a0 + k2))

# ---------------- dorsal + trailing-filament tube (separate closed shell) ------
def dorsal_loop(si):
    zr = ilerp(Z_TOPB, si) - 0.05                        # root, deep inside trunk skin
    ze = max(ilerp(Z_TOPE, si), zr + 0.02)               # membrane/streamer edge
    wm = (0.024 + 0.05 * (ze - zr)) * (1.0 - 0.8 * smoothstep(0.14, 0.26, si)) * 0 + \
         (0.024 + 0.05 * (ze - zr))
    mem = [(wm, 0.6 * zr + 0.4 * ze), (0.5 * wm, ze), (-0.5 * wm, ze),
           (-wm, 0.6 * zr + 0.4 * ze), (-0.6 * wm, zr), (0.6 * wm, zr)]
    zc = 0.5 * (ilerp(Z_FILT, si) + ilerp(Z_FILB, si))  # streamer centerline
    rr = max(0.55 * (ilerp(Z_FILB, si) - ilerp(Z_FILT, si)), 0.006)
    cir = [(rr, zc), (0.5 * rr, zc + 0.87 * rr), (-0.5 * rr, zc + 0.87 * rr),
           (-rr, zc), (-0.6 * rr, zc - 0.8 * rr), (0.6 * rr, zc - 0.8 * rr)]
    mix = smoothstep(0.74, 0.88, si)                     # membrane -> streamer blend
    endtuck = 0.35 + 0.65 * min(smoothstep(0.26, 0.34, si), 1.0)   # hide end caps inboard
    out = []
    for (mx, mz), (cx, cz) in zip(mem, cir):
        x = (mx * (1 - mix) + cx * mix) * endtuck
        z = (mz * (1 - mix) + cz * mix) - 0.03 * (1 - smoothstep(0.26, 0.34, si))
        out.append((x, z))
    if si > 0.985:                                       # converge the tip
        zcT = 0.5 * (ilerp(Z_FILT, 0.99) + ilerp(Z_FILB, 0.99))
        rT = 0.02
        out = [(x * rT, zcT + (z - zcT) * rT) for (x, z) in out]
    return out
ss = np.linspace(0.26, 0.995, 64)
add_shell([[(x, y_of_s(si), z) for (x, z) in dorsal_loop(si)] for si in ss])

# ---------------- anal tube (separate closed shell) ----------------------------
def anal_loop(si):
    zr = ilerp(Z_BOTB, si) + 0.05
    ze = min(ilerp(Z_BOTE, si), zr - 0.02)
    w = (0.022 + 0.05 * (zr - ze)) * (0.4 + 0.6 * min(smoothstep(0.22, 0.30, si),
                                                        1 - smoothstep(0.72, 0.80, si)))
    return [(w, 0.6 * zr + 0.4 * ze), (0.5 * w, ze), (-0.5 * w, ze),
            (-w, 0.6 * zr + 0.4 * ze), (-0.6 * w, zr), (0.6 * w, zr)]
ss = np.linspace(0.22, 0.80, 44)
add_shell([[(x, y_of_s(si), z) for (x, z) in anal_loop(si)] for si in ss])

# ---------------- caudal lobe (separate closed shell, lunate fan) --------------
def caud_loop(si):
    zt = ilerp(Z_CAT, si); zb = ilerp(Z_CAB, si)
    tip = smoothstep(0.915, 0.955, si)                   # taper rear edge
    zt = zt * (1 - tip) + max(zt, zb + 0.05) * tip
    if zb > zt - 0.02: zb = zt - 0.02
    w = 0.030 - 0.022 * smoothstep(0.80, 0.95, si) + 0.005
    zm = 0.5 * (zt + zb)
    return [(w, zb), (w, zm), (0.6 * w, zt), (-0.6 * w, zt), (-w, zm), (-w, zb)]
ss = np.linspace(0.785, 0.958, 30)
add_shell([[(x, y_of_s(si), z) for (x, z) in caud_loop(si)] for si in ss])

# ---------------- pectoral blades (tube around bezier spine) -------------------
def bez(p0, p1, p2, tau):
    q = (1 - tau) ** 2 * p0 + 2 * (1 - tau) * tau * p1 + tau ** 2 * p2
    dd = 2 * (1 - tau) * (p1 - p0) + 2 * tau * (p2 - p1)
    return q, dd / np.linalg.norm(dd)

def blade(p0, p1, p2, a_fn, b_fn, nst, K, tilt):
    rings = []
    for tau in np.linspace(0, 1, nst):
        q, T = bez(p0, p1, p2, tau)
        U = tilt - tilt.dot(T) * T
        U /= np.linalg.norm(U)
        W = np.cross(T, U)
        a, b = a_fn(tau), b_fn(tau)
        rings.append([q + a * np.cos(2 * np.pi * k / K) * U
                      + b * np.sin(2 * np.pi * k / K) * W for k in range(K)])
    return add_shell(rings)

pec_shells = []
for sgn in (+1.0, -1.0):
    p0 = np.array([0.050 * sgn, y_of_s(PEC_S), PEC_Z + 0.02])
    p1 = np.array([0.120 * sgn, y_of_s(PEC_S + 0.07), PEC_Z - 0.02])
    p2 = np.array([(PEC_X + 0.01) * sgn, y_of_s(PEC_S + 0.13), PEC_Z - 0.09])
    first = blade(p0, p1, p2,
                  lambda tt: 0.055 * np.sin(np.pi * (tt * 0.92 + 0.08)) ** 0.6 * (1 - 0.2 * tt),
                  lambda tt: 0.010 * (1 - tt ** 2) ** 0.7 + 0.003,
                  nst=14, K=10, tilt=np.array([0.55 * sgn, -0.15 * sgn, 0.82]))
    pec_shells.append((first, 14, 10))

V = np.array(V)
FIN_R = np.array(FIN_R); S_VAL = np.array(S_VAL)
N = len(V)
print(json.dumps({'verts': int(N), 'faces': len(F)}))

# ---------------- UVs: skin frame (nose right), snap >=2px inside opaque -------
u = np.clip(1.0 - S_VAL, 0.0, 1.0)
v = np.clip(0.5 + V[:, 2] / H, 0.01, 0.99)
col = np.clip(np.round(u * (Wm - 1)).astype(int), 0, Wm - 1)
row = np.clip(np.round((1.0 - v) * (Hm - 1)).astype(int), 0, Hm - 1)
UV = np.stack([NN_C[row, col] / (Wm - 1.0), 1.0 - NN_R[row, col] / (Hm - 1.0)], axis=1)
for (fi, nst, K) in pec_shells:                          # pectoral fan box on the flank
    for i in range(nst):
        for k in range(K):
            vi = fi + i * K + k
            tau = i / (nst - 1.0); eta = np.sin(2 * np.pi * k / K)
            uu = 0.545 + 0.075 * tau
            vv = 0.50 + 0.11 * eta
            c2 = int(np.clip(round(uu * (Wm - 1)), 0, Wm - 1))
            r2 = int(np.clip(round((1 - vv) * (Hm - 1)), 0, Hm - 1))
            UV[vi, 0] = NN_C[r2, c2] / (Wm - 1.0)
            UV[vi, 1] = 1.0 - NN_R[r2, c2] / (Hm - 1.0)

# ---------------- self-checks --------------------------------------------------
edges = []
for fc in F:
    m = len(fc)
    for k in range(m):
        a, b = sorted((fc[k], fc[(k + 1) % m]))
        edges.append(a * (N + 1) + b)
edges = np.array(edges)
_, cnts = np.unique(edges, return_counts=True)
CHK = {}
CHK['boundary_edges'] = int((cnts == 1).sum())
CHK['nonmanifold'] = int((cnts > 2).sum())
CHK['fin_pct'] = round(float(100.0 * (FIN_R > 0.5).mean()), 1)
CHK['uv_in_mask_frac'] = round(float(FILLED[row, col].mean()), 4)
NB2 = 256
tr = FIN_R < 0.5
bi = np.clip((S_VAL[tr] * NB2).astype(int), 0, NB2 - 1)
topm = np.full(NB2, -1e9); botm = np.full(NB2, 1e9)
np.maximum.at(topm, bi, V[tr, 2]); np.minimum.at(botm, bi, V[tr, 2])
sc = (np.arange(NB2) + 0.5) / NB2
occ = np.bincount(bi, minlength=NB2) > 2
CHK['sil_dev_top_px'] = round(float(np.abs(topm[occ] - ilerp(Z_TOPB, sc[occ])).max()) / H * Hm, 2)
CHK['sil_dev_bot_px'] = round(float(np.abs(botm[occ] - ilerp(Z_BOTB, sc[occ])).max()) / H * Hm, 2)
lawA = {}
for fq in (0.10, 0.30, 0.50, 0.70):
    c = int(round((1 - fq) * (Wm - 1)))
    rows = np.nonzero(FILLED[:, c])[0]
    ph = (rows.max() - rows.min()) / Hm * H if len(rows) else np.nan
    lawA['%.2f' % fq] = round(float((trunk_zt(fq) - trunk_zb(fq)) / ph), 3)
CHK['lawA_trunkH_over_silH'] = lawA
CHK['verts'] = int(N); CHK['faces'] = len(F)
print('CHECK ' + json.dumps(CHK))
json.dump(CHK, open(BASE + 'build_checks.json', 'w'), indent=1)

# ---------------- export frame: nose +Z, up +Y (loft family convention) --------
V_gl = np.stack([V[:, 0], V[:, 2], -V[:, 1]], axis=1)   # (x, z_up, -b): nose at +Z~0.5

# ---------------- mesh / object / material / export ----------------------------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
me = bpy.data.meshes.new('moorish_idol_t04')
me.from_pydata([tuple(vv) for vv in V_gl], [], [tuple(f) for f in F])
me.validate(); me.update()
import bmesh
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces: f.smooth = True
bm.to_mesh(me); bm.free(); me.update()

uvl = me.uv_layers.new(name='side')
for li in range(len(me.loops)):
    vi = me.loops[li].vertex_index
    uvl.data[li].uv = (float(UV[vi, 0]), float(UV[vi, 1]))
uvl.active_render = True; me.uv_layers.active = uvl

ca = me.color_attributes.new(name='fin_s', type='BYTE_COLOR', domain='POINT')
for vi in range(N):
    ca.data[vi].color = (float(FIN_R[vi]), float(S_VAL[vi]), 0.0, 1.0)
me.color_attributes.active_color = ca

ob = bpy.data.objects.new('moorish_idol_t04', me)
bpy.context.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True); bpy.context.view_layer.objects.active = ob

img = bpy.data.images.load(SKIN, check_existing=False)
img.colorspace_settings.name = 'sRGB'
mat = bpy.data.materials.new('skin')
mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
bsdf.inputs['Metallic'].default_value = 0.0
bsdf.inputs['Roughness'].default_value = 0.72
out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
me.materials.append(mat)

want = dict(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_yup=False,
            export_colors=True, export_vertex_color='ACTIVE', export_materials='EXPORT',
            export_image_format='AUTO', export_apply=False, export_tangents=False,
            export_attributes=True)
have = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
print('EXPORT kwargs dropped:', sorted(set(want) - have))
bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in have})

import hashlib, struct
raw = open(OUT_GLB, 'rb').read()
clen = struct.unpack('<I', raw[12:16])[0]
gj = json.loads(raw[20:20 + clen])
md5 = None
for im in gj.get('images', []):
    if 'bufferView' in im:
        bv = gj['bufferViews'][im['bufferView']]
        off = 28 + clen + bv.get('byteOffset', 0)
        md5 = hashlib.md5(raw[off:off + bv['byteLength']]).hexdigest()
skin_md5 = hashlib.md5(open(SKIN, 'rb').read()).hexdigest()
n_mesh = len(gj.get('meshes', []))
has_c0 = any('COLOR_0' in p['attributes'] for msh in gj['meshes'] for p in msh['primitives'])
has_uv = all('TEXCOORD_0' in p['attributes'] for msh in gj['meshes'] for p in msh['primitives'])
accz = [a for msh in gj['meshes'] for p in msh['primitives']
        for a in [gj['accessors'][p['attributes']['POSITION']]]]
zspan = [a['max'][2] - a['min'][2] for a in accz]
print('EXPORTED ' + json.dumps({'glb': OUT_GLB, 'bytes': len(raw), 'meshes': n_mesh,
                                'image_md5': md5, 'COLOR_0': has_c0, 'UV': bool(has_uv),
                                'md5_match': md5 == skin_md5, 'z_len_span': zspan}))
print('BUILD DONE')
