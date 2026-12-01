#!/usr/bin/env python3
"""Preflight checks for a channel package directory (repo root by default).

Regression origin: the manifest shipped once as a single concatenated line
(no LF at all), which made /query/apps print the whole manifest as the app
title and the screensaver keys never registered. These checks keep that from
ever shipping again and are build-agnostic so any Roku channel can use them:

  * line endings: pure LF, final newline, no CR anywhere;
  * every non-empty line is exactly one key=value with a plain key
    (this rejects concatenated fields, where a key would contain another
    '=...'-tail or non-key characters);
  * required keys present (Roku core set + anything passed via --require);
  * key=value pins (e.g. screensaver_private=0) via --require key=value;
  * integer fields sane;
  * every pkg:/ reference (value or <name>_hd/_fhd path key) resolves to a
    file inside the package;
  * screensaver builds (manifest declares screensaver_title) must NOT define
    RunUserInterface/Main in source/*.brs - Roku OS 16 does not list such a
    screensaver in Settings > Theme > Screensavers at all (Melly's 3830R,
    2026-11-13: picker empty for years of hybrid builds, Aquarium appeared
    the first time the channel declared only RunScreenSaver);
  * release defaults (ROKU-01, with --assert-release-defaults): the debug/demo
    hooks named in docs/stories/roku-runtime.md must ship at their release
    values - dayCycleDebug pinned off (forceHour -1.0, hoursPerSecond 0.0),
    visitDelay at its 240/480 s law, octoWaitScale at 1.0. An accelerated
    clock, forced hour or demo-patched interval that slips into a build has
    to fail HERE, not after sideloading onto Melly's stick. A hook that no
    longer exists (code removed) is not a danger and passes; a hook that
    exists with any other body fails, formatting drift included - changing a
    gait/interval intentionally means updating this table in the same commit.
  * catalog law: the BrightScript catalog function (default visitorCatalog)
    must contain no forbidden entry and may be required to keep named ones.
    Aquarium 2026-11-13: both large visitors (turtle, eagle ray) were rotated
    out; this check makes either silently creeping back onto the device a
    build failure. Missing function = missing catalog = pass.

Usage: python tools/preflight.py [pkgdir] [--require KEY[=VALUE]]...
       [--catalog NAME] [--forbid-catalog-entry KW[,KW...]]
       [--require-catalog-entry NAME[,NAME...]] [--assert-release-defaults]
       [--store]
Exit code 0 = pass, 1 = fail with reasons printed.

--store (REL-03) checks the in-memory Store archive from package.collect_entries
(store_mode) plus the on-disk branding images. It does not write dist/. The dev
manifest may still carry supports_input_launch; the Store archive must not.
title= is kept in both until a dashboard Static Analysis run says otherwise.
Dev-tree releaseMode() must stay the chatty return; the Store zip flips it.
"""
import os
import re
import sys

CORE_REQUIRED = [
    "title", "subtitle", "major_version", "minor_version", "build_version",
    "ui_resolutions",
]
PATH_KEY_RE = re.compile(r"^(?:.*(?:icon|splash|image|bg|poster|tile).*)$")
KEY_RE = re.compile(r"^[A-Za-z0-9_.\-]+$")
INT_KEYS = ("major_version", "minor_version", "build_version")
# Aquarium law (2026-11-13): both large visitors are rotated out of the
# catalog; the words below match the entry's file or name, case-insensitive.
DEFAULT_CATALOG = "visitorCatalog"
DEFAULT_FORBID = ("turtle", "eagle_ray")
CATALOG_STR_RE = re.compile(r'\b(?:file|name)\s*:\s*"([^"]*)"')
# ROKU-01 release-default hooks: function -> substrings (whitespace-folded,
# lower-cased) its body MUST contain, else the build ships a debug/demo patch.
RELEASE_HOOKS = {
    "daycycledebug": ["forcehour:-1.0", "hourspersecond:0.0"],
    "visitdelay": ["240.0+rnd(0)*240.0", "480.0+rnd(0)*240.0"],
    "octowaitscale": ["return1.0"],
}

