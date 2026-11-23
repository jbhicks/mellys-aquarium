"""tang_spec_table.py - TANG-01 frozen law source (specimen + mask anatomy ->
per-species target table JSON).

Runs HEADLESS:  /usr/bin/blender -b -P tools/webgl/pilot/tang_spec_table.py -- [out.json]
(default out: /tmp/opencode/tang-01/S1/spec_table.json)

Extracts, with the FROZEN measurement laws of the archived specimen pass
(pilot/archive/tang_anatomy_2026-11-21/tang_measure.py + tang_sil.py, re-applied
to live data by /tmp/opencode/tang-01/measure_live.py - laws unchanged):

  1. the UF:FISH:4456 scan (tools/fish-3d/models/morphosource/
     UF_Fish_4456_mesh_lowpoly_edited.glb): 160-bin top/bot/wid silhouette
     curves (snout->tail, dorsal up, fin-inclusive, height-normalized) +
     absolute anatomy numbers (snout bands, dorsal/anal origin, max-depth
     station, peduncle, aspect, lateral max for the thickness law);
  2. the three species' own leveled photo masks (build/skins/<sp>_skin.loft.npz):
     the same curves/laws in mask space (the silhouette authority per
     PLAN.md §1/§2b - masks already satisfy the specimen snout law);
  3. the §2b TARGET TABLE per species (achilles/convict/yellow): snout bands,
     dorsal origin (0.15 / 0.15 / 0.16-0.18), max depth (0.38/0.38/0.40),
     peduncle, thickness (thick 1.7-1.8 / yellow 1.0-1.2 from the lateral-max
     0.398*D law), tip-freeze window (x < 0.03-0.04), mask snout tables,
     runtime-weight loft grid, shipped cell.

Later chart/gate runs (snout_profile_gate negative controls, head-profile
charts, the candidate overlay gate) read THIS file - it is the frozen law
source for the arc; changing the numbers below is an orchestrator decision,
not a silent edit.

LAWS (verbatim provenance):
  axis        body axis = longest extent; depth = fin-inclusive taller rest axis
  snout end   end-height law: end with the SMALLER total 3%-band height is nose
  snout curve slice ptp(h) in 5%-L bands, h normalized by total fin-incl depth
  top/bot     160 bins over x in [0,1] from snout; p99.5/p0.5 of y (dorsal-up
              check: forehead band 0.05-0.2, high side = dorsal)
  dorsal      first slice whose top envelope exceeds the 6/94-percentile trunk
              band of h; anal symmetric on bot
  peduncle    min slice height over 70-90 % L
"""
import json
import os
import sys

import numpy as np

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     '..', '..', '..'))
SPEC_GLB = os.path.join(ROOT, 'tools', 'fish-3d', 'models', 'morphosource',
                        'UF_Fish_4456_mesh_lowpoly_edited.glb')
SKINS = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins')
SPECIES = ('achilles_tang', 'convict_tang', 'yellow_tang')
OUT = sys.argv[sys.argv.index('--') + 1] if '--' in sys.argv else \
    '/tmp/opencode/tang-01/S1/spec_table.json'

# §2b target table (PLAN.md, approved 2026-11-22). Bands/ranges are the frozen
# law values; measured specimen values below are re-derived every run.
TARGETS = {
    'achilles_tang': dict(
        transfer='genus (Acanthurus)',
        dorsal_origin=[0.15, 0.15], max_depth=[0.38, 0.38],
        peduncle=[0.33, 0.36], peduncle_set=0.35,
        thick=[1.7, 1.8], thick_set=1.7,
        tip_freeze=[0.03, 0.04],
        snout_law='own mask (0.46/0.65/... blunter than scan; exceeds >=0.55@0.08L)',
        cell=[110, 79]),
    'convict_tang': dict(
        transfer='species (A. triostegus - the scan IS our animal)',
        dorsal_origin=[0.15, 0.15], max_depth=[0.38, 0.38],
        peduncle=[0.33, 0.36], peduncle_set=0.34,
        thick=[1.7, 1.8], thick_set=1.7,
        tip_freeze=[0.03, 0.04],
        snout_law='own mask (matches scan to <=0.01 all five bands)',
        cell=[100, 49]),
    'yellow_tang': dict(
        transfer='family LAW only (Zebrasoma - literal scan geometry = wrong fish)',
        dorsal_origin=[0.16, 0.18], max_depth=[0.40, 0.40],
        peduncle=[0.31, 0.32], peduncle_set=0.315,
        thick=[1.0, 1.2], thick_set=1.1,
        tip_freeze=[0.03, 0.04],
        snout_law='own mask (real Zebrasoma snout: modest tip, full by ~0.15 L)',
        cell=[110, 79]),
}


