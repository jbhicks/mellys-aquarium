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
# Linux paths stay first (Noto / DejaVu / Liberation). Windows Fonts are appended so
# font-guard-selftest / exhibit panels resolve on josh-desktop without weakening the
# load_default ban or MIN_SPACE_EM floor (#58 left this RED on purpose).
_WIN_FONTS = os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "Fonts")
SANS_BOLD = ("/usr/share/fonts/noto/NotoSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
             os.path.join(_WIN_FONTS, "segoeuib.ttf"),
             os.path.join(_WIN_FONTS, "arialbd.ttf"),
             os.path.join(_WIN_FONTS, "tahomabd.ttf"))
SANS = ("/usr/share/fonts/noto/NotoSans-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
        os.path.join(_WIN_FONTS, "segoeui.ttf"),
        os.path.join(_WIN_FONTS, "arial.ttf"),
        os.path.join(_WIN_FONTS, "tahoma.ttf"))
MONO = ("/usr/share/fonts/TTF/JetBrainsMono-Regular.ttf",
        "/usr/share/fonts/noto/NotoSansMono-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        os.path.join(_WIN_FONTS, "consola.ttf"),
        os.path.join(_WIN_FONTS, "cour.ttf"))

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
    # The omitted-`font=` shape, which the text scan cannot see. Planted crime, planted clean control,
    # and one real file: if four_defects.py ever grows a font-less caption again, this control moves.
    crime = 'def draw(d):\n    d.text((12, 8), "arc 0.34", fill=(255, 255, 255))\n'
    clean = 'def draw(d):\n    d.text((12, 8), "arc 0.34", font=body, fill=(255, 255, 255))\n'
    got = fontless_text_sites(crime)
    msgs.append("PASS  convicts a caption drawn with no font= (line %s)" % got
                if got else "FAIL  the silent bitmap fallback slipped past the new check")
    got2 = fontless_text_sites(clean)
    msgs.append("PASS  a named font is left alone" if not got2
                else "FAIL  false positive on a correct draw site: %s" % got2)
    fd = os.path.join(os.path.dirname(os.path.abspath(__file__)), "eye_four_defects.py")
    fd_sites = fontless_text_sites(open(fd, encoding="utf-8-sig").read(), fd)
    msgs.append("PASS  four_defects.py draws every caption with a named font" if fd_sites == []
                else "FAIL  four_defects.py still has %d font-less site(s)" % len(fd_sites or []))
    # The over-count side, which is how this function first shipped. `fleet_legend.py` passes the face
    # positionally, so a keyword-only check convicted correct code and inflated the recorded debt.
    positional = 'draw.text((6, 6), "queen_angelfish", (210, 220, 235), font)\n'
    got3 = fontless_text_sites(positional)
    msgs.append("PASS  a positional face is left alone (indices from PIL: %s)" % FONT_POSITION
                if not got3 else
                "FAIL  false positive on a positional font, the fleet_legend shape: %s" % got3)
    # ...and the reverse: a positional literal None is the silent fallback wearing a positional argument.
    none_font = 'w = draw.textlength("arc 0.34", None)\n'
    got4 = fontless_text_sites(none_font)
    msgs.append("PASS  convicts a positional font passed as None (line %s)" % got4 if got4
                else "FAIL  a None font slipped through the positional branch")
    print("panel-font selftest: " + " | ".join(msgs))
    return 0 if all(m.startswith("PASS") for m in msgs) else 1


def fontless_text_sites(src, name="<string>"):
    """Line numbers where this code draws text WITHOUT naming a font.

    The third silent-fallback shape, and the one the original guard could not see. `ImageDraw.text()`
    with no `font=` argument does not call `load_default` in the source: PIL substitutes the built-in
    bitmap face at call time, so a text search for the fallback finds nothing while the shipped PNG is
    still unreadable. That is how `four_defects.png`, a sheet cited on the signed V-44 card, was found
    drawing every caption in the default face on 2026-12-03.

    A THIRD DRAFT'S OWN MISTAKE, found the same day by re-measuring its output. The first version of
    this function only looked for a `font=` KEYWORD, so it convicted `fleet_legend.py`'s correct call,
    `draw.text(xy, sid, (210, 220, 235), font)`, where the face is passed positionally. A checker that
    over-counts its own debt is the same fault class as one that under-counts it: the ratchet it writes
    is fiction, and the real number gets lost. So the font's position is READ from PIL rather than
    typed, and a positional face counts as supplied - but a positional `None` does not.
    """
    import ast
    try:
        tree = ast.parse(src, filename=name)
    except SyntaxError:
        return None                                   # unparsable: the caller decides how to report it
    out = []
    for node in ast.walk(tree):
        attr = getattr(node.func, "attr", "") if isinstance(node, ast.Call) else ""
        if attr not in FONT_POSITION:
            continue
        if any(k.arg == "font" for k in node.keywords):
            continue                                   # keyword form: the common case
        pos = FONT_POSITION[attr]
        if pos is not None and len(node.args) > pos:
            given = node.args[pos]
            if not (isinstance(given, ast.Constant) and given.value is None):
                continue                               # font passed positionally, and it is not None
        out.append(node.lineno)
    return out


