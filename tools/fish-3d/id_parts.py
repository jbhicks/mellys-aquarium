"""Renders each mesh part of the GLB separately to identify its role.

Usage: blender --background --python tools/fish-3d/id_parts.py -- <glb> <outdir>
"""
import bpy
import math
import mathutils
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
glb, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1])
os.makedirs(outdir, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [ob for ob in bpy.data.objects if ob.type == "MESH"]

scn = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"

key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="SUN"))
scn.collection.objects.link(key)
key.data.energy = 3.0
key.rotation_euler = (math.radians(50), 0, math.radians(20))
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", type="SUN"))
scn.collection.objects.link(fill)
fill.data.energy = 1.0
fill.data.color = (0.35, 0.6, 0.65)
fill.rotation_euler = (math.radians(-20), 0, math.radians(220))
scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True
scn.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.15, 0.2, 0.25, 1)

all_pts = []
for ob in meshes:
    all_pts.extend([ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box])
min_y = min(p.y for p in all_pts)
max_y = max(p.y for p in all_pts)
min_z = min(p.z for p in all_pts)
max_z = max(p.z for p in all_pts)
center = mathutils.Vector(((min_y + max_y) / 2, (min_z + max_z) / 2))
span = max(max_y - min_y, max_z - min_z) * 1.15

for i, ob in enumerate(meshes):
    pts = [ob.matrix_world @ mathutils.Vector(c) for c in ob.bound_box]
    ext = [max(p[j] for p in pts) - min(p[j] for p in pts) for j in range(3)]
    con = cam.constraints.new("TRACK_TO")
    con.target = _ = None
    cam.location = (span, center.x, center.y)
    cam.data.ortho_scale = span
    con = cam.constraints.new("TRACK_TO")
    tgt = bpy.data.objects.new("t%d" % i, None)
    scn.collection.objects.link(tgt)
    tgt.location = mathutils.Vector((0, center.x, center.y))
    con.target = tgt
    scn.render.engine = "BLENDER_EEVEE"
    scn.render.resolution_x = 480
    scn.render.resolution_y = 360
    scn.render.filepath = os.path.join(outdir, "part_%02d.png" % i)
    bpy.ops.render.render(write_still=True)
    for c in list(cam.constraints):
        cam.constraints.remove(c)
    print("part_%02d ext=%.2f/%.2f/%.2f" % (i, ext[0], ext[1], ext[2]))
print("done ->", outdir)
