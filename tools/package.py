"""Package the channel into dist/aquarium.zip with manifest at the zip root.

BYTE-REPRODUCIBLE BUILD (tooling debt from the v34 deploy incident, 2026-11-24:
the canonical queen-only 34 built in two trees came out same-size but different
zip md5 — fbe47f00 vs ce6fbd73 — because entries carried file mtimes and walk
order was run-dependent). Identical channel content must now produce
byte-identical zip bytes across runs AND across trees, so the zip md5 is a
crisp identity witness. Mechanism, all inside build_zip()/collect_entries():

  * entries collected first, then written in arcname-sorted order (no os.walk
    readdir dependency); arcnames normalised to "/" separators;
  * every entry is written via ZipFile.writestr() with a hand-built ZipInfo,
    so NOTHING comes from stat(): mtimes, mode bits, or tree identity cannot
    leak into the archive;
  * fixed date_time on every entry: EPOCH below = (1980, 1, 1, 0, 0, 0), the
    ZIP epoch — the one timestamp constant with no semantic meaning that can
    drift between two trees (a source-tree mtime constant would by definition
    differ between trees);
  * create_system=0 (MS-DOS), external_attr pinned to a fixed 0644 constant,
    no extra fields (zip64 never triggers at channel sizes, and writestr's
    stream framing is content-derived, hence reproducible);
  * ZIP_DEFLATED at an explicit COMPRESS_LEVEL (9): stable across runs and
    independent of zlib defaults. Changing the level changes the witness md5
    — re-record witnesses when that happens.

--selftest-deterministic builds the archive twice in memory (plus once from a
shuffled entry order) and requires byte-identical output; it touches neither
dist/ nor preflight and is safe to wire into any check suite.
"""
import hashlib
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import preflight  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
OUT = os.path.join(DIST, "aquarium.zip")

INCLUDE = ["manifest", "source", "components", "images"]

SIM_ENTRY_SRC = os.path.join(ROOT, "tools", "sim", "web", "sim_entry.brs")
SIM_ENTRY_ZIP = "source/sim_entry.brs"

# Fixed zip timestamp for EVERY entry (see module docstring). 1980-01-01 is the
# FAT/ZIP epoch: valid everywhere, and constant across trees by construction.
EPOCH = (1980, 1, 1, 0, 0, 0)
# Fixed external_attr: plain 0644 regular file. Pinned explicitly because
# zipfile.writestr() silently substitutes 0o600<<16 for 0 — pinning our own
# constant keeps the header value a property of this file, not of stdlib
# defaulting (zipfile only fills attr when it is exactly 0).
EXTERNAL_ATTR = 0o644 << 16
COMPRESS_LEVEL = 9


def collect_entries(root, sim_mode=False):
    """Return (entries, notes): entries is the sorted, canonical
    [(arcname, bytes)] list for one build; notes are the build's informational
    stdout lines. Reads the tree; writes nothing. Deliberately performs no
    stat()-derived archiving: the sorted arcname list + file CONTENTS are the
    whole input, which is what makes the build tree-identity independent."""
    files = []
    for entry in INCLUDE:
        path = os.path.join(root, entry)
        if os.path.isfile(path):
            files.append((entry, path))
        elif os.path.isdir(path):
            for dirpath, _, names in os.walk(path):
                for name in names:
                    full = os.path.join(dirpath, name)
                    arc = os.path.relpath(full, root).replace(os.sep, "/")
                    files.append((arc, full))
    if sim_mode:
        files = _sim_daytime_patch(files, notes := [])
        if os.path.isfile(SIM_ENTRY_SRC):
            with open(SIM_ENTRY_SRC, "rb") as f:
                files.append((SIM_ENTRY_ZIP, f.read()))
            notes.append("added sim entry point " + SIM_ENTRY_ZIP)
    else:
        notes = []
    entries = []
    for arc, payload in files:
        if isinstance(payload, bytes):
            entries.append((arc, payload))
        else:
            with open(payload, "rb") as f:
                entries.append((arc, f.read()))
    entries.sort(key=lambda e: e[0])
    return entries, notes


# Sim builds pin daytime so art review sees full colour and structure.
ENV_PATCH_ARC = "source/environment.brs"
ENV_PATCH_FROM = ("return { forceHour: -1.0, hoursPerSecond: 0.0 }")
ENV_PATCH_TO = ("return { forceHour: 12.0, hoursPerSecond: 0.0 }")


