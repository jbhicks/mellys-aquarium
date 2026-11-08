"""Prepare a downloaded coral scan for the WebGL reef.

A Sketchfab coral scan usually arrives with a patch of captured seabed
glued to its base - a flat skirt that makes the colony read as a model on
a tray. This script finds that skirt (a horizontal area spike near the
bottom), cuts it away, then decimates to a shippable face count and caps
the textures at 1024px.

Usage:
  blender --background --python decimate_coral.py -- <src.glb> <dst.glb> [faces]
"""
import bpy
import bmesh
import os
import sys

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
target = int(args[2]) if len(args) > 2 else 20000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]

# world-space bounds
lo = 1e18
hi = -1e18
for ob in meshes:
    mw = ob.matrix_world
    for v in ob.data.vertices:
        y = (mw @ v.co).y
        lo = min(lo, y)
        hi = max(hi, y)
height = max(hi - lo, 1e-6)
print("world y %.3f .. %.3f (h=%.3f)" % (lo, hi, height))

# --- find the captured base -------------------------------------------------
# histogram the horizontal face area per height slab. Only the bottom of the
# model can hold a captured seabed skirt, and only a *dominant* slab there
# counts: a coral's branches are full of small horizontal facets, so cutting
# at the wrong slab deletes the colony instead of the tray.
N = 48
slab_area = [0.0] * N
for ob in meshes:
    mw = ob.matrix_world
    nm = mw.to_3x3()
    for poly in ob.data.polygons:
        n = (nm @ poly.normal)
        if n.length < 1e-6:
            continue
        n.normalize()
        if abs(n.y) < 0.85:
            continue
        cy = (mw @ poly.center).y
        b = min(N - 1, max(0, int((cy - lo) / height * N)))
        slab_area[b] += poly.area

total_flat = sum(slab_area)
bot = [b for b in range(N) if b < max(2, int(N * 0.15))]
peak_bot = max((slab_area[b] for b in bot), default=0.0)
print("flat-area slabs:", " ".join("%d:%.1f" % (b, a) for b, a in enumerate(slab_area) if a > peak_bot * 0.5))

cut_idx = None
if total_flat > 0 and peak_bot > 0.35 * total_flat:
    # the skirt is the run of dominant slabs starting at the bottom
    last = 0
    for b in bot:
        if slab_area[b] > peak_bot * 0.4:
            last = b
        else:
            break
    cut_idx = last
else:
    print("no dominant base skirt (bottom holds %.0f%% of the horizontal area); keeping the whole colony"
          % (100 * peak_bot / max(total_flat, 1e-6)))

if cut_idx is not None:
    cut = lo + height * min(0.999, (cut_idx + 1) / N + 0.01)
    print("cut at %.3f (%.0f%% up)" % (cut, 100 * (cut - lo) / height))
else:
    cut = lo - 1e9

# --- cut ---------------------------------------------------------------------
for ob in meshes:
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    doomed = [f for f in bm.faces if (mw @ f.calc_center_median()).y < cut]
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context="FACES")
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()

# --- textures ----------------------------------------------------------------
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, max(1, int(img.size[1] * 1024 / img.size[0])))

# --- decimate ---------------------------------------------------------------
total = sum(len(o.data.polygons) for o in meshes)
ratio = min(1.0, target / max(total, 1))
print("faces before: %d (ratio %.4f)" % (total, ratio))
for ob in meshes:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
print("faces after: %d" % sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))

bpy.ops.object.select_all(action="DESELECT")
for ob in bpy.data.objects:
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(dst),
    export_format="GLB",
    export_texcoords=True,
    export_normals=True,
    export_image_format="AUTO",
)
print("wrote", dst, os.path.getsize(os.path.abspath(dst)), "bytes")
