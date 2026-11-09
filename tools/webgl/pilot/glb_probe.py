"""Sanity-probe freshly exported loft GLBs before studio time (spotfin lesson:
a ghost sculpt must never reach the film stage). Per file: mesh/primitive
count, POSITION extent + vertex count, COLOR_0 present (aFish swim data),
TEXCOORD_0, embedded image (skin), total index count."""
import json
import os
import struct
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
GLB_DIR = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'gltf')
SP = sys.argv[1:] or ['raccoon_butterfly', 'ornate_butterfly', 'saddle_wrasse',
                      'anthias', 'stripebelly_puffer', 'cleaner_wrasse']


def glb_json(p):
    with open(p, 'rb') as f:
        f.read(12)
        clen, _ctype = struct.unpack('<II', f.read(8))
        return json.loads(f.read(clen))


for name in SP:
    p = os.path.join(GLB_DIR, name + '.glb')
    if not os.path.exists(p):
        print(f'{name}: MISSING'); continue
    j = glb_json(p)
    acc = j['accessors']
    prims = [pr for m in j.get('meshes', []) for pr in m.get('primitives', [])]
    attrs = set()
    verts = idx = 0
    pos_min = [1e9] * 3
    pos_max = [-1e9] * 3
    for pr in prims:
        attrs |= set(pr['attributes'].keys())
        a = acc[pr['attributes']['POSITION']]
        verts += a['count']
        idx += acc[pr['indices']]['count'] if 'indices' in pr else 0
        for i in range(3):
            pos_min[i] = min(pos_min[i], a['min'][i])
            pos_max[i] = max(pos_max[i], a['max'][i])
    imgs = [im.get('mimeType', '') + str(im.get('byteLength', 0) // 1024) + 'K'
            for im in j.get('images', [])]
    ext = [round(pos_max[i] - pos_min[i], 2) for i in range(3)]
    print(f'{name:20s} prims={len(prims)} verts={verts:,} idx={idx:,} '
          f'attrs={sorted(attrs)} ext(xyz)={ext} imgs={imgs} bytes={os.path.getsize(p)//1024}K')
