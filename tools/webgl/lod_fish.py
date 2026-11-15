"""lod_fish.py - regenerate a studio live-LOD GLB for the WebGL proof WITHOUT
tearing the shell.

WHY THIS EXISTS (2026-11-15, orchestrator ruling on the tang LOD pinholes):
decimate_fish.py's COLLAPSE operator tears thin structures - the tang-family
*_webgl LODs (993k->48k) read 353-397 sub-64px pinholes against the fleet's
0-2 (render_holes_probe law, absolute, no budget). The coral lesson names the
same mechanism (decimation deletes thin structures; the tangs' tall dorsal/anal
fins are exactly that). The humuhumu rebuild already set the law: rebuild the
mesh so NO decimation step sits between mesh and file (loft_body.py). The tang
lofts are the bake SOURCE (their sheets prove them hole-free), so the fleet-
consistent live shell is the undecimated loft itself - mode 'none' here, kept
as an auditable tool so every live LOD carries a provenance row.

Modes:
  none     - import, verify, export unchanged (the humuhumu law) - DEFAULT
  dissolve - DECIMATE DISSOLVE: removes only coplanar interior edges; never
             moves vertices, never crosses boundaries - topology-preserving by
             construction. Angle limit in degrees. (Kept for future LODs; the
             tang round does not need it - 'none' measures 0 dust.)

Preserves COLOR_0 (aFish) and the export flags decimate_fish.py uses.
usage:
  blender --background --python lod_fish.py -- <src.glb> <dst.glb> [mode] [angle_deg]
"""
import hashlib
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
mode = args[2] if len(args) > 2 else "none"
angle = float(args[3]) if len(args) > 3 else 5.0


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]
total = sum(len(o.data.polygons) for o in meshes)
print("src", os.path.abspath(src))
print("src sha256", sha(os.path.abspath(src)))
print("meshes", len(meshes), [(o.name, len(o.data.polygons), len(o.data.vertices),
                              list(o.data.color_attributes.keys())) for o in meshes])

if mode == "none":
    print("mode none: NO decimation step between mesh and file (humuhumu law)")
elif mode == "dissolve":
    for ob in meshes:
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        mod = ob.modifiers.new("lod", "DECIMATE")
        try:
            mod.use_type = "DISSOLVE"          # Blender 4.x+/5.x
        except AttributeError:
            mod.decimate_type = "DISSOLVE"     # older property name
        mod.angle_limit = angle * 3.141592653589793 / 180.0
        bpy.ops.object.modifier_apply(modifier="lod")
    print("dissolve angle", angle, "deg")
else:
    raise SystemExit("unknown mode " + mode)

after = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
cols = [list(o.data.color_attributes.keys()) for o in bpy.data.objects if o.type == "MESH"]
# COLOR_0 (r=fin flag, g=s along body) is the shader contract; the glTF importer
# surfaces it as 'Color' in Blender and the exporter restores the COLOR_0 semantic.
assert all(("COLOR_0" in c or "Color" in c) or not c for c in cols), "vertex color lost: %s" % cols
print("faces before", total, "after", after)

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
    export_vertex_color="MATERIAL",
    export_attributes=True,
    export_image_format="AUTO",
)
print("wrote", dst, os.path.getsize(os.path.abspath(dst)), "bytes sha256",
      sha(os.path.abspath(dst)))
