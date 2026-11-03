"""Renders the merged fish from the side with a world-coordinate grid overlay,
so the socket region can be read off by eye.

Usage: blender --background --python tools/fish-3d/grid_render.py -- <glb> <out.png>
"""
import bpy
import math
import mathutils
import numpy as np
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
glb, out_png = os.path.abspath(argv[0]), os.path.abspath(argv[1])

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)
meshes = [ob for ob in bpy.data.objects if ob.type == "MESH"]
for ob in meshes:
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = mathutils.Matrix.Identity(4)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
fish = bpy.context.view_layer.objects.active

coords = np.array([v.co for v in fish.data.vertices])
# nose end by cross-section span (same heuristic as render_tang)
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
L = ymax - ymin
h1 = coords[coords[:, 1] < ymin + L * 0.06, 2]
h2 = coords[coords[:, 1] > ymax - L * 0.06, 2]
if h1.max() - h1.min() > h2.max() - h2.min():
    fish.data.transform(mathutils.Matrix.Rotation(math.pi, 4, "Z"))
coords = np.array([v.co for v in fish.data.vertices])
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
print("world: y[%.2f..%.2f] z[%.2f..%.2f]" % (ymin, ymax, zmin, zmax))

scn = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"

key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="SUN"))
scn.collection.objects.link(key)
key.data.energy = 3.0
key.rotation_euler = (math.radians(50), 0, math.radians(20))
scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True

yc, zc = (ymin + ymax) / 2, (zmin + zmax) / 2
tgt = bpy.data.objects.new("tgt", None)
scn.collection.objects.link(tgt)
tgt.location = (0, yc, zc)
cam.location = (40, yc, zc)
con = cam.constraints.new("TRACK_TO")
con.target = tgt
cam.data.ortho_scale = (ymax - ymin + 1)
scn.render.engine = "BLENDER_EEVEE"
scn.render.resolution_x = 1080
scn.render.resolution_y = 720
scn.render.filepath = out_png
bpy.ops.render.render(write_still=True)

# save the world->pixel mapping so the grid overlay can be drawn by the
# system python (blender's bundled python has no PIL)
import json
scale = cam.data.ortho_scale
json.dump({
    "ymin": float(ymin), "ymax": float(ymax), "zmin": float(zmin),
    "zmax": float(zmax), "yc": float(yc), "zc": float(zc),
    "scale": float(scale), "w": scn.render.resolution_x,
    "h": scn.render.resolution_y,
}, open(out_png + ".json", "w"))
print("render saved", out_png)
