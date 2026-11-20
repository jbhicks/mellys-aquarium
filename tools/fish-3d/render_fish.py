"""Generic per-species fish renderer (fish 3D render pipeline).

Pipeline per species (from fish_cfg.SPECIES):
  1. import the GLB sculpt, merge the exporter's chunk meshes
  2. normalize axes: the longest world axis becomes the body axis; the
     thinnest becomes the camera-facing thickness axis; the remainder is up
  3. point the nose at -Y (auto), level the mouth-to-tail spine
  4. stretch vertically to the src skin's aspect ratio (horizontal inflation
     for rounder species too, e.g. the puffer from the parrot base)
  5. planar side-project the skin, eye-alignment v-scale applied
  6. render N swim frames: spine wave + pitch lean + yaw breathing, at 2x
     the species' existing sheet cell size, transparent PNG.

Usage:
  blender --background --python tools/fish-3d/render_fish.py -- <species> [outdir]
"""
import bpy
import json
import math
import mathutils
import numpy as np
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fish_cfg import SPECIES  # noqa: E402

args = sys.argv[sys.argv.index("--") + 1:]
sp = args[0]
outdir = os.path.abspath(args[1] if len(args) > 1 else "tools/fish-3d/build/frames")
os.makedirs(outdir, exist_ok=True)

cfg = SPECIES[sp]
root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
glb = os.path.join(root, "tools", "fish-3d", "models", cfg.get("model", ""))
skin = os.path.join(root, "tools", "fish-3d", "build", "skins", sp + "_skin.png")
if not os.path.exists(skin):
    # A missing prepared skin used to fall through to the raw chroma-baked
    # source, whose magenta background the fin geometry samples - the whole
    # fish came out with magenta fins (that is what the yellow tang's turn
    # sheet did). Refuse instead, unless the fallback is asked for.
    if not os.environ.get("FISH_ALLOW_RAW"):
        print("FATAL: prepared skin missing for %s: %s" % (sp, skin))
        print("Run: python tools/fish-3d/prep_fish_skin.py "
              "tools/fish-photo/src/%s %s" % (cfg["src"], skin))
        print("Set FISH_ALLOW_RAW=1 to render the raw (magenta-backed) source.")
        sys.exit(2)
    skin = None
