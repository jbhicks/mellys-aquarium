"""Extract the embedded Direct3D shader assembly from Marine Aquarium.

The real-time build assembles its shaders at runtime, so the assembly source
ships as plain ASCII in the .scr, one NUL-terminated block per shader. That
is the fish deformation itself, comments and all, so the renderer can be read
rather than guessed at.

Usage: python tools/re/extract_shaders.py [file] [outdir]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
    HERE, "targets", "ma3", "sys", "MarineAquarium3.scr")
OUT = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "shaders")

HEAD = re.compile(r"^\s*((?:vs|ps)\.?[0-9][0-9a-z_]*\.?[0-9a-z]*)\s*[\r\n]")


def main():
    raw = open(SRC, "rb").read()
    os.makedirs(OUT, exist_ok=True)
    # the shader sources are NUL-terminated printable blocks
    n = 0
    pos = 0
    while True:
        end = raw.find(b"\x00", pos)
        if end < 0:
            break
        start = pos
        pos = end + 1
        if end - start < 200:
            continue
        try:
            block = raw[start:end].decode("ascii")
        except UnicodeDecodeError:
            continue
        m = HEAD.match(block)
        if not m:
            continue
        if "dcl_" not in block and "texld" not in block:
            continue
        n += 1
        path = os.path.join(OUT, "shader_%02d.txt" % n)
        # strip the padding the binary appends between blocks
        cut = block.find("PADDDS")
        if cut > 0:
            block = block[:cut]
        cut = block.find("DDS |")
        if cut > 0:
            block = block[:cut]
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(block.rstrip() + "\n")
        lines = [ln for ln in block.splitlines() if ln.strip()]
        print("\n--- shader_%02d.txt (%d lines, %s) ---" % (n, len(lines), m.group(1)))
        for ln in lines[:5]:
            print("   ", ln.strip()[:110])
    print("\nwrote", n, "shaders to", OUT)


if __name__ == "__main__":
    main()
