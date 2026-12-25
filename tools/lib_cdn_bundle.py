#!/usr/bin/env python3
"""lib_cdn_bundle.py - Deterministic LIB-01 / REL-02 HTTPS CDN Bundle Builder & Verifier.

Builds a static-host-ready directory (suitable for GitHub Releases, Cloudflare R2,
S3, or any static HTTPS bucket) containing `library.json` (schema "lib-01") and
the checksum-verified fish sprite sheets for Aquarium's `cachefs:/aquarium/lib/`
downloader (`source/lib_boot.brs` + `source/lib_fetch.brs`).

Profiles:
  store-delta (default):
      Exports the 17 non-starter catalog species (`_r.png` + `turn2_*_r.png` only,
      matching `package.py --store`'s `mirrorMode() = "load"` contract), with
      deterministic lossless clean-alpha PNG optimization and recomputed exact
      `disk_bytes`, `sha256`, and `adler32` digests.
  full-fish:
      Exports all 24 catalog species and all sheets from `lib_manifest_build.py`.

Usage:
  python tools/lib_cdn_bundle.py --out-dir dist/cdn-lib [--profile store-delta|full-fish]
  python tools/lib_cdn_bundle.py --verify dist/cdn-lib
  python tools/lib_cdn_bundle.py --selftest
"""
import argparse
import copy
import hashlib
import json
import os
import shutil
import sys
import tempfile
import zlib

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS_DIR)
PILOT_DIR = os.path.join(TOOLS_DIR, "webgl", "pilot")
for _p in (TOOLS_DIR, PILOT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import lib_manifest_build as LMB  # noqa: E402
import package  # noqa: E402
import provenance_audit  # noqa: E402
from frames_law import runtime_frames  # noqa: E402

PROFILES = ("store-delta", "full-fish")

# Measured store-delta pin (remeasured 2026-12-25 after direct-2D halo/swim realism + cleaner tone pass):
# 17 non-starter species × (_r + turn2_*_r + bank_*_r) = 47 sheets (17 swim + 17 turn2 + 13 bank).
# Hard-pin the *source* sheet bytes (git blobs, no Pillow re-encode) so CDN budget / sheet growth
# reddens QUICK on every host. The optimized shipping totals below are Linux-canonical only:
# Pillow optimize=True is host-dependent; mismatch on the optimize pin with a green source pin
# is ATTENTION, never a RED.
STORE_DELTA_PIN_SPECIES = 17
STORE_DELTA_PIN_FILES = 47
STORE_DELTA_PIN_SOURCE_BYTES = 3_076_660  # raw store-delta sheet bytes
STORE_DELTA_PIN_SOURCE_SHA12 = "6038234f2912"  # sha12 of sorted (path, sha256(raw))
STORE_DELTA_PIN_BYTES = 2_978_276  # Linux Pillow optimize=True; 2.84 MiB shipped
STORE_DELTA_PIN_MANIFEST_SHA12 = "a49375cc640a"  # Linux optimized library.json


def _hashes_bytes(data):
    sha = hashlib.sha256(data).hexdigest()
    adler = format(zlib.adler32(data) & 0xFFFFFFFF, "08x")
    return sha, adler


def source_sheets_fingerprint(files_map):
    """Host-independent fingerprint of store-delta sheet inputs (no library.json).

    Hashes sorted (posix path, sha256(raw bytes)) so a silent sheet replace
    reddens without depending on Pillow/zlib PNG re-encode output.
    Returns (total_bytes, sha12).
    """
    total = 0
    parts = []
    for rel in sorted(k for k in files_map if k != "library.json"):
        data = files_map[rel]
        total += len(data)
        parts.append(rel.encode("utf-8") + b"\0" + hashlib.sha256(data).digest())
    return total, hashlib.sha256(b"".join(parts)).hexdigest()[:12]


def _sheet_included(stem, sheet_key, rel_file, profile):
    if profile == "full-fish":
        return True
    # store-delta: omit the 7 starter species already embedded in dist/aquarium-store.zip,
    # and ship _r.png + turn2_*_r.png + bank_*_r.png because --store uses load-time mirroring.
    if stem in package.STORE_STARTER_SPECIES:
        return False
    fname = os.path.basename(rel_file)
    return fname in (f"{stem}_r.png", f"turn2_{stem}_r.png", f"bank_{stem}_r.png")


def build_bundle_in_memory(profile="store-delta", optimize_png=True):
    """Build deterministic CDN bundle files in memory.

    Returns (manifest_dict, files_map) where files_map maps relative POSIX path
    (including 'library.json') -> exact bytes.
    """
    if profile not in PROFILES:
        raise ValueError("unknown profile %r (expected one of %s)" % (profile, PROFILES))

    base_manifest = LMB.build_lib_manifest()
    cdn_manifest = copy.deepcopy(base_manifest)
    # CDN bundle serves fish art; keep scenery/creatures embedded in the package.
    cdn_manifest["scenery"] = {"decoded_bytes": base_manifest["scenery"]["decoded_bytes"], "disk_bytes": 0, "assets": {}}
    cdn_manifest["creatures"] = {"decoded_bytes": base_manifest["creatures"]["decoded_bytes"], "disk_bytes": 0, "colonies_count": base_manifest["creatures"]["colonies_count"], "assets": {}}

    files_map = {}
    exported_fish = {}
    exported_bytes = 0
    exported_count = 0

    for stem in sorted(base_manifest["fish"].keys()):
        fentry = copy.deepcopy(base_manifest["fish"][stem])
        kept_sheets = {}
        for sk in sorted(fentry.get("sheets", {}).keys()):
            sinfo = fentry["sheets"][sk]
            rel_file = sinfo["file"]
            if not _sheet_included(stem, sk, rel_file, profile):
                continue
            src_abs = os.path.join(ROOT, rel_file.replace("/", os.sep))
            if not os.path.isfile(src_abs):
                raise FileNotFoundError("Missing source fish sheet: %s" % rel_file)
            raw = open(src_abs, "rb").read()
            if optimize_png and profile == "store-delta":
                payload = package._store_optimize_png(raw, quantize_pal8=False)
            else:
                payload = raw
            sha, adler = _hashes_bytes(payload)
            kept_sheets[sk] = {
                "file": rel_file,
                "disk_bytes": len(payload),
                "sha256": sha,
                "adler32": adler,
            }
            files_map[rel_file] = payload
            exported_bytes += len(payload)
            exported_count += 1
        if kept_sheets:
            fentry["sheets"] = kept_sheets
            exported_fish[stem] = fentry

    cdn_manifest["fish"] = exported_fish

    # Recompute tier lists strictly for exported species while retaining full RAM summary.
    tiers = {"low": [], "medium": [], "high": []}
    for stem in sorted(exported_fish.keys()):
        tiers[exported_fish[stem]["tier"]].append(stem)
    cdn_manifest["ram_tiers"]["species_by_tier"] = tiers
    cdn_manifest["ram_tiers"]["tier_counts"] = {k: len(v) for k, v in tiers.items()}

    cdn_manifest["cdn"] = {
        "profile": profile,
        "mirror_mode": "load" if profile == "store-delta" else "sheets",
        "starter_species": sorted(package.STORE_STARTER_SPECIES),
        "cdn_species": sorted(exported_fish.keys()),
        "species_count": len(exported_fish),
        "file_count": exported_count,
        "total_bytes": exported_bytes,
        "total_mib": round(exported_bytes / (1024 * 1024), 2),
        "lossless_clean_alpha": bool(optimize_png and profile == "store-delta"),
    }

    manifest_bytes = (json.dumps(cdn_manifest, indent=2, sort_keys=True) + "\n").encode("utf-8")
    files_map["library.json"] = manifest_bytes
    return cdn_manifest, files_map


def write_bundle(out_dir, profile="store-delta", optimize_png=True):
    """Write a clean, deterministic CDN bundle directory."""
    manifest, files_map = build_bundle_in_memory(profile=profile, optimize_png=optimize_png)
    if os.path.exists(out_dir):
        shutil.rmtree(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    for rel in sorted(files_map.keys()):
        dst = os.path.join(out_dir, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(files_map[rel])
    return manifest, files_map


def verify_bundle(bundle_dir):
    """Verify an on-disk CDN bundle directory against schema, digests, RAM, and provenance."""
    errs = []
    man_path = os.path.join(bundle_dir, "library.json")
    if not os.path.isfile(man_path):
        return ["missing library.json in %s" % bundle_dir], None

    try:
        manifest = json.load(open(man_path, "r", encoding="utf-8"))
    except Exception as exc:
        return ["invalid library.json: %s" % exc], None

    # 1. Schema & frame-count contract
    if manifest.get("schema") != "lib-01" or manifest.get("version") != "1.0":
        errs.append("invalid schema/version: %r / %r" % (manifest.get("schema"), manifest.get("version")))
    want_frames = runtime_frames()
    got_frames = manifest.get("engine_laws", {}).get("swim_frames")
    if got_frames != want_frames:
        errs.append("swim_frames mismatch: manifest=%r runtime=%d" % (got_frames, want_frames))

    # 2. Every manifest entry exists, matches exact size, sha256, and adler32
    referenced = {"library.json"}
    total_bytes = 0
    file_count = 0
    for stem, fentry in sorted(manifest.get("fish", {}).items()):
        # Provenance check per exported species
        prov = provenance_audit.FISH_PROVENANCE.get(stem)
        if not prov:
            errs.append("uncredited species in CDN bundle: %s" % stem)
        elif prov["license"] in provenance_audit.FORBIDDEN_ACTIVE_LICENSES:
            errs.append("forbidden license %s on CDN species %s" % (prov["license"], stem))

        if fentry.get("swim_frames") != want_frames:
            errs.append("species %s swim_frames=%r != runtime %d" % (stem, fentry.get("swim_frames"), want_frames))

        for sk, sdata in sorted(fentry.get("sheets", {}).items()):
            rel = sdata.get("file", "")
            referenced.add(rel)
            fpath = os.path.join(bundle_dir, rel.replace("/", os.sep))
            if not os.path.isfile(fpath):
                errs.append("missing CDN asset: %s" % rel)
                continue
            raw = open(fpath, "rb").read()
            if len(raw) != sdata.get("disk_bytes"):
                errs.append("size mismatch for %s: disk=%d manifest=%r" % (rel, len(raw), sdata.get("disk_bytes")))
            sha, adler = _hashes_bytes(raw)
            if sha != sdata.get("sha256"):
                errs.append("SHA256 mismatch for %s: %s != %s" % (rel, sha, sdata.get("sha256")))
            if adler != sdata.get("adler32"):
                errs.append("ADLER32 mismatch for %s: %s != %s" % (rel, adler, sdata.get("adler32")))
            total_bytes += len(raw)
            file_count += 1

    # 3. Zero stray/unreferenced files in bundle_dir
    on_disk = set()
    for dp, _, names in os.walk(bundle_dir):
        for n in names:
            rel = os.path.relpath(os.path.join(dp, n), bundle_dir).replace(os.sep, "/")
            on_disk.add(rel)
    stray = sorted(on_disk - referenced)
    if stray:
        errs.append("stray unreferenced file(s) in CDN bundle: %s" % ", ".join(stray[:5]))

    # 4. CDN metadata totals match disk
    cdn_meta = manifest.get("cdn", {})
    if cdn_meta:
        if cdn_meta.get("file_count") != file_count:
            errs.append("cdn.file_count=%r != verified %d" % (cdn_meta.get("file_count"), file_count))
        if cdn_meta.get("total_bytes") != total_bytes:
            errs.append("cdn.total_bytes=%r != verified %d" % (cdn_meta.get("total_bytes"), total_bytes))

    # 5. RAM budget contract still valid
    top7 = sorted(manifest.get("fish", {}).values(), key=lambda x: x.get("total_active_bytes", 0), reverse=True)[:7]
    top7_bytes = sum(x.get("total_active_bytes", 0) for x in top7)
    if top7_bytes > LMB.ROKU_ART_BUDGET_BYTES:
        errs.append("CDN roster top-7 RAM overflow: %d > %d" % (top7_bytes, LMB.ROKU_ART_BUDGET_BYTES))

    return errs, manifest


def check_store_delta_source_pin(species_count, file_count, source_bytes, source_sha12,
                                 label="store-delta-source"):
    """Assert host-independent source sheet pin. Returns error strings."""
    errors = []
    if species_count != STORE_DELTA_PIN_SPECIES:
        errors.append(
            "%s: species_count=%r (pin %d)"
            % (label, species_count, STORE_DELTA_PIN_SPECIES)
        )
    if file_count != STORE_DELTA_PIN_FILES:
        errors.append(
            "%s: file_count=%r (pin %d)"
            % (label, file_count, STORE_DELTA_PIN_FILES)
        )
    if source_bytes != STORE_DELTA_PIN_SOURCE_BYTES:
        errors.append(
            "%s: source_bytes=%r (pin %d)"
            % (label, source_bytes, STORE_DELTA_PIN_SOURCE_BYTES)
        )
    if source_sha12 != STORE_DELTA_PIN_SOURCE_SHA12:
        errors.append(
            "%s: source_sha12=%r (pin %s)"
            % (label, source_sha12, STORE_DELTA_PIN_SOURCE_SHA12)
        )
    return errors


def check_store_delta_optimize_pin(cdn, man_sha12, label="store-delta-optimize"):
    """Assert Linux-canonical optimized shipping pin. Returns error strings.

    Callers soft-classify a miss as ATTENTION when the source pin still holds
    (Pillow optimize=True host drift), and only hard-fail when sources moved.
    """
    errors = []
    if cdn.get("total_bytes") != STORE_DELTA_PIN_BYTES:
        errors.append(
            "%s: total_bytes=%r (Linux pin %d / 2.65 MiB)"
            % (label, cdn.get("total_bytes"), STORE_DELTA_PIN_BYTES)
        )
    if man_sha12 != STORE_DELTA_PIN_MANIFEST_SHA12:
        errors.append(
            "%s: library.json sha12=%r (Linux pin %s)"
            % (label, man_sha12, STORE_DELTA_PIN_MANIFEST_SHA12)
        )
    return errors


def check_store_delta_pin(cdn, man_sha12, label="store-delta"):
    """Back-compat wrapper: species/files + Linux optimize pin (hard errors).

    Prefer check_store_delta_source_pin + check_store_delta_optimize_pin in new
    call sites. Kept so forged-total negatives and external callers still work.
    """
    errors = []
    if cdn.get("species_count") != STORE_DELTA_PIN_SPECIES:
        errors.append(
            "%s: species_count=%r (pin %d)"
            % (label, cdn.get("species_count"), STORE_DELTA_PIN_SPECIES)
        )
    if cdn.get("file_count") != STORE_DELTA_PIN_FILES:
        errors.append(
            "%s: file_count=%r (pin %d)"
            % (label, cdn.get("file_count"), STORE_DELTA_PIN_FILES)
        )
    errors.extend(check_store_delta_optimize_pin(cdn, man_sha12, label=label))
    return errors


def run_selftest():
    print("lib_cdn_bundle --selftest:")
    tmp = tempfile.mkdtemp(prefix="lib_cdn_selftest_")
    try:
        d1 = os.path.join(tmp, "b1")
        d2 = os.path.join(tmp, "b2")
        m1, f1 = write_bundle(d1, profile="store-delta")
        m2, f2 = write_bundle(d2, profile="store-delta")

        # Positive 1: determinism across two independent builds (same host)
        if sorted(f1.keys()) != sorted(f2.keys()) or any(f1[k] != f2[k] for k in f1):
            print("  [FAIL] store-delta bundle is not byte-deterministic across runs")
            return 1
        cdn = m1["cdn"]
        man_sha = hashlib.sha256(f1["library.json"]).hexdigest()[:12]
        print("  [PASS] deterministic store-delta build: %d species, %d files, %d B (%.2f MiB), library.json sha256=%s"
              % (cdn["species_count"], cdn["file_count"], cdn["total_bytes"], cdn["total_mib"], man_sha))

        # Positive 2: exact starter-species exclusion contract (17 CDN + 7 starter = 24)
        starter_overlap = set(cdn["cdn_species"]) & set(package.STORE_STARTER_SPECIES)
        if starter_overlap or cdn["species_count"] != STORE_DELTA_PIN_SPECIES:
            print("  [FAIL] store-delta species partition broken: overlap=%s count=%d" % (starter_overlap, cdn["species_count"]))
            return 1

        # Positive 2b: host-independent SOURCE sheet pin (hard). Product intent of
        # the QUICK gate is "did the CDN inputs grow / change?", not "did this
        # host's Pillow emit the Linux optimize=True bytes?".
        m_src, f_src = build_bundle_in_memory(profile="store-delta", optimize_png=False)
        src_bytes, src_sha12 = source_sheets_fingerprint(f_src)
        src_errs = check_store_delta_source_pin(
            m_src["cdn"]["species_count"], m_src["cdn"]["file_count"],
            src_bytes, src_sha12,
        )
        if src_errs:
            print("  [FAIL] store-delta SOURCE pin: %s" % src_errs)
            return 1
        print("  [PASS] store-delta SOURCE pin: %d B / %d files / source_sha12=%s"
              % (STORE_DELTA_PIN_SOURCE_BYTES, STORE_DELTA_PIN_FILES,
                 STORE_DELTA_PIN_SOURCE_SHA12))

        # Positive 2c: Linux-canonical optimize pin — soft when SOURCE holds.
        opt_errs = check_store_delta_optimize_pin(cdn, man_sha)
        if opt_errs:
            print("  [ATTENTION] store-delta OPTIMIZE pin host drift (SOURCE pin holds): %s"
                  % opt_errs)
            print("  [ATTENTION] measured optimize total_bytes=%d sha12=%s; "
                  "Linux pin %d / %s — classify as Pillow optimize=True host "
                  "dependence, not tip drift"
                  % (cdn["total_bytes"], man_sha,
                     STORE_DELTA_PIN_BYTES, STORE_DELTA_PIN_MANIFEST_SHA12))
        else:
            print("  [PASS] store-delta OPTIMIZE pin (Linux canonical): %d B / sha12=%s"
                  % (STORE_DELTA_PIN_BYTES, STORE_DELTA_PIN_MANIFEST_SHA12))

        # Positive 3: verify clean bundle
        errs, _ = verify_bundle(d1)
        if errs:
            print("  [FAIL] clean bundle failed verify_bundle: %s" % errs)
            return 1
        print("  [PASS] verify_bundle clean PASS (provenance + SHA-256 + Adler-32 + RAM + 0 stray)")

        # Negative A: tampered sheet byte
        first_rel = sorted(k for k in f1 if k != "library.json")[0]
        tamper_path = os.path.join(d1, first_rel.replace("/", os.sep))
        orig_bytes = open(tamper_path, "rb").read()
        with open(tamper_path, "wb") as fh:
            fh.write(bytes([orig_bytes[0] ^ 0xFF]) + orig_bytes[1:])
        e_tamper, _ = verify_bundle(d1)
        with open(tamper_path, "wb") as fh:
            fh.write(orig_bytes)
        if not any("SHA256 mismatch" in e for e in e_tamper) or not any("ADLER32 mismatch" in e for e in e_tamper):
            print("  [FAIL] neg-A tampered PNG not caught: %s" % e_tamper)
            return 1
        print("  [PASS] neg-A: tampered PNG byte rejected by SHA-256 & Adler-32")

        # Negative B: missing sheet
        os.unlink(tamper_path)
        e_miss, _ = verify_bundle(d1)
        with open(tamper_path, "wb") as fh:
            fh.write(orig_bytes)
        if not any("missing CDN asset" in e for e in e_miss):
            print("  [FAIL] neg-B missing PNG not caught: %s" % e_miss)
            return 1
        print("  [PASS] neg-B: missing asset rejected")

        # Negative C: stray file in bundle
        stray_path = os.path.join(d1, "images", "fish", "stray.png")
        open(stray_path, "wb").write(b"junk")
        e_stray, _ = verify_bundle(d1)
        os.unlink(stray_path)
        if not any("stray unreferenced" in e for e in e_stray):
            print("  [FAIL] neg-C stray file not caught: %s" % e_stray)
            return 1
        print("  [PASS] neg-C: stray unreferenced file rejected")

        # Negative D: swim_frames mismatch (24 vs 12)
        bad_man = copy.deepcopy(m1)
        bad_man["engine_laws"]["swim_frames"] = runtime_frames() * 2
        with open(os.path.join(d1, "library.json"), "w", encoding="utf-8") as fh:
            json.dump(bad_man, fh)
        e_frames, _ = verify_bundle(d1)
        if not any("swim_frames mismatch" in e for e in e_frames):
            print("  [FAIL] neg-D swim_frames mismatch not caught: %s" % e_frames)
            return 1
        print("  [PASS] neg-D: incompatible swim_frames contract rejected")

        # Negative E: SOURCE pin checker convicts forged totals / bad sha12
        e_pin = check_store_delta_source_pin(
            STORE_DELTA_PIN_SPECIES, STORE_DELTA_PIN_FILES,
            STORE_DELTA_PIN_SOURCE_BYTES + 1, STORE_DELTA_PIN_SOURCE_SHA12,
            label="forged-source",
        )
        if not any("source_bytes=" in e for e in e_pin):
            print("  [FAIL] neg-E source-pin checker did not catch +1 B: %s" % e_pin)
            return 1
        e_sha = check_store_delta_source_pin(
            STORE_DELTA_PIN_SPECIES, STORE_DELTA_PIN_FILES,
            STORE_DELTA_PIN_SOURCE_BYTES, "deadbeefdead",
            label="forged-source-sha",
        )
        if not any("source_sha12=" in e for e in e_sha):
            print("  [FAIL] neg-E source-pin checker did not catch bad sha12: %s" % e_sha)
            return 1
        # Optimize pin checker still convicts +1 B (used as ATTENTION signal)
        forged = dict(cdn)
        forged["total_bytes"] = STORE_DELTA_PIN_BYTES + 1
        e_opt = check_store_delta_optimize_pin(forged, man_sha, label="forged-opt")
        if not any("total_bytes=" in e for e in e_opt):
            print("  [FAIL] neg-E optimize-pin checker did not catch +1 B: %s" % e_opt)
            return 1
        print("  [PASS] neg-E: source-pin convicts +1 B / bad sha12; optimize-pin convicts +1 B")

        # Negative F: simulated host optimize drift must ATTENTION, not FAIL,
        # when SOURCE pin holds (regression guard for the Windows Pillow path).
        fake_cdn = dict(cdn)
        fake_cdn["total_bytes"] = 2_778_997  # measured josh-desktop tip witness
        fake_sha = "3abf663f4f80"
        drift_errs = check_store_delta_optimize_pin(fake_cdn, fake_sha, label="win-drift")
        if not drift_errs:
            print("  [FAIL] neg-F fake Windows optimize totals did not miss the Linux pin")
            return 1
        if check_store_delta_source_pin(
            m_src["cdn"]["species_count"], m_src["cdn"]["file_count"],
            src_bytes, src_sha12,
        ):
            print("  [FAIL] neg-F source pin unexpectedly red under optimize-only drift")
            return 1
        print("  [PASS] neg-F: Windows-class optimize drift → OPTIMIZE miss + SOURCE hold "
              "(ATTENTION path, not RED)")

        print("LIB CDN BUNDLE SELFTEST: ALL CONTROLS PASSED")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description="Deterministic LIB-01 / REL-02 HTTPS CDN bundle builder & verifier.")
    ap.add_argument("--out-dir", help="Output directory for generated CDN bundle.")
    ap.add_argument("--profile", choices=PROFILES, default="store-delta",
                    help="Export profile (default: store-delta).")
    ap.add_argument("--no-optimize", action="store_true",
                    help="Skip lossless clean-alpha PNG recompression.")
    ap.add_argument("--verify", metavar="DIR", help="Verify an existing CDN bundle directory.")
    ap.add_argument("--selftest", action="store_true", help="Run positive + 4 negative controls in temp dir.")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()
    if args.verify:
        errs, manifest = verify_bundle(args.verify)
        if errs:
            print("CDN BUNDLE VERIFY FAIL (%s):" % args.verify)
            for e in errs:
                print("  -", e)
            return 1
        cdn = (manifest or {}).get("cdn", {})
        print("CDN BUNDLE VERIFY PASS (%s): profile=%s species=%s files=%s bytes=%s"
              % (args.verify, cdn.get("profile"), cdn.get("species_count"),
                 cdn.get("file_count"), cdn.get("total_bytes")))
        return 0
    if args.out_dir:
        manifest, _ = write_bundle(args.out_dir, profile=args.profile, optimize_png=not args.no_optimize)
        errs, _ = verify_bundle(args.out_dir)
        if errs:
            print("CDN BUNDLE POST-WRITE VERIFY FAIL:", errs)
            return 1
        cdn = manifest["cdn"]
        print("Wrote verified CDN bundle to %s (profile=%s, %d species, %d files, %d B / %.2f MiB)"
              % (args.out_dir, cdn["profile"], cdn["species_count"], cdn["file_count"],
                 cdn["total_bytes"], cdn["total_mib"]))
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
