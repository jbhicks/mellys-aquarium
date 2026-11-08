"""Decimate the VIVID REALITY photogrammetry scan for the WebGL tank.

3.5M faces / 136 MB is unshippable; this targets ~120k faces with
textures capped at 1024px (the scan area is large, so 1024 loses
little at tank distance). Usage: blender --background --python <this> -- <src.glb> <dst.glb>
"""
import bpy
import os
import sys

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]

# clear default scene
bpy.ops.wm.read_factory_settings(use_empty=True)

# import the scan
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

# shrink textures first (decimation keeps UVs; smaller textures keep
# the download sane)
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, int(img.size[1] * 1024 / img.size[0]))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
total = sum(len(o.data.polygons) for o in meshes)
target = 120_000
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
