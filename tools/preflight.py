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
Exit code 0 = pass, 1 = fail with reasons printed.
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


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    pkgdir = None
    requires = []
    cat_name = DEFAULT_CATALOG
    forbid = list(DEFAULT_FORBID)
    require_cat = []
    assert_release = False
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
