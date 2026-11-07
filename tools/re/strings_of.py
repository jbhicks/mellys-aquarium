"""Grep a binary for interesting embedded strings (asset names, APIs, hints).

Usage: python tools/re/strings_of.py <file> [regex ...]
"""
import re
import subprocess
import sys

if len(sys.argv) < 2:
    print(__doc__)
    sys.exit(1)

path = sys.argv[1]
pats = sys.argv[2:] or [
    r"\.x\b", r"DirectX file", r"\.fx\b", r"caustic", r"light", r"shader",
    r"objects\\", r"fish\\", r"tank", r"vertex", r"bone", r"skeleton",
]

raw = open(path, "rb").read()
strings = re.findall(rb"[\x20-\x7e]{5,120}", raw)
seen = set()
for s in strings:
    t = s.decode("ascii", "replace")
    low = t.lower()
    for p in pats:
        if re.search(p, low):
            if t not in seen:
                seen.add(t)
                print(t)
            break
print("---", len(seen), "matching strings")
