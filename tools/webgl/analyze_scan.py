"""Analyze the raw photogrammetry scan: where is the seabed plane, and
how much of the mesh is the flat skirt around the coral head?

Usage: blender --background --python analyze_scan.py -- <src.glb>
"""
import bpy
import sys
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
src = args[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)

verts = []
faces = []
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    m = o.matrix_world
    base = len(verts)
    verts.extend([m @ v.co for v in o.data.vertices])
    for p in o.data.polygons:
        faces.append(([base + i for i in p.vertices], p.normal.copy(), m.to_3x3() @ p.normal if False else None, p.area))

ys = [v.y for v in verts]
ymin, ymax = min(ys), max(ys)
print("verts", len(verts), "faces", len(faces))
print("y range %.2f .. %.2f (h=%.2f)" % (ymin, ymax, ymax - ymin))
print("x range %.2f .. %.2f" % (min(v.x for v in verts), max(v.x for v in verts)))
print("z range %.2f .. %.2f" % (min(v.z for v in verts), max(v.z for v in verts)))

# horizontal area of faces per y slab: the seabed plane shows as a spike
N = 40
area = [0.0] * N
count = [0] * N
flat_area = [0.0] * N
for idx, n, _, a in faces:
    cy = sum(verts[i].y for i in idx) / len(idx)
    b = min(N - 1, int((cy - ymin) / max(ymax - ymin, 1e-6) * N))
    area[b] += a
    count[b] += 1
    # world normal = object normal rotated; use polygon normal directly is close enough
    if abs(n.y) > 0.8:
        flat_area[b] += a

print("\n slab   y_lo    area   faces  flat_area")
for b in range(N):
    lo = ymin + (ymax - ymin) * b / N
    print("%5d %7.2f %8.0f %7d %9.0f" % (b, lo, area[b], count[b], flat_area[b]))
