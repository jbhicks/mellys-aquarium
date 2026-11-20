import json, struct, numpy as np, io
from PIL import Image
def glb_png(path):
    d = open(path, 'rb').read(); ulen, = struct.unpack('<I', d[12:16])
    j = json.loads(d[20:20+ulen]); B = 20 + ulen + ((-(20+ulen)) % 4) + 8
    bv = j['bufferViews'][im0(j)]
    return Image.open(io.BytesIO(d[B+bv['byteOffset']:B+bv['byteOffset']+bv['byteLength']])).convert('RGB')
def im0(j): return j['images'][0]['bufferView']
a = np.array(glb_png('/tmp/opencode/anthias_zoned_cand.glb'), np.float64).mean(2)
painted = a > 2
H, W = a.shape
colmed = np.array([np.nanmedian(np.where(painted[:, i], a[:, i], np.nan)) for i in range(W)])
pad = np.pad(colmed, 40, mode='edge')
sm = np.array([np.nanmedian(pad[i:i+81]) for i in range(W)])
resid = colmed - sm
lines, last = [], -100
for i in range(41, W-41):
    if resid[i] > 5 and resid[i] >= resid[max(0, i-2):i+3].max() and i - last > 15:
        lines.append((i, round(float(resid[i]), 1)))
        last = i
print('TEXTURE SEAM LINES:', lines[:25])
prod = np.array(glb_png('tools/fish-3d/build/gltf/anthias.glb'), np.float64).mean(2)
colp = np.array([np.nanmedian(np.where(prod > 2, prod[:, i], np.nan)) for i in range(W)])
padp = np.pad(colp, 40, mode='edge')
smp = np.array([np.nanmedian(padp[i:i+81]) for i in range(W)])
residp = colp - smp
print('prod residual at same cols:', [(x, round(float(residp[x]), 1)) for x, _ in lines[:10]])
