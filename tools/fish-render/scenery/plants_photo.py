"""Photo-real reef plants (v0.11.0): keyed photo cutouts -> swaying sprite frames and
static bakes into the reef layers.

Cutouts live in PHOTO_CUT (made by tools/fish-photo/cutout.py --no-fill from the generated
images in tools/fish-photo/plants/src).  Everything here works in linear light at the
cutout's resolution and downsamples with premultiplied Lanczos at the end.

sway_frames(): smooth bend warp anchored at the base.  Base row pixels never move; lateral
displacement grows ~h^1.7 with height, with phase lag up the plant (the surge travels up
the fronds) and a per-column phase offset (neighbouring fronds don't move in lockstep),
plus an arc-length correction (tips dip slightly as they bend).  Asymmetric surge
waveform, NFR-frame seamless loop.  Optional static "rooting": contact shadow under the base
and a strip of sand/rock texture over the bottom px (sampled from the layer below)."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
from scenecore import water_rgb_lin, srgb_to_lin, lin_to_srgb

HERE = os.path.dirname(os.path.abspath(__file__))
PHOTO_CUT = os.environ.get('PHOTO_CUT', os.path.join(HERE, '..', '..', 'fish-photo', 'plants', 'cut'))

# per-plant colour grade (linear): saturation scale, value scale, tint
GRADE = {'sargassum': (0.55, 0.78, (0.90, 1.0, 0.74)), 'halimeda': (0.72, 0.80, (0.92, 1.0, 0.92)),
         'codium': (0.85, 0.85, (0.95, 1.0, 0.95)), 'padina': (0.85, 0.92, (1.0, 1.0, 0.96)),
         'seagrass': (0.82, 0.88, (0.97, 1.0, 0.95)), 'aiptasia': (0.85, 0.95, (1.0, 0.98, 0.94))}

def load(name, height, flip=False, ss=3):
    """Cutout scaled so its height is `height` output px (at ss x supersampling).
    Returns premultiplied linear RGBA float32 and the base point (x, y) in that grid."""
    im = Image.open(os.path.join(PHOTO_CUT, name + '.png')).convert('RGBA')
    if flip: im = im.transpose(Image.FLIP_LEFT_RIGHT)
    a = np.asarray(im).astype(np.float32) / 255
    ys, xs = np.nonzero(a[..., 3] > 0.05)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H = int(round(height * ss)); W = max(1, int(round(a.shape[1] * H / a.shape[0])))
    rgb = srgb_to_lin(a[..., :3]); al = a[..., 3]
    sat, val, tint = GRADE.get(name, (0.85, 0.9, (1, 1, 1)))
    lum = (rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32))[..., None]
    rgb = (lum + sat * (rgb - lum)) * val * np.asarray(tint, np.float32)
    pm = np.dstack([rgb * al[..., None], al])
    out = np.dstack([np.asarray(Image.fromarray(pm[..., c]).resize((W, H), Image.LANCZOS)) for c in range(4)])
    out[..., 3] = np.clip(out[..., 3], 0, 1); out[..., :3] = np.clip(out[..., :3], 0, out[..., 3:4])
    # base = bottom-most opaque rows, centred on their alpha mass
    rows = np.nonzero(out[..., 3].max(1) > 0.3)[0]; by = rows.max()
    band = out[max(0, by - 3 * ss):by + 1, :, 3].sum(0)
    bx = float((band * np.arange(W)).sum() / max(band.sum(), 1e-6))
    return out.astype(np.float32), (bx, float(by))

def _surge(ph):
    """Asymmetric surge: quick push shoreward, slower drift back. Mean ~0, range ~[-1,1]."""
    v = np.sin(ph) + 0.35 * np.sin(2 * ph + 0.9) + 0.08 * np.sin(3 * ph + 2.1)
    return v / 1.25


def _surge_smooth(ph):
    """REEF-08 smooth asymmetric surge: lowers peak/mean velocity 2.49x -> 1.91x
    while preserving subtle shoreward asymmetry (avoids 1-frame tip teleports)."""
    v = np.sin(ph) + 0.14 * np.sin(2 * ph + 0.7)
    return v / 1.08


def sway_frames(pm, base, nfr=12, amp=0.12, lag=1.1, colvar=0.35, pow_=1.7, pad=None, seed=0, pulse=0.0, surge_mode='legacy'):
    """Warp premultiplied RGBA into nfr frames. amp: tip displacement as a fraction of height.
    surge_mode: 'legacy' (default, bit-identical), 'smooth' (REEF-08 2-harmonic), or 'sine'."""
    h, w = pm.shape[:2]; bx, by = base
    Ht = by + 1
    padx = int(np.ceil(amp * Ht * 1.15)) + 2 if pad is None else pad
    can = np.zeros((h + 2, w + 2 * padx, 4), np.float32)
    can[1:h + 1, padx:padx + w] = pm
    H2, W2 = can.shape[:2]
    Y, X = np.mgrid[0:H2, 0:W2].astype(np.float32)
    hh = np.clip((by + 1 - Y) / Ht, 0, 1)                      # 0 at base, 1 at top
    rnd = np.random.default_rng(seed)
    cph = ndimage.gaussian_filter1d(rnd.normal(0, 1, W2), max(2, w / 14)) ; cph = cph / (np.abs(cph).max() + 1e-6)
    surge_fn = _surge_smooth if surge_mode == 'smooth' else (np.sin if surge_mode == 'sine' else _surge)
    frames = []
    for i in range(nfr):
        ph = 2 * np.pi * i / nfr
        phase = ph - lag * hh - colvar * cph[None, :] * hh
        dx = amp * Ht * hh ** pow_ * surge_fn(phase)
        dy = -(dx ** 2) / (2.2 * Ht) * hh                          # arc length: bending tips dip
        sx = X - dx; sy = Y - dy
        if pulse:                                                  # anemone: crowns breathe slightly
            sc = 1 + pulse * np.sin(ph + 0.5) * hh
            sx = bx + padx + (sx - bx - padx) / sc
        fr = np.stack([ndimage.map_coordinates(can[..., c], [sy, sx], order=3, mode='constant') for c in range(4)], -1)
        fr[..., 3] = np.clip(fr[..., 3], 0, 1); fr[..., :3] = np.clip(fr[..., :3], 0, fr[..., 3:4])
        frames.append(fr)
    return frames, (bx + padx, by + 1)

def root(frames, base, ground=None, shadow=0.5, cover=2.5, ss=3, seed=1):
    """Same in every frame: soft contact shadow just under/behind the base and, if `ground`
    (linear RGB patch sampler fn(h, w) -> HxWx3) is given, a ragged strip of ground texture
    covering the bottom `cover` output px so the stems disappear into sand/rock."""
    bx, by = base; h, w = frames[0].shape[:2]
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    rx = max(6, 0.22 * w) ; ry = 2.2 * ss
    sh = np.exp(-(((X - bx) / rx) ** 2 + ((Y - by + 0.5 * ss) / ry) ** 2)) * shadow
    out = []
    rnd = np.random.default_rng(seed)
    edge = ndimage.gaussian_filter1d(rnd.normal(0, 1, w), 1.5 * ss)
    edge = by - cover * ss * (0.7 + 0.5 * edge / (np.abs(edge).max() + 1e-6))
    cmask = np.clip((Y - edge[None, :]) / (0.8 * ss), 0, 1) * (np.abs(X - bx) < rx * 1.2)
    gpatch = ground(h, w) if ground is not None else None
    for fr in frames:
        f = fr.copy()
        # shadow sits behind the plant (darkens only what is under it on screen)
        sa = sh * (1 - f[..., 3])
        f[..., :3] = f[..., :3] * (1 - sa[..., None]) ; f[..., 3] = f[..., 3] + sa
        if gpatch is not None:
            m = cmask * np.clip(fr[..., 3] * 3, 0, 1)
            f[..., :3] = f[..., :3] * (1 - m[..., None]) + gpatch * m[..., None]
            f[..., 3] = np.maximum(f[..., 3], m)
        out.append(f)
    return out

def fog_frames(frames, row_y, fog):
    """Apply the layer fog model (scenecore.Layer.render) at screen row row_y."""
    if fog <= 0: return frames
    wcol = water_rgb_lin(np.array([row_y], np.float32))[0]
    T = np.exp(-fog * np.array([1.6, 1.0, 0.75], np.float32))
    return [np.dstack([f[..., :3] * T + wcol * (1 - T) * f[..., 3:4], f[..., 3:4]]) for f in frames]

def to_u8(pm, ss=3):
    """Premultiplied linear RGBA (ss x) -> straight sRGB uint8 at output res."""
    h, w = pm.shape[:2]; H, W = int(np.ceil(h / ss)), int(np.ceil(w / ss))
    big = np.zeros((H * ss, W * ss, 4), np.float32); big[:h, :w] = pm
    d = big.reshape(H, ss, W, ss, 4).mean(axis=(1, 3))
    a = d[..., 3:4]; rgb = np.where(a > 1e-4, d[..., :3] / np.maximum(a, 1e-4), 0)
    out = np.dstack([lin_to_srgb(np.clip(rgb, 0, 1)), a[..., 0]])
    o = np.clip(out * 255 + 0.5, 0, 255).astype(np.uint8); o[o[..., 3] < 3] = 0
    return o

def rock_spot(arr, rock, ox, oy, x_pref, search_y, xr=14, win=20, step=2, thr=0.6):
    """Nearest column to x_pref whose surface (near search_y) is bare, fairly level rock:
    the material just under the surface is rock (not coral/sponge/earlier plant), and the
    surface is level within +-5 px over +-6 px.  Returns (x, surface_y) or (None, None)."""
    for d in sorted(range(-xr, xr + 1, step), key=abs):
        x = x_pref + d
        sy = surface_y(arr, ox, oy, x, search_y, win)
        if sy is None: continue
        cx, cy = int(round(x - ox)), sy - oy
        if cx - 5 < 0 or cx + 6 > rock.shape[1] or cy + 8 > rock.shape[0]: continue
        if rock[cy + 1:cy + 8, cx - 5:cx + 6].mean() < thr: continue
        sl, sr = surface_y(arr, ox, oy, x - 6, sy, 8), surface_y(arr, ox, oy, x + 6, sy, 8)
        if sl is None or sr is None or abs(sl - sy) > 5 or abs(sr - sy) > 5: continue
        return x, sy
    return None, None

def bake(arr, ox, oy, name, bx, height, fog=0.3, search_y=None, sink=3, flip=False, ss=3, shadow=0.45, rock=None):
    """Composite a static photo plant into a rendered layer (uint8 RGBA at origin ox,oy) so
    its base sits ON the layer surface at screen column bx: the plant's bottom `sink` px go
    behind the rock lip (layer pixels in front of the base stay on top), with a contact shadow
    on the rock around the base.  Returns (new_arr, base_screen_xy)."""
    pm, (pbx, pby) = load(name, height, flip=flip, ss=ss)
    A = arr[..., 3].astype(np.float32) / 255
    if rock is not None:
        nx, sy = rock_spot(arr, rock, ox, oy, bx, search_y)
        if nx is None:
            print('  WARNING: no bare-rock spot for', name, 'near', bx, search_y); sy = surface_y(arr, ox, oy, bx, search_y)
        else:
            bx = nx
    else:
        sy = surface_y(arr, ox, oy, bx, search_y)
    if sy is None:
        print('  WARNING: no surface for', name, 'at', bx, search_y); sy = search_y
    top = sy - oy
    by_screen = oy + top + sink
    fr = fog_frames([pm], by_screen - height * 0.4, fog)[0]
    img = to_u8(fr, ss)
    # place
    px = int(round(bx - pbx / ss)); py = int(round(by_screen - pby / ss))
    h, w = img.shape[:2]
    out = arr.astype(np.float32) / 255
    rgbL = srgb_to_lin(out[..., :3])
    x0, y0 = px - ox, py - oy
    ys, xs = slice(max(0, y0), min(out.shape[0], y0 + h)), slice(max(0, x0), min(out.shape[1], x0 + w))
    sub = img[ys.start - y0:ys.stop - y0, xs.start - x0:xs.stop - x0].astype(np.float32) / 255
    sa = sub[..., 3]; srgb = srgb_to_lin(sub[..., :3])
    # the rock lip in front of the base: layer pixels below (top + 1) at the base columns
    Yl = np.arange(ys.start, ys.stop)[:, None]
    lip = (Yl > top + 1) & (A[ys, xs] > 0.5)
    sa = sa * (1 - lip * np.clip((Yl - top - 1) / 2.0, 0, 1))
    # contact shadow on the layer around the base
    Xl = np.arange(xs.start, xs.stop)[None, :]
    rx = max(5.0, w * 0.3)
    shd = shadow * np.exp(-(((Xl - (bx - ox)) / rx) ** 2 + ((Yl - (top + 2)) / 4.0) ** 2)) * A[ys, xs]
    base_rgb = rgbL[ys, xs] * (1 - shd[..., None])
    rgbL[ys, xs] = base_rgb * (1 - sa[..., None]) + srgb * sa[..., None]
    out[ys, xs, 3] = sa + out[ys, xs, 3] * (1 - sa)
    res = np.dstack([lin_to_srgb(np.clip(rgbL, 0, 1)), out[..., 3]])
    res = np.clip(res * 255 + 0.5, 0, 255).astype(np.uint8)
    return res, (bx, by_screen)

def surface_y(arr, ox, oy, x, search_y=None, win=70, thr=0.7):
    """Screen y of the rock surface (a transparent->opaque transition going down) at column x,
    the one nearest to search_y within +-win px.  None if there is none."""
    A = arr[..., 3].astype(np.float32) / 255
    cx = int(round(x - ox))
    if cx < 0 or cx >= A.shape[1]: return None
    sy = (search_y - oy) if search_y is not None else 0
    found = []
    for c in range(max(0, cx - 2), min(A.shape[1], cx + 3)):
        col = A[:, c]
        ys = np.nonzero((col[3:] > thr) & (col[:-3] < 0.3))[0] + 3
        if search_y is not None: ys = ys[np.abs(ys - sy) <= win]
        if len(ys): found.append(ys[np.argmin(np.abs(ys - sy))])
    if len(found) < 3: return None
    return oy + int(np.median(found))
