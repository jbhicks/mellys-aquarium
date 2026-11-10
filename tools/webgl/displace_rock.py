"""Give the reef's hero rocks real silhouette relief without moving their footprint or their height.

WHY THIS EXISTS. The human verdict was "incredibly low-poly and looks terrible", and pilot/reef_detail_density.py
measured the cause instead of guessing it: rock_09 is 12,416 faces on instances up to 4.8 world units tall, i.e.
627 faces per 1000 screen px^2 against a reef median of 2,673. It also measured what stops the obvious fix: the
file has NO face headroom (its "source" on disk IS the deployed mesh), so re-decimating at a bigger budget cannot
add detail. What the asset DOES carry is a 2K tangent-space normal map - the relief already exists as data, but it
is only ever faked per-pixel, so the silhouette and the self-shadowing stay a smooth lump while the shading
pretends to be rough. That mismatch is what reads as low-poly.

THE CONSTRAINT THAT SETS THE WHOLE DESIGN. The rock's height axis is the asset's THIN axis: the file extents are
0.0740 x 0.0329 x 0.1446 (measured from the raw BIN vertices) and main.js places instances with
`scale = h / bh`, bh = the Y span = 0.0329. So ANY relief that grows the Y span changes bh, which rescales every
one of the 52 rock instances and shifts every junction the silhouette probes measured - a file-only change that
breaks clause 2 from underneath the probes. Therefore displacement here uses ONLY the horizontal component of the
normal: the Y span is invariant by construction, and pilot/glb_bbox_parity.py is the gate that proves it.
Flank relief is also where the outline actually comes from, so this costs nothing visually that it must pay for.

Second constraint: the SAND-LINE BAND (y -8.12..-7.15 world) is where every junction distance is scored; the
floor is 0.05 and the tightest measured junction is 0.035. For a rock of height h planted at y = -9.0 the band
occupies normalised t <= 0.385 at h = 4.8, and lower rocks' bands reach higher, so relief fades in above
FADE_LO = 0.52 (t is normalised height, which survives main.js's per-instance rescale unchanged).

Amplitude is a fraction of the map's own measured relief (pilot/height_from_normal.py, Poisson solve validated
against a known surface at corr +0.991). The script writes a NEW file and never touches the shipped asset.

Usage:
  blender --background --python displace_rock.py -- <in.gltf> <height.png> <out.glb> [subdiv_levels]
"""
import os
import sys

import bpy
import mathutils
import numpy as np

args = sys.argv[sys.argv.index("--") + 1:]
src, heightmap, dst = os.path.abspath(args[0]), os.path.abspath(args[1]), os.path.abspath(args[2])
levels = int(args[3]) if len(args) > 3 else 1
RELIEF_FRACTION = float(args[4]) if len(args) > 4 else 1.0
FADE_LO, FADE_HI = 0.52, 0.80          # normalised height over which relief fades in
MEASURED_RELIEF_TEXELS = 201.1         # peak-to-valley from height_from_normal.py on rock_09_nor_gl_2k
MAP_W = 2048.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
if len(meshes) != 1:
    raise SystemExit("expected one mesh, found %d - this script bakes a single rock" % len(meshes))
ob = meshes[0]
print("imported %s: %d faces, %d verts" % (ob.name, len(ob.data.polygons), len(ob.data.vertices)))
if not ob.data.uv_layers:
    raise SystemExit("no UV layer - displacement cannot be mapped")

# ---- 0. bake the import transform into the mesh so co.z IS the scene's up axis ----------------
# Decided by measurement, not assumption: the glTF importer may carry the Y-up->Z-up correction on the node or
# bake it into the mesh, and guessing wrong here silently bands the rock along a HORIZONTAL axis (which is how
# the first version of this script nearly shipped - its "sand-line band" was a slice of the long axis).
mw = ob.matrix_world.copy()
me = ob.data.copy()
me.transform(mw)
ob.data = me
ob.modifiers.clear()
ob.parent = None
ob.matrix_parent_inverse.identity()
ob.matrix_world = mathutils.Matrix.Identity(4)
bpy.context.view_layer.update()

