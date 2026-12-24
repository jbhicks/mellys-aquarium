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

# V-47 standing Store headroom floor. The number is a human decision, not a taste call:
# docs/APPROVALS.md row 54 records the 2026-12-02 queue-walk word "KEEP BUDGETING THE STORE
# ROUTE. Headroom becomes a standing gate printed every build", and the same walk set the stop
# line at 200 KiB ("stop the build below 200 KiB", VERIFY-47 follow-up). An earlier autonomous
# choice of 256 KiB is superseded by that word.
# Why 200 KiB is a real number and not a rounding: measured on build 46, headroom is 317,306 B
# (310 KiB) while the largest single asset in the Store archive is bg_reef.png at 818 KiB and the
# sand floor is 385 KiB -- so today's whole margin is already smaller than one sand floor. 200 KiB
# leaves room for roughly one more fish sheet (~260 KiB is already over it) and stops the build
# before a lossless addition can be baked and discovered too late.
STORE_HEADROOM_MIN_BYTES = 200 * 1024

# Recorded Store archive baseline from V-47 (docs/APPROVALS.md row 54,
# measured 2026-12-02 pre-99a6d62: 3,584,335 B, headroom 315,665 B).
STORE_BASELINE_BYTES = 3_584_335

STORE_CATEGORIES = (
    "starter-fish",
    "scenery",
    "code/components",
    "branding/meta",
)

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
            allowed.add("bank_" + stem + "_r.png")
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
    txt = data.decode("utf-8").replace("\r\n", "\n")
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


def store_headroom_metrics(
    nbytes,
    limit=STORE_MAX_BYTES,
    min_headroom=STORE_HEADROOM_MIN_BYTES,
    baseline=STORE_BASELINE_BYTES,
):
    """Return exact Store archive size, ceiling, headroom floor, and baseline delta."""
    headroom = limit - nbytes
    delta = nbytes - baseline
    return {
        "bytes": nbytes,
        "limit_bytes": limit,
        "headroom_bytes": headroom,
        "headroom_kib": headroom / 1024.0,
        "min_headroom_bytes": min_headroom,
        "min_headroom_kib": min_headroom / 1024.0,
        "baseline_bytes": baseline,
        "delta_vs_baseline_bytes": delta,
        "ok_ceiling": nbytes <= limit,
        "ok_headroom": headroom >= min_headroom,
    }


def format_store_headroom_line(
    nbytes,
    limit=STORE_MAX_BYTES,
    min_headroom=STORE_HEADROOM_MIN_BYTES,
    baseline=STORE_BASELINE_BYTES,
):
    """One-line V-47 standing Store headroom summary printed on every --store build."""
    m = store_headroom_metrics(
        nbytes, limit=limit, min_headroom=min_headroom, baseline=baseline
    )
    status = "PASS" if (m["ok_ceiling"] and m["ok_headroom"]) else "FAIL"
    return (
        "store-headroom [%s]: %d B (%.2f MB) / %d B ceiling | "
        "headroom %d B (%.1f KiB) vs %d B (%.1f KiB) floor | "
        "delta vs V-47 baseline (%d B): %+d B"
        % (
            status,
            m["bytes"],
            m["bytes"] / 1e6,
            m["limit_bytes"],
            m["headroom_bytes"],
            m["headroom_kib"],
            m["min_headroom_bytes"],
            m["min_headroom_kib"],
            m["baseline_bytes"],
            m["delta_vs_baseline_bytes"],
        )
    )


def check_store_size(
    nbytes, limit=STORE_MAX_BYTES, min_headroom=STORE_HEADROOM_MIN_BYTES
):
    """Enforce both the 3.90 MB hard ceiling and the V-47 standing headroom floor."""
    if nbytes > limit:
        return "Store archive %d B (%.2f MB) exceeds hard ceiling %d B (%.2f MB)" % (
            nbytes, nbytes / 1e6, limit, limit / 1e6
        )
    headroom = limit - nbytes
    if headroom < min_headroom:
        return (
            "Store archive %d B (%.2f MB) leaves %d B (%.1f KiB) headroom, "
            "below V-47 standing floor %d B (%.1f KiB)"
            % (
                nbytes,
                nbytes / 1e6,
                headroom,
                headroom / 1024.0,
                min_headroom,
                min_headroom / 1024.0,
            )
        )
    return None