def _sim_daytime_patch(files, notes):
    out = []
    for arc, payload in files:
        if arc == ENV_PATCH_ARC:
            with open(payload, "rb") as f:
                data = f.read().decode("utf-8")
            data = data.replace(ENV_PATCH_FROM, ENV_PATCH_TO)
            out.append((arc, data.encode("utf-8")))
            notes.append("patched " + arc + " for daytime sim")
        else:
            out.append((arc, payload))
    return out


def build_zip(entries, out):
    """Write the canonical archive for `entries` to a path or file object.
    `out` receives bytes only; every header field is content- or constant-
    derived (see module docstring)."""
    owns = not hasattr(out, "write")
    fh = open(out, "wb") if owns else out
    try:
        with zipfile.ZipFile(fh, "w", zipfile.ZIP_DEFLATED,
                             compresslevel=COMPRESS_LEVEL) as z:
            for arc, data in sorted(entries, key=lambda e: e[0]):
                info = zipfile.ZipInfo(arc, date_time=EPOCH)
                info.compress_type = zipfile.ZIP_DEFLATED
                info.create_system = 0  # MS-DOS: no Unix mode/ownership bits
                info.external_attr = EXTERNAL_ATTR
                z.writestr(info, data)
    finally:
        if owns:
            fh.close()


def selftest_deterministic():
    """--selftest-deterministic: in-memory proof that the build is a pure
    function of tree CONTENT. Two full collect+build passes plus a third from
    shuffled entry order must produce identical bytes. Writes nothing."""
    a, _ = collect_entries(ROOT, sim_mode=False)
    b, _ = collect_entries(ROOT, sim_mode=False)
    digests = []
    blobs = []
    for entries in (a, b, list(reversed(a))):
        buf = io.BytesIO()
        build_zip(entries, buf)
        blobs.append(buf.getvalue())
        digests.append(hashlib.md5(buf.getvalue()).hexdigest())
    names = [arc for arc, _ in a]
    with zipfile.ZipFile(io.BytesIO(blobs[0])) as z:
        infos = z.infolist()
    ok = (len(set(digests)) == 1
          and names == sorted(names)
          and [i.filename for i in infos] == sorted(names)
          and all(i.date_time == EPOCH and i.external_attr == EXTERNAL_ATTR
                  and i.create_system == 0 for i in infos))
    print("selftest-deterministic: %s (%d entries, 3 in-memory builds %s, "
          "md5 %s)" % ("PASS" if ok else "FAIL", len(a),
                       "byte-identical" if len(set(digests)) == 1 else "DIFFER",
                       digests[0]))
    raise SystemExit(0 if ok else 1)


def main():
    sim_mode = "--sim" in sys.argv
    bad, _ = preflight.check(ROOT, [("screensaver_private", "0")])
    bad += preflight.check_catalog(ROOT, preflight.DEFAULT_CATALOG,
                                   preflight.DEFAULT_FORBID, [])
    if bad:
        print("PREFLIGHT FAIL — refusing to package:")
        for e in bad:
            print("  -", e)
        raise SystemExit(1)
    os.makedirs(DIST, exist_ok=True)
    entries, notes = collect_entries(ROOT, sim_mode=sim_mode)
    build_zip(entries, OUT)
    for note in notes:
        print(note)
    print("wrote", OUT, os.path.getsize(OUT), "bytes")
    # Keep the local browser sim on the same build. It serves its own copy,
    # and a stale copy looks exactly like a regression (v0.21.2).
    # Only sync when --sim: a production build must not clobber the sim entry
    # point (source/sim_entry.brs is added only in sim mode).
    if sim_mode:
        web = os.path.join(ROOT, "tools", "sim", "web")
        if os.path.isdir(web):
            import shutil
            shutil.copyfile(OUT, os.path.join(web, "aquarium.zip"))
            print("synced tools/sim/web/aquarium.zip")
    with zipfile.ZipFile(OUT) as z:
        for n in z.namelist():
            print("  ", n)


if __name__ == "__main__":
    if "--selftest-deterministic" in sys.argv:
        selftest_deterministic()
    main()
