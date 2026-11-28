# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the build_t04.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: watertight multi-part candidate builder (run under /usr/bin/blender -b -P); trunk loft + separate fin tubes + UV snap + GLB self-read
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
# build_t04.py — watertight multi-part Achilles Tang candidate T04.
# Run: /usr/bin/blender -b -P /tmp/opencode/achilles-t04/build_t04.py
# Reads t04_pre.npz (from prep_t04.py) + the t01c1 skin PNG; writes the GLB.
import json
import numpy as np
import bpy

BASE = '/tmp/opencode/achilles-t04/'
SKIN = '/home/josh/mellys-aquarium/tools/fish-3d/build/skins/achilles_tang_t01c1_skin.png'
OUT_GLB = BASE + 'achilles_tang_t04.glb'

P = np.load(BASE + 't04_pre.npz')
Hm, Wm = int(P['Hm']), int(P['Wm'])
L, H = float(P['L']), float(P['H'])
Y0 = 0.066
sgrid = np.arange(Wm) / (Wm - 1.0)
z_of_row = lambda r: H / 2.0 - (r + 0.5) / Hm * H
Z_TOP = z_of_row(P['sil_top_fs'].astype(float))
Z_BOT = z_of_row(P['sil_bot_fs'].astype(float))
Z_NHI = z_of_row(P['notch_hi'].astype(float))
Z_NLO = z_of_row(P['notch_lo'].astype(float))
S_FORK = float(P['s_fork'])
S_HI_B = 0.964
EYE_S, EYE_Z = [float(v) for v in P['eye']]
NN_R, NN_C = P['nn_r'], P['nn_c']
FILLED = P['filled'].astype(bool)

y_of_s = lambda s: Y0 + s * L
ilerp = lambda a, s: np.interp(s, sgrid, a)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)

def pchip(anchors, x):
    xs = np.array([a[0] for a in anchors]); vs = np.array([a[1] for a in anchors])
    x = np.clip(x, xs[0], xs[-1])
    h = np.diff(xs); d = np.diff(vs) / h
    m = np.zeros_like(vs); m[1:-1] = (d[:-1] + d[1:]) / 2
    for i in range(1, len(d)):
        if d[i - 1] * d[i] <= 0:
            m[i] = 0.0
    m[0], m[-1] = d[0], d[-1]
    idx = np.clip(np.searchsorted(xs, x) - 1, 0, len(xs) - 2)
    t = (x - xs[idx]) / h[idx]; t2, t3 = t * t, t * t * t
    return ((2 * t3 - 3 * t2 + 1) * vs[idx] + (t3 - 2 * t2 + t) * h[idx] * m[idx]
            + (-2 * t3 + 3 * t2) * vs[idx + 1] + (t3 - t2) * h[idx] * m[idx + 1])

# ---------------- trunk boundary curves --------------------------------------
HALF_X = lambda s: pchip([(0, 0.05), (0.02, 0.26), (0.05, 0.45), (0.08, 0.55),
                          (0.15, 0.75), (0.22, 0.88), (0.30, 0.93), (0.35, 0.95),
                          (0.45, 0.88), (0.55, 0.72), (0.65, 0.50), (0.72, 0.32),
                          (0.755, 0.22), (0.775, 0.10)], s)
F_TOP = lambda s: pchip([(0, 1.0), (0.225, 1.0), (0.26, 0.90), (0.30, 0.845),
                         (0.45, 0.835), (0.60, 0.82), (0.775, 0.80)], s)
F_BOT = lambda s: pchip([(0, 1.0), (0.335, 1.0), (0.38, 0.84), (0.50, 0.83),
                         (0.65, 0.82), (0.775, 0.80)], s)
# Match photo snout height cleanly at f6%..12% (t01warp puffed the snout slightly vs raw photo)
snout_taper = lambda s: 1.0 - 0.16 * np.exp(-((s - 0.06) / 0.055) ** 2)
z_t_top = lambda s: F_TOP(s) * ilerp(Z_TOP, s) * snout_taper(s)
z_t_bot = lambda s: F_BOT(s) * ilerp(Z_BOT, s) * snout_taper(s)

def bulge(s, z):
    z_m = 0.5 * (z_t_top(0.012) + z_t_bot(0.012))
    lip = 0.055 * np.exp(-((s - 0.011) / 0.016) ** 2) * np.exp(-((z - z_m) / 0.14) ** 2)
    eye = 0.11 * np.exp(-((s - EYE_S) / 0.030) ** 2 - ((z - EYE_Z) / 0.26) ** 2)
    return lip + eye