def _store_category(arc):
    if arc.startswith("images/fish/"):
        return "starter-fish"
    if arc.startswith("images/scenery/"):
        return "scenery"
    if arc.startswith("source/") or arc.startswith("components/"):
        return "code/components"
    return "branding/meta"


def _build_zip_bytes(entries):
    buf = io.BytesIO()
    build_zip(entries, buf)
    return buf.getvalue()


def _prepare_store_payload(arc, raw_bytes):
    """Apply the exact same deterministic PNG transform a --store build uses."""
    if arc in STORE_PAL8_SCENERY:
        return _store_optimize_png(raw_bytes, quantize_pal8=True)
    if arc.endswith(".png") and (
        any(arc.startswith(p) for p in STORE_LOSSLESS_CLEAN_PREFIXES)
        or arc.startswith("images/visitors/")
        or arc.startswith("images/creatures/")
        or arc.startswith("proposed/")
    ):
        return _store_optimize_png(raw_bytes, quantize_pal8=False)
    return raw_bytes


def analyze_store_budget(root=ROOT):
    """Build the Store zip in memory and compute exact per-category byte breakdown."""
    entries, _ = collect_entries(root, sim_mode=False, store_mode=True)
    blob = _build_zip_bytes(entries)
    total_zip = len(blob)
    cats = {
        c: {"count": 0, "raw_bytes": 0, "compressed_bytes": 0, "entries": []}
        for c in STORE_CATEGORIES
    }
    entry_sizes = {}
    comp_sum = 0
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        for info in z.infolist():
            cat = _store_category(info.filename)
            cats[cat]["count"] += 1
            cats[cat]["raw_bytes"] += info.file_size
            cats[cat]["compressed_bytes"] += info.compress_size
            cats[cat]["entries"].append((info.filename, info.compress_size, info.file_size))
            entry_sizes[info.filename] = {
                "category": cat,
                "raw_bytes": info.file_size,
                "compressed_bytes": info.compress_size,
            }
            comp_sum += info.compress_size
    for c in STORE_CATEGORIES:
        cats[c]["pct_of_zip"] = (100.0 * cats[c]["compressed_bytes"] / total_zip) if total_zip else 0.0
        cats[c]["entries"].sort(key=lambda item: (-item[1], item[0]))
    return {
        "entries": entries,
        "zip_bytes": total_zip,
        "md5": hashlib.md5(blob).hexdigest(),
        "headroom": store_headroom_metrics(total_zip),
        "categories": cats,
        "zip_overhead_bytes": total_zip - comp_sum,
        "entry_sizes": entry_sizes,
    }


def _pricing_verdict(projected_zip, limit=STORE_MAX_BYTES, min_headroom=STORE_HEADROOM_MIN_BYTES):
    headroom = limit - projected_zip
    if projected_zip > limit:
        return "EXCEEDS CEILING (+%d B over %d B limit)" % (projected_zip - limit, limit)
    if headroom < min_headroom:
        return "BREACHES HEADROOM FLOOR (-%d B below %d B floor)" % (min_headroom - headroom, min_headroom)
    return "FITS (%d B / %.1f KiB headroom remaining)" % (headroom, headroom / 1024.0)


def _apply_entry_updates(base_entries, updates):
    merged = dict(base_entries)
    for arc, payload in updates:
        merged[arc] = payload
    return sorted(merged.items(), key=lambda e: e[0])


def _resolve_price_path(raw_path, root=ROOT):
    candidates = [raw_path]
    if not os.path.isabs(raw_path):
        candidates.append(os.path.join(root, raw_path))
    for cand in candidates:
        if os.path.isfile(cand):
            full = os.path.abspath(cand)
            root_abs = os.path.abspath(root)
            try:
                rel = os.path.relpath(full, root_abs)
            except ValueError:
                rel = None
            if rel and not rel.startswith("..") and not os.path.isabs(rel):
                arc = rel.replace(os.sep, "/")
            else:
                arc = "proposed/" + os.path.basename(full)
            return full, arc
    raise FileNotFoundError("cannot price missing file: %s" % raw_path)