meta = {}
cell_px = None
# prefer the current repo sheet for engine-consistent cell size
sheet_path = os.path.join(root, "images", "fish", sp + "_r.png")
sheet_img = bpy.data.images.load(sheet_path) if os.path.exists(sheet_path) else None
if sheet_img:
    w, h = sheet_img.size
    cell_px = (w // 6, h)
    print(sp, "repo sheet cell:", cell_px, "skin:", skin)
skin = skin or os.path.join(root, "tools", "fish-photo", "src", cfg["src"])
meta_path = skin + ".json"
meta = json.load(open(meta_path)) if os.path.exists(meta_path) else {}

bpy.ops.wm.read_factory_settings(use_empty=True)
if cfg.get("loft"):
    import loft_body
    sp_skin = skin
    fish = loft_body.build(sp, sp_skin, cfg)
    L = 12.0
    coords = np.array([v.co for v in fish.data.vertices])
    ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
    zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
    yc, zc = (ymin + ymax) / 2, (zmin + zmax) / 2
else:
    bpy.ops.import_scene.gltf(filepath=glb)
    meshes = [ob for ob in bpy.data.objects if ob.type == "MESH"]
    print(sp, "chunks:", len(meshes))
    for ob in meshes:
        ob.data.transform(ob.matrix_world)
        ob.matrix_world = mathutils.Matrix.Identity(4)
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    fish = bpy.context.view_layer.objects.active
    fish.name = sp
    coords = None

# ---- normalize axes: longest -> body axis (Y), thinnest -> camera axis (X)
# (the loft mesh is already canonical: axis order, level and aspect)
if not cfg.get("loft"):
    coords = np.array([v.co for v in fish.data.vertices])
    ext = coords.max(axis=0) - coords.min(axis=0)
    order = list(np.argsort(-ext))  # [0]=longest, [1]=middle, [2]=thinnest
    # rebuild axes: Y_new = longest (body), Z_new = middle (up), X_new = thinnest
    perm = np.zeros((4, 4))
    perm[3, 3] = 1.0
    perm[1, order[0]] = 1
    perm[2, order[1]] = 1
    perm[0, order[2]] = 1
    fish.data.transform(mathutils.Matrix(perm))
    coords = np.array([v.co for v in fish.data.vertices])
    ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
    zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
    L, H0 = ymax - ymin, zmax - zmin
    print("axes normalized: L=%.2f H=%.2f X(span)=%.2f" % (
        L, H0, coords[:, 0].max() - coords[:, 0].min()))

    # ---- nose to -Y (small cross-section span end)
    h1 = coords[coords[:, 1] < ymin + L * 0.06, 2]
    h2 = coords[coords[:, 1] > ymax - L * 0.06, 2]
    if (h1.max() - h1.min()) > (h2.max() - h2.min()):
        fish.data.transform(mathutils.Matrix.Rotation(math.pi, 4, "Z"))
        print("nose was at +Y; rotated 180")
    # span law override: some sculpts have a smaller cross-section at the tail
    # than at the head (hawaiian_sergeant_v2: compact forked tail vs deep
    # nape), so the thin-end law lands the nose on the tail and everything
    # downstream (u, fin_s, the wave) runs backwards. cfg says which end is
    # the nose; rotate once and the laws re-derive consistently from it.
    if cfg.get("orient_flip"):
        fish.data.transform(mathutils.Matrix.Rotation(math.pi, 4, "Z"))
        print("orient_flip: span rule disagreed with cfg; rotated 180 (cfg nose)")
    coords = np.array([v.co for v in fish.data.vertices])

    # ---- level the spine
    ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
    zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
    L = ymax - ymin
    def slice_z(fr):
        y0 = ymin + L * fr
        sel = np.abs(coords[:, 1] - y0) < L * 0.035
        return coords[sel, 2].mean()
    z_a, z_b = slice_z(0.12), slice_z(0.88)
    zc = (zmin + zmax) / 2
    tilt = math.atan2(z_b - z_a, 0.76 * L)
    fish.data.transform(mathutils.Matrix.Translation((0, 0, zc)) @
                        mathutils.Matrix.Rotation(-tilt, 4, "X") @
                        mathutils.Matrix.Translation((0, 0, -zc)))
    coords = np.array([v.co for v in fish.data.vertices])
    z_a2, z_b2 = slice_z(0.12), slice_z(0.88)
    print("after level: z %.2f -> %.2f (residual %.1f deg)" % (
        z_a2, z_b2, math.degrees(math.atan2(z_b2 - z_a2, 0.76 * L))))

    # ---- thickness inflation (rounder species) and vertical stretch to skin
    if cfg.get("inflate"):
        f = cfg["inflate"]
        fish.data.transform(mathutils.Matrix.Scale(f, 4, (1, 0, 0)))
        print("lateral inflate x%.2f" % f)
    skin_aspect = meta.get("aspect") or (zmax - zmin) / L
    coords = np.array([v.co for v in fish.data.vertices])
    zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
    H = zmax - zmin
    stretch = skin_aspect / (H / L)
    if abs(stretch - 1) > 0.01:
        fish.data.transform(mathutils.Matrix.Scale(stretch, 4, (0, 0, 1)))
        print("vertical stretch x%.3f (skin aspect %.3f)" % (stretch, skin_aspect))

coords = np.array([v.co for v in fish.data.vertices])
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L, H = ymax - ymin, zmax - zmin
yc, zc = (ymin + ymax) / 2, (zmin + zmax) / 2
print("final bounds: L=%.2f H=%.2f" % (L, H))

# ---- skin material with planar projection
img = bpy.data.images.load(skin)
mat = bpy.data.materials.new("skin")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
outn = nt.nodes.new("ShaderNodeOutputMaterial")
if os.environ.get("FISH_FLAT"):
    emt = nt.nodes.new("ShaderNodeEmission")
    emt.inputs["Strength"].default_value = 1.0
    nt.links.new(tex.outputs["Color"], emt.inputs["Color"])
    nt.links.new(emt.outputs["Emission"], outn.inputs["Surface"])
else:
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Specular IOR Level"].default_value = 0.3
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    if os.environ.get("FISH_MAT"):
        # FISH_MAT=1: the material pass Sachs' rig had.
        #  - subsurface: a real fish's fins are thin and glow warm when
        #    the sun is behind them. Our "fins" are the body's silhouette
        #    extended, so the thin geometry picks it up and the body is
        #    barely affected.
        #  - roughness breakup: a wet body is not a uniform gloss, the
        #    scales catch light unevenly.
        bsdf.inputs["Subsurface Weight"].default_value = 0.16
        if "Subsurface Radius" in bsdf.inputs:
            bsdf.inputs["Subsurface Radius"].default_value = (0.05, 0.018, 0.010)
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.12
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 55.0
        noise.inputs["Detail"].default_value = 3.0
        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.35
        ramp.color_ramp.elements[0].color = (0.36, 0.36, 0.36, 1)
        ramp.color_ramp.elements[1].position = 0.72
        ramp.color_ramp.elements[1].color = (0.54, 0.54, 0.54, 1)
        nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
        # a wet fish is glossy, but not a chrome ball
        bsdf.inputs["Specular IOR Level"].default_value = 0.22
        # v0.25.1: the skin is a surface, not a painted sheet. A fine bump
        # breaks the highlight into scale-sized glints, and a slow mottle
        # keeps the colour from being flat.
        fine = nt.nodes.new("ShaderNodeTexNoise")
        fine.inputs["Scale"].default_value = 190.0
        fine.inputs["Detail"].default_value = 2.0
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.16
        bump.inputs["Distance"].default_value = 0.01
        nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
        if "Normal" in bsdf.inputs:
            nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        mottle = nt.nodes.new("ShaderNodeTexNoise")
        mottle.inputs["Scale"].default_value = 11.0
        mottle.inputs["Detail"].default_value = 2.0
        mramp = nt.nodes.new("ShaderNodeValToRGB")
        mramp.color_ramp.elements[0].position = 0.35
        mramp.color_ramp.elements[0].color = (0.88, 0.88, 0.88, 1)
        mramp.color_ramp.elements[1].position = 0.68
        mramp.color_ramp.elements[1].color = (1.08, 1.08, 1.08, 1)
        nt.links.new(mottle.outputs["Fac"], mramp.inputs["Fac"])
        skin_mix = nt.nodes.new("ShaderNodeMixRGB")
        skin_mix.blend_type = "MULTIPLY"
        skin_mix.inputs["Fac"].default_value = 0.65
        nt.links.new(tex.outputs["Color"], skin_mix.inputs["Color1"])
        nt.links.new(mramp.outputs["Color"], skin_mix.inputs["Color2"])
        nt.links.new(skin_mix.outputs["Color"], bsdf.inputs["Base Color"])
        print("FISH_MAT: subsurface + roughness breakup + scale bump on")
    nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])
