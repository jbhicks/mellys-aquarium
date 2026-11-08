"""Clean the photogrammetry reef scan.

The capture is a cloud of disconnected triangular flakes around one coral
head - that is what made the reef read as an eldritch mess. This script
keeps only the substantial islands (the head and its spurs), deletes the
flying flakes, fills the holes the capture left behind, and decimates.

Usage:
  blender --background --python clean_scan.py -- <src.glb> <dst.glb> [faces]
"""
import bpy
import bmesh
import os
import sys
from collections import defaultdict

args = sys.argv[sys.argv.index("--") + 1:]
src, dst = args[0], args[1]
target = int(args[2]) if len(args) > 2 else 120000

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(src))

meshes = [o for o in bpy.data.objects if o.type == "MESH"]

# The capture arrives as ~46 separate chunks that do not share vertices, so
# nothing is connected until they are joined and welded.
if len(meshes) > 1:
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    print("joined %d chunks into one mesh" % len(meshes))
meshes = [o for o in bpy.data.objects if o.type == "MESH"]
joined = meshes[0]

# weld the chunk seams so the islands join up
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
print("welded: %d verts, %d faces" % (len(joined.data.vertices), len(joined.data.polygons)))


def islands(ob):
    """Connected components of a mesh, keyed by vertex index."""
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    parent = list(range(len(bm.faces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra

    by_vert = defaultdict(list)
    for fi, f in enumerate(bm.faces):
        for v in f.verts:
            by_vert[v.index].append(fi)
    for fi_list in by_vert.values():
        for i in range(1, len(fi_list)):
            union(fi_list[0], fi_list[i])

    groups = defaultdict(list)
    for fi, f in enumerate(bm.faces):
        groups[find(fi)].append(f)
    sizes = sorted((len(v) for v in groups.values()), reverse=True)
    return bm, groups, sizes


for ob in meshes:
    bm, groups, sizes = islands(ob)
    print("%s: %d islands, largest %d faces, next %s"
          % (ob.name, len(groups), sizes[0], sizes[1:6]))
    keep = sizes[0]
    doomed = []
    for faces in groups.values():
        if len(faces) < keep * 0.12:
            doomed.extend(faces)
    if doomed:
        bmesh.ops.delete(bm, geom=doomed, context="FACES")
        print("  removed %d faces in %d small islands" % (len(doomed), len(sizes) - 1))
    # loose vertices left behind
    loose = [v for v in bm.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm, geom=loose, context="VERTS")
    # close the holes the capture left in the surface
    boundary = [e for e in bm.edges if len(e.link_faces) == 1]
    if boundary:
        try:
            bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
            print("  filled %d boundary edges" % len(boundary))
        except Exception as exc:  # noqa: BLE001
            print("  hole fill skipped:", exc)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()

# textures
for img in bpy.data.images:
    if img.size[0] > 1024:
        img.scale(1024, max(1, int(img.size[1] * 1024 / img.size[0])))

# decimate
total = sum(len(o.data.polygons) for o in meshes)
ratio = min(1.0, target / max(total, 1))
print("faces before: %d (ratio %.4f)" % (total, ratio))
for ob in meshes:
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    mod = ob.modifiers.new("dec", "DECIMATE")
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier="dec")
print("faces after: %d" % sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))

bpy.ops.object.select_all(action="DESELECT")
for ob in bpy.data.objects:
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(
    filepath=os.path.abspath(dst),
    export_format="GLB",
    export_texcoords=True,
    export_normals=True,
    export_image_format="AUTO",
)
print("wrote", dst, os.path.getsize(os.path.abspath(dst)), "bytes")
