"""Flat (unlit) UV debug render: shows raw texture mapping on the mesh.

Usage: blender --background --python tools/fish-3d/debug_uv.py -- <glb> <skin> <out>
"""
import bpy
import json
import math
import mathutils
import numpy as np
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
glb, skin, out_png = os.path.abspath(argv[0]), os.path.abspath(argv[1]), os.path.abspath(argv[2])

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
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
L = ymax - ymin
h1 = coords[coords[:, 1] < ymin + L * 0.06, 2]
h2 = coords[coords[:, 1] > ymax - L * 0.06, 2]
if (h1.max() - h1.min()) > (h2.max() - h2.min()):
    fish.data.transform(mathutils.Matrix.Rotation(math.pi, 4, "Z"))
coords = np.array([v.co for v in fish.data.vertices])
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L = ymax - ymin

def slice_z(fr):
    y0 = ymin + L * fr
    sel = np.abs(coords[:, 1] - y0) < L * 0.035
    return coords[sel, 2].mean()
zc = (zmin + zmax) / 2
z_a, z_b = slice_z(0.12), slice_z(0.88)
RX = mathutils.Matrix.Translation((0, 0, zc)) @ \
    mathutils.Matrix.Rotation(-math.atan2(z_b - z_a, 0.76 * L), 4, "X") @ \
    mathutils.Matrix.Translation((0, 0, -zc))
fish.data.transform(RX)
coords = np.array([v.co for v in fish.data.vertices])
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
H = zmax - zmin
# match the v0.18 render stretch
PAD = 0.245
meta = json.load(open(skin + ".json"))
PAD = 0.0755
target_aspect = 0.70
stretch = target_aspect / (H / (ymax - ymin))
fish.data.transform(mathutils.Matrix.Scale(stretch, 4, (0, 0, 1)))
coords = np.array([v.co for v in fish.data.vertices])
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L, H = ymax - ymin, zmax - zmin
yc, zc2 = (ymin + ymax) / 2, (zmin + zmax) / 2

img = bpy.data.images.load(skin)
mat = bpy.data.materials.new("skinflat")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
emt = nt.nodes.new("ShaderNodeEmission")
emt.inputs["Strength"].default_value = 1.0
outn = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tex.outputs["Color"], emt.inputs["Color"])
nt.links.new(emt.outputs["Emission"], outn.inputs["Surface"])
fish.data.materials.clear()
fish.data.materials.append(mat)

uvs = fish.data.uv_layers.new(name="side")
u = (coords[:, 1] - ymin) / (ymax - ymin)
v = (coords[:, 2] - zmin) / (zmax - zmin) * (1.0 / (1.0 + PAD))
for li, lp in enumerate(fish.data.loops):
    uvs.data[li].uv = (u[lp.vertex_index], v[lp.vertex_index])

uvs.active = True
uvs.active_render = True
uv_arr = np.empty(len(uvs.data) * 2, dtype=np.float32)
uvs.data.foreach_get("uv", uv_arr)
uv_arr = uv_arr.reshape(-1, 2)
print("uv extents: u[%.3f..%.3f] v[%.3f..%.3f] nloops=%d vertex probe: loop01=%s" % (
    uv_arr[:, 0].min(), uv_arr[:, 0].max(), uv_arr[:, 1].min(), uv_arr[:, 1].max(),
    len(uvs.data), [tuple(np.round(uv_arr[i], 3)) for i in (0, 1, len(uv_arr) // 2)]))
pix = np.array(img.pixels).reshape(-1, 4)
im_w, im_h = img.size[0], img.size[1]
cols = []
for i in (0, 1, len(uv_arr) // 2, len(uv_arr) - 2):
    cx = int(np.clip(uv_arr[i, 0], 0, 0.999) * im_w)
    cy = int(np.clip(uv_arr[i, 1], 0, 0.999) * im_h)
    px = pix[cy * im_w + cx]
    cols.append((round(float(uv_arr[i, 0]), 2), round(float(uv_arr[i, 1]), 2),
                 [round(float(c), 2) for c in px[:3]]))
print("sampled colors (u, v, rgb):", cols)

scn = bpy.context.scene
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = (ymax - ymin) * 2.2
cam.location = (50, yc, zc2)
tgt = bpy.data.objects.new("tgt", None)
scn.collection.objects.link(tgt)
tgt.location = (0, yc, zc2)
con = cam.constraints.new("TRACK_TO")
con.target = tgt
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"
scn.render.engine = "BLENDER_EEVEE"
scn.render.film_transparent = True
scn.render.resolution_x = 640
scn.render.resolution_y = 360
scn.render.image_settings.file_format = "PNG"
scn.render.filepath = out_png
bpy.ops.render.render(write_still=True)
print("flat uv debug render saved", out_png)