def x_from_snout(P, eps=0.03):
    """Axis + end-height law + dorsal-up orientation on a point cloud.
    Returns (x, y, W_lat, ext, L_axis, D_axis, diag) - x/y are length/height
    fractions 0..1, y dorsal-up; W_lat is |lateral| / lateral extent."""
    ext = P.max(0) - P.min(0)
    L = int(np.argmax(ext))
    rest = [i for i in range(3) if i != L]
    D = rest[int(np.argmax(ext[rest]))]
    W = [i for i in rest if i != D][0]
    s = (P[:, L] - P[:, L].min()) / ext[L]
    h = (P[:, D] - P[:, D].min()) / ext[D]

    def band(lo, hi):
        return np.ptp(h[(s >= lo) & (s < hi)]) if ((s >= lo) & (s < hi)).sum() else 0.0
    hA = band(0, eps) + band(eps, 2 * eps)
    hB = band(1 - eps, 1) + band(1 - 2 * eps, 1 - eps)
    flip = hA > hB                     # nose at the SMALLER-height end
    x = 1 - s if flip else s
    m = (x > 0.05) & (x < 0.2)
    dorsi_up = np.percentile(h[m], 98) > 1 - np.percentile(h[m], 2)
    y = h if dorsi_up else 1 - h
    diag = dict(ext_m=[round(float(e), 4) for e in ext],
                axis='xyz'[L], depth='xyz'[D], lateral='xyz'[W],
                end_height_lo=round(float(hA), 3), end_height_hi=round(float(hB), 3),
                flip=bool(flip), dorsi_up=bool(dorsi_up))
    lat = np.abs(P[:, W] - P[:, W].mean()) / ext[W] if ext[W] > 0 else np.zeros(len(P))
    return x, y, lat, ext, L, D, diag


def snout_bands(x, y):
    """The frozen 5-band law (tang_measure.py prof[:5], 20 equal slices):
    slice ptp(y) over the first five 2.5%-L bands -> @2.5/7.5/12.5/17.5/22.5 %L."""
    return [round(float(np.ptp(y[(x >= i / 20) & (x < (i + 1) / 20)])), 3)
            for i in range(5)]


def anatomy(x, y, slices=40):
    """The frozen analyse() laws on x-from-snout / height curves (point cloud)."""
    hs = np.linspace(0.02, 0.98, slices)
    top, bot = [], []
    for c in hs:
        m = (x >= c - 0.015) & (x <= c + 0.015)
        top.append(y[m].max() if m.sum() > 4 else np.nan)
        bot.append(y[m].min() if m.sum() > 4 else np.nan)
    top, bot = np.array(top), np.array(bot)
    band_lo, band_hi = np.percentile(y, 6), np.percentile(y, 94)
    dor = next((hs[i] for i in range(len(hs)) if top[i] > band_hi), float('nan'))
    ana = next((hs[i] for i in range(len(hs)) if bot[i] < band_lo), float('nan'))
    def sl(lo, hi):
        m = (x >= lo) & (x < hi)
        return np.ptp(y[m]) if m.sum() > 10 else 0.0
    ped = min(sl(a / 20, (a + 1) / 20) for a in range(14, 18))
    return dict(snout_bands=snout_bands(x, y),
                dorsal_origin=round(float(dor), 2), anal_origin=round(float(ana), 2),
                max_depth_x=round(float(hs[int(np.nanargmax(top))]), 2),
                peduncle=round(float(ped), 3))


def sil_bins(x, y, lat, bins=160):
    """160-bin top/bot (p99.5/p0.5) + wid (lateral ptp / depth-extent) curves,
    exactly the archived tang_sil.py laws."""
    edges = np.linspace(0, 1, bins + 1)
    top, bot, wid = [], [], []
    for i in range(bins):
        mm = (x >= edges[i]) & (x < edges[i + 1])
        if mm.sum() < 3:
            top.append(None); bot.append(None); wid.append(None); continue
        top.append(round(float(np.percentile(y[mm], 99.5)), 5))
        bot.append(round(float(np.percentile(y[mm], 0.5)), 5))
        wid.append(round(float(np.percentile(lat[mm], 100.0)), 5))
    return top, bot, wid


