#!/usr/bin/env blender
# queen_frontal_strip.py — nose-on evidence ladder for one queen_angelfish GLB
# 2026-11-23 (FISH-ART-07 route 2, slice 1 early-evidence gate)
#
# Flat-shaded CYCLES render (emission = skin RGB, so a pixel is exactly the painted
# texel it samples: a pure geometry+facing test, no lighting in the verdict).  One
# yaw ladder per camera side, with an identical camera, framing and light law for
# every GLB, so candidate-vs-production is a fair A/B.
#
# Frame (measured 2026-11-23 on the importer's output, not assumed): the glTF
# importer bakes its Y-up->Z-up conversion into the mesh, so the fish arrives
# upright — nose -Y, tail +Y, dorsal +Z, lateral X unchanged.  The fused eye wall
# is the raw-frame +X wall; the skin atlas is a right-flank view (head to the
# right, as `_r` bakes it) that is painted on BOTH walls' outer surfaces.  So:
#   side +X = the fused wall in front, head to image left  (the diagnostic view)
#   side -X = the right flank in front, head to image right (the `_r` convention)
# The fish rotates about world Z; +yaw always swings the nose toward the viewer.
#
# Writes into --out-dir (all transparent RGBA PNG):
#   body_{side}_f{i}.png       full body, 2x CELL_PX
#   eye_{side}_f{i}.png        eye-band zoom, 2x CELL_PX
#   hero_{side}_6x.png         representative nose-on frame, 6x
#   hero_{side}_6x_close.png   6x eye-band close-up at the same yaw
#   frame_data.json            yaw, framing, eye-band centre, pupil separation, walls
# No contact sheet is built here (this box has no PIL); the E1 assembler tiles the
# cells with ImageMagick.
#
# Usage (landmarks = the pupil-disc centre measured in that variant's own skin):
#   blender -b -P tools/fish-3d/queen_frontal_strip.py -- \
#     --glb tools/fish-3d/build/gltf/queen_angelfish_v3_candidate.glb \
#     --out-dir /tmp/opencode/queen-frontal/exec1/strip-candidate --eye-u 1876.8 --eye-v 544.4
import bpy, math, os, sys, json
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from bpy_extras.object_utils import world_to_camera_view
# Projected per-wall pupil centres are written per frame (proj_* keys) so the
# measurement script reads pixels where the eyes actually land, not where we guess.

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(flag, default=None):
    return argv[argv.index(flag) + 1] if flag in argv else default

GLB = arg("--glb", "tools/fish-3d/build/gltf/queen_angelfish_v3_candidate.glb")
OUT = arg("--out-dir", "/tmp/opencode/queen-frontal/exec1/strip")
CELLS = [float(v) for v in str(arg("--cells", "8,23,38,53,70")).split(",")]
NOSE_YAW = float(arg("--nose-yaw", "90"))
EYE_U = arg("--eye-u")
EYE_V = arg("--eye-v")
EYE_R = float(arg("--eye-r", "30"))            # landmark window, skin px
SIDES = [float(v) for v in str(arg("--sides", "-1,1")).split(",")]
CELL_PX = int(arg("--cell-px", "560"))
MARGIN = float(arg("--margin", "1.18"))
os.makedirs(OUT, exist_ok=True)
TAG = arg("--tag", os.path.splitext(os.path.basename(GLB))[0])
if EYE_U is None or EYE_V is None:
    sys.exit("EYE_LANDMARK_MISSING: pass --eye-u/--eye-v, the pupil-disc centre "
             "measured in this variant's skin (production v2: 1837.3,463.8)")

# ------------------------------------------------------------------ scene / fish
for ob in list(bpy.data.objects):
    if ob.type in {"MESH", "CAMERA", "LIGHT", "EMPTY"}:
        bpy.data.objects.remove(ob, do_unlink=True)
