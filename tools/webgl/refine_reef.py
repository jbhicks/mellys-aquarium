"""Reef density pass - regenerate the on-screen coral decimations at measured budgets.

Why this exists (2026-11-09): the human verdict on the reef was "incredibly low
poly and looks terrible". It is, and the cause is a budget law nobody chose - every
*_small.glb was cut to a FLAT ~11-31k tris whether the scan behind it had 28k or
1.1M faces, so the scene carried 61 coral instances at ~12k tris each.

The budgets below are not taste. pilot/reef_fidelity_probe.js renders each decimation
against its own full-res scan (same camera, same lights, same scanned material) and
scores per-pixel luminance RMSE plus the fraction of the scan's silhouette it still
covers. That second number is the one that mattered: decimation does not merely
coarsen a branchy coral, it DELETES the thin branches. The shipped 18k rose brain
kept 13% of its scan's silhouette; the 16k coral kept 24%.

So the law this encodes: branchy scans need most of their source faces back (coral
185k of 209k, rose brain 250k of 405k), solid ones decimate freely (brain coral 120k
of 545k keeps 100%), and two species have no headroom at all (coral_piece source is
7.4k, fan_coral_cluster_low is 2.25k) - those need a NEW SCAN, not a re-decimation,
which is the same conclusion rock_09 came to.

Writes over <name>_small.glb - the filename main.js already loads, so no code
changes and no other agent's tree is forced to care (these are git-ignored assets;
every tree regenerates its own). The previous mesh is kept as
<name>_small_pre_refine.glb so the pass is reversible.

usage:  python refine_reef.py [--dry]        (blender must be on PATH or BLENDER env)
"""
import os
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REEF = os.path.join(HERE, 'assets', 'reef', 'coral')
REFINE = os.path.join(HERE, 'refine_coral.py')

# species dir, scan (source of truth), on-screen name, faces, texture ceiling
# faces = smallest measured budget with >=0.98 silhouette coverage (see above);
# fan_coral_med is the exception: 45k and 90k score the same RMSE (14.9 vs 15.7),
# so the cheaper one wins - coverage was already 0.97.
PASS = [
    ('pavona',     'pavona_coral.glb',     'pavona_coral_small',     60000, 2048),
    ('soft_coral', 'soft_coral_set.glb',   'soft_coral_set_small',   24000, 2048),
    ('coral',      'coral.glb',            'coral_small',           185000, 2048),
    ('brain',      'brain_coral.glb',      'brain_coral_small',     120000, 2048),
    ('rose_brain', 'rose_brain_coral.glb', 'rose_brain_coral_small', 250000, 2048),
    ('fan_med',    'fan_coral_med.glb',    'fan_coral_med_small',    45000, 2048),
    # faces=0 -> hierarchy clean-up only, same mesh. These two have no face
    # headroom, but they sit on the same broken node tree as the rest, and for
    # fan_low that bug buries the whole colony under the seabed.
    ('coral_piece', 'coral_piece.glb',            'coral_piece_small',            0, 2048),
    ('fan_low',     'fan_coral_cluster_low.glb',  'fan_coral_cluster_low_small',  0, 2048),
]
NO_HEADROOM = {
    'coral_piece': 'source is 7,399 tris vs 6,998 on screen - density needs a NEW SCAN; '
                   'still re-exported here to flatten the node hierarchy',
    'fan_low': 'source IS 2,252 tris (not a decimation loss) - needs a new scan; '
               'still re-exported here to flatten the node hierarchy',
}


def blender():
    env = os.environ.get('BLENDER')
    if env and os.path.exists(env):
        return env
    for p in (r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe',
              r'C:\Program Files\Blender Foundation\Blender 4.5\blender.exe'):
        if os.path.exists(p):
            return p
    return 'blender'


def main():
    dry = '--dry' in sys.argv
    print('blender: %s' % blender())
    for sp, src, out, faces, tex in PASS:
        srcp = os.path.join(REEF, sp, src)
        onscreen = os.path.join(REEF, sp, out + '.glb')
        tmp = os.path.join(REEF, sp, out + '_refining.glb')
        if not os.path.exists(srcp):
            print('SKIP %-22s no full-res source (%s)' % (sp, src))
            continue
        print('%-22s <- %-24s %7d faces' % (out, src, faces))
        if dry:
            continue
        r = subprocess.run([blender(), '--background', '--python', REFINE, '--',
                            srcp, tmp, str(faces), str(tex)],
                           capture_output=True, text=True)
        tail = [l.strip() for l in (r.stdout + r.stderr).splitlines()
                if 'faces after' in l or 'wrote' in l]
        for l in tail:
            print('    ' + l[:110])
        if not os.path.exists(tmp):
            print('    FAILED - on-screen file left alone')
            continue
        if os.path.exists(onscreen):
            bak = os.path.join(REEF, sp, out + '_pre_refine.glb')
            if not os.path.exists(bak):
                shutil.move(onscreen, bak)
                print('    kept previous mesh: %s' % os.path.basename(bak))
            else:
                os.remove(onscreen)
        shutil.move(tmp, onscreen)
        print('    promoted -> %s (%.1f MB)' % (os.path.basename(onscreen),
                                               os.path.getsize(onscreen) / 1e6))
    for sp, why in NO_HEADROOM.items():
        print('NO-HEADROOM %-14s %s' % (sp, why))


if __name__ == '__main__':
    main()