def _font_positions():
    """Where `font` sits among the POSITIONAL arguments of each PIL draw call, measured from PIL.

    Typed indices rot the way a typed floor rotted in `eye_verdict_at_anchor.py`: PIL 13 puts font at
    position 3 for `text()` but 2 for `textbbox()` and 1 for `textlength()`, and a future signature change
    would silently turn this guard back into the over-counting one it just was. Introspection failing, the
    index is None and only the keyword form is provable, which under-claims rather than invents.
    """
    import inspect
    from PIL import ImageDraw
    pos = {}
    for name in ("text", "textbbox", "textlength", "multiline_text", "multiline_textbbox"):
        try:
            params = [p for p in inspect.signature(getattr(ImageDraw.ImageDraw, name)).parameters
                      if p != "self"]
            pos[name] = params.index("font")
        except (TypeError, ValueError):
            pos[name] = None
    return pos


FONT_POSITION = _font_positions()


# Evidence images the hub cites must be legible (docs/SIGNOFF-ASSETS.md). This ratchet held the
# measured site counts for sheets still drawing in PIL's built-in bitmap face (60 over 8 initially,
# re-baselined to 47 over 7 in 00edd43 when positional fonts were measured from PIL). All 7 remaining
# sheets (`eye_anchor_candidates.py`, `eye_anchor_exhibit.py`, `eye_anchor_selection_check.py`,
# `eye_verdict_at_anchor.py`, `fa42_tank_ab.py`, `fleet_gait_strips.py`, `posture_bars.py`) were
# converted to `panel_font` on 2026-12-03, tightening the standing budget to 0.
LEGIBILITY_DEBT = {}


def legibility_scan(root):
    """The evidence lane: tracked pilot tools that write under shots/. Returns (findings, scanned)."""
    import subprocess
    listed = subprocess.run(["git", "-C", root, "ls-files", "-z", os.path.join("tools", "webgl",
                                                                              "pilot")],
                            capture_output=True).stdout.split(b"\0")
    hits, checked = [], 0
    for raw in listed:
        rel = raw.decode("utf-8", "replace")
        if not rel.endswith(".py") or "/archive/" in rel:
            continue                                   # archive is deliberate history, as in guard()
        if os.path.basename(rel) == os.path.basename(__file__):
            continue
        path = os.path.join(root, rel)
        if not os.path.isfile(path) or os.path.islink(path):
            continue
        src = open(path, encoding="utf-8-sig", errors="replace").read()
        if "shots" not in src:
            continue                                   # not an evidence writer, so not this law
        checked += 1
        sites = fontless_text_sites(src, rel)
        base = os.path.basename(rel)
        if sites is None:
            hits.append("%s unparsable, so its draw sites cannot be vouched for" % rel)
            continue
        budget = LEGIBILITY_DEBT.get(base, 0)
        if len(sites) > budget:
            hits.append("%s has %d font-less draw site(s), budget %d (new unreadable caption?)"
                        % (rel, len(sites), budget))
        elif budget and len(sites) < budget:
            print("font-guard: %s is down to %d of %d recorded site(s) - tighten LEGIBILITY_DEBT"
                  % (base, len(sites), budget))
    return hits, checked


def guard():
    """Standing check behind INCIDENTS #14: no active tool may re-introduce a silent font fallback.

    Two forbidden shapes, in tracked code under `tools/` (excluding `.venv` and `archive`, which are
    deliberate history): a bare `ImageFont.load_default(`, which silently substitutes a face smaller than
    the caller asked for, and a literal path to the DejaVu tree, which does not exist on this host and so
    always fell through. Tracked files only, and the scan is bounded by `git ls-files`, because a
    recursive walk of `tools/` here takes minutes on a 100k-file venv - a guard that never finishes is
    not a guard.

    A third check covers the evidence lane only: any text drawn without a `font=` argument, which is
    PIL's silent bitmap fallback and never appeared in the source text. Existing sheets are ratcheted
    in LEGIBILITY_DEBT so the number can fall but not rise.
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
    leg_hits, leg_checked = legibility_scan(root)
    hits += leg_hits
    if hits:
        print("font-guard: FAIL  %d silent-font-fallback site(s):" % len(hits))
        for h in hits[:12]:
            print("  -", h)
        return 1
    print("font-guard: PASS  %d tracked tool(s) scanned, no load_default fallback, no absent DejaVu "
          "path; evidence lane %d tool(s) within the recorded legibility budget of %d font-less "
          "draw site(s)" % (scanned, leg_checked, sum(LEGIBILITY_DEBT.values())))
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