_before = set(bpy.data.objects)
bpy.ops.import_scene.gltf(filepath=GLB)
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o not in _before]
assert meshes, "no mesh imported from %s" % GLB
bpy.ops.object.select_all(action="DESELECT")
for o in meshes:
    o.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1:
    bpy.ops.object.join()
fish = bpy.context.view_layer.objects.active
fish.name = "Fish_%s" % TAG
co = np.empty(len(fish.data.vertices) * 3)
fish.data.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
ctr = (co.min(0) + co.max(0)) / 2.0
fish.data.transform(Matrix.Translation(-ctr))
co = co - ctr                       # the same verts, centred: keep the numpy copy in step
bpy.context.view_layer.update()
print("LOCAL_EXTENTS x %.3f y %.3f z %.3f" % tuple(np.ptp(co, axis=0)))

skin_img = next((i for i in bpy.data.images if i.size[0] > 16 and i.name != "Render Result"), None)
assert skin_img, "no texture image imported"
SKIN_W, SKIN_H = skin_img.size[0], skin_img.size[1]
print("SKIN_IMAGE", skin_img.name, SKIN_W, SKIN_H, "landmark", EYE_U, EYE_V)

flat = bpy.data.materials.new("FlatSkin")
nt = flat.node_tree
emis = nt.nodes.new("ShaderNodeEmission")
emis.inputs["Strength"].default_value = 1.0
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = skin_img
tex.extension = "EXTEND"
nt.links.new(tex.outputs["Color"], emis.inputs["Color"])
nt.links.new(emis.outputs["Emission"], nt.nodes["Material Output"].inputs["Surface"])
for slot in fish.material_slots:
    slot.material = flat

# ------------------------------------------------------------------ camera
cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam = bpy.data.objects.new("Cam", cam_data)
bpy.context.collection.objects.link(cam)
cam.rotation_mode = "QUATERNION"
bpy.context.scene.camera = cam

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 1          # pure emission: no noise, one sample is exact
sc.cycles.use_denoising = False
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
world = bpy.data.worlds.get("World") or bpy.data.worlds.new("World")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)

# ------------------------------------------------------------------ landmarks
loop_uv = np.empty(len(fish.data.loops) * 2)
uvl = fish.data.uv_layers.active.data
for i, l in enumerate(fish.data.loops):
    loop_uv[2 * i] = uvl[l.index].uv.x
    loop_uv[2 * i + 1] = uvl[l.index].uv.y
loop_uv = loop_uv.reshape(-1, 2)
vidx = np.fromiter((l.vertex_index for l in fish.data.loops), np.int64, len(fish.data.loops))
# FRAME LAW (measured 2026-11-23, dbg_img/dbg_clusters): the glTF importer flips UV v
# for the whole mesh AND stores the image buffer v-flipped — so Cycles samples the
# right texel (renders are correct), but selection coordinates are NOT the authored
# skin coordinates.  Loop v here is the importer's; the authored-skin px of a loop
# are (uv.x, uv.y) directly, NOT (uv.x, 1-uv.y).  The skin landmark passed on the
# CLI is in AUTHORED px (the atlas the baker painted), so we index by uv.y itself.
u_px = loop_uv[:, 0] * (SKIN_W - 1)
v_auth = loop_uv[:, 1] * (SKIN_H - 1)          # authored skin px, top-down
_lin = np.array(skin_img.pixels[:], dtype=np.float32).reshape(SKIN_H, SKIN_W, 4)[:, :, :3][::-1]
_srgb = np.where(_lin > 0.0031308, 1.055 * np.power(np.maximum(_lin, 0.0), 1.0 / 2.4) - 0.055,
                 12.92 * _lin) * 255.0
LUMA = _srgb @ np.array([0.2126, 0.7152, 0.0722])
luma_loop = LUMA[np.clip(v_auth.round().astype(int), 0, SKIN_H - 1),
                 np.clip(u_px.round().astype(int), 0, SKIN_W - 1)]
