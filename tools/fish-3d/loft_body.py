"""Procedural fish body loft: builds a real 3D fish mesh from a silhouette.

The silhouette comes from tools/fish-photo/src (already keyed, leveled and
cropped by prep_fish_skin.py into <skin>.loft.npz). The mesh is an inflated
shell: half-thickness at any point is the true elliptic profile of the
NORMALISED distance-to-edge over the silhouette column - peak
thick_k*span on the column's deepest spine, zero at the rim - so bodies
have a round fish-lens cross-section (~0.22*thick of body depth total)
and fins end up paper-thin without any hand-segmentation. (Pre-v0.27 law A
saturated at 0.40*span PER FACE: an 88%-of-height pancake, two silhouette
sheets hollow between them - human verdict 2026-11-08. Law B fixed that but
clamped d against 0.16*span, leaving a flat slab across tall bodies -
"low-poly" verdict the same day; law C normalises by the column's own max
depth: no plateau, no slab.) The nose is always at -Y (cfg["nose"] overrides
prep's auto-detect for deep-bodied fish) and the mesh is centered,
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
    # prep's auto-detect law ("thinner end = snout") is wrong for deep-bodied
    # small-tailed fish (stripebelly puffer shipped swimming tail-first -
    # human verdict 2026-11-09); cfg["nose"] overrides the photo metadata.
    nose = str(cfg.get("nose", nz["nose"]))
    ch, cw = mask.shape

    if nose == "right":
        mask = mask[:, ::-1]  # make the nose the leftmost column (-Y)

    L = 12.0                       # canonical body length
    H = L * aspect
    thick_k = float(cfg.get("thick", 1.1) * 0.11)
    px2world = L / float(cw)       # mask pixel -> canonical body length units

    # per-column span / centre / max-inside-distance, lightly smoothed: raw
    # per-pixel steps in these made banding in the shaded profile (the
    # "low-poly" verdict 2026-11-09 - smooth normals survived export, the
    # silhouette did not).
    d = chamfer_dist(mask)
    span = np.zeros(cw)
    dcol = np.zeros(cw)
    for c in range(cw):
        rows = np.where(mask[:, c])[0]
        if len(rows):
            span[c] = rows.max() - rows.min() + 1
            dcol[c] = d[rows, c].max()

    def _smooth3(a, passes=2):
        for _ in range(passes):
            a[1:-1] = (a[:-2] + 2.0 * a[1:-1] + a[2:]) / 4.0
        return a
    _smooth3(span)
    _smooth3(dcol)

    ROWS, COLS = cfg.get("grid", (314, 448))
    # cfg["grid"]: loft grid size (default = the shipped 314x448 for every
    # existing species - byte-identical meshes). The full grid samples BELOW
    # mask pixel density (448 cols over a 972px mask), i.e. pure waste: the
    # runtime humuhumu got rebuilt at (176, 124) precisely so NO decimation
    # step sits between mesh and file (decimate_fish.py tore 16-33% odd thick
    # rays into the old sculpt webgl build - the "hollow humu", GATES.md).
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
            # True elliptic cross-section (see docstring): half-thickness is
            # T*sqrt(1-u^2) with u the NORMALISED lateral distance to the
            # silhouette (0 on the deepest spine of the column, 1 at the rim),
            # so there is no saturated plateau across wide bodies - the old
            # d/(0.16*span) clamp made the middle of every tall fish a flat
            # slab with a rounded shoulder, which read as low-poly/plastic.
            # Column amplitude still fades for membrane-thin columns (fins).
            D = dcol[c]
            n0 = min(D / (0.16 * s + 1.0), 1.0)
            u = (D - d[r, c]) / (D + 1e-6)
            t = thick_k * s * math.sqrt(max(0.0, n0 * (2.0 - n0)))
            t *= math.sqrt(max(0.0, 1.0 - u * u))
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
