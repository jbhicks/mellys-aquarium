"""Procedural fish body loft: builds a real 3D fish mesh from a silhouette.

The silhouette comes from tools/fish-photo/src (already keyed, leveled and
cropped by prep_fish_skin.py into <skin>.loft.npz). The mesh is an inflated
shell: half-thickness at any point is the elliptic (lens) profile of the
distance-to-edge over the silhouette column - thick_k*span at the centreline,
zero at the rim with a round tangent - so bodies get a real fish-lens cross-
section (~0.26*thick of body depth total) and fins end up paper-thin without
any hand-segmentation. (The pre-v0.27 law saturated at 0.40*span PER FACE:
an 88%-of-height pancake, two silhouette sheets with a hollow between them
that shows up head-on as two mirror-image fish - human verdict 2026-11-08.)
The nose is always at -Y and the mesh is centered,
level (the mask was leveled in prep), aspect-true: skin projection maps 1:1.

Usage (inside render_fish.py): loft_body.build(sp, skin_path, cfg) -> bpy Object
"""
import bpy
import math
import numpy as np


def chamfer_dist(mask):
    """Approx-Euclidean distance to the background inside a boolean mask,
    normalized so 1.0 == 1 pixel of separation (chamfer 3/4 weights)."""
    d = np.where(mask, 1e6, 0.0).astype(np.float32)
    h, w = d.shape
    idx = np.arange(w, dtype=np.float32)
    w1 = 1.0
    w2 = 4.0 / 3.0
    rows = np.arange(h, dtype=np.float32)
    # forward pass (top-left)
    for r in range(1, h):
        rn = np.minimum(d[r], d[r - 1] + w1)                      # up
        rn_diag = np.full(w, 1e6, np.float32)
        prev = d[r - 1]
        # diagonals: shift
        rn_diag_l = np.empty(w, np.float32); rn_diag_l[0] = 1e6
        rn_diag_l[1:] = prev[:-1] + w2
        rn_diag_r = np.empty(w, np.float32); rn_diag_r[-1] = 1e6
        rn_diag_r[:-1] = prev[1:] + w2
        d[r] = np.minimum(np.minimum(rn, rn_diag_l), rn_diag_r)
    for r in range(h - 1, -1, -1):
        if r < h - 1:
            rn_diag_l = np.empty(w, np.float32); rn_diag_l[0] = 1e6
            rn_diag_l[1:] = d[r + 1][:-1] + w2
            rn_diag_r = np.empty(w, np.float32); rn_diag_r[-1] = 1e6
            rn_diag_r[:-1] = d[r + 1][1:] + w2
            d[r] = np.minimum(np.minimum(d[r], d[r + 1] + w1),
                              np.minimum(rn_diag_l, rn_diag_r))
    # horizontal passes per row: forward = min_{j<=i} d[j]+(i-j), backward =
    # min_{j>=i} d[j]+(j-i) (both unit-weight L1 propagation; the chamfer
    # 3/4 diagonal is handled by the vertical passes). The previous backward
    # pass ran the cumulative min over the ALREADY-reversed-back array, i.e.
    # min over the wrong side, which made the whole transform return a
    # negative ramp (rectangle centre: should be +5, measured -19).
    for r in range(h):
        acc = np.minimum.accumulate(d[r] - w1 * idx) + w1 * idx
        d[r] = np.minimum(d[r], acc)
        acc = (np.minimum.accumulate(d[r][::-1] - w1 * idx) + w1 * idx)[::-1]
        d[r] = np.minimum(d[r], acc)
    return d


def build(sp, skin_path, cfg):
    nz = np.load(skin_path.replace(".png", ".loft.npz"))
    mask = nz["mask"].astype(bool)
    aspect = float(nz["aspect"])
    nose = str(nz["nose"])
    ch, cw = mask.shape

    if nose == "right":
        mask = mask[:, ::-1]  # make the nose the leftmost column (-Y)

    L = 12.0                       # canonical body length
    H = L * aspect
    thick_k = float(cfg.get("thick", 1.1) * 0.11)
    px2world = L / float(cw)       # mask pixel -> canonical body length units

    # per-column span and center so thickness lays symmetric on the body line
    d = chamfer_dist(mask)
    span = np.zeros(cw)
    comv = np.zeros(cw)
    for c in range(cw):
        rows = np.where(mask[:, c])[0]
        if len(rows):
            span[c] = rows.max() - rows.min() + 1
            comv[c] = rows.mean()

    ROWS = 224
    COLS = 320
    verts = []
    faces = []
    grid = {}
    col_to_frac = np.linspace(0.5 / COLS, 1 - 0.5 / COLS, COLS)
    row_to_frac = np.linspace(0.5 / ROWS, 1 - 0.5 / ROWS, ROWS)
    mask_i = mask.astype(np.float32)
    for j, vf in enumerate(row_to_frac):
        # mask row (top-based) for this v fraction
        r = int(np.clip((1.0 - vf) * (ch - 1), 0, ch - 1))
        for i, uf in enumerate(col_to_frac):
            c = int(np.clip(uf * (cw - 1), 0, cw - 1))
            if not mask[r, c]:
                continue
            s = max(span[c], 3.0)
            # Lens cross-section (see docstring): half-thickness follows the
            # elliptic profile T*sqrt(n*(2-n)) with n = d/(0.16*s), reaching
            # T = thick_k*s along the centreline and tapering to a knife edge
            # at the silhouette rim (so the mirrored shell closes there).
            # Fins keep small d relative to s and stay membrane-thin.
            n = min(d[r, c] / (0.16 * s + 1.0), 1.0)
            t = thick_k * s * math.sqrt(max(0.0, n * (2.0 - n)))
            t = min(t, 0.30 * s) * px2world
            # world coordinates: body axis along +Y (nose at 0), up = Z
            x = t
            y = uf * L
            z = (vf - 0.5) * H
            idx = len(verts)
            verts.append((x, y, z))
            grid[(j, i)] = idx

    def face(a, b, c, dd, flip):
        q = [a, b, c, dd] if not flip else [dd, c, b, a]
        faces.append(q)

    front = []
    for (j, i), idx in grid.items():
        front.append((j, i, idx))
    frmap = {(j, i): idx for j, i, idx in front}
    for j, i, idx in front:
        r0 = frmap.get((j, i))
        rx = frmap.get((j, i + 1))
        ry = frmap.get((j + 1, i))
        rd = frmap.get((j + 1, i + 1))
        if r0 and rx and ry and rd:
            face(r0, rx, rd, ry, True)  # front, +X, normal +X side
    # back surface: mirror verts on -X
    backmap = {}
    for j, i, idx in front:
        v = verts[idx]
        backmap[(j, i)] = len(verts)
        verts.append((-v[0], v[1], v[2]))
    for (j, i), idx in backmap.items():
        r0 = backmap.get((j, i))
        rx = backmap.get((j, i + 1))
        ry = backmap.get((j + 1, i))
        rd = backmap.get((j + 1, i + 1))
        if r0 and rx and ry and rd:
            face(r0, rx, rd, ry, False)  # back, -X side

    me = bpy.data.meshes.new(sp + "_loft")
    me.from_pydata(verts, [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(sp, me)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    try:
        bpy.ops.object.shade_smooth()
    except Exception:
        pass
    return ob
