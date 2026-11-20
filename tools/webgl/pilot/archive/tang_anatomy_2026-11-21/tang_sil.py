# headless: blender -b -P tang_sil.py
# Side-view silhouette (snout->tail, dorsal up) per fish, for overlay drawing.
import bpy, numpy as np, json

def verts_of(path):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    V = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        V.append(np.array([(mw @ v.co)[:] for v in o.data.vertices], float))
    return np.vstack(V)

def sil(name, path, bins=160):
    P = verts_of(path)
    ext = P.max(0) - P.min(0)
    L = int(np.argmax(ext)); rest = [i for i in range(3) if i != L]
    D = rest[int(np.argmax(ext[rest]))]
    s = (P[:, L] - P[:, L].min()) / ext[L]
    h = (P[:, D] - P[:, D].min()) / ext[D]
    # end-height law for snout
    t = 0.03
    def sl(lo, hi): return np.ptp(h[(s >= lo) & (s < hi)])
    flip = sl(0, t) + sl(t, 2*t) > sl(1-t, 1) + sl(1-2*t, 1-t)
    x = 1 - s if flip else s
    # dorsal-up check: forehead behind snout rises steeply (high side), jaw is flat
    m = (x > 0.05) & (x < 0.2)
    dorsi_up = np.percentile(h[m], 98) > 1 - np.percentile(h[m], 2)
    y = h if dorsi_up else 1 - h
    edges = np.linspace(0, 1, bins + 1)
    top, bot, wid = [], [], []
    for i in range(bins):
        mm = m & (x >= edges[i]) & (x < edges[i+1]) if False else (x >= edges[i]) & (x < edges[i+1])
        if mm.sum() < 3:
            top.append(np.nan); bot.append(np.nan); wid.append(np.nan); continue
        top.append(float(np.percentile(y[mm], 99.5)))   # p99.5: kill stray verts, keep sail
        bot.append(float(np.percentile(y[mm], 0.5)))
        wid.append(float(np.ptp(P[mm, rest[0] if rest[0] != D else rest[1]]) / ext[D]))
    return dict(name=name, top=top, bot=bot, wid=wid, bins=bins, dorsi_up=bool(dorsi_up),
                aspect=round(float(ext[D] / ext[L]), 3))

FILES = [
    ('specimen', '/home/josh/mellys-aquarium/tools/fish-3d/models/morphosource/UF_Fish_4456_mesh_lowpoly_edited.glb'),
    ('yellow', '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/yellow_tang_webgl.glb'),
    ('convict', '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/convict_tang.glb'),
    ('achilles', '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/achilles_tang.glb'),
]
out = [sil(n, p) for n, p in FILES]
json.dump(out, open('/tmp/opencode/tang_sil.json', 'w'))
print('WROTE', [ (o['name'], o['dorsi_up']) for o in out ])
