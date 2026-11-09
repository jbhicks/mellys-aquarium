#!/usr/bin/env python3
"""Build the Phase-10 pilot channel zip: the shipping channel, with the
yellow tang's art replaced by the WebGL studio's captured frames.

usage: python make_pilot_zip.py [--studio] [--out ..\\..\\sim\\web\\aquarium.zip]

The sheets come from pilot_bake.py's output (yellow_tang_studio_r/_l.png).
With --studio they replace pkg:/images/fish/yellow_tang_{r,l}.png 1:1 in a
staged copy of the channel; without it, the zip is the control build (current
art). Only files the manifest ships are staged: manifest, source/, components/,
images/.
"""
import argparse, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))


def build(out, studio, hour=None):
    n = 0
    with zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as z:
        def put(src, arc):
            nonlocal n
            if hour is not None and arc.endswith('source/main.brs'):
                # simulator-only day override, same trick as tools/sim/mkvariant.sh
                txt = open(src, encoding='utf-8').read()
                old = 'return { forceHour: -1.0, hoursPerSecond: 0.0 }'
                new = 'return {{ forceHour: %.1f, hoursPerSecond: 0.0 }}'.replace('{{', '{').replace('}}', '}') % hour
                assert old in txt, 'dayCycleDebug() shape changed'
                z.writestr(arc, txt.replace(old, new))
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
            for sfx in ('r', 'l'):
                p = os.path.join(HERE, f'yellow_tang_studio_{sfx}.png')
                if not os.path.exists(p):
                    sys.exit(f'missing {p}; run pilot_bake.py first')
                swap[f'images/fish/yellow_tang_{sfx}.png'] = p
        fdir = os.path.join(ROOT, 'images')
        for dirpath, _, files in os.walk(fdir):
            for f in files:
                p = os.path.join(dirpath, f)
                arc = os.path.relpath(p, ROOT).replace('\\', '/')
                if arc in swap:
                    put(swap[arc], arc)
                    print('SWAPPED ->', arc)
                else:
                    put(p, arc)
    return n


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--studio', action='store_true')
    ap.add_argument('--hour', type=float, default=None, help='pin the sim day cycle (dev override)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'tools', 'sim', 'web', 'aquarium.zip'))
    a = ap.parse_args()
    cnt = build(a.out, a.studio, a.hour)
    print(('STUDIO ' if a.studio else 'CONTROL ') + a.out, '->', cnt, 'files,', os.path.getsize(a.out), 'bytes')