# Official Channel Store sizes (developer.roku.com, mm_icon_focus_* and splash).
# The REL-05 story's 336x210 / 248x140 numbers are stale against that page.
# Kept here, not imported from package.py, so preflight stays import-cycle free
# at module load (package.py imports preflight).
STORE_BRAND = (
    ("images/icon_hd.png", 290, 218),
    ("images/icon_fhd.png", 540, 405),
    ("images/splash_hd.png", 1280, 720),
    ("images/splash_fhd.png", 1920, 1080),
)
STORE_BRAND_MAX = 250 * 1024


def _fn_bodies(pkgdir, fname):
    """Bodies of `function <fname>(` across source/*.brs ([] when absent)."""
    bodies = []
    srcdir = os.path.join(pkgdir, "source")
    if not os.path.isdir(srcdir):
        return bodies
    for name in sorted(os.listdir(srcdir)):
        if not name.lower().endswith(".brs"):
            continue
        text = open(os.path.join(srcdir, name), "r",
                    encoding="utf-8", errors="replace").read()
        for m in re.finditer(r"(?im)^\s*function\s+%s\s*\(" % re.escape(fname),
                             text):
            end = re.search(r"(?im)^\s*end\s+function", text[m.end():])
            bodies.append(text[m.end(): m.end() + end.start()] if end
                          else text[m.end():])
    return bodies


def check_release(pkgdir):
    errs = []
    for fname, needles in RELEASE_HOOKS.items():
        bodies = _fn_bodies(pkgdir, fname)
        if not bodies:
            continue  # hook removed from the codebase: no danger to assert
        norm = ["".join(b.split()).lower() for b in bodies]
        for want in needles:
            if not any(want in b for b in norm):
                errs.append("%s is not at its release default (missing %r) - "
                            "a debug/demo patch would ship" % (fname, want))
    return errs


def catalog_entries(pkgdir, fname):
    """String-literal tokens of a BrightScript `function <fname>()` literal-array
    catalog. Returns None when no source file defines it."""
    toks = []
    srcdir = os.path.join(pkgdir, "source")
    if not os.path.isdir(srcdir):
        return None
    for name in sorted(os.listdir(srcdir)):
        if not name.lower().endswith(".brs"):
            continue
        text = open(os.path.join(srcdir, name), "r",
                    encoding="utf-8", errors="replace").read()
        m = re.search(r"(?im)^\s*function\s+%s\s*\(" % re.escape(fname), text)
        if not m:
            continue
        end = re.search(r"(?im)^\s*end\s+function", text[m.end():])
        body = text[m.end(): m.end() + end.start()] if end else text[m.end():]
        toks.extend(CATALOG_STR_RE.findall(body))
    return toks


def check_catalog(pkgdir, fname, forbid, require):
    errs = []
    toks = catalog_entries(pkgdir, fname)
    if toks is None:
        return errs  # no catalog function: no catalogued entries either
    low = [t.lower() for t in toks]
    for kw in forbid:
        hit = [t for t in toks if kw.lower() in t.lower()]
        if hit:
            errs.append("%s contains forbidden entry %r (matched %s)"
                        % (fname, kw, ", ".join(hit)))
    for want in require:
        if want.lower() not in low:
            errs.append("%s is missing required entry %r" % (fname, want))
    return errs