z = np.array([v.co.z for v in me.vertices])
x = np.array([v.co.x for v in me.vertices])
yv = np.array([v.co.y for v in me.vertices])
ext = [float(np.ptp(x)), float(np.ptp(yv)), float(np.ptp(z))]
print("baked mesh-space extents  x %.4f  y %.4f  z %.4f   (z is the scene's up axis)" % tuple(ext))
Y_SPAN0 = ext[2]
XY_SPAN0 = max(ext[0], ext[1])

# ---- 1. subdivide WITHOUT smoothing (same shape, more samples) ----------------
sub = ob.modifiers.new("sub", "SUBSURF")
sub.subdivision_type = 'SIMPLE'        # Catmull-Clark would round the authored rock and move the band
sub.levels = levels
sub.render_levels = levels
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.object.modifier_apply(modifier="sub")
print("subdivided x%d -> %d faces" % (levels, len(me.polygons)))

# ---- 2. sample the height field at each vertex --------------------------------
# Both maps are stored with identical row conventions and three.js flips them identically on upload, so ANY
# consistent row mapping keeps the added relief aligned with the baked shading; using a DIFFERENT one for each
# would double-vision the bumps, which is the failure this comment exists to prevent.
# Blender's bundled Python has NO PIL, and dragging 4.2M values through Python objects is slow regardless, so
# height_from_normal.py writes a raw float32 companion (row 0 = the image's top row, same convention as the
# normal map it came from, which is what keeps the new relief aligned with the baked shading).
if not heightmap.lower().endswith(".f32"):
    raise SystemExit("expected the raw .f32 height field written by pilot/height_from_normal.py, got %s" % heightmap)
side = int(round((os.path.getsize(heightmap) / 4.0) ** 0.5))
if side * side * 4 != os.path.getsize(heightmap):
    raise SystemExit("%s is not a square float32 field" % heightmap)
himg = np.fromfile(heightmap, dtype=np.float32).reshape(side, side).astype(np.float64)
Hpx, Wpx = himg.shape
uvlay = me.uv_layers.active
uvs = {}
for poly in me.polygons:
    for li in poly.loop_indices:
        vi = me.loops[li].vertex_index
        if vi not in uvs:
            uvs[vi] = (uvlay.data[li].uv[0], uvlay.data[li].uv[1])
uu = np.array([uvs.get(v.index, (0.5, 0.5))[0] % 1.0 for v in me.vertices])
vv = np.array([uvs.get(v.index, (0.5, 0.5))[1] for v in me.vertices])
col = np.clip((uu * Wpx).astype(int), 0, Wpx - 1)
row = np.clip(((1.0 - vv) * Hpx).astype(int), 0, Hpx - 1)
hval = himg[row, col]
print("height samples: %d verts  mean %.3f  stdev %.3f" % (len(hval), hval.mean(), hval.std()))

# ---- 3. vertical fade mask x horizontal-projected normal ---------------------
zmin, zmax = z.min(), z.max()
zr = max(zmax - zmin, 1e-9)
t = (np.array([v.co.z for v in me.vertices]) - zmin) / zr
w = np.where(t <= FADE_LO, 0.0, np.where(t >= FADE_HI, 1.0, (t - FADE_LO) / (FADE_HI - FADE_LO)))
print("mask: %d of %d verts at zero weight (band t<=%.2f covers y -8.12..-7.15 for every rock)" % (
    int((w == 0).sum()), len(w), FADE_LO))