fish.data.materials.clear()
fish.data.materials.append(mat)

uvs = fish.data.uv_layers.new(name="side")
u_raw = (coords[:, 1] - ymin) / (ymax - ymin)
# u must count nose->tail; the skin's nose side decides the flip
u = u_raw if meta.get("nose", "left") == "left" else 1.0 - u_raw
v_scale = 1.0 / (1.0 + meta.get("pad_bottom", 0.0))
v = (coords[:, 2] - zmin) / (zmax - zmin) * v_scale
for li, lp in enumerate(fish.data.loops):
    uvs.data[li].uv = (u[lp.vertex_index], v[lp.vertex_index])
uvs.active = True
uvs.active_render = True

# ---- v0.25.1: the fins get their own material
#
# The dorsal, anal and caudal fins of a sculpt are separate geometry that
# reaches past the painted body, so their UVs fall outside the skin
# islands and sample the chroma margin (that is the magenta fin). Here we
# find those vertices, pull their UVs back onto the body edge so they
# take the body's colour, and give them their own material: a translucent
# membrane with visible fin rays. Real fins are thin and glow when the sun
# is behind them; painted body texture does not.
if (os.environ.get("FISH_FIN") or os.environ.get("FISH_GLTF")) and not os.environ.get("FISH_FLAT"):
    IW = img.size[0]
    IH = img.size[1]
    # Fin-attribute law (measured 2026-11-12, pilot/fish_fin_coverage.py): the
    # production skin is RGB - prep_fish_skin keys the background INTO a body-
    # gradient fill and saves three channels - so this image's alpha is 1.0
    # everywhere, the old silhouette read flagged nothing, and every shipping
    # pipeline GLB exported COLOR_0 red identically zero. The silhouette is the
    # PREPARED MASK sidecar (<skin>.loft.npz: leveled, cropped keying at crop
    # resolution cw*ch, PIL photo order, row 0 = top). The production skin
    # bytes are untouched - this is classification for the vertex attribute,
    # not a change to what renders.
    sil = None   # bool [bottom-up row, image column] at skin resolution
    zone = None  # bool, same grid: thin-membrane zone INSIDE the silhouette
    nz_path = skin.replace(".png", ".loft.npz")
    if os.path.exists(nz_path):
        nz = np.load(nz_path)
        mk = np.asarray(nz["mask"]).astype(bool)
        mh, mw = mk.shape
        # nearest resample crop(mh,mw) -> skin(IH,IW). u is already image-column
        # space (the nose flip is folded into u by the UV block above), v is
        # bottom-up, so index top-based rows in reverse, then no flip needed.
        r_top = np.minimum((np.arange(IH)[::-1] * mh) // IH, mh - 1)
        c_ix = np.minimum((np.arange(IW) * mw) // IW, mw - 1)
        sil = mk[r_top][:, c_ix]
        # Registration law, measured per export (2026-11-13): some shipping GLBs
        # carry skin UVs that run BACKWARD along the body - the documented,
        # load-bearing puffer flip:true / parrot flipU:true pathology, visible
        # as corr(u,z) = -1. A mask applied in that u space is then MIRRORED
        # against the geometry, and the silhouette law flags whole body flanks
        # as fins (measured on the puffer candidate: 13% outside-flagged, body-
        # thick). Decide by measurement, not species knowledge: correlate the
        # geometry's own per-column vertical extent against the mask's, direct
        # and u-mirrored, and take whichever registration fits.
        nose_u = meta.get("nose", "left")
        NB = 64
        b_ix = np.clip((u * NB).astype(int), 0, NB - 1)
        gh = np.full(NB, np.nan)
        gl_ = np.full(NB, np.nan)
        for k in range(NB):
            sel = b_ix == k
            if sel.sum() > 50:
                gh[k] = np.percentile(v[sel], 99.0)
                gl_[k] = np.percentile(v[sel], 1.0)
        edges = np.linspace(0, IW, NB + 1).astype(int)
        mh_hi = np.full(NB, np.nan)
        mh_lo = np.full(NB, np.nan)
        for k in range(NB):
            rows = np.where(sil[:, edges[k]:max(edges[k] + 1, edges[k + 1])].any(axis=1))[0]
            if len(rows):
                mh_hi[k] = rows.max() / float(IH - 1)
                mh_lo[k] = rows.min() / float(IH - 1)
        ok = ~np.isnan(gh) & ~np.isnan(mh_hi)

        def _corr(a, b):
            a = a - a.mean()
            b = b - b.mean()
            return float((a * b).mean() / (np.sqrt((a * a).mean() * (b * b).mean()) + 1e-12))

        sc_d = _corr(gh[ok], mh_hi[ok]) + _corr(gl_[ok], mh_lo[ok])
        sc_m = _corr(gh[ok], mh_hi[::-1][ok]) + _corr(gl_[ok], mh_lo[::-1][ok])
        if sc_m > sc_d:
            print("FISH_FIN: mask registration is MIRRORED against the geometry"
                  " (score %.2f vs direct %.2f) - unmirroring for classification"
                  " (this file's UV runs backwards; cf. studio flip flags)"
                  % (sc_m, sc_d))
            sil = sil[:, ::-1]
            nose_u = "left" if nose_u == "left" else "right"  # mirror the band
        else:
            print("FISH_FIN: mask registration direct (score %.2f vs mirrored %.2f)"
                  % (sc_d, sc_m))
        # Two-axis thin-membrane law (calibrated on all 10 prepared masks,
        # 2026-11-12): BODY = pixels admitting BOTH a horizontal segment of
        # 6% of body length AND a vertical segment of 13% of body height
        # inside the silhouette; MEMBRANE = the rest (thin in either axis:
        # the fanned caudal sheet, ray fields, fin tips). Measured body-core
        # false positive <=0.1% of mid-body mask. The known gap - a long low
        # sail SITTING on the body (the tang dorsal/anal) is outside neither
        # axis - is CLOSED 2026-11-20 by the envelope-ridge law below
        # (pilot/sail_env_probe.py census).
        def _h_open(m, r):
            w_ = m.shape[1]
            r = max(1, int(r))
            rl = np.zeros_like(m, dtype=np.int32)
            for c in range(w_):
                rl[:, c] = np.where(m[:, c], (rl[:, c - 1] if c else 0) + 1, 0)
            fits = rl >= r
            core = np.zeros_like(m)
            for k in range(r):
                core[:, :w_ - k] |= fits[:, k:]
            return core

        def _h_runs(m):
            out = np.zeros_like(m, dtype=np.int32)
            for c in range(m.shape[1]):
                out[:, c] = np.where(m[:, c], (out[:, c - 1] if c else 0) + 1, 0)
            return out
        zone = sil & ~(_h_open(sil, 0.06 * IW) & _h_open(sil.T, 0.13 * IH).T)
        # Envelope-ridge law (FISH-ART-02 sail-on-body clause, 2026-11-20): the
        # two-axis law above cannot see a long low sail sitting ON the body - it
        # is thin in neither axis. Opening the silhouette by a DISK of radius
        # 0.08*IH keeps exactly the thick torso (a disk fits) and drops the
        # sail; ridge = mask minus envelope, kept where its vertical run is
        # >= 0.025*IH (notch slivers are not membrane; the depth law came from
        # the census of all 21 prepared masks - pilot/sail_env_probe.py).
        # Documented failure modes: fused fin-base wedges get flagged (harmless
        # - those vertices should flutter); very tight crops can flag bbox-edge
        # columns (raccoon_butterfly_v2). Zero torso-flank misclassification
        # under eye review at every tested radius.
        def _disk_open(m, r):
            r = max(2, int(r))
            Hh, Ww = m.shape
            rl = _h_runs(m)
            er = np.ones_like(m)
            rows = np.arange(Hh)
            for dy in range(-r, r + 1):
                w = int(np.floor(np.sqrt(r * r - dy * dy)))
                ysrc = np.clip(rows + dy, 0, Hh - 1)
                cond = rl[np.ix_(ysrc, np.clip(np.arange(Ww) + w, 0, Ww - 1))] >= 2 * w + 1
                er &= cond & ((rows + dy) >= 0)[:, None] & ((rows + dy) < Hh)[:, None]
            op = np.zeros_like(m)
            for dy in range(-r, r + 1):
                w = int(np.floor(np.sqrt(r * r - dy * dy)))
                if w >= Ww:
                    continue
                src = er[np.clip(rows + dy, 0, Hh - 1), :]
                bad = (rows + dy < 0) | (rows + dy >= Hh)
                cs = np.cumsum(src, axis=1)
                idx = np.arange(Ww)
                lft = idx - w - 1
                acc = cs[:, np.clip(idx + w, 0, Ww - 1)] \
                    - np.where(lft >= 0, cs[:, np.clip(lft, 0, Ww - 1)], 0)
                acc[bad, :] = 0
                op |= acc >= 1
            return op & m

        def _v_depth(m, minlen):
            keep = np.zeros_like(m)
            minlen = max(2, int(minlen))
            for x in range(m.shape[1]):
                idx = np.flatnonzero(m[:, x])
                if not len(idx):
                    continue
                split = np.r_[0, np.flatnonzero(np.diff(idx) > 1) + 1]
                ends = np.r_[split[1:], len(idx)]
                for s, e in zip(split, ends):
                    if e - s >= minlen:
                        keep[idx[s]:idx[e - 1] + 1, x] = True
            return keep

        ridge = sil & ~_disk_open(sil, 0.08 * IH) & ~zone
        zone = zone | _v_depth(ridge, 0.025 * IH)
        nb = int(0.10 * IW)   # anatomically nothing fin-shaped ahead of the head
        if nose_u == "left":
            zone[:, :nb] = False
        else:
            zone[:, IW - nb:] = False
    else:
        nose_u = meta.get("nose", "left")
        px = np.empty(IW * IH * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        sil = px.reshape(IH, IW, 4)[:, :, 3] > 0.5
        print("FISH_FIN: no %s sidecar - silhouette falls back to image alpha"
              " (on an RGB prepared skin this flags NOTHING and the fin gate"
              " fails the export: prep the mask or grade the file RAW)"
              % os.path.basename(nz_path))
    # vertical extent of the opaque body in every u column (image rows are
    # bottom-up in Blender, so row/IH is already v)
    vlo = np.zeros(IW)
    vhi = np.zeros(IW)
    filled = np.zeros(IW, dtype=bool)
    for x in range(IW):
        rows = np.where(sil[:, x])[0]
        if len(rows):
            vlo[x] = rows.min() / float(IH - 1)
            vhi[x] = rows.max() / float(IH - 1)
            filled[x] = True
    if filled.sum() > 4:
        # columns the fish does not reach take the nearest filled column
        idx = np.where(filled)[0]
        for x in range(IW):
            if not filled[x]:
                j = idx[np.argmin(np.abs(idx - x))]
                vlo[x] = vlo[j]
                vhi[x] = vhi[j]
        ui = np.clip((u * (IW - 1)).astype(int), 0, IW - 1)
        vlo_i = vlo[ui]
        vhi_i = vhi[ui]
        outside = (v < vlo_i - 0.004) | (v > vhi_i + 0.004)
        # The nose band is exempt from the OUTSIDE law too (RAW demo measured
        # 2026-11-12): a sculpted snout rounds out ABOVE the photo's head
        # profile, which tapers down toward the mouth line - the flags sat at
        # mid-body height to g=0.12, a thin sheet, not a fin. Anatomically no
        # fin lies ahead of the head; 0.15 is margin over the measured snout.
        nb_out = int(0.15 * IW)
        if nose_u == "left":
            outside &= ui >= nb_out
        else:
            outside &= ui < IW - nb_out
        n_out = int(outside.sum())
        if zone is not None:
            # loft geometry lives INSIDE the mask, so the silhouette test above
            # cannot see its fins; the thin-region zone is what flags them
            vi = np.clip((v * (IH - 1)).astype(int), 0, IH - 1)
            in_zone = zone[vi, ui] & ~outside
            outside = outside | in_zone
            print("FISH_FIN: %d verts past the silhouette, %d in thin-membrane"
                  " zone, %d total fin-flagged of %d"
                  % (n_out, int(in_zone.sum()), int(outside.sum()), len(outside)))

        # ---- v0.26.0: export the rest pose for the WebGL build ----
        # FISH_GLTF=1 writes a .glb with the mesh in its rest pose, the
        # planar skin UVs and the skin texture packed in. Two values ride
        # along in a vertex colour attribute so the shader does not need
        # to know Blender's axes: r = "this vertex is fin geometry",
        # g = "how far along the body it is" (0 at the nose, 1 at the
        # tail). The swim wave is analytic, so the same maths that baked
        # six frames for the Roku can run continuously in a vertex shader.
        if os.environ.get("FISH_GLTF"):
            try:
                # s = how far along the body this vertex is (0 nose, 1 tail);
                # the same measure the swim wave uses
                s_here = (coords[:, 1] - ymin) / (ymax - ymin)
                if cfg.get("gltf_s_flip"):
                    s_here = 1.0 - s_here
                    print("FISH_GLTF: s flipped (nose convention fix)")
                attr = fish.data.color_attributes.new(
                    name="fin_s", type="BYTE_COLOR", domain="POINT")
                for i in range(len(fish.data.vertices)):
                    flag = 1.0 if outside[i] else 0.0
                    attr.data[i].color = (flag, float(s_here[i]), 0.0, 1.0)
                # the sculpt brought its own UV and colour layers; drop them so
                # the exporter writes exactly one of each (otherwise TEXCOORD_0
                # ends up being the wrong one and the skin samples nowhere)
                for lay in list(fish.data.uv_layers):
                    if lay.name != "side":
                        fish.data.uv_layers.remove(lay)
                for att in list(fish.data.color_attributes):
                    if att.name != "fin_s":
                        fish.data.color_attributes.remove(att)
                fish.data.uv_layers.active = fish.data.uv_layers["side"]
                # make fin_s the *active* colour layer, otherwise the glTF
                # exporter writes its own default white layer as COLOR_0 and
                # our data ends up in COLOR_1
                try:
                    fish.data.color_attributes.active_color = attr
                except Exception:
                    fish.data.color_attributes.active_color_index = 0
                print("FISH_GLTF: vertex attribute fin_s written")
            except Exception as e:
                print("FISH_GLTF: color attribute failed:", e)

        if os.environ.get("FISH_GLTF"):
            try:
                glb_dir = os.path.join(root, "tools", "fish-3d", "build", "gltf")
                if not os.path.isdir(glb_dir):
                    os.makedirs(glb_dir)
                glb_path = os.environ.get("FISH_GLTF_OUT") or os.path.join(
                    glb_dir, "%s.glb" % sp)
                bpy.ops.object.select_all(action="DESELECT")
                fish.select_set(True)
                bpy.context.view_layer.objects.active = fish
                if cfg.get("gltf_rot_y_180"):
                    # orientation fix: needs validated axis/apply for this pipeline; s_flip is correct.
                    # Keep live assets on existing flip until end-to-end verified.
                    print("FISH_GLTF: gltf_rot_y_180 configured (orientation validation pending; s_flip applied)")
                want = dict(
                    filepath=glb_path,
                    export_format="GLB",
                    export_cameras=False,
                    export_lights=False,
                    export_yup=True,
                    export_apply=False,
                    export_texcoords=True,
                    export_normals=True,
                    export_materials="EXPORT",
                    export_colors=True,
                    export_animations=False,
                    export_image_format="AUTO",
                    use_selection=True,
                    export_all_vertex_colors=False,
                    export_active_vertex_color_when_no_material=False,
                    export_vertex_color="ACTIVE",
                )
                # the exporter's argument names moved around between Blender
                # versions, so pass only what this build actually has
                have = set(bpy.ops.export_scene.gltf.get_rna_type().properties.keys())
                if "export_selected" in have:
                    want["export_selected"] = True
                    want.pop("use_selection", None)
                bpy.ops.export_scene.gltf(**{k: v for k, v in want.items() if k in have})
                print("FISH_GLTF: wrote", glb_path)
            except Exception as e:
                print("FISH_GLTF: export failed:", e)
            if os.environ.get("FISH_GLTF_ONLY"):
                print("FISH_GLTF_ONLY: skipping frame renders")
                sys.exit(0)

        if outside.any():
            v_new = np.clip(v, vlo_i, vhi_i)
            for li, lp in enumerate(fish.data.loops):
                vi = lp.vertex_index
                uvs.data[li].uv = (u[vi], v_new[vi])
            # the fin material: translucent membrane + fin rays
            fin_mat = bpy.data.materials.new("fin")
            fin_mat.use_nodes = True
            fnt = fin_mat.node_tree
            fnt.nodes.clear()
            ftex = fnt.nodes.new("ShaderNodeTexImage")
            ftex.image = img
            ftex.interpolation = "Cubic"
            fbsdf = fnt.nodes.new("ShaderNodeBsdfPrincipled")
            fbsdf.inputs["Roughness"].default_value = 0.42
            fbsdf.inputs["Specular IOR Level"].default_value = 0.25
            # a fin is a thin membrane: lighter than the body and warm
            mix = fnt.nodes.new("ShaderNodeMixRGB")
            mix.blend_type = "MIX"
            mix.inputs["Fac"].default_value = 0.45
            mix.inputs["Color2"].default_value = (0.96, 0.93, 0.84, 1)
            # fin rays: bands across the body, the way the rays run in a
            # dorsal or caudal fin
            wave = fnt.nodes.new("ShaderNodeTexWave")
            wave.wave_type = "BANDS"
            wave.bands_direction = "X"
            wave.inputs["Scale"].default_value = 26.0
            wave.inputs["Distortion"].default_value = 1.2
            wramp = fnt.nodes.new("ShaderNodeValToRGB")
            wramp.color_ramp.elements[0].position = 0.35
            wramp.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1)
            wramp.color_ramp.elements[1].position = 0.65
            wramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
            fnt.links.new(wave.outputs["Fac"], wramp.inputs["Fac"])
            rays = fnt.nodes.new("ShaderNodeMixRGB")
            rays.blend_type = "MULTIPLY"
            rays.inputs["Fac"].default_value = 1.0
            fnt.links.new(mix.outputs["Color"], rays.inputs["Color1"])
            fnt.links.new(wramp.outputs["Color"], rays.inputs["Color2"])
            fnt.links.new(rays.outputs["Color"], fbsdf.inputs["Base Color"])
            fbsdf.inputs["Subsurface Weight"].default_value = 0.55
            if "Subsurface Radius" in fbsdf.inputs:
                fbsdf.inputs["Subsurface Radius"].default_value = (0.09, 0.05, 0.03)
            if "Subsurface Scale" in fbsdf.inputs:
                fbsdf.inputs["Subsurface Scale"].default_value = 0.08
            if hasattr(fbsdf, "subsurface_method"):
                try:
                    fbsdf.subsurface_method = "RANDOM_WALK"
                except Exception:
                    pass
            fout = fnt.nodes.new("ShaderNodeOutputMaterial")
            fnt.links.new(fbsdf.outputs["BSDF"], fout.inputs["Surface"])
            fish.data.materials.append(fin_mat)
            marked = 0
            for poly in fish.data.polygons:
                vids = [lp.vertex_index for lp in
                        fish.data.loops[poly.loop_start:poly.loop_start + poly.loop_total]]
                if vids and all(outside[vi] for vi in vids):
                    poly.material_index = 1
                    marked += 1
            print("FISH_FIN: %d fin vertices, %d fin polygons" % (n_out, marked))

# ---- lights: front key (sun, tracked), top sun, blue-green bounce
#
# Two rigs. "studio" (default) is the v0.18.x rig: a strong key from the
# camera side, like a portrait light. "scene" (FISH_RIG=scene) matches the
# light the reef is actually lit by: the sun is overhead (the background's
# shafts come from above), the flank gets a soft cool fill instead of a
# key, and the belly picks up the warm bounce off the sand. That is the
# difference between a fish that was lit in this tank and one that was lit
# on a table in a studio and dropped into the tank.
scn = bpy.context.scene
rig = os.environ.get("FISH_RIG", "studio")
ketgt = bpy.data.objects.new("keytgt", None)
scn.collection.objects.link(ketgt)
ketgt.location = (0, yc, zc)
key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="SUN"))
scn.collection.objects.link(key)
key.data.energy = 2.9
key.data.color = (1.0, 0.985, 0.95)
key.location = (26, yc, zc + 5)
kcon = key.constraints.new("TRACK_TO")
kcon.target = ketgt
topsun = bpy.data.objects.new("top", bpy.data.lights.new("top", type="SUN"))
scn.collection.objects.link(topsun)
topsun.data.energy = 1.7
topsun.data.color = (1.0, 0.98, 0.92)
topsun.rotation_euler = (math.radians(35), 0, math.radians(90))
filll = bpy.data.objects.new("fill", bpy.data.lights.new("fill", type="SUN"))
scn.collection.objects.link(filll)
filll.data.energy = 0.75
filll.data.color = (0.30, 0.62, 0.70)
filll.rotation_euler = (math.radians(150), 0, math.radians(200))
scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True
bgn = scn.world.node_tree.nodes.get("Background")
bgn.inputs[0].default_value = (0.18, 0.34, 0.44, 1)
bgn.inputs[1].default_value = 0.55
if rig == "scene":
    # sun overhead, soft cool fill from the camera side, warm sand bounce
    key.data.energy = 1.05
    key.data.color = (0.80, 0.90, 1.0)
    topsun.data.energy = 3.2
    topsun.data.color = (1.0, 0.97, 0.87)
    topsun.rotation_euler = (math.radians(14), 0, math.radians(90))
    filll.data.energy = 0.95
    filll.data.color = (1.0, 0.84, 0.60)
    bgn.inputs[0].default_value = (0.20, 0.38, 0.48, 1)
    bgn.inputs[1].default_value = 0.78
    print("FISH_RIG=scene: overhead sun, cool flank fill, warm sand bounce")

