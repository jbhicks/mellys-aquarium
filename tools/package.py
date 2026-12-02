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
STORE_OUT = os.path.join(DIST, "aquarium-store.zip")

# REL-02 Roku Streaming Store Certification 3.7 ceiling: hard <= 3.90 MB
# (comfortably below Roku's 4.0 MB .pkg limit).
STORE_MAX_BYTES = 3_900_000

# Curated 7 iconic Hawaiian starter species bundled offline in --store builds
# (_r.png + turn2_*_r.png only; remaining 17 species stream into cachefs:/ via LIB-02).
STORE_STARTER_SPECIES = (
    "yellow_tang",
    "moorish_idol",
    "humuhumu",
    "queen_angelfish",
    "flame_angel",
    "green_chromis",
    "cleaner_wrasse",
)

# Foliage sheets quantized to indexed RGBA (pal8) inside --store archives only;
# all reef/sand/caustic/shaft/shadow layers and all 7 starter fish stay 100% lossless RGBA.
STORE_PAL8_SCENERY = {
    "images/scenery/anemone_sheet.png",
    "images/scenery/limu_a_sheet.png",
    "images/scenery/limu_b_sheet.png",
    "images/scenery/seagrass_sheet.png",
}

STORE_LOSSLESS_CLEAN_PREFIXES = (
    "images/scenery/bg_reef.png",
    "images/scenery/sand_floor.png",
    "images/scenery/mid_reef.png",
    "images/scenery/fg_left.png",
    "images/scenery/fg_right.png",
    "images/fish/",
)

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


def _store_allowed_arc(arc):
    """Return True iff `arc` belongs in the <= 3.9 MB Roku Store starter archive."""
    if arc.startswith("images/visitors/") or arc.startswith("images/creatures/"):
        return False
    if arc.startswith("images/fish/"):
        fname = arc[len("images/fish/"):]
        allowed = set()
        for stem in STORE_STARTER_SPECIES:
            allowed.add(stem + "_r.png")
            allowed.add("turn2_" + stem + "_r.png")
        return fname in allowed
    return True


def _store_optimize_png(raw_bytes, quantize_pal8=False):
    """Deterministic PNG optimization for --store builds.
    Zeroes invisible RGB where alpha == 0 (100% visually identical under alpha
    compositing) and optionally quantizes foliage sheets to 256-color indexed RGBA."""
    import numpy as np
    from PIL import Image

    im = Image.open(io.BytesIO(raw_bytes)).convert("RGBA")
    arr = np.array(im)
    arr[arr[:, :, 3] == 0, :3] = 0
    clean = Image.fromarray(arr, "RGBA")
    if quantize_pal8:
        out_im = clean.quantize(
            colors=256,
            method=Image.Quantize.FASTOCTREE,
            dither=Image.Dither.FLOYDSTEINBERG,
        )
    else:
        out_im = clean
    buf = io.BytesIO()
    out_im.save(buf, format="PNG", optimize=True, compress_level=9)
    opt = buf.getvalue()
    return opt if len(opt) < len(raw_bytes) else raw_bytes


def _store_mirror_patch(data):
    """Patch mirrorMode() to 'load' inside --store archives only."""
    txt = data.decode("utf-8")
    old = 'function mirrorMode() as string\n    return "sheets"'
    new = 'function mirrorMode() as string\n    return "load"'
    if old in txt:
        txt = txt.replace(old, new, 1)
    return txt.encode("utf-8")


# Dev tree stays `return false` (chatty sideload). The Store zip flips that
# one return so the gated [pyaw]/[turn2]/[yawcap]/cleaning prints go quiet.
RELEASE_MODE_FROM = "function releaseMode() as boolean\n    return false"
RELEASE_MODE_TO = "function releaseMode() as boolean\n    return true"


def _store_release_mode_patch(data):
    txt = data.decode("utf-8")
    if RELEASE_MODE_FROM not in txt:
        raise RuntimeError("source/release_mode.brs is missing the dev return false pin")
    return txt.replace(RELEASE_MODE_FROM, RELEASE_MODE_TO, 1).encode("utf-8")


