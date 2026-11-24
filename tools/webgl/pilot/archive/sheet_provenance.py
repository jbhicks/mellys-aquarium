"""Are the shipped images/fish sheets the same BYTES as pilot_bake's output, or a different pipeline's?

This decides what a re-bake is allowed to touch. pilot_bake.py writes <stem>_studio12_r.png into tools/webgl/pilot;
the channel loads images/fish/<stem>_r.png. If those two are the same file, re-running pilot_bake with the fixed
resample regenerates the shipped art exactly, cell for cell. If they differ, the shipped art came from somewhere
else (tools/webgl/bake_sheets.py -> tools/fish-render/make_sheets.py, the production path) and replacing it with a
pilot_bake output would be swapping pipelines under the guise of a bug fix.
"""
import hashlib
import os

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
STEMS = ['convict_tang', 'achilles_tang', 'parrotfish', 'yellow_tang', 'humuhumu']

for s in STEMS:
    a = os.path.join(ROOT, 'images', 'fish', s + '_r.png')
    if not os.path.exists(a):
        print('%-15s no shipped sheet' % s)
        continue
    ha = hashlib.md5(open(a, 'rb').read()).hexdigest()[:10]
    sa = Image.open(a).size
    print('%-15s shipped %-10s %s' % (s, '%dx%d' % sa, ha))
    for name in (s + '_studio12_r.png', s + '_studio6_r.png', 'tang_studio12_r.png'):
        b = os.path.join(ROOT, 'tools', 'webgl', 'pilot', name)
        if not os.path.exists(b):
            continue
        hb = hashlib.md5(open(b, 'rb').read()).hexdigest()[:10]
        sb = Image.open(b).size
        print('        %-26s %-10s %s  %s'
              % (name, '%dx%d' % sb, hb, 'SAME BYTES AS SHIPPED' if hb == ha else 'differs'))
