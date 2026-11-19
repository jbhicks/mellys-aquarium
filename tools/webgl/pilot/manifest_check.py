#!/usr/bin/env python3
"""manifest_check.py - FISH-ART-01 slice 1: the gate over the asset manifest.

Enforces the story's acceptance sentence: "renaming or retiring an asset cannot
make a gate grade the wrong file". Measured checks, no new art law:
  C1 the manifest on disk is CURRENT (rebuilt from today's tables/bytes) -
     art or asset moved without a rebuild = FAIL (stale-manifest class)
  C2 every recorded file (sheets, live GLBs) exists with the recorded hash -
     rename/replace/retire = FAIL
  C3 3D-film/flat species resolve to a studio entry with a present GLB file
  C4 every film_registry 'current' round names a stem that is in the manifest
Exit 0 = manifest is the truth; nonzero = every divergence is printed.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import manifest_build as MB  # noqa: E402


def main():
    errs = []
    if not os.path.exists(MB.OUT):
        sys.exit('no manifest - run manifest_build.py')
    on_disk = json.load(open(MB.OUT))
    fresh = MB.build()
    # C1: semantic equality (timestamps excluded)
    for key in ('fish', 'studio_only', 'runtime_special', 'visitors', 'creatures'):
        if on_disk.get(key) != fresh.get(key):
            diff = sorted(set(on_disk.get(key, {})) ^ set(fresh.get(key, {}))) or ['(content)']
            errs.append('C1 manifest section %r is STALE (rebuild): %s' % (key, diff))
    # C2 + C3 on the fresh build (it is the current truth if C1 passed)
    for stem, row in fresh['fish'].items():
        for tag, ent in row['sheets'].items():
            p = os.path.join(MB.ROOT, ent['file'])
            if not os.path.exists(p):
                errs.append('C2 %s sheet %s missing: %s' % (stem, tag, ent['file']))
            elif MB.sha(p) != ent['sha256']:
                errs.append('C2 %s sheet %s hash drift: %s' % (stem, tag, ent['file']))
        st = row.get('studio')
        if st and st.get('glb_live'):
            p = os.path.join(MB.ROOT, st['glb_live'].lstrip('/'))
            if st.get('glb_live_sha256') == 'FILE-MISSING':
                errs.append('C3 %s live GLB missing on disk: %s' % (stem, st['glb_live']))
            elif not os.path.exists(p):
                errs.append('C3 %s GLB path drift: %s' % (stem, st['glb_live']))
        if row['class'] in ('3d-film', 'flat-render-2d') and not st:
            errs.append('C3 %s class %s has no studio body' % (stem, row['class']))
    reg = json.load(open(os.path.join(HERE, 'film_registry.json')))['films']
    for fid, rec in reg.items():
        if rec.get('status') == 'current' and rec.get('species') \
                and rec['species'] not in fresh['fish']:
            errs.append('C4 registry round %r is current for stem %r not in the '
                        'manifest' % (fid, rec['species']))
    if errs:
        print('\n'.join(errs))
        print('manifest check: %d FAIL' % len(errs))
        sys.exit(1)
    print('manifest check: OK (%d fish, sheets+GLBs resolve, registry joins)'
          % len(fresh['fish']))


if __name__ == '__main__':
    main()