def _resolve_species_files(stem, root=ROOT):
    clean = stem.strip()
    if clean.endswith("_r.png"):
        clean = clean[:-len("_r.png")]
    elif clean.endswith(".png"):
        clean = clean[:-len(".png")]
    swim_arc = "images/fish/%s_r.png" % clean
    swim_full = os.path.join(root, swim_arc.replace("/", os.sep))
    if not os.path.isfile(swim_full):
        fish_dir = os.path.join(root, "images", "fish")
        known = []
        if os.path.isdir(fish_dir):
            for fn in sorted(os.listdir(fish_dir)):
                if fn.endswith("_r.png") and not fn.startswith("turn"):
                    known.append(fn[:-len("_r.png")])
        raise FileNotFoundError(
            "unknown species stem %r (missing %s); known stems: %s"
            % (stem, swim_arc, ", ".join(known))
        )
    files = [(swim_full, swim_arc)]
    turn2_arc = "images/fish/turn2_%s_r.png" % clean
    turn2_full = os.path.join(root, turn2_arc.replace("/", os.sep))
    if os.path.isfile(turn2_full):
        files.append((turn2_full, turn2_arc))
    # bank sidecars (bankArtFor, FM02-RT2 / V-81): Store builds use load-time
    # mirroring (mirrorMode() == "load") and bundle only _r.png, matching turn2.
    bank_arc = "images/fish/bank_%s_r.png" % clean
    bank_full = os.path.join(root, bank_arc.replace("/", os.sep))
    if os.path.isfile(bank_full):
        files.append((bank_full, bank_arc))
    return clean, files


def price_store_additions(root=ROOT, paths=None, species_stems=None, base=None):
    """Price proposed lossless files or fish species against current Store headroom.

    Rebuilds the canonical zip in memory for exact compressed byte deltas
    (including PNG alpha-zero optimization and ZIP header overhead). Writes nothing.
    """
    budget = base if base is not None else analyze_store_budget(root)
    base_entries = budget["entries"]
    base_map = dict(base_entries)
    base_zip = budget["zip_bytes"]

    units = []
    for p in paths or []:
        full, arc = _resolve_price_path(p, root=root)
        units.append((arc, [(full, arc)], None))
    for stem in species_stems or []:
        clean, files = _resolve_species_files(stem, root=root)
        units.append(("species:%s" % clean, files, clean))

    items = []
    combined_updates = []
    for label, file_specs, species_stem in units:
        updates = []
        file_rows = []
        all_existing = True
        for full, arc in file_specs:
            with open(full, "rb") as fh:
                raw = fh.read()
            payload = _prepare_store_payload(arc, raw)
            existed = arc in base_map
            if not existed:
                all_existing = False
            updates.append((arc, payload))
            file_rows.append({
                "arc": arc,
                "source_path": full,
                "raw_bytes": len(raw),
                "store_payload_bytes": len(payload),
                "existed": existed,
            })
        combined_updates.extend(updates)
        merged = _apply_entry_updates(base_entries, updates)
        new_blob = _build_zip_bytes(merged)
        new_zip = len(new_blob)
        delta = new_zip - base_zip
        new_headroom = STORE_MAX_BYTES - new_zip
        if species_stem and species_stem in STORE_STARTER_SPECIES and delta == 0:
            mode = "already-bundled"
        elif all_existing:
            mode = "replace"
        else:
            mode = "add"
        items.append({
            "label": label,
            "mode": mode,
            "files": file_rows,
            "raw_bytes": sum(r["raw_bytes"] for r in file_rows),
            "store_payload_bytes": sum(r["store_payload_bytes"] for r in file_rows),
            "delta_zip_bytes": delta,
            "projected_zip_bytes": new_zip,
            "projected_headroom_bytes": new_headroom,
            "projected_headroom_kib": new_headroom / 1024.0,
            "fits_ceiling": new_zip <= STORE_MAX_BYTES,
            "fits_floor": new_headroom >= STORE_HEADROOM_MIN_BYTES,
            "verdict": _pricing_verdict(new_zip),
        })

    combined = None
    if combined_updates:
        merged_all = _apply_entry_updates(base_entries, combined_updates)
        all_zip = len(_build_zip_bytes(merged_all))
        all_headroom = STORE_MAX_BYTES - all_zip
        combined = {
            "delta_zip_bytes": all_zip - base_zip,
            "projected_zip_bytes": all_zip,
            "projected_headroom_bytes": all_headroom,
            "projected_headroom_kib": all_headroom / 1024.0,
            "fits_ceiling": all_zip <= STORE_MAX_BYTES,
            "fits_floor": all_headroom >= STORE_HEADROOM_MIN_BYTES,
            "verdict": _pricing_verdict(all_zip),
        }

    return {
        "budget": budget,
        "items": items,
        "combined": combined,
    }


