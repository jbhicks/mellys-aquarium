"""Expand a horizontal film-strip sheet to 24 cells by duplicating every
frame (fishcore-era species too small to re-film, e.g. cleaner wrasse at a
26-px cell). Keeps the channel contract fw = width / fishFrames() == cell.
usage: python dup_frames.py <png> [--src 12 --dst 24]"""
import argparse
import os

from PIL import Image

ap = argparse.ArgumentParser()
ap.add_argument('png')
ap.add_argument('--src', type=int, default=12)
ap.add_argument('--dst', type=int, default=24)
a = ap.parse_args()
im = Image.open(a.png).convert('RGBA')
fw, fh = im.size
assert fw % a.src == 0, 'width %d not divisible by %d' % (fw, a.src)
cw = fw // a.src
out = Image.new('RGBA', (cw * a.dst, fh), (0, 0, 0, 0))
for i in range(a.dst):
    src = im.crop((i // (a.dst // a.src) * cw, 0, i // (a.dst // a.src) * cw + cw, fh))
    out.paste(src, (i * cw, 0))
out.save(a.png, optimize=True)
print('%s: %d x %d -> %dx%d (%d cells of %dpx)' % (
    os.path.basename(a.png), fw, fh, out.size[0], out.size[1], a.dst, cw))
