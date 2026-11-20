# headless: blender -b -P tang_eyes.py
# Where is the eye on the real specimen? How blunt is the real snout?
import bpy, numpy as np, json

def load_verts(path):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            mw = o.matrix_world
            return np.array([(mw @ v.co)[:] for v in o.data.vertices], float)

P = load_verts('/home/josh/mellys-aquarium/tools/fish-3d/models/morphosource/UF_Fish_4456_mesh_lowpoly_edited.glb')
ext = P.max(0) - P.min(0)
L = int(np.argmax(ext)); rest = [i for i in range(3) if i != L]
D = rest[int(np.argmax(ext[rest]))]          # depth (dorsal-ventral)
W = [i for i in rest if i != D][0]          # width (lateral)
x = 1 - (P[:, L] - P[:, L].min()) / ext[L]   # flip=True: snout at s=1 -> x from snout
h = (P[:, D] - P[:, D].min()) / ext[D]
lat = np.abs(P[:, W] - P[:, W].mean()) / ext[W]
mid = np.abs(h - 0.5) < 0.25

# lateral-extreme profile: outer surface height vs snout distance
xs = np.linspace(0, 0.35, 15)
prof = []
for c in xs:
    m = (x >= c - 0.012) & (x <= c + 0.012) & mid
    prof.append([round(float(c), 3), round(float(lat[m].max()), 3)] if m.sum() > 5 else [round(float(c), 3), 0])

# candidate eye bulges: local lateral maxima outside the smooth taper
# smooth taper model: monotone increase of latmax(x); eye = region where
# lateral extent rises faster than the trunk behind it in 0<x<0.30
latmax = np.array([p[1] for p in prof])
grad = np.gradient(latmax, xs)
eye_guess = xs[int(np.argmax(grad[(xs > 0.05) & (xs < 0.30)])) + int((xs <= 0.05).sum())]

# snout tip roundness: height of the last 2% vs 2-5% of body
tip = np.ptp(h[x > 0.98]) if (x > 0.98).sum() else 0  # after flip snout is at x=1? measure both ends
r = dict(axis=('xyz'[L], 'xyz'[D], 'xyz'[W]), flip_note='snout at s=%s' % ('1' if latmax[0] > np.max(h) else '?'),
         lateral_profile=prof, eye_bulge_x=round(float(eye_guess), 3),
         latmax=round(float(latmax.max()), 3), grad_peak=round(float(grad.max()), 3))
print('EYESPEC', json.dumps(r, default=float))
json.dump(r, open('/tmp/opencode/tang_eyes.json', 'w'), indent=1, default=float)
print('WROTE /tmp/opencode/tang_eyes.json')