def print_store_budget(root=ROOT, paths=None, species_stems=None, as_json=False):
    """CLI handler for --store-budget / --price / --price-species (read-only)."""
    import json

    try:
        priced = price_store_additions(root=root, paths=paths, species_stems=species_stems)
    except FileNotFoundError as exc:
        print("STORE BUDGET ERROR:", exc, file=sys.stderr)
        raise SystemExit(1)

    budget = priced["budget"]
    hm = budget["headroom"]
    sz_err = check_store_size(budget["zip_bytes"])

    if as_json:
        out = {
            "zip_bytes": budget["zip_bytes"],
            "md5": budget["md5"],
            "headroom": hm,
            "zip_overhead_bytes": budget["zip_overhead_bytes"],
            "categories": {
                c: {
                    "count": budget["categories"][c]["count"],
                    "raw_bytes": budget["categories"][c]["raw_bytes"],
                    "compressed_bytes": budget["categories"][c]["compressed_bytes"],
                    "pct_of_zip": round(budget["categories"][c]["pct_of_zip"], 2),
                }
                for c in STORE_CATEGORIES
            },
            "priced_items": priced["items"],
            "combined": priced["combined"],
            "gate_error": sz_err,
        }
        print(json.dumps(out, indent=2))
        raise SystemExit(0 if sz_err is None else 1)

    print(format_store_headroom_line(budget["zip_bytes"]))
    print("Store archive md5: %s (%d entries)" % (budget["md5"], len(budget["entries"])))
    print("")
    print("Category breakdown (compressed bytes inside dist/aquarium-store.zip):")
    print("  %-18s %6s %11s %11s %9s %7s" % ("category", "files", "payload B", "zip B", "zip KiB", "% zip"))
    print("  " + "-" * 68)
    total_files = 0
    total_raw = 0
    for c in STORE_CATEGORIES:
        row = budget["categories"][c]
        total_files += row["count"]
        total_raw += row["raw_bytes"]
        print(
            "  %-18s %6d %11d %11d %9.1f %6.1f%%"
            % (
                c,
                row["count"],
                row["raw_bytes"],
                row["compressed_bytes"],
                row["compressed_bytes"] / 1024.0,
                row["pct_of_zip"],
            )
        )
    ov = budget["zip_overhead_bytes"]
    print(
        "  %-18s %6s %11s %11d %9.1f %6.1f%%"
        % ("zip-overhead", "-", "-", ov, ov / 1024.0, 100.0 * ov / budget["zip_bytes"])
    )
    print("  " + "-" * 68)
    print(
        "  %-18s %6d %11d %11d %9.1f %6.1f%%"
        % ("TOTAL", total_files, total_raw, budget["zip_bytes"], budget["zip_bytes"] / 1024.0, 100.0)
    )
    print("")
    print(
        "Remaining budget before %d B (%.1f KiB) standing floor: %+d B (%+.1f KiB)"
        % (
            STORE_HEADROOM_MIN_BYTES,
            STORE_HEADROOM_MIN_BYTES / 1024.0,
            hm["headroom_bytes"] - STORE_HEADROOM_MIN_BYTES,
            (hm["headroom_bytes"] - STORE_HEADROOM_MIN_BYTES) / 1024.0,
        )
    )

    if priced["items"]:
        print("")
        print("Proposed asset pricing (exact in-memory --store zip delta):")
        for item in priced["items"]:
            print(
                "  * %s [%s]: %+d B (%+.1f KiB) zip delta "
                "(raw %d B -> store payload %d B)"
                % (
                    item["label"],
                    item["mode"],
                    item["delta_zip_bytes"],
                    item["delta_zip_bytes"] / 1024.0,
                    item["raw_bytes"],
                    item["store_payload_bytes"],
                )
            )
            for fr in item["files"]:
                if len(item["files"]) > 1:
                    print(
                        "      - %s (raw %d B -> store payload %d B)"
                        % (fr["arc"], fr["raw_bytes"], fr["store_payload_bytes"])
                    )
            print(
                "      projected: %d B (%.2f MB) | headroom: %d B (%.1f KiB) | %s"
                % (
                    item["projected_zip_bytes"],
                    item["projected_zip_bytes"] / 1e6,
                    item["projected_headroom_bytes"],
                    item["projected_headroom_kib"],
                    item["verdict"],
                )
            )
        if len(priced["items"]) > 1 and priced["combined"] is not None:
            comb = priced["combined"]
            print(
                "  => COMBINED (%d items): %+d B (%+.1f KiB) | projected %d B (%.2f MB) | "
                "headroom %d B (%.1f KiB) | %s"
                % (
                    len(priced["items"]),
                    comb["delta_zip_bytes"],
                    comb["delta_zip_bytes"] / 1024.0,
                    comb["projected_zip_bytes"],
                    comb["projected_zip_bytes"] / 1e6,
                    comb["projected_headroom_bytes"],
                    comb["projected_headroom_kib"],
                    comb["verdict"],
                )
            )

    if sz_err:
        print("STORE SIZE GATE FAIL:", sz_err)
        raise SystemExit(1)
    raise SystemExit(0)