# ---- camera: ortho side view; frame the fish to fill the species cell
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"
cell_px = cell_px or (220, 216)
cam.data.ortho_scale = (ymax - ymin) * cell_px[0] / (cell_px[0] - 14.0)
cam.location = (50, yc, zc)
con = cam.constraints.new("TRACK_TO")
con.target = ketgt
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"

scn.render.engine = "BLENDER_EEVEE"
scn.render.film_transparent = not bool(os.environ.get("FISH_FLAT"))
scn.render.resolution_x = cell_px[0]
scn.render.resolution_y = cell_px[1]
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
scn.view_settings.look = "None"
scn.view_settings.view_transform = "Standard"

# ---- swim: spine wave + pitch lean + yaw breathing
# -- turn mode: renders the turn-through poses instead
turn_mode = "--turn" in sys.argv
base = coords.copy()
NFRAMES = 6
s = (base[:, 1] - ymin) / (ymax - ymin)
wave_lead = getattr(bpy.types, "SPEC_WAVE_LEAD", None)
if turn_mode:
    yaws = [math.radians(28.0), math.radians(58.0), math.radians(85.0)]
    for fi in range(3):
        c2 = base.copy()
        M = mathutils.Matrix.Translation(pivot := mathutils.Vector(base.mean(axis=0))) @ \
            mathutils.Matrix.Rotation(yaws[fi], 4, "Z") @ \
            mathutils.Matrix.Translation(-pivot)
        arr = np.array(M)
        c2 = c2 @ arr[:3, :3].T + arr[:3, 3]
        fish.data.vertices.foreach_set("co", c2.reshape(-1))
        fish.data.update()
        scn.render.filepath = os.path.join(outdir, "turn_f%d.png" % fi)
        bpy.ops.render.render(write_still=True)
        print("turn frame %d -> %s" % (fi, scn.render.filepath))
    print("TURN FRAMES DONE", sp)
    sys.exit(0)