def _store_manifest_patch(data):
    """Strip channel-only manifest keys from the Store zip (Roku Static Analysis
    Requirement 4.5): standalone screensavers must declare screensaver_title=
    and omit both title= and supports_input_launch=. Dev root manifest keeps them."""
    kept = []
    for line in data.decode("utf-8").splitlines():
        if line.startswith("supports_input_launch=") or line.startswith("title="):
            continue
        kept.append(line)
    out = "\n".join(kept)
    if not out.endswith("\n"):
        out += "\n"
    return out.encode("utf-8")


def collect_entries(root, sim_mode=False, store_mode=False, sim_species=None):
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
                    if store_mode and not _store_allowed_arc(arc):
                        continue
                    files.append((arc, full))
    notes = []
    if sim_mode:
        files = _sim_daytime_patch(files, notes)
        if sim_species:
            files = _sim_species_patch(files, notes, sim_species)
        if os.path.isfile(SIM_ENTRY_SRC):
            with open(SIM_ENTRY_SRC, "rb") as f:
                files.append((SIM_ENTRY_ZIP, f.read()))
            notes.append("added sim entry point " + SIM_ENTRY_ZIP)
    entries = []
    for arc, payload in files:
        if isinstance(payload, bytes):
            data = payload
        else:
            with open(payload, "rb") as f:
                data = f.read()
        if store_mode:
            if arc == "source/main.brs":
                data = _store_mirror_patch(data)
            elif arc == "source/release_mode.brs":
                data = _store_release_mode_patch(data)
            elif arc == "manifest":
                data = _store_manifest_patch(data)
            elif arc in STORE_PAL8_SCENERY:
                data = _store_optimize_png(data, quantize_pal8=True)
            elif arc.endswith(".png") and any(arc.startswith(p) for p in STORE_LOSSLESS_CLEAN_PREFIXES):
                data = _store_optimize_png(data, quantize_pal8=False)
        entries.append((arc, data))
    if store_mode:
        notes.append("store profile: %d starter species, load-time mirroring, pal8 foliage"
                     % len(STORE_STARTER_SPECIES))
    entries.sort(key=lambda e: e[0])
    return entries, notes


# Sim builds pin daytime so art review sees full colour and structure.
ENV_PATCH_ARC = "source/environment.brs"
ENV_PATCH_FROM = ("return { forceHour: -1.0, hoursPerSecond: 0.0 }")
ENV_PATCH_TO = ("return { forceHour: 12.0, hoursPerSecond: 0.0 }")


# SIM-ONLY single-species witness. The runtime draws each new species at random
# by weight every speciesDelay() (90-150 s), so a species the WebGL studio does
# not model at all (flame_angel is direct-2D only) can take many minutes to appear
# in a sim capture. speciesHeldOut() has exactly ONE runtime use - the addSpecies
# candidate filter (main.brs:423) - so pinning it to one file changes the spawn
# roster and nothing else. Never applied outside --sim.
SPECIES_PATCH_ARC = "source/fish_catalog.brs"
SPECIES_PATCH_FROM = ("function speciesHeldOut(file as string) as boolean\n"
                      "    held = []")


def _sim_species_patch(files, notes, name):
    patched = False
    out = []
    for arc, payload in files:
        if arc == SPECIES_PATCH_ARC:
            if isinstance(payload, bytes):
                data = payload.decode("utf-8")
            else:
                with open(payload, "rb") as f:
                    data = f.read().decode("utf-8")
            if SPECIES_PATCH_FROM not in data:
                raise SystemExit("sim-species: %s no longer carries the "
                                 "speciesHeldOut() roster hook - refusing to build a "
                                 "sim build that would silently show the wrong roster"
                                 % SPECIES_PATCH_ARC)
            data = data.replace(
                SPECIES_PATCH_FROM,
                SPECIES_PATCH_FROM + '\n    if file <> "%s" then return true' % name, 1)
            patched = True
            out.append((arc, data.encode("utf-8")))
        else:
            out.append((arc, payload))
    if not patched:
        raise SystemExit("sim-species: %s missing from the archive" % SPECIES_PATCH_ARC)
    notes.append("SIM-ONLY roster pinned to species '%s' "
                 "(not a shippable archive)" % name)
    return out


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


