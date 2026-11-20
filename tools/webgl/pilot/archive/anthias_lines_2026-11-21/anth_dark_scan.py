import json, struct, numpy as np, io
from PIL import Image
def glb_png(path):
    d = open(path, 'rb').read(); ulen, = struct.unpack('<I', d[12:16])
    j = json.loads(d[20:20+ulen]); B = 20 + ulen + ((-(20+ulen)) % 4) + 8
    bv = j['bufferViews'][j['images'][0]['bufferView']]
    a = np.array(Image.open(io.BytesIO(d[B+bv['byteOffset']:B+bv['byteOffset']+bv['byteLength']])).convert('L'), np.float64)
    return a
for tag, p in (('prod', 'tools/fish-3d/build/gltf/anthias.glb'),
               ('cand', '/tmp/opencode/anthias_zoned_cand.glb')):
    a = glb_png(p)
    H, W = a.shape
    m = np.where(a > 2, a, np.nan)
    colmed = np.nanmedian(m, axis=0)
    pad = np.pad(colmed, 40, mode='edge')
    sm = np.array([np.nanmedian(pad[i:i+81]) for i in range(W)])
    resid = colmed - sm
    lines, last = [], -100
    for i in range(41, W-41):
        if resid[i] < -5 and resid[i] <= resid[max(0, i-2):i+3].min() and i-last > 15:
            lines.append((i, round(float(resid[i]), 1), round(float(np.nanpercentile(np.abs(np.diff(a[:, i-1:i+2], axis=1)[a[:, i] > 2].ravel()) if False else 0), 1))))
            last = i
    print(tag, 'DARK seam columns:', lines[:20])
