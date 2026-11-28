# PROVENANCE (archived 2026-11-27, ACHILLES-T04 recipe preservation task):
# Verbatim copy of the render_t04.py used for the Achilles Tang t04 rebuild arc, taken from
# /tmp/opencode/achilles-t04/ (the t04 working dir; GLB evidence: tools/webgl/shots/
# ACHILLES_T04/, shipped t01c1 comparison, gates green 2026-11-27).
# Stage: evidence renders (side/3-4/head-on/top, fin-mask debug, A/B vs t01c1) via Blender
# WARNING for reuse on other species: this file HARD-CODES Achilles constants
# (NPZ mask shape 521x1026, L=11.84, ASPECT, fin s-ranges, fin geometry tables,
# eye/snout anchors, md5 27395c91...). Derive per-species tables from that species'
# own loft NPZ + live GLB; do NOT sed-replace numbers. See tools/fish-3d/rebuild/
# (moorish_t04 lane derives its own tables) and tools/webgl/pilot/GATES.md.
# render_evidence.py — render turntable / fin-mask / t01c1-compare frames for t03.
# Run: /usr/bin/blender -b -P /tmp/opencode/achilles-t04/render_evidence.py
# Produces raw frames in /tmp/opencode/achilles-t04/render/ for PIL compositing.
import os

import bpy
import numpy as np
from mathutils import Vector

T03 = "/tmp/opencode/achilles-t04/achilles_tang_t04.glb"
T01 = "/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/achilles_tang_t01c1.glb"
OUT = "/tmp/opencode/achilles-t04/render"
LEN = 11.84
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print("REND:", *a)


# ---------- scene ----------
for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
sc = bpy.context.scene
for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT", "CYCLES"):
    try:
        sc.render.engine = eng
        break
    except Exception:
        continue
log("engine", sc.render.engine)
sc.render.resolution_x = 900
sc.render.resolution_y = 700
sc.render.film_transparent = True
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.15, 0.17, 0.20, 1)

sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 4.0
sc.collection.objects.link(sun)
from math import radians
sun.rotation_euler = (radians(55), radians(-14), radians(35))
fill = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
fill.data.energy = 800
sc.collection.objects.link(fill)
fill.location = (12, -14, 16)

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
cam.data.type = "ORTHO"
cam.data.clip_end = 300
sc.camera = cam
sc.collection.objects.link(cam)

VIEWS = {  # (camera pos, ortho_scale)
    "side":    ((24, 0, 0), 13.6),
    "34front": ((17.0, -15.0, 6.5), 12.8),
    "headon":  ((0, -24, 0.4), 6.4),
    "top":     ((0, 0, 24), 13.6),
}


def render(view, path):
    pos, scale = VIEWS[view]
    cam.data.ortho_scale = scale
    cam.location = pos
    cam.rotation_euler = Vector(pos).to_track_quat("Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, path)
    bpy.ops.render.render(write_still=True)
    log("rendered", path)


# ---------- generic fish import + orient ----------
def import_fish(path):
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o.name not in before and o.type == "MESH"]
    assert len(new) == 1, [o.name for o in new]
    ob = new[0]
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    for m in ob.data.materials:
        if m and m.use_nodes:
            nt = m.node_tree
            tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None)
            bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
            if tex and bsdf:
                for l in list(bsdf.inputs['Base Color'].links):
                    nt.links.remove(l)
                nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    return ob


def s_per_vertex(me):
    """Normalized s (COLOR_0 green) per vertex from any color attribute, or None."""
    att = None
    for a in me.color_attributes:
        att = a
        if a.domain == "CORNER":
            break
    if att is None:
        return None
    n = len(me.vertices)
    out = np.zeros(n)
    cnt = np.zeros(n)
    if att.domain == "CORNER":
        nl = len(me.loops)
        arr = np.empty(nl * 4)
        att.data.foreach_get("color", arr)
        arr = arr.reshape(-1, 4)
        li = np.empty(nl, dtype=np.int64)
        me.loops.foreach_get("vertex_index", li)
        np.add.at(out, li, arr[:, 1])
        np.add.at(cnt, li, 1)
    else:
        arr = np.empty(n * 4)
        att.data.foreach_get("color", arr)
        out = arr.reshape(-1, 4)[:, 1]
        cnt[:] = 1
    ok = cnt > 0
    out[ok] /= cnt[ok]
    return out


