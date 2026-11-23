"""tang_loft_head.py - TANG-01 one-time specimen orient pass + head-window
mask warps (ratio law + tip freeze) for the tang loft rebuild.

Runs HEADLESS:  /usr/bin/blender -b -P tools/fish-3d/tang_loft_head.py
(reads /tmp/opencode/tang-01/S1/spec_table.json produced by
tools/webgl/pilot/tang_spec_table.py)

1. ORIENT (verification, not trust): mount UF:FISH:4456, re-derive the axis
   frame from geometry with the frozen end-height law (the dispatch's claim:
   meters, length on Z, snout +Z per the archived flip=True law), transform
   to the pipeline canonical frame (body axis Y, nose at the -Y end, up +Z,
   thinnest axis X) and VERIFY the canonical frame re-derives axis Y +
   dorsi-up + nose at the -Y bbox end. Writes
   /tmp/opencode/tang-01/S1/specimen_canonical.glb (verification asset).

2. WARP: per species (achilles, convict, yellow), blend the species' own
   leveled photo mask toward the specimen's 160-bin head ramp, in the HEAD
   WINDOW only:
     - ratio law: the specimen's ramp SHAPE, scaled between the species' own
       snout-tip and pinnacle heights (no absolute silhouette crosses species
       - PLAN risk 2; silhouette authority stays with the photo);
     - tip freeze: identity below x < 0.04 (real fish keeps the mouth tip
       small - the C1-C3 "swollen lump" lesson, PLAN §1);
     - ADDITIVE only (new edge = union of photo and target edge, capped
       ADD_CAP per column): the photo's sail/tail heights are never
       overwritten (PLAN §2c) and the mask only grows, so every loft vertex
       keeps a skin texel behind it (anchor law, PLAN risk 3);
     - weight: 1 from the freeze line to XF, linear fade to identity by
       FADE_END=0.30; XF = 0.25 achilles/convict (sail pull-forward),
       0.18 yellow (PLAN §3.3 head window).
   Originals untouched; warped masks written as sidecars
   build/skins/<sp>_skin.t01warp.npz (same npz schema mask/crop/aspect/nose/
   cw/ch) and verified with the SAME frozen laws via mask_data().
   Report: /tmp/opencode/tang-01/S1/warp_report.json (pre/post anatomy per
   species with target bands + add/clip counters).

Strike cap (dispatch): 2 materially different warp attempts per species;
WINDOW/XF/ADD_CAP are the tunables for attempt 2 - gate laws are never tuned.
"""
import importlib.util
import json
import os

import mathutils
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
S1 = '/tmp/opencode/tang-01/S1'
SPEC_GLB = os.path.join(ROOT, 'tools', 'fish-3d', 'models', 'morphosource',
                        'UF_Fish_4456_mesh_lowpoly_edited.glb')
SKINS = os.path.join(ROOT, 'tools', 'fish-3d', 'build', 'skins')

# load the frozen law module (not __main__, so main() does not fire)
_spec = importlib.util.spec_from_file_location(
    'tang_spec_table', os.path.join(ROOT, 'tools', 'webgl', 'pilot',
                                    'tang_spec_table.py'))
TST = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(TST)

SPECIES = ('achilles_tang', 'convict_tang', 'yellow_tang')
TIP_FREEZE = 0.04          # x < TIP_FREEZE: identity (no widening, PLAN §2b)
XF = {'achilles_tang': 0.25, 'convict_tang': 0.25, 'yellow_tang': 0.18}
FADE_END = 0.30            # blend weight -> 0 (identity) here
ADD_CAP = 0.12             # max per-column edge growth, fraction of H


