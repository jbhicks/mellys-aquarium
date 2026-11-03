"""Batch preview: renders each downloaded GLB from the side under the same
underwater light rig, then (system python, second stage) assembles a contact
sheet. Used to pick geometry bases for each tank species.

Usage: blender --background --python tools/fish-3d/batch_preview.py -- <outdir>
"""
import bpy
import math
import mathutils
import numpy as np
import os
import sys

outdir = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
moddir = os.path.abspath("tools/fish-3d/models")
os.makedirs(outdir, exist_ok=True)

models = [os.path.join(moddir, f) for f in os.listdir(moddir) if f.endswith(".glb")]

for glb in models:
    tag = os.path.basename(glb).replace(".glb", "")[:34]
    try:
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
        zmin, zmax = coords[:, 2].min(), coords[:, 2].max()
        L, H = ymax - ymin, zmax - zmin
        yc, zc = (ymin + ymax) / 2, (zmin + zmax) / 2

        scn = bpy.context.scene
        key = bpy.data.objects.new("key", bpy.data.lights.new("key", type="SUN"))
        scn.collection.objects.link(key)
        key.data.energy = 3.0
        key.data.color = (1.0, 0.98, 0.94)
        key.location = (30, yc, zc + 4)
        ketgt = bpy.data.objects.new("ketgt", None)
        scn.collection.objects.link(ketgt)
        ketgt.location = (0, yc, zc)
        kc = key.constraints.new("TRACK_TO")
        kc.target = ketgt
        scn.world = bpy.data.worlds.new("w")
        scn.world.use_nodes = True
        scn.world.node_tree.nodes.get("Background").inputs[0].default_value = (0.10, 0.24, 0.34, 1)

        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        scn.collection.objects.link(cam)
        scn.camera = cam
        cam.data.type = "ORTHO"
        cam.data.ortho_scale = max(L, H) * 1.5
        cam.location = (40, yc, zc)
        camp = cam.constraints.new("TRACK_TO")
        camp.target = ketgt
        camp.track_axis = "TRACK_NEGATIVE_Z"
        camp.up_axis = "UP_Y"

        scn.render.engine = "BLENDER_EEVEE"
        scn.render.film_transparent = False
        scn.render.resolution_x = 520
        scn.render.resolution_y = 292
        scn.render.image_settings.file_format = "PNG"
        scn.render.filepath = os.path.join(outdir, "prev_" + tag + ".png")
        bpy.ops.render.render(write_still=True)
        print("PREVIEW OK", tag, "L=%.1f H=%.1f" % (L, H))
    except Exception as e:
        print("PREVIEW FAIL", tag, repr(e)[:120])
print("BATCH DONE")
