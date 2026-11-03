"""Yellow tang sprite renderer (fish 3D render pipeline, phase A prototype).

Pipeline:
  1. import the CC-BY sculpt (GLB), merge the exporter's mesh chunks
  2. planar side-project the photo skin (nose->tail maps to image u)
  3. auto-detect the eye socket rim (boundary loop in the head region) and
     add a glossy eyeball sphere
  4. deform the body along the spine axis for a 6-frame swim cycle
  5. render transparent PNG frames at 2x cell resolution (220x216)

Usage:
  blender --background --python tools/fish-3d/render_tang.py -- \
      <glb> <skin.png> <outdir> [stage=full|pose]
"""
import bpy
import json
import math
import mathutils
import numpy as np
import os
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
glb, skin, outdir = os.path.abspath(argv[0]), os.path.abspath(argv[1]), os.path.abspath(argv[2])
os.makedirs(outdir, exist_ok=True)
stage = argv[3] if len(argv) > 3 else "full"

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=glb)

# ---------------------------------------------------------------- merge
# Bake each chunk's world transform into its vertices, merge to one object.
meshes = [ob for ob in bpy.data.objects if ob.type == "MESH"]
for ob in meshes:
    ob.data.transform(ob.matrix_world)
    ob.matrix_world = mathutils.Matrix.Identity(4)
    ob.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
fish = bpy.context.view_layer.objects.active
fish.name = "tang"

coords = np.array([v.co for v in fish.data.vertices])
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L = ymax - ymin

# nose end = the end with the smaller vertical cross-section (tail fin is tall)
h1 = coords[coords[:, 1] < ymin + L * 0.06, 2]
h2 = coords[coords[:, 1] > ymax - L * 0.06, 2]
if (h1.max() - h1.min()) > (h2.max() - h2.min()):
    fish.data.transform(mathutils.Matrix.Rotation(math.pi, 4, "Z"))
    print("nose was at +Y; rotated 180 deg")
coords = np.array([v.co for v in fish.data.vertices])

# body tilt: don't know head z precisely yet -> level by rotating about X so
# that the spine (mean z of the 15%/85% y slices) runs horizontal
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L, H0 = ymax - ymin, zmax - zmin
def slice_z(fr):
    y0 = ymin + L * fr
    sel = np.abs(coords[:, 1] - y0) < L * 0.035
    return coords[sel, 2].mean()
z_a, z_b = slice_z(0.12), slice_z(0.88)
tilt = math.atan2(z_b - z_a, 0.76 * L)
print("spine tilt %.1f deg (z %.2f -> %.2f)" % (math.degrees(tilt), z_a, z_b))
zc = (zmin + zmax) / 2
# rotate by -tilt to level the spine
RX = mathutils.Matrix.Translation((0, 0, zc)) @ \
    mathutils.Matrix.Rotation(-tilt, 4, "X") @ \
    mathutils.Matrix.Translation((0, 0, -zc))
fish.data.transform(RX)
coords = np.array([v.co for v in fish.data.vertices])
z_a2, z_b2 = slice_z(0.12), slice_z(0.88)
print("after level: z %.2f -> %.2f (residual %.1f deg)" % (
    z_a2, z_b2, math.degrees(math.atan2(z_b2 - z_a2, 0.76 * L))))
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
H = zmax - zmin

# match the reference photo's body aspect; overshoot slightly to the old
# sheet's fatter proportions (content 74x106 -> 0.70) for the tank read
target_aspect = 0.70
stretch = target_aspect / (H / (ymax - ymin))
if abs(stretch - 1) > 0.01:
    fish.data.transform(mathutils.Matrix.Scale(stretch, 4, (0, 0, 1)))
    print("vertical stretch x%.3f" % stretch)

# eyeball: measured off the grid render (pre-level coordinates), pushed
# through the same transform chain the mesh went through
#   1. the mesh was leveled by rotating about X (pivot zc) - the eye point
#      rotates along; measured level residual was -0.1 deg (already level)
#   2. vertical stretch about z=0
eye_y, eye_x, eye_z = -3.2, 0.9, 1.05
m = mathutils.Matrix.Scale(stretch, 4, (0, 0, 1))
level_rx = mathutils.Matrix.Rotation(-math.atan2(2.30 - (-0.77), 0.76 * L), 4, "X")
eye_world = m @ mathutils.Vector((eye_x, eye_y, eye_z))
print("eyeball placed at", tuple(round(float(c), 2) for c in eye_world))

coords = np.array([v.co for v in fish.data.vertices])
ymin, ymax = coords[:, 1].min(), coords[:, 1].max()
zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
L, H = ymax - ymin, zmax - zmin
yc, zcmid = (ymin + ymax) / 2, (zmin + zmax) / 2
print("final bounds: y[%.2f..%.2f] z[%.2f..%.2f] L=%.2f H=%.2f" % (ymin, ymax, zmin, zmax, L, H))