def check_store_size(nbytes, limit=STORE_MAX_BYTES):
    if nbytes > limit:
        return "Store archive %d B (%.2f MB) exceeds hard ceiling %d B (%.2f MB)" % (
            nbytes, nbytes / 1e6, limit, limit / 1e6
        )
    return None


def selftest_store(run_boot=False):
    """--store --selftest: verifies Store archive determinism, <= 3.9 MB ceiling,
    omitted _l/visitors/creatures contract, negative size-overflow control, and
    (with --boot) offline brs-node boot with zero missing-asset errors."""
    a, _ = collect_entries(ROOT, sim_mode=False, store_mode=True)
    b, _ = collect_entries(ROOT, sim_mode=False, store_mode=True)
    digests = []
    blobs = []
    for entries in (a, b, list(reversed(a))):
        buf = io.BytesIO()
        build_zip(entries, buf)
        blobs.append(buf.getvalue())
        digests.append(hashlib.md5(buf.getvalue()).hexdigest())
    names = [arc for arc, _ in a]
    errs = []
    if len(set(digests)) != 1:
        errs.append("Store builds are not byte-identical: %s" % digests)
    sz_err = check_store_size(len(blobs[0]))
    if sz_err:
        errs.append(sz_err)
    if any(n.startswith("images/visitors/") or n.startswith("images/creatures/") for n in names):
        errs.append("Store archive contains parked visitors/ or creatures/ assets")
    if any(n.startswith("images/fish/") and n.endswith("_l.png") for n in names):
        errs.append("Store archive contains pre-flipped _l.png sheets")
    with zipfile.ZipFile(io.BytesIO(blobs[0])) as zstore:
        man = zstore.read("manifest").decode("utf-8")
        rel = zstore.read("source/release_mode.brs").decode("utf-8")
    man_keys = {}
    for line in man.splitlines():
        if "=" in line:
            k, _, v = line.partition("=")
            man_keys[k] = v
    if "supports_input_launch" in man_keys:
        errs.append("Store manifest still contains supports_input_launch")
    if "title" in man_keys:
        errs.append("Store manifest still contains title= (violates Roku Static Analysis Req 4.5)")
    if "screensaver_title" not in man_keys:
        errs.append("Store manifest lost screensaver_title")
    if man_keys.get("screensaver_private") != "0":
        errs.append("Store manifest screensaver_private=%r (expected '0')" % man_keys.get("screensaver_private"))
    for req_arc in ("components/SettingsScene.xml", "components/SettingsScene.brs", "source/lib_sha256.brs"):
        if req_arc not in names:
            errs.append("Store archive missing required release file: %s" % req_arc)
    if "return true" not in rel or "return false" in rel:
        errs.append("Store releaseMode() was not flipped off the dev return")
    dev_rel = open(os.path.join(ROOT, "source", "release_mode.brs"), encoding="utf-8").read()
    if "return false" not in dev_rel or "return true" in dev_rel:
        errs.append("dev tree releaseMode() must stay return false")
    for stem in STORE_STARTER_SPECIES:
        for want in ("images/fish/%s_r.png" % stem, "images/fish/turn2_%s_r.png" % stem):
            if want not in names:
                errs.append("Store archive missing starter asset: %s" % want)
    # Negative control: synthetic overflow MUST be caught
    if check_store_size(STORE_MAX_BYTES + 1) is None:
        errs.append("negative control failed: size ceiling did not reject overflow")

    if run_boot and not errs:
        import subprocess
        import tempfile
        sim_entries, _ = collect_entries(ROOT, sim_mode=True, store_mode=True)
        with tempfile.TemporaryDirectory() as td:
            zpath = os.path.join(td, "aquarium-store-sim.zip")
            build_zip(sim_entries, zpath)
            try:
                r = subprocess.run(
                    ["npx", "-y", "brs-node", zpath, "-a", "60"],
                    cwd=ROOT, capture_output=True, text=True, timeout=45,
                )
                out = r.stdout + r.stderr
            except subprocess.TimeoutExpired as e:
                out = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or "")
                out += (e.stderr or b"").decode() if isinstance(e.stderr, bytes) else (e.stderr or "")
            booted = "[aquarium] v" in out
            crashed = "EXIT_BRIGHTSCRIPT_CRASH" in out or "No entry point" in out
            failed_loads = [ln for ln in out.splitlines() if "FAILED to load" in ln]
            if not booted or crashed or failed_loads:
                errs.append(
                    "Store offline brs-node boot failed (booted=%s crashed=%s failed_loads=%d): %s"
                    % (booted, crashed, len(failed_loads), out.strip()[-400:])
                )
            else:
                print("  [PASS] store offline brs-node boot: booted=True crashed=False failed_loads=0")

    if errs:
        print("selftest-store: FAIL")
        for e in errs:
            print("  -", e)
        raise SystemExit(1)
    print("selftest-store: PASS (%d entries, %d B / %.2f MB <= %.2f MB, 3 builds byte-identical, "
          "md5 %s, overflow negative control PASS)"
          % (len(a), len(blobs[0]), len(blobs[0]) / 1e6, STORE_MAX_BYTES / 1e6, digests[0]))
    raise SystemExit(0)


