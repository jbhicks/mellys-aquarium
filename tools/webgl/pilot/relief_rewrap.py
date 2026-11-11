"""Rewrap a baked candidate GLB into the shipped .gltf+.bin slot, keeping the shipped JSON's materials,
texture URIs, names and accessor layout - so the denser geometry reaches main.js without one code edit.

WHY THIS EXISTS. The relief round (displace_rock.py at fraction 0.15 -> rock_09_disp_2k_f015.glb) passed every
law-of-visibility the reef probes know (seam 0/over3px 0, interpenetrations unchanged, floating 0, height span
bit-exact so scale=h/bh never moves), but main.js loads assets/reef/rock_09/rock_09_2k.gltf and main.js is the
A lane. The B lane owns assets and budgets, and assets/reef/ is git-ignored - so shipping is a byte swap in
the shipped slot, not a code change. This does the swap the only safe way: parse the shipped JSON, substitute
ONLY the geometry arrays (positions, normals, UVs, indices) and the buffer plumbing they imply, and write the
new .gltf + .bin from the candidate's exact bytes - no float re-encode, so the file that loads is provably the
file that was probed (verified by pilot/measure_parked_relief.py against the same numbers as the in-memory swap).

usage: relief_rewrap.py <candidate.glb> [shipped.gltf]      defaults: f015 candidate, rock_09_2k.gltf.
Refuses unless the shipped layout is the known pos/nor/uv/idx accessor set, and prints a pre-swap .bak
alongside the originals (ignored tree - this is the only copy history keeps).
"""
import json
import os
import shutil
import struct
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))

CT_SIZE = {5126: 4, 5123: 2, 5125: 4}
TYPE_N = {'VEC3': 3, 'VEC2': 2, 'SCALAR': 1}


def glb_parts(path):
    b = open(path, 'rb').read()
    assert b[:4] == b'glTF', path
    off, j, bn = 12, None, None
    while off + 8 <= len(b):
        ln, typ = struct.unpack_from('<II', b, off)
        off += 8
        data = b[off:off + ln]
        off += ln
        if typ == 0x4E4F534A:
            j = json.loads(data.decode('utf-8'))
        elif typ == 0x004E4942:
            bn = data
    return j, bn


def accessor_bytes(j, bn, idx):
    a = j['accessors'][idx]
    bv = j['bufferViews'][a['bufferView']]
    assert bv.get('byteStride') in (None, 0), 'strided accessor'
    n = a['count'] * TYPE_N[a['type']] * CT_SIZE[a['componentType']]
    return a, bv, bn[bv.get('byteOffset', 0):bv.get('byteOffset', 0) + n]


def main():
    rk = os.path.join(ROOT, 'tools', 'webgl', 'assets', 'reef', 'rock_09')
    cand = sys.argv[1] if len(sys.argv) > 1 else 'rock_09_disp_2k_f015.glb'
    cand = cand if os.path.isabs(cand) else os.path.join(rk, cand)
    ship_path = sys.argv[2] if len(sys.argv) > 2 else os.path.join(rk, 'rock_09_2k.gltf')
    cj, cbn = glb_parts(cand)
    sj = json.load(open(ship_path, encoding='utf-8'))

    sp = sj['meshes'][0]['primitives'][0]['attributes']
    cp = cj['meshes'][0]['primitives'][0]['attributes']
    order = ['POSITION', 'NORMAL', 'TEXCOORD_0']                    # shipped accessor layout: 0,1,2,+indices=3
    assert [sp.get(k) for k in order] == [0, 1, 2] and sj['meshes'][0]['primitives'][0]['indices'] == 3, \
        'unexpected shipped accessor layout - refusing to guess'

    prim0 = cj['meshes'][0]['primitives'][0]
    src = {'POSITION': prim0['attributes']['POSITION'],
           'NORMAL': prim0['attributes']['NORMAL'],
           'TEXCOORD_0': prim0['attributes']['TEXCOORD_0'],
           'INDICES': prim0['indices']}

    new, packed_names = [], []
    for name in order + ['INDICES']:
        a, bv, raw = accessor_bytes(cj, cbn, src[name])
        new.append((name, a, raw))
        print('%-11s accessor %d: count %6d  %s %s  %d bytes' % (
            name, src[name], a['count'], a['type'], hex(a['componentType']), len(raw)))

    # pack: each array 4-byte aligned (all sizes here are multiples of 4; assert anyway)
    pack, off = [], 0
    bvs, accs = [], []
    for name, a, raw in new:
        assert len(raw) % 4 == 0, name
        bvs.append({'buffer': 0, 'byteOffset': off, 'byteLength': len(raw),
                    'target': 34963 if name == 'INDICES' else 34962})
        na = {'bufferView': len(bvs) - 1, 'componentType': a['componentType'], 'count': a['count'],
              'type': a['type']}
        if name == 'POSITION':
            pos = np.frombuffer(raw, np.float32, a['count'] * 3).reshape(-1, 3)
            na['min'] = [float(v) for v in pos.min(0)]
            na['max'] = [float(v) for v in pos.max(0)]
            print('POSITION bounds min %s max %s' % ([round(v, 4) for v in na['min']],
                                                     [round(v, 4) for v in na['max']]))
        accs.append(na)
        pack.append(raw)
        off += len(raw)
        # accessor ORDER must match the shipped one: pos, nor, uv, idx - the loop order is exactly that
    sj['accessors'] = accs
    sj['bufferViews'] = bvs
    sj['buffers'][0]['byteLength'] = off

    bak_gltf = ship_path + '.prelief.bak'
    bak_bin = sj['buffers'][0].get('uri', 'rock_09.bin')
    bak_bin_path = os.path.join(os.path.dirname(ship_path), bak_bin)
    if not os.path.exists(bak_gltf):
        shutil.copy2(ship_path, bak_gltf)
        shutil.copy2(bak_bin_path, bak_bin_path + '.prelief.bak')
        print('backed up shipped pair -> %s (+ .prelief.bak bin)' % bak_gltf)
    else:
        print('backup already exists (idempotent re-run) - not overwriting first-swap copy')

    with open(ship_path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(sj, f, indent=2)
        f.write('\n')
    with open(bak_bin_path, 'wb') as f:
        f.write(b''.join(pack))
    print('wrote %s (%d B) + %s (%d B) from %s' % (
        os.path.basename(ship_path), os.path.getsize(ship_path), os.path.basename(bak_bin_path),
        os.path.getsize(bak_bin_path), os.path.basename(cand)))
    return 0


if __name__ == '__main__':
    sys.exit(main())
