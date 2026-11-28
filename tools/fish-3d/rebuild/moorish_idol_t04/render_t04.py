# PROVENANCE (archived 2026-11-27, MOORISH-IDOL-T04 recipe preservation task):
# Copy of the Blender evidence render script used for the moorish idol t04 early-proof arc, from
# /tmp/opencode/moorish-t04/. Adapted from the archived Achilles t04 recipe
# (tools/fish-3d/rebuild/achilles_t04/): same shell/cap/UV-snap machinery, ALL
# species tables derived fresh from the moorish v2 loft NPZ + live
# moorish_idol_v3.glb (no Achilles constants). Verified against candidate GLB
# tools/fish-3d/build/gltf/moorish_idol_t04.glb md5 5bf2b13a7a005bc69647de93d5eeb2047cd1
# (topology gate PASS; early proof REJECTED: belly sliver + pectoral dark spike
# remain — see REPORT.md; one-correction cap consumed).
# Inputs: tools/fish-3d/build/skins/moorish_idol_v2_skin.loft.npz (aligned
# geometry/skin) + moorish_idol_v2_skin.png; v3 embedded texture = tone ref only.
# render_t04.py — MOORISH IDOL t04 early-evidence renders (adapted from the
# archived Achilles recipe: tools/fish-3d/rebuild/achilles_t04/render_t04.py).
# Candidate + live v3 source are already in the same (x=thick, y=up, z=nose+Z)
# loft frame, so the Achilles bbox-orient rig is not needed — both are centered
# and rendered with identical cameras (head-on, 3/4 front, side reference).
# Run: /usr/bin/blender -b -P /tmp/opencode/moorish-t04/render_t04.py
import os
import bpy
import numpy as np
from mathutils import Vector
from math import radians

CAND = '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/moorish_idol_t04.glb'
V3 = '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/moorish_idol_v3.glb'
OUT = '/tmp/opencode/moorish-t04/render'
os.makedirs(OUT, exist_ok=True)


def log(*a):
    print('REND:', *a)


for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
sc = bpy.context.scene
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT', 'CYCLES'):
    try:
        sc.render.engine = eng
        break
    except Exception:
        continue
log('engine', sc.render.engine)
sc.render.resolution_x = 900
sc.render.resolution_y = 760
sc.render.film_transparent = True
sc.world.use_nodes = True
sc.world.node_tree.nodes['Background'].inputs[0].default_value = (0.15, 0.17, 0.20, 1)

sun = bpy.data.objects.new('sun', bpy.data.lights.new('sun', 'SUN'))
sun.data.energy = 4.0
sc.collection.objects.link(sun)
sun.rotation_euler = (radians(55), radians(-14), radians(35))
fill = bpy.data.objects.new('fill', bpy.data.lights.new('fill', 'AREA'))
fill.data.energy = 40
sc.collection.objects.link(fill)
fill.location = (1.0, -1.2, 1.4)

cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type = 'ORTHO'
cam.data.clip_end = 50
sc.camera = cam
sc.collection.objects.link(cam)

VIEWS = {  # camera pos (nose +Z convention), ortho_scale
    'headon': ((0.0, 0.06, 1.7), 0.92),
    '34front': ((0.85, 0.62, 1.35), 1.15),
    'side': ((-1.8, 0.0, 0.0), 1.05),
}


def render(view, path):
    pos, scale = VIEWS[view]
    cam.data.ortho_scale = scale
    cam.location = pos
    cam.rotation_euler = (Vector(pos) - Vector((0, 0, 0))).to_track_quat('Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(OUT, path)
    bpy.ops.render.render(write_still=True)
    log('rendered', path)


def import_fish(path, center=True):
    before = {o.name for o in bpy.data.objects}
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o.name not in before and o.type == 'MESH']
    assert len(new) == 1, [o.name for o in new]
    ob = new[0]
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    if center:
        # center on the trunk bbox, excluding the trailing filament (thin top verts)
        keep = co[:, 1] < np.percentile(co[:, 1], 98)
        c05 = 0.5 * (co[keep].max(0) + co[keep].min(0))
        co -= c05
        me.vertices.foreach_set('co', co.reshape(-1))
        me.update()
    for m in me.materials:
        if m and m.use_nodes:
            nt = m.node_tree
            tex = next((nd for nd in nt.nodes if nd.type == 'TEX_IMAGE'), None)
            bsdf = next((nd for nd in nt.nodes if nd.type == 'BSDF_PRINCIPLED'), None)
            if tex and bsdf:
                for l in list(bsdf.inputs['Base Color'].links):
                    nt.links.remove(l)
                nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    return ob


cand = import_fish(CAND)
v3 = import_fish(V3)
for ob, nm in ((cand, 'cand'), (v3, 'v3')):
    me = ob.data
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    log(nm, 'bbox min', co.min(0).round(3).tolist(), 'max', co.max(0).tolist(), 'tris', len(me.polygons))

v3.hide_render = True
for view in ('headon', '34front', 'side'):
    render(view, 't04_%s.png' % view)
cand.hide_render = True
v3.hide_render = False
for view in ('headon', '34front', 'side'):
    render(view, 'v3_%s.png' % view)

# fin-mask debug (COLOR_0 red channel; importer renames COLOR_0)
attr_name = cand.data.color_attributes[0].name
log('fin attribute:', attr_name)
dbg = bpy.data.materials.new('fin_debug')
dbg.use_nodes = True
nt = dbg.node_tree
nt.nodes.clear()
attr = nt.nodes.new('ShaderNodeAttribute')
attr.attribute_name = attr_name
sep = nt.nodes.new('ShaderNodeSeparateColor')
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.interpolation = 'CONSTANT'
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.065, 0.065, 0.07, 1)
ramp.color_ramp.elements[1].position = 0.5
ramp.color_ramp.elements[1].color = (1.0, 0.16, 0.03, 1)
em = nt.nodes.new('ShaderNodeEmission')
outn = nt.nodes.new('ShaderNodeOutputMaterial')
nt.links.new(attr.outputs['Color'], sep.inputs['Color'])
nt.links.new(sep.outputs['Red'], ramp.inputs['Fac'])
nt.links.new(ramp.outputs['Color'], em.inputs['Color'])
nt.links.new(em.outputs['Emission'], outn.inputs['Surface'])
slot = cand.material_slots[0]
orig = slot.material
cand.hide_render = False
v3.hide_render = True
slot.material = dbg
for view in ('side', '34front'):
    render(view, 't04_fin_%s.png' % view)
slot.material = orig
print('RENDER_EVIDENCE_DONE')