def main():
    sim_mode = "--sim" in sys.argv
    store_mode = "--store" in sys.argv
    # SIM-ONLY roster pin (see _sim_species_patch). Refused for any build that is
    # not --sim, so a pinned archive can never be mistaken for a shippable one.
    sim_species = None
    for arg in sys.argv[1:]:
        if arg.startswith("--sim-species="):
            sim_species = arg.split("=", 1)[1].strip()
    if sim_species and not sim_mode:
        raise SystemExit("--sim-species needs --sim: a roster-pinned archive is a "
                         "capture instrument, never a shippable package")
    bad, _ = preflight.check(ROOT, [("screensaver_private", "0")])
    bad += preflight.check_catalog(ROOT, preflight.DEFAULT_CATALOG,
                                   preflight.DEFAULT_FORBID, [])
    bad += preflight.check_brand_images(ROOT)
    if bad:
        print("PREFLIGHT FAIL — refusing to package:")
        for e in bad:
            print("  -", e)
        raise SystemExit(1)
    os.makedirs(DIST, exist_ok=True)
    entries, notes = collect_entries(ROOT, sim_mode=sim_mode, store_mode=store_mode,
                                     sim_species=sim_species)
    out_path = STORE_OUT if store_mode else OUT
    build_zip(entries, out_path)
    sz = os.path.getsize(out_path)
    if store_mode:
        sz_err = check_store_size(sz)
        if sz_err:
            print("STORE SIZE GATE FAIL:", sz_err)
            raise SystemExit(1)
    for note in notes:
        print(note)
    print("wrote", out_path, sz, "bytes")
    # Keep the local browser sim on the same build. It serves its own copy,
    # and a stale copy looks exactly like a regression (v0.21.2).
    # Only sync when --sim (non-store): a production/store build must not clobber
    # the full-fleet sim package.
    if sim_mode and not store_mode:
        web = os.path.join(ROOT, "tools", "sim", "web")
        if os.path.isdir(web):
            import shutil
            shutil.copyfile(out_path, os.path.join(web, "aquarium.zip"))
            print("synced tools/sim/web/aquarium.zip")
    with zipfile.ZipFile(out_path) as z:
        for n in z.namelist():
            print("  ", n)


if __name__ == "__main__":
    if "--selftest-deterministic" in sys.argv:
        selftest_deterministic()
    if "--store" in sys.argv and "--selftest" in sys.argv:
        selftest_store(run_boot=("--boot" in sys.argv))
    main()
