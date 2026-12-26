#!/usr/bin/env python3
"""lib_manifest_build.py - Deterministic LIB-01 Art Library Manifest Generator.

Ingests tools/fish-3d/fish_manifest.json, images/scenery/manifest.json,
images/creatures/manifest.json, and on-disk PNG assets in images/.

Emits a versioned, authoritative LIB-01 manifest containing:
  - Schema "lib-01", version "1.0"
  - Compressed on-disk bytes, SHA-256 and Adler-32 checksums per asset
  - Decoded 3.7384x depth-scaled roBitmap RGBA RAM footprints
  - Tiered selection categories: low (< 2.0 MiB), medium (2.0 - 3.5 MiB), high (> 3.5 MiB)
  - Whole-channel memory verification against ROKU-03 budget (40.0 MiB)

Usage:
  python tools/webgl/pilot/lib_manifest_build.py [--out <path>] [--stdout]
  python tools/webgl/pilot/lib_manifest_build.py --selftest
"""
import argparse
import copy
import hashlib
import json
import os
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FISH_MANIFEST = os.path.join(ROOT, "tools", "fish-3d", "fish_manifest.json")
SCENERY_MANIFEST = os.path.join(ROOT, "images", "scenery", "manifest.json")
CREATURES_MANIFEST = os.path.join(ROOT, "images", "creatures", "manifest.json")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # sibling pilot modules
# V-38 promotion contract: the swim cell count IS fishFrames() (same law as
# ram_budget_audit.py). The F12 diet halved the cells at unchanged cell width, so a
# literal 24 here double-counted every species in the TRACKED lib manifest summary.
from frames_law import runtime_frames

SWIM_FRAMES = runtime_frames()
ROKU_SWIM_DEPTH_MULTIPLIER = 2.0 * (1.00**2 + 0.76**2 + 0.54**2)  # 3.7384x
ROKU_ART_BUDGET_BYTES = 40 * 1024 * 1024  # 40 MiB (artBudgetBytes)

# Tier thresholds for active species footprint
TIER_LOW_MAX_BYTES = int(2.0 * 1024 * 1024)     # < 2.0 MiB
TIER_MED_MAX_BYTES = int(3.5 * 1024 * 1024)     # 2.0 - 3.5 MiB


def sha256_file(filepath):
    """Compute exact hex SHA-256 for a file on disk."""
    h = hashlib.sha256()
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def adler32_file(filepath):
    """Compute 8-hex Adler-32 for a file on disk (device verifier lane)."""
    a = zlib.adler32(b"")
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            a = zlib.adler32(chunk, a)
    return format(a & 0xFFFFFFFF, "08x")