V, F, FIN_R, S_VAL = [], [], [], []

def add_shell(rings, fin_mode='all'):
    """rings: list (stations) of list of (x,y,z) loop points, ordered CCW looking
    down +axis. Builds quads + convex-polygon fan caps. Returns first vert idx."""
    first = len(V)
    nst, K = len(rings), len(rings[0])
    for i, rg in enumerate(rings):
        for k, (x, y, z) in enumerate(rg):
            V.append((x, y, z))
            sv = float(np.clip((y - Y0) / L, 0.0, 1.0))
            if fin_mode == 'zero':
                fr = 0.0
            elif fin_mode == 'outer_crest':
                fr = 1.0 if k in (2, 3) else 0.0
            elif fin_mode == 'caudal':
                fr = 1.0 if sv > 0.85 else 0.0
            else:
                fr = 0.25 if i == 0 else 1.0
            FIN_R.append(fr)
            S_VAL.append(sv)
    fc = []
    for i in range(nst - 1):
        a0, b0 = first + i * K, first + (i + 1) * K
        for k in range(K):
            k2 = (k + 1) % K
            fc.append((a0 + k, a0 + k2, b0 + k2, b0 + k))
    for base in (first, first + (nst - 1) * K):
        for k in range(1, K - 1):
            fc.append((base, base + k + 1, base + k))
    F.extend(fc)
    return first

# ---------------- trunk (closed, cosine-clustered, pole caps) ----------------
NY, NT = 144, 56
tt = np.linspace(0, 1, NY)
S_TR = 0.775 * (1 - np.cos(np.pi * tt)) / 2
TH = np.linspace(0, 2 * np.pi, NT, endpoint=False)
tr_first = len(V)
for si in S_TR:
    zt, zb = z_t_top(si), z_t_bot(si)
    kap = 1.0 - 0.75 * smoothstep(0.757, 0.775, si)
    zc, az = 0.5 * (zt + zb), 0.5 * (zt - zb) * kap
    hx = HALF_X(si) * (1.0 if si < 0.757 else 0.65 - 0.15 * smoothstep(0.757, 0.775, si))
    for a in TH:
        z = zc + az * np.cos(a)
        V.append(((hx + bulge(si, z)) * np.sin(a), y_of_s(si), z))
        FIN_R.append(0.0); S_VAL.append(float(si))
for k in range(NT):
    k2 = (k + 1) % NT
    F.append((0, k2, k))                                   # nose pole fan
for j in range(NY - 1):
    a0, b0 = tr_first + j * NT, tr_first + (j + 1) * NT
    for k in range(NT):
        k2 = (k + 1) % NT
        F.append((a0 + k, b0 + k, b0 + k2, a0 + k2))
V.append((0.0, y_of_s(S_TR[0]), 0.5 * (z_t_top(S_TR[0]) + z_t_bot(S_TR[0]))))
FIN_R.append(0.0); S_VAL.append(0.0)
V.append((0.0, y_of_s(S_TR[-1]), 0.5 * (z_t_top(S_TR[-1]) + z_t_bot(S_TR[-1]))))
FIN_R.append(0.0); S_VAL.append(float(S_TR[-1]))
pole_p = len(V) - 1
for k in range(NT):
    k2 = (k + 1) % NT
    F.append((pole_p, tr_first + (NY - 1) * NT + k, tr_first + (NY - 1) * NT + k2))

# ---------------- fins: closed tubes -----------------------------------------
def dorsal_loop(si):
    zr = z_t_top(si) - 0.12
    zc = max(ilerp(Z_TOP, si), zr + 0.05) + 0.07
    zm = 0.5 * (zr + zc)
    return [(0.060, zr), (0.045, zm), (0.012, zc), (-0.012, zc), (-0.045, zm), (-0.060, zr)]

def anal_loop(si):
    zr = z_t_bot(si) + 0.12
    zc = min(ilerp(Z_BOT, si), zr - 0.05) - 0.07
    zm = 0.5 * (zr + zc)
    return [(-0.060, zr), (-0.045, zm), (-0.012, zc), (0.012, zc), (0.045, zm), (0.060, zr)]

def caudA_loop(si):
    top = ilerp(Z_TOP, si) - 0.020
    bot = ilerp(Z_BOT, si) + 0.015
    zm = 0.5 * (top + bot)
    w = 0.045 - 0.008 * (si - 0.745) / 0.146
    return [(w, bot), (w, zm), (w * 0.9, top), (-w * 0.9, top), (-w, zm), (-w, bot)]

