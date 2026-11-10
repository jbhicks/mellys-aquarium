"""Reef asset census: for every reef GLB/GLTF under tools/webgl/assets/reef,
report verts, tris, textures attached, and file size. The 'incredibly
low-poly' human verdict on the reef shots (2026-11-09) needs the numbers
before any fix: which assets were decimated to how few tris, and which
have normal maps that could be carrying detail the geometry lacks."""
import glob
import json
import os
import struct

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..',
                     'tools', 'webgl', 'assets', 'reef')
ROOT = os.path.abspath(ROOT)
total_v = total_t = 0
for p in sorted(glob.glob(os.path.join(ROOT, '**', '*.gltf'), recursive=True)) + \
          sorted(glob.glob(os.path.join(ROOT, '**', '*.glb'), recursive=True)):
    rel = os.path.relpath(p, ROOT)
    if '_pre_refine' in p:
        # refine_reef.py keeps the mesh it replaced so the pass is reversible and
        # the old decimation can be loaded for an A/B - it is not in the scene, so
        # counting it would inflate every total the next agent reads here.
        continue
    try:
        if p.endswith('.glb'):
            with open(p, 'rb') as f:
                f.read(12)
                jl, jt = struct.unpack('<II', f.read(8))
                j = json.loads(f.read(jl))
        else:
            j = json.loads(open(p, encoding='utf-8').read())
        v = t = 0
        mats = set()
        for m in j.get('meshes', []):
            for prim in m['primitives']:
                acc = prim['attributes']['POSITION']
                v += j['accessors'][acc]['count']
                if 'indices' in prim:
                    t += j['accessors'][prim['indices']]['count'] // 3
        for prim in [pp for mm in j.get('meshes', []) for pp in mm['primitives']]:
            if 'material' in prim:
                mats.add(prim['material'])
        has_nor = any('NORMAL' in mm['primitives'][0]['attributes']
                      for mm in j.get('meshes', []))
        textures = len(j.get('textures', []))
        size = os.path.getsize(p) / 1e6
        print(f'{rel:55s} v={v:>8,} tris={t:>8,} textures={textures} '
              f'normals={"Y" if has_nor else "N"} file={size:.2f}MB')
        total_v += v
        total_t += t
    except Exception as e:
        print(rel, 'ERR', e)
print(f'\nTOTAL visible-ish: v={total_v:,} tris={total_t:,}')