amp = 0.26 * (np.clip(s - 0.16, 0, None) / 0.84) ** 2.2 * (ymax - ymin)
tail_extra = (np.clip(s - 0.88, 0, None) / 0.12) * 0.02 * L
# v0.25.0: the caudal fin trails the peduncle. A real tail lags the body
# by a beat - that lag is most of what makes a swimming fish read as an
# animal with momentum instead of a wave sliding through it. The lag is a
# phase delay that grows through the last 14% of the body.
fin_mask = np.clip((s - 0.86) / 0.14, 0.0, 1.0) ** 1.4
lag = 0.13 * fin_mask
pivot = mathutils.Vector(base.mean(axis=0))
for fr in range(NFRAMES):
    phi = fr / NFRAMES
    c2 = base.copy()
    c2[:, 0] = base[:, 0] + amp * np.sin(2 * math.pi * (phi - 0.80 * s - lag))
    c2[:, 2] = base[:, 2] + tail_extra * np.sin(2 * math.pi * (phi - 0.9 * s - lag * 0.6))
    c2[:, 2] += 0.026 * L * np.sin(2 * math.pi * phi)
    th_p = math.radians(2.1) * math.sin(2 * math.pi * (phi + 0.12))
    Mx = mathutils.Matrix.Rotation(th_p, 4, "X")
    th_y = math.radians(4.0) * math.sin(2 * math.pi * phi)
    Mz = mathutils.Matrix.Rotation(th_y, 4, "Z")
    M = mathutils.Matrix.Translation(pivot) @ Mz @ Mx @ \
        mathutils.Matrix.Translation(-pivot)
    arr = np.array(M)
    c2 = c2 @ arr[:3, :3].T + arr[:3, 3]
    fish.data.vertices.foreach_set("co", c2.reshape(-1))
    fish.data.update()
    scn.render.filepath = os.path.join(outdir, "%s_f%d.png" % (sp, fr))
    bpy.ops.render.render(write_still=True)
    print("frame %d done -> %s" % (fr, scn.render.filepath))
print("ALL FRAMES DONE", sp)