# ---------------------------------------------------------------- UV skin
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
# alignment: the mesh's eye (v .682 of the bbox) must sample the photo eye
# (v .564): solving 0.564 = (0.682 - PAD)/(1 + PAD) gives PAD = 0.0755; the
# skin canvas is padded at the bottom by the same ratio (see prep_skin)
V_SCALE = 1.0 / (1.0 + 0.0755)
v = (coords[:, 2] - zmin) / (zmax - zmin) * V_SCALE
for li, lp in enumerate(fish.data.loops):
    uvs.data[li].uv = (u[lp.vertex_index], v[lp.vertex_index])
uvs.active = True
uvs.active_render = True

# ---------------------------------------------------------------- eyeball
# (dropped for now: the photo skin paints the eye; a 3D ball read googly)


# target for the key light
scn = bpy.context.scene
ketgt = bpy.data.objects.new("keytgt", None)
scn.collection.objects.link(ketgt)
ketgt.location = (0, yc, zcmid)

# ---------------------------------------------------------------- lights
# soft key from the camera side (underwater light is scattered diffuse,
# the visible face of the fish is what we light), slightly high like sun
key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="SUN"))
scn.collection.objects.link(key)
key.data.energy = 4.2
key.data.color = (1.0, 0.985, 0.95)
key.location = (26, yc, zcmid + 6)
kcon = key.constraints.new("TRACK_TO")
kcon.target = ketgt
# sun from above for the back/shading of the top surfaces
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", type="SUN"))
scn.collection.objects.link(sun)
sun.data.energy = 2.2
sun.data.color = (1.0, 0.98, 0.92)
sun.rotation_euler = (math.radians(35), 0, math.radians(90))
# blue-green water bounce from below
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", type="SUN"))
scn.collection.objects.link(fill)
fill.data.energy = 1.2
fill.data.color = (0.30, 0.62, 0.70)
fill.rotation_euler = (math.radians(150), 0, math.radians(200))
scn.world = bpy.data.worlds.new("w")
scn.world.use_nodes = True
bgn = scn.world.node_tree.nodes.get("Background")
bgn.inputs[0].default_value = (0.20, 0.34, 0.42, 1)
bgn.inputs[1].default_value = 0.85

# ---------------------------------------------------------------- camera
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scn.collection.objects.link(cam)
scn.camera = cam
cam.data.type = "ORTHO"
# frame content: fish fills 206 of the 220px canvas width -> px scale
ortho = (ymax - ymin) * 220.0 / 206.0
cam.data.ortho_scale = ortho
yc, zcmid = (ymin + ymax) / 2, (zmin + zmax) / 2
cam.location = (50, yc, zcmid)
tgt = bpy.data.objects.new("tgt", None)
scn.collection.objects.link(tgt)
tgt.location = (0, yc, zcmid)
con = cam.constraints.new("TRACK_TO")
con.target = tgt

scn.render.engine = "BLENDER_EEVEE"
scn.render.film_transparent = True
scn.render.resolution_x = 220
scn.render.resolution_y = 216
scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
scn.view_settings.look = "None"
scn.view_settings.view_transform = "Standard"

# ---------------------------------------------------------------- swim
base = coords.copy()
NFRAMES = 6
s = (base[:, 1] - ymin) / (ymax - ymin)
amp = 0.26 * (np.clip(s - 0.16, 0, None) / 0.84) ** 2.2 * (ymax - ymin)
tail_extra = (np.clip(s - 0.88, 0, None) / 0.12) * 0.02 * (ymax - ymin)
pivot = base.mean(axis=0)
Lc = base[:, 0].max() - base[:, 0].min()
for fr in range(NFRAMES):
    phi = fr / NFRAMES
    c2 = base.copy()
    # spine wave: lateral slice displacement, head steady, tail whips
    c2[:, 0] = base[:, 0] + amp * np.sin(2 * math.pi * (phi - 0.80 * s))
    c2[:, 2] = base[:, 2] + tail_extra * np.sin(2 * math.pi * (phi - 0.9 * s))
    # subtle vertical bob, phase-lagged for the push-through-water feel
    c2[:, 2] += 0.028 * (ymax - ymin) * np.sin(2 * math.pi * phi)
    # pitch: the Sprite-plane lean (nose dips/rises slightly with the beat)
    th_p = math.radians(2.1) * math.sin(2 * math.pi * (phi + 0.12))
    Mx = mathutils.Matrix.Rotation(th_p, 4, "X")
    # yaw: the body swings a few degrees toward/away from the camera over the
    # beat, so the silhouette width breathes (the main 3D-ness cue)
    th_y = math.radians(4.0) * math.sin(2 * math.pi * phi)
    Mz = mathutils.Matrix.Rotation(th_y, 4, "Z")
    M = mathutils.Matrix.Translation(pivot) @ Mz @ Mx @ \
        mathutils.Matrix.Translation(-pivot)
    arr = np.array(M.to_4x4())
    c2 = c2 @ arr[:3, :3].T + arr[:3, 3]
    fish.data.vertices.foreach_set("co", c2.reshape(-1))
    fish.data.update()
    scn.render.filepath = os.path.join(outdir, "tang_f%d.png" % fr)
    bpy.ops.render.render(write_still=True)
    print("frame %d done -> %s" % (fr, scn.render.filepath))
print("ALL FRAMES DONE")
