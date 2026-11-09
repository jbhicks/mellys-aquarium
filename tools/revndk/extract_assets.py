"""Extract the non-ELF files embedded in an IDK squashfs data region.

Files after the main binary in the inflated region (in order): manifest-ish
text, the app icon PNG, main.brs stub and the shader sources - squashfs puts
small files into fragments, and our simple chain sees them as separate blocks.
We slice the region at content signatures (NUL padding + next signature).

Usage: python tools/revndk/extract_assets.py <data_region.bin> <outdir>
"""
import os
import re
import sys

SIGS = [
    ("manifest", re.compile(rb"(?m)^title=|\bsquashfs-system|ui_res_adjustable", re.M)),
    ("brs", re.compile(rb"(?m)^\s*sub\s+Main\b|^\s*'?---\s* Roku", re.I)),
    ("src_cpp", re.compile(rb"// Copyright 2021 Roku")),
    ("src_hash", re.compile(rb"# Copyright 2021 Roku")),
    ("glsl", re.compile(rb"(?m)^void main\s*\(|^uniform mat4|^precision (low|medium|high)")),
    ("png", re.compile(rb"\x89PNG\r\n\x1a\n")),
]


def clean_tail(buf):
    end = len(buf)
    while end > 0 and buf[end - 1] == 0:
        end -= 1
    return buf[:end]


def main(region_path, outdir):
    b = open(region_path, "rb").read()
    # skip the ELF: start after its last byte = first non-ELF-looking content
    starts = []
    for kind, rx in SIGS:
        for m in rx.finditer(b):
            starts.append((m.start(), kind))
    starts.sort()
    # drop matches inside the first 0x27824 bytes (the ELF) except signature 0
    starts = [(o, k) for o, k in starts if o >= 0x27824 or k == "elf"]
    os.makedirs(outdir, exist_ok=True)
    seen = []
    for i, (off, kind) in enumerate(starts):
        if any(0 <= off - prev < 48 for prev, _ in seen):   # same header, other sig
            continue
        end = starts[i + 1][0] if i + 1 < len(starts) else len(b)
        blob = clean_tail(b[off:end])
        name = os.path.join(outdir, "%s_%06x.txt" % (kind, off))
        if kind == "png":
            name = name[:-4] + ".png"
            open(name, "wb").write(blob)
        else:
            open(name, "wb").write(blob)
        seen.append((off, kind))
        print("%-10s @0x%06x %8d  %r" % (kind, off, len(blob), blob[:60]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