def check(pkgdir, requires):
    errs = []
    mpath = os.path.join(pkgdir, "manifest")
    if not os.path.isfile(mpath):
        return ["no manifest at %s" % mpath], {}
    raw = open(mpath, "rb").read()
    if not raw:
        return ["manifest is empty"], {}
    if b"\r" in raw:
        errs.append("manifest contains CR (must be pure LF)")
    if not raw.endswith(b"\n"):
        errs.append("manifest has no final newline")
    if b"\n" not in raw:
        errs.append("manifest has no LF at all: fields are concatenated")
    fields = {}
    text_lines = raw.decode("utf-8", "replace").split("\n")
    for i, line in enumerate(text_lines, 1):
        if line == "" and i == len(text_lines):
            continue  # trailing newline
        if "=" not in line:
            errs.append("line %d: not a key=value pair: %r" % (i, line[:60]))
            continue
        key, _, value = line.partition("=")
        if "=" in value and re.search(r"[A-Za-z0-9_]=", value):
            errs.append("line %d: value contains another '=': concatenated "
                        "fields? %r" % (i, line[:80]))
        if not key or not KEY_RE.match(key):
            errs.append("line %d: bad key %r" % (i, key[:60]))
            continue
        if key in fields:
            errs.append("duplicate key %r" % key)
        fields[key] = value
    for k in CORE_REQUIRED:
        if k not in fields:
            errs.append("required key missing: %s" % k)
    for k in INT_KEYS:
        if k in fields:
            try:
                int(fields[k])
            except ValueError:
                errs.append("%s is not an integer: %r" % (k, fields[k]))
    for k, want in requires:
        if k not in fields:
            errs.append("required key missing: %s" % k)
        elif want is not None and fields[k] != want:
            errs.append("%s=%r (expected %r)" % (k, fields[k], want))
    # pkg:/ references
    for k, v in fields.items():
        for ref in re.findall(r"pkg:/[^\s,;]+", v):
            rel = ref[len("pkg:/"):].replace("/", os.sep).lstrip(os.sep)
            if not os.path.isfile(os.path.join(pkgdir, rel)):
                errs.append("%s references missing file: %s" % (k, ref))
    # path-like keys whose value looks like a bare path
    for k, v in fields.items():
        if (PATH_KEY_RE.match(k) or k.endswith("_path")) and v and not v.startswith("pkg:") \
                and "/" in v and not v.startswith("http"):
            rel = v.replace("/", os.sep).lstrip(os.sep)
            if not os.path.isfile(os.path.join(pkgdir, rel)):
                errs.append("%s references missing file: %s" % (k, v))
    # screensaver law: a channel registering screensaver_title must NOT declare
    # an app entry point - Roku OS 16 then omits it from the screensaver
    # picker entirely (measured on 3830R / 16.0.4, 2026-11-13).
    if "screensaver_title" in fields:
        srcdir = os.path.join(pkgdir, "source")
        if os.path.isdir(srcdir):
            for name in sorted(os.listdir(srcdir)):
                if not name.lower().endswith(".brs"):
                    continue
                with open(os.path.join(srcdir, name), "r",
                          encoding="utf-8", errors="replace") as fh:
                    if re.search(r"(?im)^\s*(sub|function)\s+(RunUserInterface|Main)\b",
                                 fh.read()):
                        errs.append("%s declares RunUserInterface/Main: a "
                                    "screensaver_title channel must not, or "
                                    "Settings > Theme > Screensavers will not "
                                    "list it" % name)
    return errs, fields


def check_brand_images(pkgdir):
    """Exact pixel size, RGB/RGBA, non-interlaced, and the 250 KiB budget."""
    errs = []
    try:
        from PIL import Image
    except ImportError:
        return ["Pillow is required to check store branding images"]
    total = 0
    for rel, w, h in STORE_BRAND:
        path = os.path.join(pkgdir, rel.replace("/", os.sep))
        if not os.path.isfile(path):
            errs.append("missing branding image %s" % rel)
            continue
        total += os.path.getsize(path)
        with Image.open(path) as im:
            if im.size != (w, h):
                errs.append("%s is %dx%d, expected %dx%d" % (rel, im.size[0], im.size[1], w, h))
            # Indexed (P) is required to fit the 250 KiB cap. A 48-colour plate
            # converted back to RGB measured 1.3 MB and an 8-colour RGB plate
            # still measured 749154 B. Roku decodes non-interlaced indexed PNG.
            if im.mode not in ("RGB", "RGBA", "P"):
                errs.append("%s mode is %s, expected RGB, RGBA, or P" % (rel, im.mode))
            if im.info.get("interlace"):
                errs.append("%s is interlaced" % rel)
    if total >= STORE_BRAND_MAX:
        errs.append("icon+splash total %d B exceeds %d B" % (total, STORE_BRAND_MAX))
    return errs


