"""Quick A/B: renders one large head-close frame with normals flipped vs not.

Usage: blender --background --python tools/fish-3d/debug_normals.py -- <glb> <skin> <outdir>
"""
import bpy
import math
import mathutils
import numpy as np
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
glb, skin, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1]), os.path.abspath(argv[2])
os.makedirs(outdir, exist_ok=True)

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

# nose=end with smaller cross-section span; level the spine; no stretch here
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
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L = ymax - ymin
yc, zcmid = (ymin + ymax) / 2, (zmin + zmax) / 2

# camera-facing sample: mean vertex normal of the +X-most 2% of vertices
vnorms = np.array([v.normal for v in fish.data.vertices])
vco = np.array([v.co for v in fish.data.vertices])
thr = np.percentile(vco[:, 0], 98)
sel = vco[:, 0] > thr
dots = (vnorms[sel] * np.array([1.0, 0, 0])).sum(axis=1)
print("+X-face normal . +X: mean=%.3f min=%.3f" % (dots.mean(), dots.min()))

img = bpy.data.images.load(skin)
mat = bpy.data.materials.new("skin")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
bsdf.inputs["Roughness"].default_value = 0.5
bsdf.inputs["Specular IOR Level"].default_value = 0.3
outn = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(bsdf.outputs["BSDF"], outn.inputs["Surface"])
fish.data.materials.clear()
fish.data.materials.append(mat)
uvs = fish.data.uv_layers.new(name="side")
u = (coords[:, 1] - ymin) / (ymax - ymin)
zlo, zhi = coords[:, 2].min(), coords[:, 2].max()
v = (coords[:, 2] - zlo) / (zhi - zlo)
for li, lp in enumerate(fish.data.loops):
    uvs.data[li].uv = (u[lp.vertex_index], v[lp.vertex_index])

scn = bpy.context.scene
ketgt = bpy.data.objects.new("keytgt", None)
scn.collection.objects.link(ketgt)
ketgt.location = (0, yc, zcmid)
key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="SUN"))
scn.collection.objects.link(key)
key.data.energy = 2.6
key.data.color = (1.0, 0.985, 0.95)
key.location = (26, yc, zcmid + 6)
kcon = key.constraints.new("TRACK_TO")
kcon.target = ketgt
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", type="SUN"))
scn.collection.objects.link(sun)
sun.data.energy = 2.2
sun.rotation_euler = (math.radians(35), 0, math.radians(90))
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", type="SUN"))
scn.collection.objects.link(fill)
fill.data.energy = 0.9
fill.data.color = (0.30, 0.62, 0.70)
fill.rotation_euler = (math.radians(150), 0, math.radians(200))
scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True
scn.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.12, 0.28, 0.38, 1)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = (ymax - ymin) * 2.2
cam.location = (50, yc, zcmid)
con = cam.constraints.new("TRACK_TO")
con.target = ketgt
con.track_axis = "TRACK_NEGATIVE_Z"
con.up_axis = "UP_Y"

scn.render.engine = "BLENDER_EEVEE"
scn.render.film_transparent = True
scn.render.resolution_x = 640
scn.render.resolution_y = 360
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
head_y = ymin + (ymax - ymin) * 0.3

for tag, flip in (("plain", False), ("flipped", True)):
    if flip:
        bpy.ops.object.select_all(action="DESELECT")
        fish.select_set(True)
        bpy.context.view_layer.objects.active = fish
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.flip_normals()
        bpy.ops.object.mode_set(mode="OBJECT")
        vnorms = np.array([v.normal for v in fish.data.vertices])
        dots = (vnorms[sel] * np.array([1.0, 0, 0])).sum(axis=1)
        print("flipped +X-face normal . +X: mean=%.3f" % dots.mean())
    scn.render.filepath = os.path.join(outdir, "norm_%s.png" % tag)
    bpy.ops.render.render(write_still=True)
    print("saved", scn.render.filepath)