def caudB_loop(si):
    e = smoothstep(0.880, 0.897, si)
    top = ilerp(Z_TOP, si) - 0.030 + 0.032 * e
    tip = smoothstep(0.950, S_HI_B, si)
    bot = max(ilerp(Z_NHI, si) - 0.004, ilerp(Z_BOT, si) + 0.030)
    bot = bot * (1.0 - tip) + (top - 0.02) * tip
    if bot > top - 0.015:
        bot = top - 0.015
    zm = 0.5 * (top + bot)
    w = 0.030 - 0.020 * smoothstep(0.876, S_HI_B, si)
    return [(w, bot), (w, zm), (w, top), (-w, top), (-w, zm), (-w, bot)]

def caudC_loop(si):
    e = smoothstep(0.880, 0.897, si)
    bot = ilerp(Z_BOT, si) + 0.030 - 0.032 * e
    tip = smoothstep(0.962, 0.978, si)
    top = min(ilerp(Z_NLO, si) + 0.004, ilerp(Z_TOP, si) - 0.030)
    top = top * (1.0 - tip) + (bot + 0.02) * tip
    if top < bot + 0.015:
        top = bot + 0.015
    zm = 0.5 * (top + bot)
    w = 0.030 - 0.020 * smoothstep(0.876, 0.978, si)
    return [(-w, bot), (-w, zm), (-w, top), (w, top), (w, zm), (w, bot)]

def fin_tube(loop_fn, s_lo, s_hi, nst, uniform=False, fin_mode='outer_crest'):
    tau = np.linspace(0, 1, nst)
    ss = s_lo + (s_hi - s_lo) * (tau if uniform else (1 - np.cos(np.pi * tau)) / 2)
    rings = [[(x, y_of_s(si), z) for (x, z) in loop_fn(si)] for si in ss]
    return add_shell(rings, fin_mode=fin_mode)

fin_tube(dorsal_loop, 0.23, 0.76, 42, fin_mode='outer_crest')
fin_tube(anal_loop, 0.34, 0.76, 38, uniform=True, fin_mode='outer_crest')
fin_tube(caudA_loop, 0.745, S_FORK + 0.004, 18, uniform=True, fin_mode='caudal')
fin_tube(caudB_loop, S_FORK - 0.006, S_HI_B, 26, uniform=True, fin_mode='caudal')
fin_tube(caudC_loop, S_FORK - 0.006, 0.978, 26, uniform=True, fin_mode='caudal')

# ---------------- pectoral / pelvic blades (tube around bezier spine) --------
def bez(p0, p1, p2, tau):
    q = (1 - tau) ** 2 * p0 + 2 * (1 - tau) * tau * p1 + tau ** 2 * p2
    d = 2 * (1 - tau) * (p1 - p0) + 2 * tau * (p2 - p1)
    return q, d / np.linalg.norm(d)

def blade(p0, p1, p2, a_fn, b_fn, nst, K, tilt, feather_root=True):
    rings = []
    for tau in np.linspace(0, 1, nst):
        q, T = bez(p0, p1, p2, tau)
        U = tilt - tilt.dot(T) * T
        U /= np.linalg.norm(U)
        W = np.cross(T, U)
        a, b = a_fn(tau), b_fn(tau)
        rg = []
        for k in range(K):
            ang = 2 * np.pi * k / K
            rg.append(q + a * np.cos(ang) * U + b * np.sin(ang) * W)
        rings.append(rg)
    return add_shell(rings, fin_mode='zero')

pec_shells = []
for sgn in (+1.0, -1.0):
    p0 = np.array([0.55 * sgn, y_of_s(0.235), -0.38])
    p1 = np.array([1.25 * sgn, y_of_s(0.300), -0.46])
    p2 = np.array([1.55 * sgn, y_of_s(0.375), 0.10])
    first = blade(p0, p1, p2,
                  lambda tt: 0.30 * np.sin(np.pi * (tt * 0.94 + 0.06)) ** 0.65 * (1 - 0.25 * tt),
                  lambda tt: 0.05 * (1 - tt ** 2) ** 0.7 + 0.008,
                  nst=16, K=10, tilt=np.array([0.12 * sgn, -0.45 * sgn, 0.88 * sgn]))
    pec_shells.append((first, 16, 10))