# Landmark verts = the periocular window, weighted by how dark the sampled texel is,
# so the pupil disc dominates the centroid without needing a mesh vertex to fall
# exactly inside it (the candidate's 27 px pupil is smaller than the tessellation).
EYE_SEL = (np.abs(u_px - float(EYE_U)) < EYE_R) & (np.abs(v_auth - float(EYE_V)) < EYE_R)
W_LOOP = np.clip(140.0 - luma_loop, 0.0, 140.0) ** 2
# Vertex-level dark weight inside the periocular window; the pupil-disc verts are
# the dark core.  WALL split is by MESH POSITION x (not normals, not loop weights:
# the 2026-11-23 first attempt mixed nose-tip verts into the near wall and produced
# centroids near x=0).  x is invariant through the importer's X-rotation, so these
# numbers match the raw GLB file bytes.
_vw = np.zeros(len(co))
np.maximum.at(_vw, vidx, W_LOOP)
_inwin = np.unique(vidx[EYE_SEL])
_core = _inwin[_vw[_inwin] >= 0.6 * _vw[_inwin].max()]
NEAR_M = _core[co[_core][:, 0] > 0.03]
FAR_M = _core[co[_core][:, 0] < -0.03]
_dx = co[_core][:, 0]
print("CORE_X_HIST", [int(t) for t in np.histogram(_dx, bins=8, range=(-0.12, 0.12))[0]],
      "edges", [round(float(t), 3) for t in np.histogram(_dx, bins=8, range=(-0.12, 0.12))[1]])
_top = _inwin[np.argsort(-_vw[_inwin])[:80]]
print("DARKEST80_X_HIST", [int(t) for t in np.histogram(co[_top][:, 0], bins=8, range=(-0.12, 0.12))[0]],
      "x span", round(float(co[_top][:, 0].min()), 4), round(float(co[_top][:, 0].max()), 4))
print("EYE_LANDMARK_LOOPS %d verts %d core %d (weight max %.0f)"
      % (EYE_SEL.sum(), _inwin.size, _core.size, W_LOOP.max()))
print("EYE_PUPIL_VERTS near %d (mean x %.4f) far %d (mean x %.4f)"
      % (NEAR_M.size, co[NEAR_M][:, 0].mean(), FAR_M.size, co[FAR_M][:, 0].mean()))
print("EYE_PUPIL_SYMMETRY absdiff %.4f" % abs(co[NEAR_M][:, 0].mean() + co[FAR_M][:, 0].mean()))

def set_pose(side, yaw):
    fish.rotation_mode = "QUATERNION"
    fish.rotation_quaternion = Quaternion(Vector((0, 0, 1)), math.radians(side * yaw))
    bpy.context.view_layer.update()

def world(pts):
    return pts @ np.array([[fish.matrix_world[j][i] for i in range(3)] for j in range(3)]).T \
        + np.array(fish.matrix_world.translation)

def eye_stats(side, yaw):
    """World centroid of the pupil-disc verts, split by wall, at this yaw."""
    set_pose(side, yaw)
    p_near = world(co[NEAR_M]).mean(0)
    p_far = world(co[FAR_M]).mean(0)
    c = (p_near + p_far) / 2.0
    mid_mesh = Vector((0.0, float(co[_core][:, 1].mean()), float(co[_core][:, 2].mean())))
    LAST_EYE.clear()
    LAST_EYE.update(near=p_near, far=p_far, centre=c, mid=fish.matrix_world @ mid_mesh)
    out = dict(eye_centre=[round(float(v), 4) for v in c],
               near_centre=[round(float(v), 4) for v in p_near],
               far_centre=[round(float(v), 4) for v in p_far])
    sep = float(np.linalg.norm(p_near - p_far))
    out["wall_separation_world"] = round(sep, 4)
    return out

LAST_EYE = {}