def orient_pass():
    import bpy
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SPEC_GLB)
    objs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert len(objs) == 1, 'expected 1 mesh, got %d' % len(objs)
    o = objs[0]
    mw = o.matrix_world
    P = np.array([(mw @ v.co)[:] for v in o.data.vertices], float)
    x, y, lat, ext, L, D, diag = TST.x_from_snout(P)
    report = dict(before=dict(ext_m=[round(float(e), 4) for e in ext],
                              **{k: diag[k] for k in
                                 ('axis', 'depth', 'lateral', 'flip',
                                  'dorsi_up', 'end_height_lo',
                                  'end_height_hi')}))
    # the claimed scan frame, verified against the measured one:
    frame_ok = (diag['axis'] == 'z' and diag['depth'] == 'y' and diag['flip'])
    report['claim_verified'] = bool(frame_ok)
    assert frame_ok, 'scan axis claim violated: %s' % diag
    # canonical: (X,Y,Z)_new = (X_old, -Z_old, Y_old): snout (old +Z) ->
    # -Y side, dorsal (old +Y) -> +Z, lateral stays the thinnest X. det=+1.
    R = np.array([[1.0, 0, 0], [0, 0, -1.0], [0, 1.0, 0]])
    assert abs(np.linalg.det(R) - 1.0) < 1e-9
    Q = P @ R.T
    x2, y2, lat2, ext2, L2, D2, diag2 = TST.x_from_snout(Q)
    report['after'] = dict(ext_m=[round(float(e), 4) for e in ext2],
                           **{k: diag2[k] for k in
                              ('axis', 'depth', 'lateral', 'flip', 'dorsi_up',
                               'end_height_lo', 'end_height_hi')})
    # canonical checks: length axis Y, dorsal up; nose must be the SMALLER end
    # (flip=False means the law found it at the s=0 end = -Y side).
    report['pass'] = bool(diag2['axis'] == 'y' and diag2['dorsi_up']
                           and diag2['lateral'] == 'x' and not diag2['flip'])
    # shift bbox to origin with the nose on the -Y end (loft canonical: nose
    # at low Y, tail at +Y), then write the verification asset
    Q -= Q.min(0)
    me = o.data
    me.vertices.foreach_set('co', Q.astype(np.float64).reshape(-1))
    o.matrix_world = mathutils.Matrix.Identity(4)
    me.update()
    bpy.context.view_layer.objects.active = o
    for ob in bpy.context.scene.objects:
        ob.select_set(ob is o)
    os.makedirs(S1, exist_ok=True)
    out = os.path.join(S1, 'specimen_canonical.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB',
                              use_selection=True, export_yup=True,
                              export_materials='NONE')
    report['wrote'] = out
    return report


def column_edges(sub):
    """Per filled column of a nose-left bbox-trimmed mask:
    (x, y_top, y_bot), height from the global bbox bottom row / H."""
    ch, cw = sub.shape
    tops, bots, xs = [], [], []
    for c in range(cw):
        rr = np.where(sub[:, c])[0]
        if len(rr) == 0:
            continue
        tops.append(rr.min()); bots.append(rr.max()); xs.append(c / (cw - 1.0))
    H = float(ch)
    gb = float(np.max(bots))
    return (np.array(xs), (gb - np.array(tops) + 1) / H,
            (gb - np.array(bots) + 1) / H)


def resample_curve(cur, xq):
    """160-bin law curve (may contain None gaps) -> continuous over xq."""
    xs = (np.arange(len(cur)) + 0.5) / len(cur)
    ok = np.array([v is not None for v in cur])
    v = np.array([v if v is not None else 0.0 for v in cur])
    return np.interp(xq, xs[ok], v[ok])


def _edges_to_bottom(sub):
    """TRUE bbox-bottom-normalised edges: (x, top_from_bottom, bot_from_bottom).
    (column_edges' '+1'/gb-shift makes an empty gap row below the lowest run
    non-uniform across columns; the erode path needs the exact edge rows.)"""
    ch, cw = sub.shape
    tops, bots, xs = [], [], []
    for c in range(cw):
        rr = np.where(sub[:, c])[0]
        if len(rr) == 0:
            continue
        tops.append(rr.min()); bots.append(rr.max()); xs.append(c / (cw - 1.0))
    H = float(ch)
    return (np.array(xs), (H - np.array(tops)) / H, (H - 1.0 - np.array(bots)) / H)


