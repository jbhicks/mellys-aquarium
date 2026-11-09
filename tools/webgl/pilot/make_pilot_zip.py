#!/usr/bin/env python3
"""Build the Phase-10 pilot channel zip: the shipping channel, with the
yellow tang's art replaced by the WebGL studio's captured frames.

usage: python make_pilot_zip.py [--studio] [--twelve] [--out ..\\..\\sim\\web\\aquarium.zip]

The sheets come from pilot_bake.py's output:
  --studio           swap yellow_tang_{r,l}.png for the 6-frame studio sheet
  --studio --twelve  12-FRAME A/B: swap the 12-frame studio sheet
                     (tang_studio12_*), patch fishFrames() -> 12 in the zip's
                     main.brs, and frame-DUPLICATE every other species' swim
                     sheet (each pose twice) so their on-screen motion is
                     unchanged while the engine counts 12 cells.
Without flags, the zip is the control build (current art, 6 frames).
Only files the manifest ships are staged: manifest, source/, components/,
images/.  --hour pins the day cycle (simulator-only dev override, same trick
as tools/sim/mkvariant.sh).
"""
import argparse, io, os, sys, zipfile
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def double_frames(data, nf=6):
    im = Image.open(io.BytesIO(data)).convert('RGBA')
    fw = im.width // nf
    out = Image.new('RGBA', (fw * 2 * nf, im.height), (0, 0, 0, 0))
    for i in range(nf):
        fr = im.crop((i * fw, 0, (i + 1) * fw, im.height))
        out.paste(fr, (2 * i * fw, 0))
        out.paste(fr, ((2 * i + 1) * fw, 0))
    buf = io.BytesIO()
    out.save(buf, 'PNG')
    return buf.getvalue()


def patch_brs(txt, hour, twelve):
    if hour is not None:
        old = 'return { forceHour: -1.0, hoursPerSecond: 0.0 }'
        new = 'return {{ forceHour: %.1f, hoursPerSecond: 0.0 }}'.replace('{{', '{').replace('}}', '}') % hour
        assert old in txt, 'dayCycleDebug() shape changed'
        txt = txt.replace(old, new)
    if twelve:
        i = txt.index('function fishFrames')
        j = txt.index('return 6', i)
        txt = txt[:j] + 'return 12' + txt[j + len('return 6'):]
    return txt


def build(out, studio, hour=None, twelve=False, fish_dir=None):
    fish_map = {}
    if fish_dir:
        for f in os.listdir(fish_dir):
            fish_map['images/fish/' + f] = os.path.join(fish_dir, f)
    n = 0
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        def put(src, arc):
            nonlocal n
            if arc.endswith('source/main.brs') and (hour is not None or twelve):
                z.writestr(arc, patch_brs(open(src, encoding='utf-8').read(), hour, twelve))
                n += 1
                return
            z.write(src, arc)
            n += 1
        put(os.path.join(ROOT, 'manifest'), 'manifest')
        for d in ('source', 'components'):
            for dirpath, _, files in os.walk(os.path.join(ROOT, d)):
                for f in files:
                    p = os.path.join(dirpath, f)
                    put(p, os.path.relpath(p, ROOT).replace('\\', '/'))
        swap = {}
        if studio:
            if twelve:
                # every filmed species: pilot studio12 sheet -> its production name
                pairs = [('yellow_tang', 'tang_studio12'),
                         ('convict_tang', 'convict_tang_studio12'),
                         ('achilles_tang', 'achilles_tang_studio12'),
                         ('humuhumu', 'humuhumu_studio12'),
                         ('parrotfish', 'parrotfish_studio12')]
            else:
                pairs = [('yellow_tang', 'yellow_tang_studio')]
            for prod, tag in pairs:
                for sfx in ('r', 'l'):
                    p = os.path.join(HERE, f'{tag}_{sfx}.png')
                    if not os.path.exists(p):
                        sys.exit(f'missing {p}; run pilot_bake.py first')
                    swap[f'images/fish/{prod}_{sfx}.png'] = p
        fdir = os.path.join(ROOT, 'images')
        for dirpath, _, files in os.walk(fdir):
            for f in files:
                p = os.path.join(dirpath, f)
                arc = os.path.relpath(p, ROOT).replace('\\', '/')
                if arc in swap:
                    z.write(swap[arc], arc)
                    print('SWAPPED ->', arc)
                    n += 1
                    continue
                if arc in fish_map:          # override wrecked tree art
                    p = fish_map[arc]
                if twelve and arc.startswith('images/fish/') and arc.endswith(('_r.png', '_l.png')) \
                        and not os.path.basename(arc).startswith('turn_'):
                    z.writestr(arc, double_frames(open(p, 'rb').read()))
                    n += 1
                    continue
                put(p, arc)
    return n


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--studio', action='store_true')
    ap.add_argument('--twelve', action='store_true', help='12-frame A/B build')
    ap.add_argument('--hour', type=float, default=None, help='pin the sim day cycle (dev override)')
    ap.add_argument('--fish-dir', default=None,
                    help='dir of known-good images/fish PNGs to use instead of the tree')
    ap.add_argument('--out', default=os.path.join(ROOT, 'tools', 'sim', 'web', 'aquarium.zip'))
    a = ap.parse_args()
    cnt = build(a.out, a.studio, a.hour, a.twelve, a.fish_dir)
    print(('STUDIO' if a.studio else 'CONTROL') + ('12 ' if a.twelve else ' ') + a.out,
          '->', cnt, 'files,', os.path.getsize(a.out), 'bytes')
