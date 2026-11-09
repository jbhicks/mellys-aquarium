"""Re-export a GLB through Blender to modern glTF PBR materials (drops deprecated
KHR_materials_pbrSpecularGlossiness when possible). Preserves geometry/textures.

Usage:
  blender --background --python convert_glb_pbr.py -- <src.glb> <dst.glb>
"""
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1 :]
src, dst = args[0], args[1]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

# Best-effort: convert principled/spec-gloss setups to metallic-roughness-friendly
# values. Blender's importer maps spec-gloss; exporter writes standard PBR.
for mat in bpy.data.materials:
    if not mat.use_nodes or not mat.node_tree:
        continue
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED':
            # leave as-is; exporter will emit metallicRoughness
            pass

os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
bpy.ops.object.select_all(action="DESELECT")
for ob in bpy.data.objects:
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(dst),
    export_format="GLB",
    export_texcoords=True,
    export_normals=True,
    export_vertex_color="MATERIAL",
    export_attributes=True,
    export_materials="EXPORT",
    export_image_format="AUTO",
)
print("wrote", dst, os.path.getsize(os.path.abspath(dst)), "bytes")
