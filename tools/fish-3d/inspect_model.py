"""First look at the downloaded model: inventory, bounding box, preview render.

Usage in blender CLI:
  blender --background --python tools/fish-3d/inspect_model.py -- tools/fish-3d/models/yellow_tang.glb tools/fish-3d/build/preview.png
"""
import bpy
import math
import mathutils
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
glb, preview = argv[0], (argv[1] if len(argv) > 1 else "tools/fish-3d/build/preview.png")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(glb))

print("== objects ==")
meshes = [ob for ob in bpy.data.objects]
for ob in meshes:
    info = ""
    if ob.type == "MESH":
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        pts = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
        ext = [max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)]
        info = "tris=%d extent=%.2f x %.2f x %.2f (world)" % (tris, ext[0], ext[1], ext[2])
    print("obj:", ob.type, ob.name, info)

print("== materials ==")
for mat in bpy.data.materials:
    texnodes = [n.inputs[0].links[0].from_node.name for n in getattr(mat, "node_tree", []) and mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].links]
    print("material:", mat.name)

imgs = [n.name for n in bpy.data.images if n.name != "Render Result"]
print("images:", imgs)
for n in bpy.data.images:
    if n.has_data:
        print("   ", n.name, n.size[0], "x", n.size[1])

# frame the mesh extents for the camera
pts = []
for ob in bpy.data.objects:
    if ob.type == "MESH":
        pts.extend([ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box])
center = mathutils.Vector([sum(p[i] for p in pts) / len(pts) for i in range(3)])
dims = mathutils.Vector([max(p[i] for p in pts) - min(p[i] for p in pts) for i in range(3)])
r = max(dims)

scn = bpy.context.scene
scn.collection.objects.link(bpy.data.objects.new("target", None))
target = bpy.data.objects.get("target")
target.location = center
bpy.context.view_layer.objects.active = target

cam = bpy.context.scene.camera or bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
if not cam.name in scn.collection.objects:
    scn.collection.objects.link(cam)
    scn.camera = cam
cam.location = center + mathutils.Vector((r * 1.6, 0, 0))
cam.data.lens = 60
con = cam.constraints.new("TRACK_TO")
con.target = target
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", type="SUN"))
scn.collection.objects.link(sun)
sun.data.energy = 4.0
sun.rotation_euler = (math.radians(55), 0, math.radians(-35))
con2 = sun.constraints.new("TRACK_TO")
con2.target = target

scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True
scn.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.02, 0.09, 0.16, 1)

scn.render.engine = "BLENDER_EEVEE"
scn.render.resolution_x = 960
scn.render.resolution_y = 540
scn.render.filepath = os.path.abspath(preview)
bpy.ops.render.render(write_still=True)
print("preview:", scn.render.filepath)
