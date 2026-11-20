# si_scan_topology.py — topology-before-placement measurement for the REEF-03 hero-replacement
# batch (plan gate bdc7e78, rules R2/R3): triangle count, welded connected-component census
# (the shattered-cloud law that rejected reef_head.glb), bbox. Replaces the per-slice heredoc.
# usage: python si_scan_topology.py <file.glb> [deployed-tris]   (R3 bar: >= 4x deployed)
import json, struct, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

p = sys.argv[1]
dep = int(sys.argv[2]) if len(sys.argv) > 2 else 0
d = open(p, 'rb').read()
jlen = struct.unpack('<I', d[12:16])[0]
g = json.loads(d[20:20 + jlen])
binoff = 20 + jlen + 8
acc = g['accessors']; bvs = g['bufferViews']
ES = {'SCALAR': {5123: 2, 5125: 4, 5121: 1, 5126: 4}, 'VEC3': {5126: 4, 5123: 2, 5125: 4, 5121: 1}}
DT = {5123: '<u2', 5125: '<u4', 5126: '<f4', 5121: '<u1'}

def read(ai):
    a = acc[ai]; bv = bvs[a['bufferView']]
    comp = {'SCALAR': 1, 'VEC3': 3}[a['type']]
    el = ES[a['type']][a['componentType']] * comp
    start = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
    return np.frombuffer(d[binoff + start:binoff + start + a['count'] * el],
                         dtype=DT[a['componentType']]).reshape(a['count'], comp)

pos, idx, off = [], [], 0
for m in g['meshes']:
    for pr in m['primitives']:
        a = read(pr['attributes']['POSITION'])
        pos.append(a)
        idx.append(read(pr['indices']).ravel() + off if 'indices' in pr
                   else np.arange(off, off + len(a) - len(a) % 3))   # non-indexed: drop trailing partial tri
        off += len(a)
P = np.vstack(pos); t = np.concatenate(idx).reshape(-1, 3)
_, inv = np.unique(np.round(P * 1000).astype(np.int64), axis=0, return_inverse=True)
n = int(inv.max()) + 1
E = inv[t[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)]
k, lab = connected_components(coo_matrix((np.ones(len(E)), (E[:, 0], E[:, 1])), shape=(n, n)), directed=False)
sz = np.sort(np.bincount(lab))[::-1]
tris = len(t)
print(json.dumps({
    'file': p.split('/')[-1], 'bytes': len(d), 'tris': int(tris), 'verts': int(len(P)),
    'welded_verts': n, 'components': int(k), 'top3': sz[:3].tolist(),
    'major_gt_1pct': int((sz > n * 0.01).sum()),
    'bbox_m': np.round(P.max(0) - P.min(0), 3).tolist(),
    'R2_single_component': bool((sz > n * 0.01).sum() <= 1),
    'R3_headroom': (round(tris / dep, 1) if dep else None),
    'R3_pass': (tris >= 4 * dep if dep else None),
}))