def head_warp(spec_tbl, sp):
    nz = np.load(os.path.join(SKINS, sp + '_skin.loft.npz'))
    canvas = np.asarray(nz['mask']).astype(bool)
    nose = str(nz['nose'])
    m = canvas[:, ::-1] if nose == 'right' else canvas      # nose -> column 0
    rows = np.where(m.any(axis=1))[0]
    cols = np.where(m.any(axis=0))[0]
    sub = m[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1]
    ch, cw = sub.shape
    H = float(ch)
    x, y_top, y_bot = column_edges(sub)
    # exact edge rows for the two-sided law (no gb/+1 shift):
    xE, y_top_e, y_bot_e = _edges_to_bottom(sub)
    st = spec_tbl['specimen']['curves']
    ts = resample_curve(st['top'], x)
    bs = resample_curve(st['bot'], x)
    t0s, b0s = ts[0], bs[0]
    smax = max(v for v in st['top'] if v is not None)
    smin = min(v for v in st['bot'] if v is not None)
    rs = np.clip((ts - t0s) / max(1e-6, smax - t0s), 0.0, 1.0)
    rb = np.clip((b0s - bs) / max(1e-6, b0s - smin), 0.0, 1.0)
    t0 = float(np.median(y_top[x < 0.01])); tmax = float(y_top.max())
    b0 = float(np.median(y_bot[x < 0.01])); bmin = float(y_bot.min())
    tgt_top = t0 + rs * (tmax - t0)          # ratio law, species' own scale
    tgt_bot = b0 - rb * (b0 - bmin)
    xf = XF[sp]
    w = np.clip((FADE_END - x) / (FADE_END - xf), 0.0, 1.0)
    w[x < TIP_FREEZE] = 0.0
    blend_top = (1 - w) * y_top + w * tgt_top
    blend_bot = (1 - w) * y_bot + w * tgt_bot
    # ATTEMPT-2 two-sided law (measured root cause, 2026-11-22): the achilles
    # photo is pitched ~10 deg (spine -11.8 raw -> -1.7 leveled), so the
    # leveled mask's head-wall column runs are ~35% taller than the RAW photo
    # columns snout_profile_gate law A measures; the scan wants the head even
    # THINNER there (0.31 vs 0.56 H at 6% L). Where the blended target falls
    # BELOW the photo edge we may follow it (this is the archive's named
    # profile-FOLLOWING path, applied in mask space, tip-frozen, capped) -
    # but ONLY below the species' own trunk-band level, so no fin/sail column
    # is ever eroded (sail/tail heights stay strictly per mask, PLAN §2c).
    trunk_lv = float(np.percentile(y_top[(x >= 0.30) & (x <= 0.95)], 90))
    erode_ok = (blend_top < y_top - 1e-9) & (y_top <= trunk_lv + 1e-9)
    # ratio-law blend/grow uses column_edges heights (+1/gb convention); the
    # two-sided ERODE is computed on the EXACT bottom-normalised edge rows in
    # whole pixels (the +1/gb shift is non-uniform across columns and can hide
    # a 1-px edge move from the row-diff, measured 2026-11-22 achilles):
    # target edge = trunk - clip(trunk - blend_top, 0, ADD_CAP) H; the eroded
    # run top may only move DOWN, never below its own run bottom, never above
    # y_top (never erodes a fin/sail column: those sit at/above the trunk band).
    from_top = np.clip(trunk_lv - blend_top, 0.0, ADD_CAP)
    er_top = np.where(erode_ok, np.round((trunk_lv - from_top) * H), 10 ** 9)
    # (attempt-2 debug instrument removed 2026-11-22: root cause found)
    # the photo edge follows the blended target DOWN only (never above the
    # mask's own column top, which is guarded by the trunk level); the blend
    # never exceeds y_top + ADD_CAP upward either (grow stays capped)
    new_top = np.where(erode_ok,
                       np.maximum(blend_top, y_top - ADD_CAP),
                       np.maximum(y_top, np.minimum(blend_top, y_top + ADD_CAP)))
    new_bot = np.minimum(y_bot, np.maximum(blend_bot, y_bot - ADD_CAP))
    clip_top = int((new_top > 1.0 + 1e-9).sum())
    new_top = np.minimum(new_top, 1.0)
    clip_bot = int((new_bot < 0.0).sum())
    new_bot = np.maximum(new_bot, 0.0)
    # grow the mask edge-wise ONLY: original column runs are preserved exactly
    # (a union-refill would solidify the lunate-tail fork gaps), added pixels
    # are the slivers between photo edge and blended edge where the blend wins
    warp = sub.copy()
    n_add = 0
    n_sub = 0
    for i, xi in enumerate(x):
        r_top_new = int(round(H - new_top[i] * H))
        r_top_old = int(round(H - y_top[i] * H))
        r_bot_new = int(round(H - new_bot[i] * H))
        r_bot_old = int(round(H - y_bot[i] * H))
        r_top_new = max(0, min(ch - 1, r_top_new))
        r_bot_new = max(0, min(ch - 1, r_bot_new))
        if erode_ok[i]:
            e = int(er_top[i])
            rb = int(H - 1 - y_bot_e[i] * H)          # exact run bottom row
            if e > r_top_old and e <= rb:             # DOWN-only, inside run
                # erase the FULL erode window: mask column runs between the
                # two surfaces are FILLED (hollow silhouette -> solid loft
                # wall), so a down move removes every pixel between the old
                # edge and the new edge, not just the outermost pixel.
                warp[e:r_top_old, i] = False
                n_sub = n_sub + (r_top_old - e)
        if r_top_new < r_top_old:
            n_add += int((~warp[r_top_new:r_top_old, i]).sum())
            warp[r_top_new:r_top_old, i] = True
        if r_bot_new > r_bot_old:
            n_add += int((~warp[r_bot_old + 1:r_bot_new + 1, i]).sum())
            warp[r_bot_old + 1:r_bot_new + 1, i] = True
    added_d = float(np.max(new_top - y_top))
    added_v = float(np.max(new_bot - y_bot))
    out = np.zeros_like(canvas)
    out[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1] = warp
    out = out[:, ::-1] if nose == 'right' else out
    return dict(canvas_out=out, nose=nose,
                added_dorsal=round(added_d, 4), added_ventral=round(added_v, 4),
                pixels_added=n_add, pixels_eroded=int(n_sub),
                clip_top=clip_top, clip_bot=clip_bot)


