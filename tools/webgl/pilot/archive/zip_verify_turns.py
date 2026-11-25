"""Ship-verify: the control zip's turn art must be byte-identical to the
audited, promoted images/fish sheets. Also re-hash the swim art and list every
fish PNG in the zip vs the tree, so a stale-zip promotion can never ship."""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ZP = os.path.join(ROOT, 'tools', 'sim', 'web', 'aquarium.zip')
h = lambda b: hashlib.md5(b).hexdigest()[:10]
z = zipfile.ZipFile(ZP)
bad = 0
for name in sorted(os.listdir(os.path.join(ROOT, 'images', 'fish'))):
    arc = 'images/fish/' + name
    tree = open(os.path.join(ROOT, 'images', 'fish', name), 'rb').read()
    # law (measured v0.25.x): package.py zips the tree VERBATIM - swim, turn_
    # and turn2_ sheets must all be byte-identical in the package, so the
    # gated on-disk bytes ARE the shipped bytes (turn2 contract: turn2_check).
    try:
        data = z.read(arc)
    except KeyError:
        print('MISSING FROM ZIP:', arc); bad += 1; continue
    same = h(data) == h(tree)
    if not same:
        print(f'DIFFERS: {arc} zip={h(data)} tree={h(tree)}')
        bad += 1
print('turn sheets verified:', 'ALL MATCH promoted bytes' if bad == 0 else f'{bad} MISMATCH')
sys.exit(1 if bad else 0)
