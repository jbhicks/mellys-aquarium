"""Decimate a fish GLB for the WebGL proof while preserving shader attributes.

Fish GLBs from the pipeline carry COLOR_0 (r=fin flag, g=s along body) which
main.js converts to aFish for the swim shader. A plain decimate can drop or
mis-handle vertex colors; this script applies decimation and keeps custom data.

Usage:
  blender --background --python decimate_fish.py -- <src.glb> <dst.glb> [target_faces] [max_tex]
"""
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1 :]
src, dst = args[0], args[1]
target = int(args[2]) if len(args) > 2 else 18000
max_tex = int(args[3]) if len(args) > 3 else 1024

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
print("meshes", len(meshes), [(o.name, len(o.data.polygons), len(o.data.vertices), list(o.data.color_attributes.keys())) for o in meshes])

# textures: cap size (big skins dominate GLB size)
for img in bpy.data.images:
    if img.size[0] > max_tex or img.size[1] > max_tex:
        w = img.size[0]
        h = img.size[1]
        scale = min(max_tex / max(w, 1), max_tex / max(h, 1), 1.0)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        print("scale image", img.name, w, h, "->", nw, nh)
        img.scale(nw, nh)

total = sum(len(o.data.polygons) for o in meshes)
ratio = min(1.0, target / max(total, 1))
print("faces before", total, "target", target, "ratio", ratio)

for ob in meshes:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    # preserve boundaries/UV seams where possible; vertex colors are mesh data
    try:
        mod.delimit = {"UV"}
    except Exception:
        pass
    bpy.ops.object.modifier_apply(modifier="dec")
    # report attributes after
    print("after", ob.name, len(ob.data.polygons), len(ob.data.vertices), list(ob.data.color_attributes.keys()))

print("faces after", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))

bpy.ops.object.select_all(action="DESELECT")
for ob in bpy.data.objects:
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob

os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(dst),
    export_format="GLB",
    export_texcoords=True,
    export_normals=True,
    export_vertex_color="MATERIAL",  # export active vertex colors when present
    export_attributes=True,
    export_image_format="AUTO",
)
print("wrote", dst, os.path.getsize(os.path.abspath(dst)), "bytes")
