"""Prepare the VIVID REALITY photogrammetry scan for the WebGL tank.

The raw scan is a coral head sitting on a large captured patch of bright
seabed. That seabed ring is what made the model read as a floating island,
so this script cuts everything below a horizontal plane (default: keep the
top 76% of the bounding box), then decimates to a shippable face count and
caps the textures at 1024px.

Usage:
  blender --background --python decimate_reef.py -- <src.glb> <dst.glb> [keep] [faces]

  keep   fraction of the height to keep from the top (default 0.76)
  faces  target face count after decimation (default 120000)
"""
import bpy
import bmesh
import os
import sys

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
keep = float(args[2]) if len(args) > 2 else 0.76
target = int(args[3]) if len(args) > 3 else 120_000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]

# world-space bounds, so the crop plane is horizontal in the scene
lo = 1e18
hi = -1e18
for ob in meshes:
    mw = ob.matrix_world
    for v in ob.data.vertices:
        y = (mw @ v.co).y
        lo = min(lo, y)
        hi = max(hi, y)
if keep < 0.999:
    cut = hi - (hi - lo) * keep
    print("world y %.2f .. %.2f, keep top %.0f%% -> cut at %.2f" % (lo, hi, keep * 100, cut))

    # drop whole faces below the plane. Keep the objects' transforms intact:
    # baking matrix_world here makes the glTF exporter apply its Z-up -> Y-up
    # conversion twice, which tips the reef onto its side on re-import.
    for ob in meshes:
        mw = ob.matrix_world
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        doomed = [f for f in bm.faces if (mw @ f.calc_center_median()).y < cut]
        if doomed:
            bmesh.ops.delete(bm, geom=doomed, context="FACES")
        # loose vertices left behind by the cut
        loose = [v for v in bm.verts if not v.link_faces]
        if loose:
            bmesh.ops.delete(bm, geom=loose, context="VERTS")
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()
else:
    print("keep=1.0 -> no crop (decimate only)")

# shrink textures first (decimation keeps UVs; smaller textures keep the
# download sane)
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, int(img.size[1] * 1024 / img.size[0]))

total = sum(len(o.data.polygons) for o in meshes)
ratio = min(1.0, target / max(total, 1))
print("faces before: %d (ratio %.4f)" % (total, ratio))

bpy.ops.object.select_all(action="DESELECT")
for ob in meshes:
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")

total2 = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
print("faces after: %d" % total2)

for ob in bpy.data.objects:
    bpy.ops.object.select_all(action="DESELECT")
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