for sgn in (+1.0, -1.0):
    p0 = np.array([0.14 * sgn, y_of_s(0.258), 0.5 * (z_t_top(0.258) + z_t_bot(0.258))])
    p1 = np.array([0.26 * sgn, y_of_s(0.335), ilerp(Z_BOT, 0.335) - 0.02])
    p2 = np.array([0.32 * sgn, y_of_s(0.405), ilerp(Z_BOT, 0.405) + 0.03])
    blade(p0, p1, p2,
          lambda tt: 0.17 * np.sin(np.pi * (tt * 0.9 + 0.1)) ** 0.7 * (1 - 0.3 * tt),
          lambda tt: 0.032 * (1 - tt ** 2) ** 0.6 + 0.006,
          nst=12, K=8, tilt=np.array([0.72 * sgn, 0.12 * sgn, -0.68]))

V = np.array(V)
FIN_R = np.array(FIN_R); S_VAL = np.array(S_VAL)
N = len(V)
print(json.dumps({'verts': int(N), 'faces': len(F)}))

# ---------------- UVs (snap >=2px inside opaque mask) ------------------------
s_w = np.clip((V[:, 1] - Y0) / L, 0.0, 1.0)
u = 1.0 - s_w
v = (V[:, 2] + H / 2.0) / H
col = np.clip(np.round(u * (Wm - 1)).astype(int), 0, Wm - 1)
row = np.clip(np.round((1.0 - v) * (Hm - 1)).astype(int), 0, Hm - 1)
UV = np.stack([NN_C[row, col] / (Wm - 1.0), 1.0 - NN_R[row, col] / (Hm - 1.0)], axis=1)
for (fi, nst, K) in pec_shells:
    for i in range(nst):
        for k in range(K):
            vi = fi + i * K + k
            tau = i / (nst - 1.0)
            eta = np.sin(2 * np.pi * k / K)
            uu = 0.687 + 0.086 * smoothstep(0.0, 1.0, tau)
            vv = 0.425 + 0.070 * eta
            c2 = int(np.clip(round(uu * (Wm - 1)), 0, Wm - 1))
            r2 = int(np.clip(round((1 - vv) * (Hm - 1)), 0, Hm - 1))
            UV[vi, 0] = NN_C[r2, c2] / (Wm - 1.0)
            UV[vi, 1] = 1.0 - NN_R[r2, c2] / (Hm - 1.0)

# ---------------- self-checks ------------------------------------------------
edges = []
for fc in F:
    m = len(fc)
    for k in range(m):
        a, b = sorted((fc[k], fc[(k + 1) % m]))
        edges.append(a * (N + 1) + b)
edges = np.array(edges)
_, cnts = np.unique(edges, return_counts=True)
boundary = int((cnts == 1).sum())
nonman = int((cnts > 2).sum())
fin_pct = float(100.0 * (FIN_R > 0.5).mean())

# UV legality: every sampled pixel opaque + >=2px inside (target set property)
ok_uv = FILLED[np.clip(row, 0, Hm - 1), np.clip(col, 0, Wm - 1)]
# silhouette envelope deviation vs mask (all shells)
NB2 = 256
bi = np.clip((s_w * NB2).astype(int), 0, NB2 - 1)
topm = np.full(NB2, -1e9); botm = np.full(NB2, 1e9)
np.maximum.at(topm, bi, V[:, 2]); np.minimum.at(botm, bi, V[:, 2])
sc = (np.arange(NB2) + 0.5) / NB2
dev_t = np.abs(topm - ilerp(Z_TOP, sc)) / H * Hm
dev_b = np.abs(botm - ilerp(Z_BOT, sc)) / H * Hm
occ = np.bincount(bi, minlength=NB2) > 2
lawA = {}
for fq in (0.06, 0.10, 0.15, 0.22):
    c = int(round(fq * (Wm - 1)))
    mh = topm[int(fq * NB2)] - botm[int(fq * NB2)]
    ph = ilerp(Z_TOP - Z_BOT, np.array([fq]))[0]
    lawA[f'{fq:.2f}'] = round(float(mh / ph), 3)
# law C canyon replica (front 30% from nose; nose at low y here)
m30 = s_w < 0.30
g = 60
gx = np.clip(((V[m30, 0] - V[m30, 0].min()) / np.ptp(V[m30, 0]) * (g - 1)).astype(int), 0, g - 1)
gy = np.clip(((V[m30, 2] - V[m30, 2].min()) / np.ptp(V[m30, 2]) * (g - 1)).astype(int), 0, g - 1)
grid = np.zeros((g, g), bool)
grid[gy, gx] = True
# binary_closing 3x3 + fill_holes, pure numpy (small grid)
import itertools
def dilate(a):
    out = a.copy()
    for dy, dx in itertools.product((-1, 0, 1), repeat=2):
        out |= np.roll(np.roll(a, dy, 0), dx, 1)
    return out