def selftest_store(run_boot=False):
    """--store --selftest: verifies Store archive determinism, <= 3.9 MB ceiling,
    V-47 standing headroom floor, omitted _l/visitors/creatures contract, negative
    size-overflow and headroom-floor-breach controls, pricing sanity, and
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
    zip_len = len(blobs[0])
    print(format_store_headroom_line(zip_len))
    errs = []
    if len(set(digests)) != 1:
        errs.append("Store builds are not byte-identical: %s" % digests)
    sz_err = check_store_size(zip_len)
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
        bank_want = "images/fish/bank_%s_r.png" % stem
        if os.path.isfile(os.path.join(ROOT, bank_want)) and bank_want not in names:
            errs.append("Store archive missing starter bank asset: %s" % bank_want)

    # Negative control 1: synthetic > STORE_MAX_BYTES overflow MUST be caught
    over_err = check_store_size(STORE_MAX_BYTES + 1)
    if over_err is None or "exceeds hard ceiling" not in over_err:
        errs.append("negative control 1 failed: size ceiling did not reject overflow (got=%r)" % (over_err,))

    # Negative control 2 (V-47): breaching STORE_HEADROOM_MIN_BYTES while still
    # <= STORE_MAX_BYTES MUST fail loudly, while sitting right on the floor passes.
    breach_sz = STORE_MAX_BYTES - STORE_HEADROOM_MIN_BYTES + 1
    if breach_sz > STORE_MAX_BYTES:
        errs.append("negative control 2 invalid: breach_sz exceeds STORE_MAX_BYTES")
    else:
        breach_err = check_store_size(breach_sz)
        if breach_err is None or "headroom" not in breach_err.lower() or "exceeds hard ceiling" in breach_err:
            errs.append(
                "negative control 2 failed: headroom floor did not reject %d B <= %d B (got=%r)"
                % (breach_sz, STORE_MAX_BYTES, breach_err)
            )
    at_floor_sz = STORE_MAX_BYTES - STORE_HEADROOM_MIN_BYTES
    floor_err = check_store_size(at_floor_sz)
    if floor_err is not None:
        errs.append("boundary control failed: exact floor %d B rejected (%s)" % (at_floor_sz, floor_err))

    # Budget accounting & pricing sanity (exact sum match + non-starter species pricing)
    budget = analyze_store_budget(ROOT)
    cat_sum = sum(budget["categories"][c]["compressed_bytes"] for c in STORE_CATEGORIES)
    if budget["zip_bytes"] != zip_len or (cat_sum + budget["zip_overhead_bytes"]) != zip_len:
        errs.append(
            "budget breakdown sum mismatch: zip=%d vs cats=%d + overhead=%d"
            % (zip_len, cat_sum, budget["zip_overhead_bytes"])
        )
    sample_price = price_store_additions(ROOT, species_stems=["achilles_tang"], base=budget)
    if len(sample_price["items"]) != 1 or sample_price["items"][0]["delta_zip_bytes"] <= 0:
        errs.append("pricing control failed for non-starter species achilles_tang: %r" % (sample_price["items"],))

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
    hm = store_headroom_metrics(zip_len)
    print(
        "selftest-store: PASS (%d entries, %d B / %.2f MB <= %.2f MB, "
        "headroom %d B / %.1f KiB >= %.1f KiB floor, %+d B vs V-47, "
        "3 builds byte-identical, md5 %s, overflow + headroom-floor negative controls PASS)"
        % (
            len(a),
            zip_len,
            zip_len / 1e6,
            STORE_MAX_BYTES / 1e6,
            hm["headroom_bytes"],
            hm["headroom_kib"],
            hm["min_headroom_kib"],
            hm["delta_vs_baseline_bytes"],
            digests[0],
        )
    )
    raise SystemExit(0)


def _parse_cli_args(argv):
    import argparse

    ap = argparse.ArgumentParser(
        description="Package Aquarium channel zips (--store for <=3.90 MB Roku Store profile, --store-budget for V-47 pricing)."
    )
    ap.add_argument("--sim", action="store_true", help="Build browser/brs-node sim package.")
    ap.add_argument("--store", action="store_true", help="Build Roku Store <= 3.90 MB starter package.")
    ap.add_argument("--sim-species", default=None, help="SIM-ONLY roster pin to one species.")
    ap.add_argument("--selftest-deterministic", action="store_true", help="Verify byte-identical deterministic packaging.")
    ap.add_argument("--selftest", action="store_true", help="With --store, run Store archive selftests.")
    ap.add_argument("--boot", action="store_true", help="With --store --selftest, also run offline brs-node boot.")
    ap.add_argument("--store-budget", action="store_true", help="Print V-47 Store headroom & per-category byte breakdown (read-only).")
    ap.add_argument(
        "--price",
        nargs="+",
        action="append",
        default=[],
        metavar="PATH",
        help="Price one or more proposed asset file(s) against remaining Store headroom (implies --store-budget).",
    )
    ap.add_argument(
        "--price-species",
        nargs="+",
        action="append",
        default=[],
        metavar="STEM",
        help="Price one or more catalog species stems against remaining Store headroom (implies --store-budget).",
    )
    ap.add_argument("--json", action="store_true", help="With --store-budget, emit machine-readable JSON.")
    return ap.parse_args(argv)


def main(args=None):
    if args is None:
        args = _parse_cli_args(sys.argv[1:])
    sim_mode = args.sim
    store_mode = args.store
    # SIM-ONLY roster pin (see _sim_species_patch). Refused for any build that is
    # not --sim, so a pinned archive can never be mistaken for a shippable one.
    sim_species = args.sim_species.strip() if args.sim_species else None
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
        print(format_store_headroom_line(sz))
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
    _args = _parse_cli_args(sys.argv[1:])
    if _args.selftest_deterministic:
        selftest_deterministic()
    if _args.store_budget or _args.price or _args.price_species:
        _flat_paths = [p for group in _args.price for p in group]
        _flat_species = [s for group in _args.price_species for s in group]
        print_store_budget(ROOT, paths=_flat_paths, species_stems=_flat_species, as_json=_args.json)
    if _args.store and _args.selftest:
        selftest_store(run_boot=_args.boot)
    main(_args)
