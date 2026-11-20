# headless: blender -b -P c3_render.py -- <glb> <out.png>
import bpy, math, sys
IN, OUT = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
mw = None
for o in bpy.context.scene.objects:
    if o.type == 'MESH':
        mw = o.matrix_world
        break
import numpy as np
P = np.vstack([np.array([o.matrix_world @ v.co for v in o.data.vertices], float)
               for o in bpy.context.scene.objects if o.type == 'MESH'])
cen = (P.min(0) + P.max(0)) / 2
L = P[:, 1].max() - P[:, 1].min()
cam_data = bpy.data.cameras.new('c'); cam_data.type = 'ORTHO'; cam_data.ortho_scale = L * 1.12
cam = bpy.data.objects.new('c', cam_data)
cam.location = (cen[0] + L * 2.2, cen[1], cen[2])
cam.rotation_euler = (math.radians(90), 0, math.radians(90))   # at +X, looking -X at the fish's side
bpy.context.scene.collection.objects.link(cam)
bpy.context.scene.camera = cam
sc = bpy.context.scene
sc.render.engine = 'BLENDER_WORKBENCH'
sc.display.shading.light = 'STUDIO'
sc.display.shading.color_type = 'TEXTURE'
sc.render.resolution_x = 900; sc.render.resolution_y = 640
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print('SHOT', OUT)