# relief in the map's own units -> world: relief_uv = 201.1/2048 uv; the rock's plan size per UV unit
relief_uv = MEASURED_RELIEF_TEXELS / MAP_W
relief_local = relief_uv * XY_SPAN0 * RELIEF_FRACTION
strength = relief_local * 2.0          # mid_level 0.5: h-0.5 swings +/- half, so peak-to-valley is the span
# (hval - 0.5) does not span a full unit, so the real peak-to-valley is less than `strength`; measure it
# instead of assuming it, then convert to WORLD units for the two rock sizes that matter. The conversion uses
# main.js's own formula (scale = h / bh, bh = the height axis span) so what is printed is what ships.
observed_span = float(hval.max() - hval.min())
HERO_H, RUBBLE_H = 4.8, 0.46
for tag, hh in (("hero", HERO_H), ("rubble", RUBBLE_H)):
    print("   %s h=%.2f u: relief would be %.3f world units peak-to-valley (scale %.1fx)"
          % (tag, hh, observed_span * strength * hh / Y_SPAN0, hh / Y_SPAN0))
WORLD_RELIEF_HERO = observed_span * strength * HERO_H / Y_SPAN0
MAX_RELIEF_U = 0.35                     # generous for a 21-unit-long slab; above this the rock reads crumpled
print("relief to apply: %.6f mesh units, observed map span %.3f -> hero %.3f u (budget %.2f u)"
      % (relief_local, observed_span, WORLD_RELIEF_HERO, MAX_RELIEF_U))
if WORLD_RELIEF_HERO > MAX_RELIEF_U:
    raise SystemExit("ABORT: relief %.2f u exceeds the %.2f u budget - lower RELIEF_FRACTION (arg 5)"
                     % (WORLD_RELIEF_HERO, MAX_RELIEF_U))


normals = np.array([v.normal[:] for v in me.vertices])
nh = np.stack([normals[:, 0], normals[:, 1], np.zeros(len(normals))], axis=1)
lnh = np.linalg.norm(nh, axis=1)
keep = lnh > 1e-6
nh[keep] /= lnh[keep, None]
scale = (hval - 0.5) * strength * w
disp = nh * scale[:, None]
for i, v in enumerate(me.vertices):
    v.co.x += float(disp[i, 0])
    v.co.y += float(disp[i, 1])
    # NO z term: the height axis is the placement axis, so it is left exactly alone
me.update()
bpy.context.view_layer.update()

z2 = np.array([v.co.z for v in me.vertices])
moved = np.hypot(disp[:, 0], disp[:, 1])
print("displaced: mean %.6f  max %.6f mesh units; verts moved %d" % (moved.mean(), moved.max(), int((moved > 1e-9).sum())))
print("height axis invariance: before %.6f  after %.6f  delta %.9f" % (
    zmax - zmin, z2.max() - z2.min(), (z2.max() - z2.min()) - (zmax - zmin)))
band = t <= 0.42
print("band (t<=0.42): verts %d  max horizontal movement %.6f mesh units" % (int(band.sum()), float(moved[band].max()) if band.any() else 0.0))

# ---- 4. recompute normals so the new facets actually shade as faceted ---------
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
try:
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    print("recomputed vertex normals")
except Exception as e:
    print("normal recompute skipped:", e)

# ---- 5. export with an identity node so glTF Y == the mesh's up axis ---------
for nm in ("sub",):
    m = ob.modifiers.get(nm)
    if m:
        ob.modifiers.remove(m)
for o in [o for o in bpy.data.objects if o.type == "MESH" and o != ob]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT')
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(filepath=dst, export_format='GLB', use_selection=True,
                          export_texcoords=True, export_normals=True, export_image_format='AUTO')
size = os.path.getsize(dst) / 1e6
print("wrote %s  %d faces  %.1f MB" % (os.path.basename(dst), len(me.polygons), size))
print("placement neutrality: Y span %.6f (shipped %.6f)  -> scale h/bh unchanged for all %s" % (
    z2.max() - z2.min(), Y_SPAN0, "52 rocks"))
print("judging the LOOK still needs rendered frames and the human eye; this only fixes the geometry claim.")
