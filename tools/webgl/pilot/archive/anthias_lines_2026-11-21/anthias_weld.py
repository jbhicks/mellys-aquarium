# headless: weld + smooth-normal + reskin test on the anthias GLB (candidate only)
import bpy, sys, numpy as np
argv = sys.argv[sys.argv.index("--") + 1:]
IN, OUT = argv
bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
o = [x for x in bpy.context.scene.objects if x.type == 'MESH'][0]
me = o.data

bpy.ops.object.select_all(action='DESELECT')
o.select_set(True); bpy.context.view_layer.objects.active = o
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=1e-5)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth()

# weld collapses duplicate verts, which breaks imported custom normals -> clear
# them so the shell exports honest per-loop smooth normals without a split map
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.customdata_custom_splitnormals_clear()
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.shade_smooth()
print('WELD verts', len(me.vertices), 'polys', len(me.polygons), 'custom-normals', bool(me.has_custom_normals))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
print('WROTE', OUT)
