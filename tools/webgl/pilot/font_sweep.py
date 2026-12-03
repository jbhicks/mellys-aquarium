#!/usr/bin/env python3
"""Point every evidence-image tool at the one legible font resolver (panel_font.py).

Two shapes grew here: a copied DejaVu loader that silently fell back to PIL's embedded default
face (10 px at a 15 px request, a two-pixel space; the reason panels read as glued words: "0.094of0.35"), and bare `ImageFont.load_default()`
calls that never had a legible font to begin with. Both are replaced by calls that raise instead of
drawing something a human cannot read.

Dry run by default; `--write` applies. Every rewritten file is parsed before it is accepted, and a
file whose pattern is not one of the two known shapes is reported, not guessed at.
"""
import ast
import glob
import os
import re
import sys

PILOT = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(PILOT, "..", "..", ".."))
TARGETS = sorted(glob.glob(os.path.join(ROOT, "tools", "webgl", "pilot", "*.py"))
                 + glob.glob(os.path.join(ROOT, "tools", "fish-render", "scenery", "*.py")))
SELF = os.path.basename(__file__)

# The copied loader, in either of the two spellings it shipped in.
LOADERS = [
    re.compile(r"    dflt = ImageFont\.load_default\(\)\n"
               r"    return \[f if f is not None else dflt for f in out\]"),
    re.compile(r"    default = ImageFont\.load_default\(\)\n"
               r"    return \[f if f is not None else default for f in out\]"),
]
# Self-contained on purpose: it must not assume the host file already imports os or sys, since the
# sweep cannot tell what those files import and in what order.
IMPORT_LINE = ("import sys as _pf_sys, os as _pf_os\n"
               "_pf_sys.path.insert(0, _pf_os.path.dirname(_pf_os.path.abspath(__file__)))\n"
               "import panel_font  # one legible font resolver; raises instead of drawing unreadably\n")


def add_import(src):
    if re.search(r"^import panel_font", src, re.M):
        return src
    m = re.search(r"^(?:import|from) .*$(?:\n(?:import|from) .*$)*", src, re.M)
    if not m:
        return src
    end = m.end()
    return src[:end] + "\n" + IMPORT_LINE + src[end:]


def patch(path, write):
    src = open(path, encoding="utf-8").read()
    if "load_default" not in src:
        return None
    new, notes = src, []
    for rx in LOADERS:
        if rx.search(new):
            new = rx.sub("    return panel_font.fonts()", new, count=1)
            notes.append("dejavu loader -> panel_font.fonts()")
    n = len(re.findall(r"ImageFont\.load_default\(\)", new))
    if n:
        new = re.sub(r"ImageFont\.load_default\(\)",
                     'panel_font.load(panel_font.SANS, 15, "label")', new)
        notes.append("%d bare load_default -> panel_font.load" % n)
    if new == src:
        return "UNRECOGNISED shape (needs a human look)"
    if "panel_font" in new:
        new = add_import(new)
    try:
        ast.parse(new)
    except SyntaxError as exc:
        return "REFUSED, result would not parse: %s" % exc
    if write:
        open(path, "w", encoding="utf-8").write(new)
    return "; ".join(notes) + ("" if write else "   [dry run]")


def main():
    write = "--write" in sys.argv
    hits = skipped = 0
    for path in TARGETS:
        if os.path.basename(path) == SELF or os.path.basename(path) == "panel_font.py":
            continue
        r = patch(path, write)
        if not r:
            continue
        hits += 1
        if r.startswith(("UNRECOGNISED", "REFUSED")):
            skipped += 1
        print("%-44s %s" % (os.path.relpath(path, ROOT), r))
    left = [os.path.relpath(p, ROOT) for p in TARGETS
            if "load_default" in open(p, encoding="utf-8", errors="replace").read()
            and os.path.basename(p) not in (SELF, "panel_font.py")]
    print("font-sweep: %s %d file(s); %d need a human look; %d still call load_default: %s"
          % ("APPLIED" if write else "REPORT", hits, skipped, len(left), ", ".join(left) or "none"))
    return 1 if (write and left) else 0


if __name__ == "__main__":
    sys.exit(main())
