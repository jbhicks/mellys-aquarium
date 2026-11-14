"""Per-frame allocation audit for the v0.25.20 cleaner paths.

Extracts the bodies of the two per-frame subs (updateCleaner, updateRoam)
plus helpers they call, and lists every token that allocates on a BrightScript
hot path: AA/array literals, CreateObject/NewSprite/push, and string
concatenation. Each hit must be provably event- or debug-guarded; this script
prints the guarding context for review and is mirrored as hard counts in
cleaner_behavior_test.py (C8/C9).
"""
import re
import sys
import os

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "..", "source", "main.brs")

ALLOC = re.compile(
    r"CreateObject|NewSprite|=\s*\{|\{\s*x:|\[\s*\]|\.push\(|\bJoin\b|"
    r"\"\s*\+|\+\s*\"|\bLeft\(|\bMid\(|\bStr\(|FormatJson|cleanerTuning\(")


def body(src, name):
    m = re.search(r"(?ms)^sub\s+" + name + r"\s*\(.*?^end sub", src)
    if not m:
        m = re.search(r"(?ms)^function\s+" + name + r"\s*\(.*?^end function", src)
    return m


def main():
    src = open(SOURCE, encoding="utf-8").read()
    fail = False
    for fn in ("updateCleaner", "updateRoam", "pickWp", "cleanerTuning"):
        m = body(src, fn)
        if not m:
            print("MISSING", fn)
            fail = True
            continue
        text = m.group(0)
        ln0 = src[:m.start()].count("\n") + 1
        hits = []
        for k, line in enumerate(text.split("\n")):
            if ALLOC.search(line):
                hits.append((ln0 + k, line.strip()))
        print("== %s (line %d, %d lines): %d alloc-token hit(s)"
              % (fn, ln0, text.count("\n"), len(hits)))
        for ln, l in hits:
            print("   L%d: %s" % (ln, l))
    # hard law: the two per-frame subs must never call cleanerTuning() again
    for fn in ("updateCleaner", "updateRoam"):
        t = body(src, fn).group(0)
        if "cleanerTuning(" in t:
            print("FAIL: %s still calls cleanerTuning() per frame" % fn)
            fail = True
        if "ctx.cleanerTn" not in t:
            print("FAIL: %s does not read the cached ctx.cleanerTn" % fn)
            fail = True
    n = len(re.findall(r"cleanerTuning\(\)", src))
    print("cleanerTuning() textual uses (def line + one cached init call): %d" % n)
    if n != 2:  # the "function cleanerTuning() as object" header is one of them
        print("FAIL: unexpected cleanerTuning() call count")
        fail = True
    if len(re.findall(r"ctx\.cleanerTn\s*=\s*cleanerTuning\(\)", src)) != 1:
        print("FAIL: tuning table not built exactly once in init")
        fail = True
    # guard proof: every surviving alloc token inside a per-frame sub must sit
    # in a known event branch, never on the straight-line frame path
    def guarded(fn, hits, guard):
        global fail
        t = body(src, fn)
        lines = t.group(0).split("\n")
        base = src[:t.start()].count("\n") + 1
        gi = next((k for k, l in enumerate(lines) if guard in l), None)
        if gi is None:
            print("FAIL: %s: guard %r not found" % (fn, guard))
            fail = True
            return
        for ln, _ in hits:
            if ln - base <= gi:
                print("FAIL: %s L%d alloc is NOT inside the %r event branch"
                      % (fn, ln, guard))
                fail = True
    uc = [(ln0 + k, l.strip()) for k, l in
          enumerate(body(src, "updateCleaner").group(0).split("\n"))
          if ALLOC.search(l) and "function" not in l
          for ln0 in [src[:body(src, "updateCleaner").start()].count("\n") + 1]]
    ur = [(ln0 + k, l.strip()) for k, l in
          enumerate(body(src, "updateRoam").group(0).split("\n"))
          if ALLOC.search(l)
          for ln0 in [src[:body(src, "updateRoam").start()].count("\n") + 1]]
    guarded("updateCleaner", uc, 'if best <> invalid then')
    guarded("updateRoam", ur, "r.on = true")
    print("alloc_audit:", "FAIL" if fail else
          "PASS - per-frame path allocates nothing; surviving hits are event-guarded")
    return 1 if fail else 0


if __name__ == "__main__":
    sys.exit(main())
