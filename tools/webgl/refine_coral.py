"""Raise the density of an already-clean coral scan for the WebGL reef.

decimate_coral.py is the *intake* script: it cuts the captured seabed skirt off
a fresh Sketchfab download and caps textures at 1024 px, because it was written
to make a huge scan shippable. This is the opposite job - the reef read "low
poly" in the human verdict, and the cause is that the same 1024-px / ~20k-tri
budget is what is still on screen. So: no skirt cut (these sources are already
cut), a much higher face budget, and textures kept at up to 4K.

Usage:
  blender --background --python refine_coral.py -- <src.glb> <dst.glb> [faces] [maxtex]
"""
import bpy
import os
import sys

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
target = int(args[2]) if len(args) > 2 else 120000
maxtex = int(args[3]) if len(args) > 3 else 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
if not meshes:
    raise SystemExit("no meshes in %s" % src)

total = sum(len(o.data.polygons) for o in meshes)
print("faces before: %d  target: %d" % (total, target))

# Decimate per object in proportion to its share of the triangle count, so a
# set (soft_coral_set, fan clusters) keeps its composition instead of letting
# one big mesh eat the whole budget.
ratio = min(1.0, float(target) / max(total, 1))
for ob in meshes:
    share = len(ob.data.polygons) * ratio
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
    print("  %s -> %d faces (share %.0f)" % (ob.name, len(ob.data.polygons), share))

after = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
print("faces after: %d (ratio %.4f)" % (after, ratio))

# Textures: keep what the scan has, up to maxtex. Upscaling never happens -
# img.scale only shrinks - so this is a ceiling, not a resize.
for img in bpy.data.images:
    if img.size[0] > maxtex or img.size[1] > maxtex:
        f = maxtex / float(max(img.size[0], img.size[1]))
        img.scale(max(1, int(img.size[0] * f)), max(1, int(img.size[1] * f)))
        print("  texture %s -> %dx%d" % (img.name, img.size[0], img.size[1]))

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
