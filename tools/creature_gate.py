#!/usr/bin/env python3
"""creature_gate.py - LIFE-RUNTIME-PARK release guard for the creature fleet.

Companion gate to creature_anchors.py (which checks WHERE creatures would stand).
This one greps the shipped runtime bytes and asset pair:

  1. creaturesEnabled() must return false. The creature fleet stays parked in
     the shipped channel until the human promotes it after the sim witness
     (DECISION-LOG 2026-11-22 rulings; the witness flips the flag ONLY in a
     staged /tmp copy). A `return true` here would ship the fleet dark-on.
  2. ctx.creatureHoles must be gone from every source file (ruling 6: the
     hand-listed table is deleted outright, not kept as a fallback - a straggler
     would let a silent re-wire put the invisible colony back).
  3. The creature catalog's sheets exist for BOTH facings (the generated
     manifest carries facing -1/+1, ruling 3), and each sheet's pixel width
     matches frames * fw from creatureCatalog() - a half-promoted pair would
     load one facing and print the other as garbage.

Exit 0 = release-clean. Wired into tools/check_all.py QUICK.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import preflight  # noqa: E402  (same tools dir as package.py's precedent)

FLAG = "creaturesenabled"


def main():
    errs = []
    bodies = preflight._fn_bodies(ROOT, FLAG)
    if not bodies:
        errs.append("creaturesEnabled() not found in source/ - the release pin "
                    "needs the gate function to exist")
    else:
        norm = ["".join(b.split()).lower() for b in bodies]
        for b in norm:
            if "returnfalse" not in b:
                errs.append("creaturesEnabled() is not at its release default "
                            "(missing 'return false') - a debug flag flip would ship")
    srcs = []
    srcdir = os.path.join(ROOT, "source")
    for name in sorted(os.listdir(srcdir)):
        if name.lower().endswith(".brs"):
            srcs.append((name, open(os.path.join(srcdir, name), encoding="utf-8").read()))
    for name, text in srcs:
        if "creatureHoles" in text:
            errs.append("ctx.creatureHoles survives in source/%s - ruling 6 deleted "
                        "the hand-listed table outright" % name)
    cat = open(os.path.join(ROOT, "source", "fish_catalog.brs"), encoding="utf-8").read()
    m = re.search(r"function creatureCatalog\(\) as object(.*?)end function", cat, re.S)
    rows = re.findall(r'file: "([^"]+)", frames: (\d+), fw: (\d+), fh: (\d+)',
                      m.group(1)) if m else []
    if not rows:
        errs.append("no creatureCatalog() rows parsed - the gate has nothing to check")
    from PIL import Image
    for file_, nf, fw, fh in rows:
        for suf in ("_r", "_l"):
            p = os.path.join(ROOT, "images", "creatures", file_ + suf + ".png")
            if not os.path.exists(p):
                errs.append("images/creatures/%s%s.png missing (manifest carries "
                            "facing -1/+1)" % (file_, suf))
                continue
            with Image.open(p) as im:
                if im.width != int(nf) * int(fw) or im.height != int(fh):
                    errs.append("%s%s.png is %dx%d, creatureCatalog row %s wants "
                                "%dx%d" % (file_, suf, im.width, im.height,
                                            file_, int(nf) * int(fw), int(fh)))
    if errs:
        print("creature_gate: FAIL")
        for e in errs:
            print("  -", e)
        return 1
    print("creature_gate: PASS (flag off, holes table gone, %d species x 2 facings "
          "sized to catalog)" % len(rows))
    return 0


if __name__ == "__main__":
    sys.exit(main())