def file_hashes(filepath):
    """Read bytes ONCE, return (sha256_hex, adler32_hex)."""
    h = hashlib.sha256()
    a = zlib.adler32(b"")
    with open(filepath, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
            a = zlib.adler32(chunk, a)
    return h.hexdigest(), format(a & 0xFFFFFFFF, "08x")


def build_lib_manifest():
    """Build the complete deterministic LIB-01 art library manifest dictionary."""
    with open(FISH_MANIFEST) as f:
        fm = json.load(f)
    sm = json.load(open(SCENERY_MANIFEST)) if os.path.exists(SCENERY_MANIFEST) else {}
    cm = json.load(open(CREATURES_MANIFEST)) if os.path.exists(CREATURES_MANIFEST) else {}

    manifest = {
        "schema": "lib-01",
        "version": "1.0",
        "title": "Aquarium Master Art Library Manifest",
        "spec_reference": "docs/stories/art-library.md (LIB-01)",
        "engine_laws": {
            "swim_frames": SWIM_FRAMES,
            "swim_depth_multiplier": round(ROKU_SWIM_DEPTH_MULTIPLIER, 4),
            "swim_multiplier_formula": "2_dirs * (1.00^2 + 0.76^2 + 0.54^2)",
            "art_budget_bytes": ROKU_ART_BUDGET_BYTES,
            "art_budget_mib": 40.0,
            "active_roster_standard_size": 7,
        },
        "fish": {},
        "scenery": {},
        "creatures": {},
        "ram_tiers": {
            "tier_definitions": {
                "low": {"max_bytes": TIER_LOW_MAX_BYTES, "description": "Footprint < 2.0 MiB (memory-miser tier)"},
                "medium": {"min_bytes": TIER_LOW_MAX_BYTES, "max_bytes": TIER_MED_MAX_BYTES, "description": "Footprint 2.0 - 3.5 MiB (balanced roster)"},
                "high": {"min_bytes": TIER_MED_MAX_BYTES, "description": "Footprint > 3.5 MiB (featured hero species)"},
            },
            "species_by_tier": {"low": [], "medium": [], "high": []},
            "tier_counts": {"low": 0, "medium": 0, "high": 0},
        },
        "summary": {},
    }

    total_disk_bytes = 0
    total_assets_count = 0

    # 1. Process Fish Assets
    for stem in sorted(fm.get("fish", {}).keys()):
        fentry = fm["fish"][stem]
        fw, fh = fentry["cell"]
        swim_single_dir_bytes = fw * SWIM_FRAMES * fh * 4
        swim_runtime_bytes = int(round(swim_single_dir_bytes * ROKU_SWIM_DEPTH_MULTIPLIER))

        t1_bytes = 0
        t1_cell = [0, 0]
        if "turn" in fentry and "v1" in fentry["turn"]:
            t1_cell = fentry["turn"]["v1"]["cell"]
            t1_frames = fentry["turn"]["v1"].get("frames", 3)
            t1_bytes = t1_cell[0] * t1_frames * t1_cell[1] * 4 * 2

        t2_bytes = 0
        t2_cell = [0, 0]
        if "turn" in fentry and "v2" in fentry["turn"]:
            t2_cell = fentry["turn"]["v2"]["cell"]
            t2_frames = fentry["turn"]["v2"].get("frames", 5)
            t2_bytes = t2_cell[0] * t2_frames * t2_cell[1] * 4 * 2

        active_turn_bytes = t2_bytes if t2_bytes > 0 else t1_bytes
        bank_bytes = 0
        bank_cell = [0, 0]
        bank_r_rel = f"images/fish/bank_{stem}_r.png"
        bank_l_rel = f"images/fish/bank_{stem}_l.png"
        bank_r_abs = os.path.join(ROOT, bank_r_rel)
        if os.path.exists(bank_r_abs):
            bank_cell = [fw, fh]
            bank_bytes = fw * 2 * fh * 4 * 2

        total_species_active = swim_runtime_bytes + active_turn_bytes + bank_bytes

        # Tier assignment
        if total_species_active < TIER_LOW_MAX_BYTES:
            tier = "low"
        elif total_species_active <= TIER_MED_MAX_BYTES:
            tier = "medium"
        else:
            tier = "high"

        manifest["ram_tiers"]["species_by_tier"][tier].append(stem)

        # Asset files
        sheets = {}
        for sk in sorted(fentry.get("sheets", {}).keys()):
            srel = fentry["sheets"][sk]["file"]
            sabs = os.path.join(ROOT, srel)
            if os.path.exists(sabs):
                fsize = os.path.getsize(sabs)
                fsha, fadler = file_hashes(sabs)   # one read for both digests
                total_disk_bytes += fsize
                total_assets_count += 1
            else:
                fsize = 0
                fsha = fentry["sheets"][sk].get("sha256", "")
                fadler = ""

            sheets[sk] = {
                "file": srel,
                "disk_bytes": fsize,
                "sha256": fsha,
                "adler32": fadler,
            }

        for bsk, brel in (("bank_r", bank_r_rel), ("bank_l", bank_l_rel)):
            babs = os.path.join(ROOT, brel)
            if os.path.exists(babs) and bsk not in sheets:
                fsize = os.path.getsize(babs)
                fsha, fadler = file_hashes(babs)
                total_disk_bytes += fsize
                total_assets_count += 1
                sheets[bsk] = {
                    "file": brel,
                    "disk_bytes": fsize,
                    "sha256": fsha,
                    "adler32": fadler,
                }

        manifest["fish"][stem] = {
            "stem": stem,
            "tier": tier,
            "cell": [fw, fh],
            "swim_frames": SWIM_FRAMES,
            "swim_single_dir_bytes": swim_single_dir_bytes,
            "swim_runtime_bytes": swim_runtime_bytes,
            "turn1_cell": t1_cell,
            "turn1_bytes": t1_bytes,
            "turn2_cell": t2_cell,
            "turn2_bytes": t2_bytes,
            "bank_cell": bank_cell,
            "bank_bytes": bank_bytes,
            "active_turn_bytes": active_turn_bytes,
            "total_active_bytes": total_species_active,
            "sheets": sheets,
        }

    manifest["ram_tiers"]["tier_counts"] = {
        k: len(v) for k, v in manifest["ram_tiers"]["species_by_tier"].items()
    }

    # 2. Process Scenery Assets
    scenery_files = [
        "images/scenery/bg_reef.png", "images/scenery/mid_reef.png", "images/scenery/fg_left.png",
        "images/scenery/fg_right.png", "images/scenery/sand_floor.png", "images/scenery/shafts.png",
        "images/scenery/caustic_a.png", "images/scenery/caustic_b.png", "images/scenery/fish_shadow.png",
        "images/scenery/seagrass_sheet.png", "images/scenery/limu_a_sheet.png", "images/scenery/limu_b_sheet.png",
        "images/scenery/anemone_sheet.png"
    ]
    scenery_assets = {}
    scenery_disk_total = 0
    for srel in scenery_files:
        sabs = os.path.join(ROOT, srel)
        if os.path.exists(sabs):
            fsize = os.path.getsize(sabs)
            fsha, fadler = file_hashes(sabs)
            scenery_disk_total += fsize
            total_disk_bytes += fsize
            total_assets_count += 1
            scenery_assets[os.path.basename(srel)] = {
                "file": srel,
                "disk_bytes": fsize,
                "sha256": fsha,
                "adler32": fadler,
            }

    scenery_decoded_bytes = sm.get("total_decoded_bytes", 6587008)
    manifest["scenery"] = {
        "decoded_bytes": scenery_decoded_bytes,
        "disk_bytes": scenery_disk_total,
        "assets": scenery_assets,
    }

    # 3. Process Creature Assets
    creature_files = ["images/creatures/garden_eel_l.png", "images/creatures/garden_eel_r.png"]
    creatures_assets = {}
    creatures_disk_total = 0
    creatures_decoded_bytes = 468032  # 284x206x4 x 2 dirs
    for crel in creature_files:
        cabs = os.path.join(ROOT, crel)
        if os.path.exists(cabs):
            fsize = os.path.getsize(cabs)
            fsha, fadler = file_hashes(cabs)
            creatures_disk_total += fsize
            total_disk_bytes += fsize
            total_assets_count += 1
            creatures_assets[os.path.basename(crel)] = {
                "file": crel,
                "disk_bytes": fsize,
                "sha256": fsha,
                "adler32": fadler,
            }

    manifest["creatures"] = {
        "decoded_bytes": creatures_decoded_bytes,
        "disk_bytes": creatures_disk_total,
        "colonies_count": len(cm.get("colonies", [])),
        "assets": creatures_assets,
    }

    # 4. Summary & Verification
    ranked_species = sorted(
        manifest["fish"].values(), key=lambda x: x["total_active_bytes"], reverse=True
    )
    top_7_active_bytes = sum(x["total_active_bytes"] for x in ranked_species[:7])
    safety_margin_pct = ((ROKU_ART_BUDGET_BYTES - top_7_active_bytes) / ROKU_ART_BUDGET_BYTES) * 100.0

    manifest["summary"] = {
        "total_catalog_species": len(manifest["fish"]),
        "total_tracked_assets": total_assets_count,
        "total_disk_bytes": total_disk_bytes,
        "total_disk_mib": round(total_disk_bytes / (1024 * 1024), 2),
        "worst_case_top7_active_bytes": top_7_active_bytes,
        "worst_case_top7_active_mib": round(top_7_active_bytes / (1024 * 1024), 2),
        "budget_safety_margin_pct": round(safety_margin_pct, 1),
        "channel_steady_state_ram_bytes": scenery_decoded_bytes + creatures_decoded_bytes + top_7_active_bytes,
        "channel_steady_state_ram_mib": round((scenery_decoded_bytes + creatures_decoded_bytes + top_7_active_bytes) / (1024 * 1024), 2),
        "budget_verified": top_7_active_bytes <= ROKU_ART_BUDGET_BYTES and safety_margin_pct >= 15.0,
    }

    return manifest


def validate_manifest(manifest_dict):
    """Validate integrity and budget rules of a manifest dictionary."""
    errors = []
    # 1. Schema check
    if manifest_dict.get("schema") != "lib-01" or manifest_dict.get("version") != "1.0":
        errors.append("Invalid schema or version")

    # 2. Check all fish assets exist and have valid sha256
    for stem, fentry in manifest_dict.get("fish", {}).items():
        for sk, sdata in fentry.get("sheets", {}).items():
            fpath = os.path.join(ROOT, sdata["file"])
            if not os.path.exists(fpath):
                errors.append(f"Missing fish sheet: {sdata['file']}")
            else:
                actual_sha = sha256_file(fpath)
                if actual_sha != sdata["sha256"]:
                    errors.append(f"SHA256 mismatch for {sdata['file']}: {actual_sha} != {sdata['sha256']}")
                actual_adler = adler32_file(fpath)
                if actual_adler != sdata["adler32"]:
                    errors.append(f"ADLER32 mismatch for {sdata['file']}: {actual_adler} != {sdata['adler32']}")

    # 3. Check tier allocations
    tiers = manifest_dict.get("ram_tiers", {}).get("species_by_tier", {})
    all_tiered = set(tiers.get("low", []) + tiers.get("medium", []) + tiers.get("high", []))
    if len(all_tiered) != len(manifest_dict.get("fish", {})):
        errors.append("Not all species classified into tiers")

    # 4. Check budget
    top_7 = sorted(manifest_dict.get("fish", {}).values(), key=lambda x: x["total_active_bytes"], reverse=True)[:7]
    top_7_bytes = sum(x["total_active_bytes"] for x in top_7)
    if top_7_bytes > ROKU_ART_BUDGET_BYTES:
        errors.append(f"Active roster overflow: {top_7_bytes} > {ROKU_ART_BUDGET_BYTES}")

    return errors


def run_selftest():
    """Execute positive and negative control validation."""
    print("[selftest] Phase 1: Building and validating baseline manifest...")
    manifest = build_lib_manifest()
    errors = validate_manifest(manifest)
    if errors:
        print("[selftest] FAIL: Baseline validation returned errors:", errors)
        return 1

    summary = manifest["summary"]
    print(f"[selftest] PASS: Baseline manifest valid ({summary['total_catalog_species']} species, "
          f"{summary['total_tracked_assets']} assets, {summary['total_disk_mib']} MiB disk, "
          f"top-7 RAM {summary['worst_case_top7_active_mib']} MiB, headroom {summary['budget_safety_margin_pct']}%)")
    print(f"[selftest] Tiers: Low={manifest['ram_tiers']['tier_counts']['low']}, "
          f"Med={manifest['ram_tiers']['tier_counts']['medium']}, "
          f"High={manifest['ram_tiers']['tier_counts']['high']}")

    print("[selftest] Phase 1b: Literal Adler-32 positive controls (pre-measured)...")
    cw_sheets = manifest.get("fish", {}).get("cleaner_wrasse", {}).get("sheets", {})
    # These literals are the SENTINEL half of the control: they catch a generator and a
    # byte set drifting together (a silent art change the manifest happily attests). They
    # therefore move only at a GATED ART PROMOTION - re-measure with
    #   python -c "import zlib,os;f=open(PATH,'rb').read();print(len(f),'%08x'%(zlib.adler32(f)&0xffffffff))"
    # Values: post-d3b3d67 v0.25.53 F12 12-cell diet bytes (cleaner wrasse dorsal ridge polish).
    controls = {
        "l": ("images/fish/cleaner_wrasse_l.png", 68265, "e05c9f99"),
        "r": ("images/fish/cleaner_wrasse_r.png", 68499, "097befb1"),
    }
    for sk, (rel, size, adler) in controls.items():
        sheet = cw_sheets.get(sk)
        on_disk = os.path.join(ROOT, rel)
        if not sheet or not os.path.exists(on_disk):
            print(f"[selftest] FAIL: cleaner_wrasse sheet '{sk}' missing")
            return 1
        ok = (sheet["disk_bytes"] == size and sheet["adler32"] == adler
              and os.path.getsize(on_disk) == size
              and adler32_file(on_disk) == adler)
        if not ok:
            print(f"[selftest] FAIL: {rel} adler control mismatch: {sheet}")
            return 1
    print("[selftest] PASS: cleaner_wrasse l/r adler32 %s / %s (F12 diet bytes)"
          % (controls["l"][2], controls["r"][2]))

    print("[selftest] Phase 2: Negative control A (tampered SHA-256 hash)...")
    tampered_manifest = copy.deepcopy(manifest)
    first_sp = next(iter(tampered_manifest["fish"]))
    first_sheet = next(iter(tampered_manifest["fish"][first_sp]["sheets"]))
    tampered_manifest["fish"][first_sp]["sheets"][first_sheet]["sha256"] = "deadbeef" * 8
    err_a = validate_manifest(tampered_manifest)
    if not err_a or not any("SHA256 mismatch" in e for e in err_a):
        print("[selftest] FAIL: Tampered SHA-256 was not caught!")
        return 1
    print(f"[selftest] PASS: Correctly rejected tampered SHA-256: {err_a[0]}")

    print("[selftest] Phase 2: Negative control B (tier/budget overflow injection)...")
    overflow_manifest = copy.deepcopy(manifest)
    overflow_manifest["fish"]["whale_shark"] = {
        "stem": "whale_shark",
        "tier": "high",
        "total_active_bytes": 100 * 1024 * 1024,  # 100 MiB
        "sheets": {}
    }
    err_b = validate_manifest(overflow_manifest)
    if not err_b or not any("overflow" in e for e in err_b):
        print("[selftest] FAIL: Budget overflow was not caught!")
        return 1
    print(f"[selftest] PASS: Correctly rejected budget overflow: {err_b[-1]}")

    print("[selftest] ALL CONTROLS PASSED")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Deterministic LIB-01 Art Library Manifest Generator.")
    parser.add_argument("--out", type=str, help="Output manifest JSON path.")
    parser.add_argument("--stdout", action="store_true", help="Print manifest JSON to stdout.")
    parser.add_argument("--selftest", action="store_true", help="Run positive + negative control tests.")
    args = parser.parse_args()

    if args.selftest:
        return run_selftest()

    manifest = build_lib_manifest()
    manifest_text = json.dumps(manifest, indent=2, sort_keys=True) + "\n"

    if args.stdout:
        sys.stdout.write(manifest_text)

    if args.out:
        out_dir = os.path.dirname(args.out)
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.out, "w") as f:
            f.write(manifest_text)
        print(f"Wrote LIB-01 manifest to {args.out} ({len(manifest['fish'])} species, {manifest['summary']['total_tracked_assets']} assets)")
    elif not args.stdout:
        summary = manifest["summary"]
        print(f"LIB-01 Manifest Generated ({summary['total_catalog_species']} species, {summary['total_tracked_assets']} assets):")
        print(f"  - Total on-disk size:     {summary['total_disk_mib']} MiB ({summary['total_disk_bytes']:,} bytes)")
        print(f"  - Worst-case top-7 RAM:   {summary['worst_case_top7_active_mib']} MiB (Headroom: {summary['budget_safety_margin_pct']}%)")
        print(f"  - Channel steady RAM:     {summary['channel_steady_state_ram_mib']} MiB")
        print(f"  - Tiers: Low={manifest['ram_tiers']['tier_counts']['low']}, Med={manifest['ram_tiers']['tier_counts']['medium']}, High={manifest['ram_tiers']['tier_counts']['high']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