def erode(a):
    out = a.copy()
    for dy, dx in itertools.product((-1, 0, 1), repeat=2):
        out &= np.roll(np.roll(a, dy, 0), dx, 1)
    return out
closed = erode(dilate(dilate(grid)))
# wrap-around rolls are harmless on the interior; fix borders conservatively by padding
gp = np.pad(grid, 1)
cl = erode(dilate(dilate(gp)))[1:-1, 1:-1]
def fill_holes(a):
    from collections import deque
    lab = np.zeros_like(a, int)   # 0 unknown, 1 outside, 2 hole
    dq = deque()
    for i in range(g):
        for j in (0, g - 1):
            for p, q in ((i, j), (j, i)):
                if not a[p, q] and lab[p, q] == 0:
                    lab[p, q] = 1; dq.append((p, q))
    while dq:
        p, q = dq.popleft()
        for dp, dq2 in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            r, c = p + dp, q + dq2
            if 0 <= r < g and 0 <= c < g and lab[r, c] == 0 and not a[r, c]:
                lab[r, c] = 1; dq.append((r, c))
    return a | (lab == 0)
hull = fill_holes(cl)
canyon = float((hull & ~cl).sum() / max(1, hull.sum()))
CHK = {'verts': int(N), 'faces': len(F), 'boundary_edges': boundary, 'nonmanifold': nonman,
       'fin_pct': round(fin_pct, 1), 'uv_in_mask_frac': round(float(ok_uv.mean()), 4),
       'sil_dev_top_px': round(float(dev_t[occ].max()), 2), 'sil_dev_bot_px': round(float(dev_b[occ].max()), 2),
       'lawA_ratios_vs_mask': lawA, 'canyon': round(canyon, 4)}
print('CHECK ' + json.dumps(CHK))

# ---------------- mesh / object / material / export ---------------------------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
me = bpy.data.meshes.new('achilles_tang_t04')
me.from_pydata([tuple(v) for v in V], [], [tuple(f) for f in F])
me.validate()
me.update()
import bmesh
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
for f in bm.faces:
    f.smooth = True
bm.to_mesh(me); bm.free(); me.update()

uvl = me.uv_layers.new(name='side')
for li in range(len(me.loops)):
    vi = me.loops[li].vertex_index
    uvl.data[li].uv = (float(UV[vi, 0]), float(UV[vi, 1]))
uvl.active_render = True
me.uv_layers.active = uvl

ca = me.color_attributes.new(name='fin_s', type='BYTE_COLOR', domain='POINT')
for vi in range(N):
    ca.data[vi].color = (float(FIN_R[vi]), float(S_VAL[vi]), 0.0, 1.0)
while len(me.color_attributes) > 1 or me.color_attributes[0].name != 'fin_s':
    break
me.color_attributes.active_color = ca
try:
    me.color_attributes.render_color = ca
except Exception:
    pass

ob = bpy.data.objects.new('achilles_tang_t04', me)
bpy.context.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob

img = bpy.data.images.load(SKIN, check_existing=False)
img.colorspace_settings.name = 'sRGB'
mat = bpy.data.materials.new('skin')
mat.use_nodes = True
mat.use_backface_culling = False
nt = mat.node_tree
nt.nodes.clear()
tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
bsdf.inputs['Metallic'].default_value = 0.0
bsdf.inputs['Roughness'].default_value = 0.72
out = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
me.materials.append(mat)

want = dict(filepath=OUT_GLB, export_format='GLB', use_selection=True, export_yup=True,
            export_colors=True, export_vertex_color='ACTIVE', export_materials='EXPORT',
            export_image_format='AUTO', export_apply=False, export_tangents=False,
            export_attributes=True)
have = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
print('EXPORT kwargs dropped:', sorted(set(want) - have))
bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in have})

# ---------------- GLB self-read: image md5 + COLOR_0 presence -----------------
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
n_mesh = len(gj.get('meshes', []))
has_c0 = any('COLOR_0' in p['attributes'] for msh in gj['meshes'] for p in msh['primitives'])
has_uv = all('TEXCOORD_0' in p['attributes'] for msh in gj['meshes'] for p in msh['primitives'])
print('EXPORTED ' + json.dumps({'glb': OUT_GLB, 'bytes': len(raw), 'meshes': n_mesh,
                                'image_md5': md5, 'COLOR_0': has_c0, 'UV': bool(has_uv),
                                'md5_match': md5 == '27395c918fa9a1813d6d398555e49cd3'}))
print('BUILD DONE')

