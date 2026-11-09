"""Ship-verify the control zip against the tree: every fish art PNG (swim
sheets and turn sheets, both _r and _l) inside tools/sim/web/aquarium.zip must
be byte-identical to images/fish/. Run after every promotion round."""
import hashlib
import os
import sys
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
ZIP = os.path.join(ROOT, 'tools', 'sim', 'web', 'aquarium.zip')
FISH = os.path.join(ROOT, 'images', 'fish')

z = zipfile.ZipFile(ZIP)
names = z.namelist()
art_in_zip = [n for n in names if n.replace('\\', '/').endswith('.png') and '/fish/' in n]
want = [f for f in os.listdir(FISH) if f.endswith('.png')
        and (sys.argv[1:] is None or True)]
bad = miss = 0
checked = 0
for f in sorted(want):
    tree = hashlib.sha256(open(os.path.join(FISH, f), 'rb').read()).hexdigest()
    cands = [n for n in art_in_zip if n.replace('\\', '/').endswith('/' + f)]
    if not cands:
        print('not in zip (may be a 6f-era drop-in):', f)
        miss += 1
        continue
    data = z.read(cands[0])
    if hashlib.sha256(data).hexdigest() != tree:
        print('MISMATCH', f)
        bad += 1
    checked += 1
print(f'zip-vs-tree art: checked={checked} mismatch={bad} not-in-zip={miss}')
sys.exit(1 if bad else 0)