def specimen_data():
    import bpy
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SPEC_GLB)
    P = []
    for o in bpy.context.scene.objects:
        if o.type != 'MESH':
            continue
        mw = o.matrix_world
        P.append(np.array([(mw @ v.co)[:] for v in o.data.vertices], float))
    P = np.vstack(P)
    x, y, lat, ext, L, D, diag = x_from_snout(P)
    a = anatomy(x, y)
    top, bot, wid = sil_bins(x, y, lat)
    # lateral max for the thickness law (archived tang_eyes.py latmax)
    mid = np.abs(y - 0.5) < 0.25
    xs = np.linspace(0, 0.35, 15)
    latp = [round(float(lat[(x >= c - 0.012) & (x <= c + 0.012) & mid].max()), 3)
            if ((x >= c - 0.012) & (x <= c + 0.012) & mid).sum() > 5 else 0.0 for c in xs]
    return dict(source=os.path.relpath(SPEC_GLB, ROOT).replace('\\', '/'),
                nverts=int(len(P)), units='meters', orient=diag,
                aspect=round(float(ext[D] / ext[L]), 3),
                latmax=max(latp), lateral_profile=[[round(float(c), 3), float(v)] for c, v in zip(xs, latp)],
                curves=dict(bins=160, top=top, bot=bot, wid=wid), **a)


def mask_data(sp, mask_override=None):
    """The same laws in leveled-mask space (the silhouette authority).

    mask_override: optional bool array at the sidecar's canvas (PIL row order);
    lets tang_loft_head.py verify its warped sidecars with THIS frozen law.

    Mask-space mapping of the point-cloud laws, one-to-one: height y is
    measured from the BBOX BOTTOM row in units of the fin-inclusive bbox
    height (the GLB law's global h); a column's slice top/bot are its outer
    edge rows (y_top = (bottom_row - top_row)/H, y_bot = (bottom_row -
    bot_row)/H); the 6/94 trunk band is taken over the union of the edge
    values (the GLB percentiles are over its vertex height distribution).
    Snout bands: the ptp over a 5%-L slice in the point cloud is the height
    span of the head columns there; on a solid mask the equivalent is the
    column-run h at the band centre. Dorsal/anal: first slice whose outer
    edge crosses the trunk band - identical semantics to analyse()."""
    nz = np.load(os.path.join(SKINS, sp + '_skin.loft.npz'))
    mk = (np.asarray(mask_override) if mask_override is not None
          else np.asarray(nz['mask'])).astype(bool)
    nose = str(nz['nose'])
    if nose == 'right':
        mk = mk[:, ::-1]                     # nose at column 0 -> x grows aft
    rows = np.where(mk.any(axis=1))[0]
    cols = np.where(mk.any(axis=0))[0]
    mk = mk[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]   # bbox crop (fin-incl)
    ch, cw = mk.shape
    H = float(ch)
    tops, bots, xs = [], [], []
    for c in range(cw):
        rr = np.where(mk[:, c])[0]
        if len(rr) == 0:
            continue
        tops.append(rr.min()); bots.append(rr.max())
        xs.append(c / (cw - 1.0))
    xs = np.array(xs)
    gb = float(np.max(bots))                                 # global bbox bottom row
    y_top = (gb - np.array(tops) + 1) / H                    # 1.0 at sail/pinnacle row
    y_bot = (gb - np.array(bots) + 1) / H                    # small at deepest belly
    hh = y_top - y_bot                                     # column run / H
    # dorsal-up check (same forehead-band idea): between 0.05 and 0.2 L the
    # forehead edge rises steeply from the axis (high side); the jaw is flat.
    m = (xs > 0.05) & (xs < 0.2)
    rise_hi = np.ptp(y_top[m]); rise_lo = np.ptp(y_bot[m])
    dorsi_up = bool(rise_hi > rise_lo)
    # NOTE on the curve convention: 'top' = edge ABOVE the trunk axis line,
    # 'bot' = edge below it (both positive), the chart convention of
    # shots/tang01_head_profile_LIVE.png which draws (0.5+D, 0.5-V) style.
    mid = 0.5 * (np.array(tops) + np.array(bots))
    sel = (xs >= 0.26) & (xs <= 0.60)
    pa = np.polyfit(xs[sel], mid[sel], 1)
    axline = np.polyval(pa, xs)
    Dv = (axline - np.array(tops)) / H                     # dorsal half, +
    Vv = (np.array(bots) - axline) / H                     # ventral half, +
    if not dorsi_up:
        Dv, Vv = Vv, Dv
        y_top, y_bot = 1.0 - y_bot, 1.0 - y_top
    edges = np.linspace(0, 1, 161)
    bi = np.clip(np.digitize(xs, edges) - 1, 0, 159)
    # same convention as the archived tang_sil.json (y from the bbox bottom):
    # top = slice max height, bot = slice min height (p99.5/p0.5 are the GLB
    # curve laws; on exact mask edges max/min is the edge-equivalent).
    top160 = [round(float(np.max(y_top[bi == b])), 5) if (bi == b).any() else None
              for b in range(160)]
    bot160 = [round(float(np.min(y_bot[bi == b])), 5) if (bi == b).any() else None
              for b in range(160)]
    # trunk band over the FILL (the GLB law's 6/94 percentiles sit over a
    # body-uniform height population): weight each column by its run.
    yy, ww = [], []
    for k in range(len(hh)):
        g = np.linspace(y_bot[k], y_top[k], 21)
        yy.append(g); ww.append(np.full(21, hh[k] / 21.0))
    yy, ww = np.concatenate(yy), np.concatenate(ww)
    o = np.argsort(yy); v = yy[o]; c = np.cumsum(ww[o]); c = (c - 0.5 * ww[o]) / c[-1]
    band_lo = float(np.interp(0.06, c, v)); band_hi = float(np.interp(0.94, c, v))
    hs = np.linspace(0.02, 0.98, 40)
    dtop = np.array([y_top[(xs >= c - 0.015) & (xs <= c + 0.015)].max()
                     if ((xs >= c - 0.015) & (xs <= c + 0.015)).any() else np.nan
                     for c in hs])
    dbot = np.array([y_bot[(xs >= c - 0.015) & (xs <= c + 0.015)].min()
                     if ((xs >= c - 0.015) & (xs <= c + 0.015)).any() else np.nan
                     for c in hs])
    dor = next((hs[i] for i in range(40) if dtop[i] > band_hi), float('nan'))
    ana = next((hs[i] for i in range(40) if dbot[i] < band_lo), float('nan'))
    ped = min(hh[(xs >= a / 20) & (xs < (a + 1) / 20)].max()
              if ((xs >= a / 20) & (xs < (a + 1) / 20)).any() else 0.0
              for a in range(14, 18))
    bands = [round(float(hh[(xs >= i / 20) & (xs < (i + 1) / 20)].max()), 3)
             for i in range(5)]
    return dict(mask='tools/fish-3d/build/skins/%s_skin.loft.npz' % sp,
                nose=nose, bbox_wh=[cw, ch],
                aspect=round(ch / cw, 4), aspect_npz=round(float(nz['aspect']), 4),
                fill=round(float(mk.mean()), 3), snout_bands=bands,
                dorsal_origin=round(float(dor), 2), anal_origin=round(float(ana), 2),
                max_depth_x=round(float(hs[int(np.argmax(dtop - dbot))]), 2),
                peduncle=round(float(ped), 3), dorsi_up=bool(dorsi_up),
                grid=_grid(ch, cw, mk.mean()),
                curves=dict(bins=160, top=top160, bot=bot160))


