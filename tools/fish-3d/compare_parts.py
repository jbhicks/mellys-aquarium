"""Compares the mesh parts: centroid, body axis bends, tail offsets — are
they swim poses of the same fish?

Usage: blender --background --python tools/fish-3d/compare_parts.py -- <glb>
"""
import bpy
import mathutils
import sys
import os

argv = sys.argv[sys.argv.index("--") + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.abspath(argv[0]))

import numpy as np
names = ["Object_%d" % i for i in range(1, 10)]
for i, ob in enumerate(sorted([o for o in bpy.data.objects if o.type == "MESH"], key=lambda o: o.name)):
    coords = np.array([ob.matrix_world @ co.co for co in ob.data.vertices])
    ys, zs, xs = coords[:, 1], coords[:, 2], coords[:, 0]
    # body line: mean z as function of y bins (tail bend shows as drop)
    bins = np.linspace(ys.min(), ys.max(), 8)
    prof = []
    for j in range(7):
        sel = (ys >= bins[j]) & (ys < bins[j + 1])
        prof.append(zs[sel].mean() if sel.any() else 0.0)
    print("part %d n=%5d y[%.1f..%.1f] meanx=%.2f spine_z=%s" % (
        i, len(coords), ys.min(), ys.max(), xs.mean(),
        " ".join("%+.2f" % p for p in prof)))
