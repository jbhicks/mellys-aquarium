# headless: blender -b -P tang_measure.py
# Measures head/fin anatomy of the FLMNH specimen vs our shipped tang GLBs.
import bpy, numpy as np, sys, time

def verts_of(path):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    V = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        mw = o.matrix_world
        V.append(np.array([ (mw @ v.co)[:] for v in me.vertices ], float))
    return np.vstack(V)

def analyse(name, path, slices=40):
    t0 = time.time()
    P = verts_of(path)
    ext = P.max(0) - P.min(0)
    L_axis = int(np.argmax(ext))                       # length
    rest = [i for i in range(3) if i != L_axis]
    # depth = taller of the two cross axes (laterally compressed fish)
    depths = [ext[i] for i in rest]
    D_axis = rest[int(np.argmax(depths))]
    s = (P[:, L_axis] - P[:, L_axis].min()) / (P[:, L_axis].max() - P[:, L_axis].min())  # 0..1
    h = (P[:, D_axis] - P[:, D_axis].min()) / (P[:, D_axis].max() - P[:, D_axis].min())  # 0..1
    def slice_h(lo, hi):
        m = (s >= lo) & (s < hi)
        return np.ptp(h[m]) if m.sum() > 10 else 0.0
    # end-height law (sheet_facing_probe in 3D): fin end keeps height to the tip,
    # head end tapers gradually
    tip = 0.03
    hA = slice_h(0, tip) + slice_h(tip, 2*tip)          # end at s=0
    hB = slice_h(1-tip, 1) + slice_h(1-2*tip, 1-tip)    # end at s=1
    flip = hA > hB                                      # if s=0 end keeps height, snout is at s=1
    x = 1 - s if flip else s                            # normalized from snout
    def sl(lo, hi):
        m = (x >= lo) & (x < hi)
        return np.ptp(h[m]) if m.sum() > 10 else 0.0
    prof = [round(sl(i/20, (i+1)/20), 3) for i in range(20)]
    # trunk band: 88th pct of |h - midline| like trunk_filter; fins exceed it
    mid = (h.max() + h.min()) / 2 if not flip else None
    # dorsal/anal origins: first x where slice max above/below trunk exceeds band
    hs = np.linspace(0.02, 0.98, slices)
    top, bot = [], []
    for c in hs:
        m = (x >= c - 0.015) & (x <= c + 0.015)
        if m.sum() < 5:
            top.append(np.nan); bot.append(np.nan); continue
        top.append(h[m].max()); bot.append(h[m].min())
    top, bot = np.array(top), np.array(bot)
    band_lo, band_hi = np.percentile(h, 6), np.percentile(h, 94)
    dor = next((hs[i] for i in range(len(hs)) if top[i] > band_hi), float('nan'))
    ana = next((hs[i] for i in range(len(hs)) if bot[i] < band_lo), float('nan'))
    # peduncle: min slice height between 70-90% L
    ped = min(sl(a/20, (a+1)/20) for a in range(14, 18))
    maxh = max(prof)
    out = dict(name=name, axis=('xyz'[L_axis], 'xyz'[D_axis]), flip=bool(flip),
               snout25=[round(p,3) for p in prof[:5]], maxheight=round(maxh,3),
               x_at_maxh=round(float(hs[int(np.argmax(top))]),2),
               dorsal_origin=round(float(dor),2), anal_origin=round(float(ana),2),
               peduncle=round(ped,3), secs=round(time.time()-t0,1), nverts=len(P))
    return out, P

FILES = [
    ('specimen A.triostegus', '/home/josh/mellys-aquarium/tools/fish-3d/models/morphosource/UF_Fish_4456_mesh_lowpoly_edited.glb'),
    ('yellow_tang (ours)',    '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/yellow_tang_webgl.glb'),
    ('convict_tang (ours)',   '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/convict_tang.glb'),
    ('achilles_tang (ours)',  '/home/josh/mellys-aquarium/tools/fish-3d/build/gltf/achilles_tang.glb'),
]
rows = []
for n, p in FILES:
    try:
        r, P = analyse(n, p)
        rows.append(r)
        print('RESULT', r, flush=True)
    except Exception as e:
        print('ERROR', n, repr(e), flush=True)

import json
json.dump(rows, open('/tmp/opencode/tang_measure.json','w'), indent=1)
print('WROTE /tmp/opencode/tang_measure.json')