SPLIT_FACTOR = 3.92  # glTF POSITION entries per loft mesh vertex, measured
#                      2026-11-22 on the achilles candidate (2074684/529310)
#                      and confirmed on the shipped humuhumu.glb (same route):
#                      the exporter welds nothing for this mesh class.


def _grid(ch, cw, fill, target_verts=540000):
    """Loft grid sized so the UNdecimated export ships near the current runtime
    weight (achilles live LOD = 539k POSITION entries / ~35 MB; humuhumu law -
    the tang LOD is lod_fish.py mode=none, NO decimate step). target_verts is
    counted in FILE space (POSITION entries) because that is what the studio
    loads: grid verts = samples x fill x 2 (mirrored shell), file verts =
    grid verts x SPLIT_FACTOR."""
    f = np.sqrt(target_verts / SPLIT_FACTOR / 2.0 / max(1.0, fill * ch * cw))
    return [int(round(ch * f)), int(round(cw * f))]


def main():
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    spc = specimen_data()
    out = dict(round='TANG-01-S1', generated_by='tools/webgl/pilot/tang_spec_table.py',
               laws=__doc__, specimen=spc, masks={}, targets=TARGETS)
    for s in SPECIES:
        out['masks'][s] = mask_data(s)
        print('MASK', s, json.dumps({k: v for k, v in out['masks'][s].items()
                                     if k != 'curves'}))
    json.dump(out, open(OUT, 'w'), indent=1)
    print('SPECIMEN', json.dumps({k: v for k, v in spc.items() if k != 'curves'}))
    print('WROTE', OUT)


if __name__ == '__main__':
    main()
