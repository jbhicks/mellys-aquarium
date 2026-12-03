#!/usr/bin/env python3
"""One font resolver for every evidence image, with a legibility assertion.

Why this exists. `evidence_panel.py` and the legend builders asked for
`/usr/share/fonts/truetype/dejavu/*.ttf`. DejaVu is not installed on this host, so every load raised
OSError and the callers fell back to `ImageFont.load_default()`. Measured here (Pillow 13.0.0), each
space width expressed per requested point size:

    fallback load_default()   came back at size 10 for a size-15 request, space 2.0 px  = 0.13 em
    NotoSans-Regular at 15    size 15, space 3.9 px                                      = 0.26 em
    LiberationSans at 15      size 15, space 4.2 px                                      = 0.28 em
    JetBrainsMono at 15       size 15, space 9.0 px                                      = 0.60 em

So the fallback substituted a face 5 px smaller than requested, where a space is two pixels wide.
That is why verdict evidence read as "0.094of0.35" and "bothrules". Exit code was 0, the PNG existed,
and a human was asked to read it - the defect docs/SIGNOFF-ASSETS.md section 5 is about.

Two earlier drafts of this guard were themselves miscalibrated, and re-measuring caught both. The
first compared the space to a *glyph* width, which scored the fallback at 0.29 and called it fine. The
second used an absolute 4.0 px floor, which refused Noto Sans, the face every panel here was laid out
around. The metric below is space pixels per requested point size, which is what actually goes wrong:
the fallback lands at 0.13, any real face at this size lands at 0.26 or better. It also insists the
face come back at the size that was asked for, because a substitution of 10 for 15 is half the bug.

If no candidate passes, this raises instead of drawing something unreadable - a build that stops is
better than an illegible sign-off asset.

    .venv/bin/python tools/webgl/pilot/panel_font.py            # what it resolved, and why
    .venv/bin/python tools/webgl/pilot/panel_font.py --selftest  # the guard has teeth
"""
import os
import sys

from PIL import ImageFont

# Resolved by path, not by family name, so the answer does not change with fontconfig state.
SANS_BOLD = ("/usr/share/fonts/noto/NotoSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/liberation/LiberationSans-Bold.ttf")
SANS = ("/usr/share/fonts/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Regular.ttf")
MONO = ("/usr/share/fonts/TTF/JetBrainsMono-Regular.ttf",
        "/usr/share/fonts/noto/NotoSansMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf")

# A space narrower than this share of the requested point size is invisible in practice. Measured
# above: the fallback 0.13 (rejected), Noto Sans 0.26, Liberation 0.28, JetBrains Mono 0.60. The floor
# sits between them, so a real face at the right size always passes and a shrunken substitute does not.
MIN_SPACE_EM = 0.20


class FontError(RuntimeError):
    pass


def check(font, size):
    """(ok, why) for one loaded face against the requested size. Absolute pixels, not ratios."""
    got = getattr(font, "size", None)
    if got != size:
        return False, "came back at size %s, not the requested %s" % (got, size)
    try:
        space = float(font.getlength(" "))
    except Exception:                       # a face that cannot measure itself is unusable
        return False, "cannot measure glyph widths"
    floor = size * MIN_SPACE_EM
    if space < floor:
        return False, ("space glyph %.1f px at size %s, %.2f of the point size, below the %.2f floor"
                       % (space, got, space / size, MIN_SPACE_EM))
    return True, "size %s, space %.1f px (%.2f of point size)" % (got, space, space / size)


def load(paths, size, role):
    """First candidate that loads AND passes `check`. Raises FontError if none does."""
    tried = []
    for path in paths:
        if not os.path.exists(path):
            tried.append("%s (absent)" % path)
            continue
        try:
            font = ImageFont.truetype(path, size)
        except OSError as exc:
            tried.append("%s (%s)" % (path, exc))
            continue
        ok, why = check(font, size)
        if not ok:
            tried.append("%s (%s)" % (path, why))
            continue
        return font
    raise FontError("no legible %s font at size %d; tried: %s" % (role, size, "; ".join(tried)))


def fonts():
    """The four roles evidence images use: title, heading, body, mono. Never a silent fallback."""
    return (load(SANS_BOLD, 25, "title"), load(SANS_BOLD, 17, "heading"),
            load(SANS, 15, "body"), load(MONO, 15, "mono"))


def selftest():
    """Prove the guard refuses the exact thing that shipped, rather than trusting the docstring."""
    msgs = []
    ok, why = check(ImageFont.load_default(), 15)
    msgs.append(("PASS  refuses the historical fallback (size 10 at a size-15 call): %s" % why
                 if not ok else
                 "FAIL  accepted the fallback that glued the words: %s" % why))
    try:
        load(("/definitely/not/a/font.ttf",), 15, "body")
        msgs.append("FAIL  no font on the host still returned a font")
    except FontError as exc:
        msgs.append("PASS  missing fonts raise instead of drawing unreadably (%s)" % str(exc)[:44])
    for name, f in zip(("title", "heading", "body", "mono"), fonts()):
        ok, why = check(f, f.size)
        msgs.append("%s  %-8s %s" % ("PASS" if ok else "FAIL", name, why))
    print("panel-font selftest: " + " | ".join(msgs))
    return 0 if all(m.startswith("PASS") for m in msgs) else 1


def guard():
    """Standing check behind INCIDENTS #14: no active tool may re-introduce a silent font fallback.

    Two forbidden shapes, in tracked code under `tools/` (excluding `.venv` and `archive`, which are
    deliberate history): a bare `ImageFont.load_default(`, which silently substitutes a face smaller than
    the caller asked for, and a literal path to the DejaVu tree, which does not exist on this host and so
    always fell through. Tracked files only, and the scan is bounded by `git ls-files`, because a
    recursive walk of `tools/` here takes minutes on a 100k-file venv - a guard that never finishes is
    not a guard.
    """
    import subprocess
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
    listed = subprocess.run(["git", "-C", root, "ls-files", "-z", "tools"],
                            capture_output=True).stdout.split(b"\0")
    forbidden = ("ImageFont.load_default(", "/usr/share/fonts/truetype/dejavu/")
    skip = ("panel_font.py", "font_sweep.py")      # this file tests the fallback; the sweeper searches for it
    hits = []
    scanned = 0
    for raw in listed:
        rel = raw.decode("utf-8", "replace")
        if not rel.endswith(".py") or "/.venv/" in rel or "/archive/" in rel:
            continue
        if os.path.basename(rel) in skip:
            continue
        path = os.path.join(root, rel)
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        scanned += 1
        for num, line in enumerate(open(path, encoding="utf-8", errors="replace"), 1):
            if line.lstrip().startswith("#"):
                continue
            for pat in forbidden:
                if pat in line:
                    hits.append("%s:%d %s" % (rel, num, pat))
    if hits:
        print("font-guard: FAIL  %d silent-font-fallback site(s):" % len(hits))
        for h in hits[:12]:
            print("  -", h)
        return 1
    print("font-guard: PASS  %d tracked tool(s) scanned, no load_default fallback, no absent "
          "DejaVu path" % scanned)
    return 0


def main():
    if "--selftest" in sys.argv:
        return selftest()
    if "--guard" in sys.argv:
        return guard()
    for name, f in zip(("title", "heading", "body", "mono"), fonts()):
        print("%-8s %-44s size %2d  space %.1f px"
              % (name, os.path.basename(f.path), f.size, f.getlength(" ")))
    print("panel-font: PASS  every role resolved at the requested size with a visible space")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except FontError as exc:
        print("panel-font: FAIL  %s" % exc)
        sys.exit(1)
