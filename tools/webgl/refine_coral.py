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
import mathutils
import os
import sys

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
# faces <= 0 means "clean only": no decimation, just the hierarchy flatten below.
# Two species need that (coral_piece, fan_low) - their sources have no face
# headroom to spend, but they are still sitting on the broken node hierarchy.
target = int(args[2]) if len(args) > 2 else 120000
maxtex = int(args[3]) if len(args) > 3 else 2048

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
if not meshes:
    raise SystemExit("no meshes in %s" % src)

total = sum(len(o.data.polygons) for o in meshes)
print("faces before: %d  target: %d" % (total, target))

if target > 0:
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
else:
    ratio = 1.0
    print("clean-only pass: no decimation")

after = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
print("faces after: %d (ratio %.4f)" % (after, ratio))

# Textures: keep what the scan has, up to maxtex. Upscaling never happens -
# img.scale only shrinks - so this is a ceiling, not a resize.
for img in bpy.data.images:
    if img.size[0] > maxtex or img.size[1] > maxtex:
        f = maxtex / float(max(img.size[0], img.size[1]))
        img.scale(max(1, int(img.size[0] * f)), max(1, int(img.size[1] * f)))
        print("  texture %s -> %dx%d" % (img.name, img.size[0], img.size[1]))

# ---- flatten the node hierarchy -------------------------------------------
# Every Sketchfab scan ships as  Scene > Sketchfab_model(-90 deg X, the Z-up to
# Y-up conversion) > SfM node > meshes, and the -90 (plus a scale, 0.01 for
# pavona) lives on an EMPTY, not on the meshes. main.js normalizeCoral() bakes
# each MESH's world matrix into its geometry and then zeroes the root and the
# meshes - but not the empties - so the parent transform is applied a SECOND
# time to already-baked vertices. Measured on the live reef, that puts 7 of 8
# species' bases 0.78-2.11 units under the seabed and their centres up to 2.58
# units sideways of where CORAL_SCANS thinks they are: the coral is partly or
# wholly below the sand plane, and fish graze at empty water because __reefHeads
# uses the intended x/z. So the asset is exported with the transforms baked into
# the vertex data and nothing but identity nodes left to double-apply. This is
# also just correct hygiene for a shipped mesh: the file should not depend on
# how a particular loader walks its hierarchy.
mw = {}
for ob in meshes:
    mw[ob.name] = ob.matrix_world.copy()
for ob in meshes:
    me = ob.data.copy()
    me.transform(mw[ob.name])          # also rotates the normals
    # NOTE: ob.data.copy() already carries the material slots and each polygon's
    # material_index, so slots must NOT be re-added here - that would duplicate
    # every material and silently desync the indices.
    ob.modifiers.clear()
    ob.data = me
    ob.parent = None
    ob.matrix_parent_inverse.identity()
    ob.matrix_world = mathutils.Matrix.Identity(4)
for ob in [o for o in bpy.data.objects if o.type != "MESH"]:
    bpy.data.objects.remove(ob, do_unlink=True)
bpy.context.view_layer.update()
print("hierarchy flattened: %d mesh nodes at identity, empties removed" % len(meshes))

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