def proj_px(p):
    """Px position of a world point in the frame the camera is CURRENTLY set for."""
    v = world_to_camera_view(sc, cam, Vector(p))
    res = sc.render.resolution_x
    return [round(float(v.x * res), 1), round(float((1.0 - v.y) * res), 1)]

def projections():
    return {k: proj_px(v) for k, v in LAST_EYE.items() if v is not None}

SCALE = 0.0
for side in SIDES:
    for y in CELLS + [NOSE_YAW]:
        set_pose(side, y)
        w_ = np.array([fish.matrix_world @ Vector(v) for v in co[::37]])
        SCALE = max(SCALE, max(np.ptp(w_[:, 1]), np.ptp(w_[:, 2])) * MARGIN)
print("ORTHO_SCALE", round(SCALE, 4))
SCALE = float(SCALE)

def shoot(path, factor, zoom=1.0, center=(0.0, 0.0), side=-1.0):
    # side=-1 -> camera on -X: forward +X, image right = -Y = the nose side, so the
    #           atlas art reads as drawn (head RIGHT = the `_r` production view) on
    #           this wall; the fused +X wall's eye wraps across the nose front, and
    #           that is exactly what the `_r` strip has to show.
    # side=+1 -> camera on +X: the fused wall directly in front, head reading left
    #           (diagnostic mirror view; the atlas art looks mirrored from here).
    # Basis printed and checked 2026-11-23 rather than assumed.
    cam_data.ortho_scale = SCALE * zoom
    cam.location = Vector((4.0 * side, center[0], center[1]))
    cam.rotation_quaternion = Vector((-side, 0, 0)).to_track_quat("-Z", "Y")
    sc.render.resolution_x = sc.render.resolution_y = int(CELL_PX * factor)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return path

SIDE_NAME = {-1.0: "r", 1.0: "fused"}
frames = {}
for side in SIDES:
    for i, y in enumerate(CELLS):
        st = eye_stats(side, y)
        shoot(os.path.join(OUT, "body_%s_f%d.png" % (SIDE_NAME[side], i)), 2.0, side=side)
        st["proj_body"] = projections()
        c = st["eye_centre"]
        shoot(os.path.join(OUT, "eye_%s_f%d.png" % (SIDE_NAME[side], i)), 2.0,
              zoom=0.34, center=(c[1], c[2]), side=side)
        st["proj_eye"] = projections()
        st.update(yaw=y, side=side, ortho_scale=round(SCALE, 4), eye_zoom=0.34)
        frames["%s_f%d" % (SIDE_NAME[side], i)] = st
    set_pose(side, NOSE_YAW)
    shoot(os.path.join(OUT, "hero_%s_6x.png" % SIDE_NAME[side]), 6.0, side=side)
    st = eye_stats(side, NOSE_YAW)
    c = st["eye_centre"]
    shoot(os.path.join(OUT, "hero_%s_6x_close.png" % SIDE_NAME[side]), 6.0,
          zoom=0.26, center=(c[1], c[2]), side=side)
    st["proj_close"] = projections()
    st.update(yaw=NOSE_YAW, side=side, eye_zoom=0.26)
    frames["%s_hero" % SIDE_NAME[side]] = st
json.dump(dict(tag=TAG, glb=os.path.abspath(GLB), cells=CELLS, nose_yaw=NOSE_YAW,
               ortho_scale=round(SCALE, 4), cell_px=CELL_PX,
               sides={str(s): SIDE_NAME[s] for s in SIDES},
               image_right={"r": "world -Y (head right, `_r` convention)",
                           "fused": "world +Y (head left, fused wall in front)"},
               landmark_skin_px=[float(EYE_U), float(EYE_V)],
               landmark_window_px=EYE_R, frames=frames),
          open(os.path.join(OUT, "frame_data.json"), "w"), indent=1, sort_keys=True)
print("STRIP_DONE", TAG, OUT)