def check_store(pkgdir):
    """Store-zip contract (manifest keys + releaseMode flip). Image sizes are
    check_brand_images(); the CLI runs that too. Imports package inside the
    function (package.py imports preflight at module top)."""
    errs = []
    dev_path = os.path.join(pkgdir, "source", "release_mode.brs")
    if not os.path.isfile(dev_path):
        errs.append("dev tree is missing source/release_mode.brs")
    else:
        dev_rel = open(dev_path, encoding="utf-8").read()
        if "return false" not in dev_rel or "return true" in dev_rel:
            errs.append("dev tree releaseMode() must stay return false")
    import package  # local import: package.py imports preflight at module top
    try:
        entries, _notes = package.collect_entries(pkgdir, sim_mode=False, store_mode=True)
    except RuntimeError as exc:
        return errs + ["store collect failed: %s" % exc]
    by_name = dict(entries)
    man = by_name.get("manifest", b"").decode("utf-8", "replace")
    rel = by_name.get("source/release_mode.brs", b"").decode("utf-8", "replace")
    keys = {}
    for line in man.splitlines():
        if "=" in line:
            k, _, v = line.partition("=")
            keys[k] = v
    if "screensaver_title" not in keys:
        errs.append("store manifest is missing screensaver_title")
    if "title" not in keys:
        errs.append("store manifest is missing title (kept until Static Analysis says otherwise)")
    if "supports_input_launch" in keys:
        errs.append("store manifest still contains supports_input_launch")
    if "return true" not in rel or "return false" in rel:
        errs.append("store releaseMode() must be the silent return and must not keep the dev return")
    if b"\r" in by_name.get("manifest", b""):
        errs.append("store manifest contains CR")
    if not by_name.get("manifest", b"").endswith(b"\n"):
        errs.append("store manifest has no final newline")
    return errs


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    pkgdir = None
    requires = []
    cat_name = DEFAULT_CATALOG
    forbid = list(DEFAULT_FORBID)
    require_cat = []
    assert_release = False
    store = False
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--require" and i + 1 < len(argv):
            spec = argv[i + 1]
            k, sep, v = spec.partition("=")
            requires.append((k, v if sep else None))
            i += 2
        elif a == "--assert-release-defaults":
            assert_release = True
            i += 1
        elif a == "--store":
            store = True
            i += 1
        elif a == "--catalog" and i + 1 < len(argv):
            cat_name = argv[i + 1]
            i += 2
        elif a == "--forbid-catalog-entry" and i + 1 < len(argv):
            forbid.extend(x for x in argv[i + 1].split(",") if x)
            i += 2
        elif a == "--require-catalog-entry" and i + 1 < len(argv):
            require_cat.extend(x for x in argv[i + 1].split(",") if x)
            i += 2
        elif a.startswith("--"):
            i += 1
        elif pkgdir is None:
            pkgdir = os.path.abspath(a)
            i += 1
        else:
            i += 1
    if pkgdir is None:
        pkgdir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    errs, fields = check(pkgdir, requires)
    errs += check_catalog(pkgdir, cat_name, forbid, require_cat)
    if assert_release:
        errs += check_release(pkgdir)
    errs += check_brand_images(pkgdir)
    if store:
        errs += check_store(pkgdir)
    if errs:
        print("PREFLIGHT FAIL (%s):" % pkgdir)
        for e in errs:
            print("  -", e)
        return 1
    print("PREFLIGHT OK (%d fields, manifest pure-LF, refs exist)" % len(fields))
    toks = catalog_entries(pkgdir, cat_name)
    print("  catalog %s: %d entry token(s)%s; forbidden: %s"
          % (cat_name, 0 if toks is None else len(toks),
             " (function absent)" if toks is None else "",
             ", ".join(forbid) if forbid else "-"))
    for k, v in fields.items():
        print("  %s = %s" % (k, v))
    if store:
        print("  store: releaseMode flipped, supports_input_launch dropped, branding within budget")
    return 0


if __name__ == "__main__":
    sys.exit(main())