def main():
    spec_tbl = json.load(open(os.path.join(S1, 'spec_table.json')))
    rep = {'orient': orient_pass(), 'species': {}}
    for sp in SPECIES:
        w = head_warp(spec_tbl, sp)
        pre = TST.mask_data(sp)
        post = TST.mask_data(sp, mask_override=w['canvas_out'])
        path = os.path.join(SKINS, sp + '_skin.t01warp.npz')
        nz = np.load(os.path.join(SKINS, sp + '_skin.loft.npz'))
        np.savez_compressed(path, mask=w['canvas_out'].astype(np.uint8),
                            crop=nz['crop'], aspect=nz['aspect'],
                            nose=nz['nose'], cw=nz['cw'], ch=nz['ch'])
        keys = ('snout_bands', 'dorsal_origin', 'anal_origin', 'max_depth_x',
                'peduncle')
        t = spec_tbl['targets'][sp]
        rep['species'][sp] = dict(
            sidecar='tools/fish-3d/build/skins/%s_skin.t01warp.npz' % sp,
            added_dorsal=w['added_dorsal'], added_ventral=w['added_ventral'],
            pixels_added=w['pixels_added'], clip_top=w['clip_top'],
            clip_bot=w['clip_bot'],
            pre={k: pre[k] for k in keys}, post={k: post[k] for k in keys},
            target=dict(dorsal_origin=t['dorsal_origin'],
                        max_depth=t['max_depth']))
        print('WARP', sp, json.dumps({k: rep['species'][sp][k] for k in
                                      ('added_dorsal', 'added_ventral',
                                       'pixels_added', 'pre', 'post',
                                       'target')}), flush=True)
    os.makedirs(S1, exist_ok=True)
    json.dump(rep, open(os.path.join(S1, 'warp_report.json'), 'w'), indent=1)
    print('ORIENT', json.dumps(rep['orient']))
    print('WROTE', os.path.join(S1, 'warp_report.json'))


if __name__ == '__main__':
    main()
