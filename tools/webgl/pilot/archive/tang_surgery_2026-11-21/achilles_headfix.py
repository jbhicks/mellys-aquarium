# headless: blender -b -P achilles_headfix.py -- <in.glb> <out.glb>
# Specimen-driven head correction, candidate C2 (achilles first).
# The defect is snout HEIGHT (slice top-minus-bottom), which is pointy because
# our snout tip is a thin lens. The real fish blunts fast: jaw drops AND forehead
# rises. So morph HEAD COLUMNS symmetrically toward the specimen column, anchored
# on the column midline, blended out by x=0.42. Plus the sail forward shear.
# Belly/anal OUTSIDE the head window and x>=0.42 untouched. Fields C1-smooth.
import bpy, numpy as np, json, sys

argv = sys.argv[sys.argv.index("--") + 1:]
IN = argv[0]; OUT = argv[1]
S = {r['name']: r for r in json.load(open('/tmp/opencode/tang_sil.json'))}
BINS = S['specimen']['bins']
xs = (np.arange(BINS) + 0.5) / BINS

def smooth(a, k=4):
    a = np.nan_to_num(np.asarray(a, float), nan=0.5)
    pad = np.pad(a, k, mode='edge')
    return np.convolve(pad, np.ones(2*k+1)/(2*k+1), 'same')[k:-k]

sp_top = smooth(np.array(S['specimen']['top']))
sp_bot = smooth(np.array(S['specimen']['bot']))
# (2) shear schedule: forward shift of the dorsal sail, faded out mid-body
A = 0.085
q = np.where(xs <= 0.30, 1.0, np.clip(1 - (xs - 0.30) / 0.32, 0, 1)) ** 2

bpy.ops.wm.read_homefile(use_empty=True)
bpy.ops.import_scene.gltf(filepath=IN)
objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
print('objects:', [(o.name, len(o.data.vertices)) for o in objs])
allW = [np.array([o.matrix_world @ v.co for v in o.data.vertices], float) for o in objs]
P = np.vstack(allW)
Ly = P[:, 1].max() - P[:, 1].min()                       # length axis y, snout at -Y
zx = np.array([P[:, 2].min(), P[:, 2].max()])
x = (P[:, 1] - P[:, 1].min()) / Ly                      # 0 snout .. 1 tail
z = (P[:, 2] - zx[0]) / (zx[1] - zx[0])                # fin-inclusive normalized depth

# current body column (top/bot) per x-bin, from THIS mesh (not the sil snapshot,
# which was a different file), so the morph is anchored on actual geometry
NW = 160; edges = np.linspace(0, 1, NW + 1)
cur_top = np.full(NW, 0.6); cur_bot = np.full(NW, 0.4)
for i in range(NW):
    m = (x >= edges[i]) & (x < edges[i + 1])
    if m.sum() < 8:
        continue
    cur_top[i] = np.percentile(z[m], 99); cur_bot[i] = np.percentile(z[m], 1)
ce = (edges[:-1] + edges[1:]) / 2
cur_top = smooth(cur_top, k=3); cur_bot = smooth(cur_bot, k=3)

# target column half-extents = specimen, but keep OUR midline & scale so we do
# not teleport the whole head. Grow current half-heights toward specimen ratios.
cur_mid = (cur_top + cur_bot) / 2
cur_half = np.maximum((cur_top - cur_bot) / 2, 1e-3)
sp_half = np.interp(ce, xs, (sp_top - sp_bot) / 2)
gain = np.clip(sp_half / cur_half, 1.0, 2.2)           # widen thin columns
win = np.where(x <= 0.30, 1.0, np.clip(1 - (x - 0.30) / 0.15, 0, 1)) ** 2
gain_x = np.where(x < 0.45, np.interp(x, ce, gain), 1.0)
g = (gain_x - 1.0) * (win ** 1.5)                      # 0..1.2 extra half-height
mid_x = np.interp(x, ce, cur_mid)
sign = z - mid_x                                        # >0 dorsal, <0 ventral
# ventral growth is JAW-ONLY (x<~0.28): past that the belly must not move, or the
# anal-fin origin drifts forward (measured collateral in C2).
g = np.where(sign < 0, g * np.where(x < 0.24, 1.0, np.clip(1 - (x - 0.24) / 0.08, 0, 1)), g)
# scale each side outward from the midline by (1 + g) -> symmetric blunt
newz = mid_x + sign * (1.0 + g)

# (2) sail shear: move only the fin (thin, high) forward; keep body x
halfw = np.abs(P[:, 0] - np.median(P[:, 0]))
thr = 0.35 * np.percentile(halfw, 99)
is_fin = halfw < thr
u_shear = np.clip((z - (np.interp(x, ce, cur_top) - 0.10)) / 0.14, 0, 1) * is_fin
qs = np.interp(x, xs, q) * A
newy = P[:, 1] - Ly * qs * u_shear

delta = np.zeros_like(P)
delta[:, 2] = (newz - z) * (zx[1] - zx[0])
delta[:, 1] = newy - P[:, 1]
i = 0
for o, Vo in zip(objs, allW):
    n = len(Vo); sl = slice(i, i + n); i += n
    mw_i = o.matrix_world.inverted(); R = np.array(mw_i.to_3x3()).T
    me = o.data
    co = np.empty(n * 3, np.float64); me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3) + delta[sl] @ R
    me.vertices.foreach_set('co', co.ravel()); me.update_tag()
lift = (newz - z)
print('moved %d/%d  max grow %.3fL  max shear %.3fL' % (
    int((np.abs(lift) > 1e-4).sum()), len(P), float(np.max(np.abs(lift))),
    float(np.max(np.abs(newy - P[:, 1])) / Ly)))
bpy.ops.export_scene.gltf(filepath=OUT, export_format='GLB')
print('WROTE', OUT)