def orient(ob):
    """Map to: nose -Y, tail +Y, dorsal +Z; center; Y-span = LEN. Rotation-only
    (right-handed): r2=tail dir from s-law, r3=up from fin-crest asymmetry,
    r1 = r2 x r3. Returns (span_before, len_ax, up_ax, s_used)."""
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    span = co.max(0) - co.min(0)
    len_ax = int(np.argmax(span))
    other = [i for i in range(3) if i != len_ax]
    up_ax = other[int(np.argmax(span[other]))]

    s = s_per_vertex(me)
    if s is not None and s.max() - s.min() > 0.2:
        med = np.median(co[:, len_ax])
        tail_on_pos = s[co[:, len_ax] > med].mean() > s[co[:, len_ax] <= med].mean()
        e_tail = np.zeros(3)
        e_tail[len_ax] = 1 if tail_on_pos else -1
        s_used = True
    else:                                # no s: assume +len_ax is nose (tang loft)
        e_tail = np.zeros(3)
        e_tail[len_ax] = -1
        s_used = False
    # up sign: fin crest makes the dorsal side reach farther from centroid
    c_up = co[:, up_ax] - co[:, up_ax].mean()
    e_up = np.zeros(3)
    e_up[up_ax] = 1 if c_up.max() > -c_up.min() else -1
    e_side = np.cross(e_tail, e_up)      # rows r1,r2,r3 right-handed
    M = np.vstack([e_side, e_tail, e_up])
    assert abs(np.linalg.det(M) - 1) < 1e-6, np.linalg.det(M)
    co2 = co @ M.T
    co2 -= (co2.max(0) + co2.min(0)) / 2.0
    co2 *= LEN / (co2[:, 1].max() - co2[:, 1].min())
    me.vertices.foreach_set("co", co2.reshape(-1))
    me.update()
    return span, len_ax, up_ax, s_used


t03 = import_fish(T03)
log("t03 orient", orient(t03))
me = t03.data
co = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", co)
co = co.reshape(-1, 3)
log("t03 bbox", co.min(0).round(3).tolist(), co.max(0).round(3).tolist())

t01 = import_fish(T01)
log("t01 orient", orient(t01))

# ---------- t03 skin renders ----------
t01.hide_render = True
for view in ("side", "34front", "headon", "top"):
    render(view, "t04_%s.png" % view)

# ---------- fin-mask debug ----------
dbg = bpy.data.materials.new("fin_debug")
dbg.use_nodes = True
nt = dbg.node_tree
nt.nodes.clear()
attr = nt.nodes.new("ShaderNodeAttribute")
attr.attribute_name = "fin_s"
try:
    attr.attribute_type = "COLOR"
except Exception:
    pass
sep = nt.nodes.new("ShaderNodeSeparateColor")
ramp = nt.nodes.new("ShaderNodeValToRGB")
ramp.color_ramp.interpolation = "CONSTANT"
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.065, 0.065, 0.07, 1)    # body: dark grey
ramp.color_ramp.elements[1].position = 0.5
ramp.color_ramp.elements[1].color = (1.0, 0.16, 0.03, 1)       # fin: orange-red
em = nt.nodes.new("ShaderNodeEmission")
out = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(attr.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Red"], ramp.inputs["Fac"])
nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
slot = t03.material_slots[0]
orig = slot.material
# the glTF importer renames COLOR_0; point the Attribute node at the real layer
attr.attribute_name = t03.data.color_attributes[0].name
log("fin debug attribute:", t03.data.color_attributes[0].name)
slot.material = dbg
for view in ("side", "34front"):
    render(view, "t04_fin_%s.png" % view)
slot.material = orig

# ---------- t01c1 same cams ----------
t03.hide_render = True
t01.hide_render = False
for view in ("headon", "34front"):
    render(view, "t01_%s.png" % view)

print("RENDER_EVIDENCE_DONE")
