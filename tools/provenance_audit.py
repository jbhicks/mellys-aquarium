#!/usr/bin/env python3
"""provenance_audit.py - Mechanical asset provenance, license, and clean-room audit (REL-06).

Verifies that 100% of shipped PNG assets under images/ and every asset listed in
the LIB-01 library manifest maps to a documented, Store-compatible provenance
record backed by tools/fish-3d/CREDITS.md, tools/fish-photo/REFERENCES.md, and
root NOTICE.md, with zero CC BY-SA / CC BY-NC / GPL contamination on active
shipped art and clean-room isolation preserved.

Usage:
  python tools/provenance_audit.py                # audit repo images/ + LIB-01
  python tools/provenance_audit.py --strict-commercial  # also flag non-commercial museum refs
  python tools/provenance_audit.py --json         # emit machine-readable report
  python tools/provenance_audit.py --selftest     # run audit + 5 negative controls
"""
import argparse
import copy
import hashlib
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PILOT_DIR = os.path.join(ROOT, "tools", "webgl", "pilot")
if PILOT_DIR not in sys.path:
    sys.path.insert(0, PILOT_DIR)

# License tags strictly forbidden on active shipped assets for Roku Store distribution.
FORBIDDEN_ACTIVE_LICENSES = {
    "CC-BY-SA",
    "CC-BY-SA-2.0",
    "CC-BY-SA-3.0",
    "CC-BY-SA-4.0",
    "CC-BY-NC",
    "CC-BY-NC-SA",
    "GPL",
    "GFDL",
    "UNKNOWN",
    "ALL-RIGHTS-THIRD-PARTY",
}

ALLOWED_ACTIVE_LICENSES = {
    "MIT-Original",
    "Project-AI",
    "Public-Domain",
    "CC0-1.0",
    "CC-BY-2.0",
    "CC-BY-4.0",
    "CC-BY-4.0+FLMNH-NC-Free",
}

# Clean-room sentinel tokens that must never appear in shipped runtime/assets.
CLEAN_ROOM_FORBIDDEN_RE = re.compile(r"\b(revndk|ma3_extract|ma3-snapshot|innoextract)\b", re.I)

# Authoritative per-species provenance table for images/fish/*.png.
# Every entry names the doc that records its upstream lineage (verified on disk)
# and the attribution anchor verified in root NOTICE.md when required.
FISH_PROVENANCE = {
    "achilles_tang": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Achilles_Tang_v2.glb",
        "notice_anchor": "arwenrivendell",
        "notes": "Multi-part t04 rebuild from pinned project skin; Sketchfab CC BY 4.0 tang lineage.",
    },
    "anthias": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Lyretail_Anthias_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "3D loft/v2 pipeline; PD Thurner Hof + IFREMER CC BY 4.0 refs in CREDITS.md.",
    },
    "cleaner_wrasse": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Hawaiian cleaner wrasse",
        "notice_anchor": "reference-guided generated sprites",
        "notes": "3D loft/generated sprite; reference-only Commons lineage.",
    },
    "clown_wrasse": {
        "license": "CC-BY-2.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "clown_wrasse_zerpe.jpg",
        "notice_anchor": "Rickard Zerpe",
        "notes": "Direct-2D anatomical cutout from Rickard Zerpe CC BY 2.0 photo.",
    },
    "convict_tang": {
        "license": "CC-BY-4.0+FLMNH-NC-Free",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "UF:FISH:4456",
        "notice_anchor": "ark:/87602/m4/775911",
        "notes": "t01c1 loft guided by FLMNH UF:FISH:4456 (non-commercial free distribution).",
    },
    "flame_angel": {
        "license": "CC-BY-2.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "flame_angel_maerz.jpg",
        "notice_anchor": "Andreas März",
        "notes": "Direct-2D anatomical cutout from Andreas März CC BY 2.0 photo.",
    },
    "garibaldi_damselfish": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Garibaldi_Damselfish_Vibrant_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "Flat-lit v2 AI GLB render.",
    },
    "green_chromis": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Green_Chromis_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "Flat-lit v2 AI GLB render.",
    },
    "hawaiian_sergeant": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Hawaiian_Sergeant.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "Side-profile render of user-provided v2 AI GLB.",
    },
    "humuhumu": {
        "license": "CC-BY-4.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "MTSUichthyology",
        "notice_anchor": "MTSUichthyology",
        "notes": "Triggerfish sculpt CC BY 4.0 + project/Smithsonian PD skin lineage.",
    },
    "mandarin_fish": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Mandarin_Fish_Vibrant_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "Flat-lit v2 AI GLB render.",
    },
    "milletseed_butterfly": {
        "license": "CC-BY-4.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "milletseed_butterflyfish_irvine.jpg",
        "notice_anchor": "Thomas Irvine",
        "notes": "Direct-2D cutout from Thomas Irvine CC BY 4.0 photo.",
    },
    "moorish_idol": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Moorish_Idol_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "3D loft/v3 face skin from project v2 AI GLB.",
    },
    "ornate_butterfly": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Ornate_Butterflyfish_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "3D loft/v2 pipeline from project v2 AI GLB.",
    },
    "pacific_blue_tang": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Pacific_Blue_Tang_Vibrant_Refined_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "Flat-lit v2 AI GLB render.",
    },
    "parrotfish": {
        "license": "CC-BY-4.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "SammyCAnimation",
        "notice_anchor": "SammyCAnimation",
        "notes": "Parrotfish sculpt CC BY 4.0 + project v2 skin.",
    },
    "pink_maomao": {
        "license": "CC-BY-2.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "maomao_longimanus_Gratwicke_CC-BY2.jpg",
        "notice_anchor": "Brian Gratwicke",
        "notes": "Direct-2D cutout from Brian Gratwicke CC BY 2.0 photo.",
    },
    "pyramid_butterfly": {
        "license": "CC-BY-2.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "pyramid_butterflyfish_zerpe.jpg",
        "notice_anchor": "Rickard Zerpe",
        "notes": "Direct-2D cutout from Rickard Zerpe CC BY 2.0 photo.",
    },
    "queen_angelfish": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Queen_Angelfish_Vibrant_Refined_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "v4 3D-UV rebuild from project v2 AI GLB.",
    },
    "raccoon_butterfly": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "Raccoon_Butterflyfish_v2.glb",
        "notice_anchor": "user-generated AI models",
        "notes": "3D loft/v2 pipeline from project v2 AI GLB.",
    },
    "saddle_wrasse": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "saddle_wrasse_1.jpg",
        "notice_anchor": "reference-guided generated sprites",
        "notes": "Loft/generated sprite; no upstream photo pixels shipped.",
    },
    "spotfin": {
        "license": "CC-BY-4.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "spotfin_butterflyfish_jacobson.jpg",
        "notice_anchor": "Pauline Walsh Jacobson",
        "notes": "Direct-2D cutout from Pauline Walsh Jacobson CC BY 4.0 photo.",
    },
    "stripebelly_puffer": {
        "license": "CC-BY-4.0",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "SammyCAnimation",
        "notice_anchor": "SammyCAnimation",
        "notes": "Inflated parrotfish sculpt CC BY 4.0 + generated skin.",
    },
    "yellow_tang": {
        "license": "CC-BY-4.0+FLMNH-NC-Free",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "arwenrivendell",
        "notice_anchor": "ark:/87602/m4/775911",
        "notes": "Sketchfab CC BY 4.0 tang lineage + FLMNH UF:FISH:4456 law-level head profile.",
    },
}

SCENERY_PROVENANCE = {
    "bg_reef.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "images/scenery/bg_reef.png",
        "notice_anchor": "slice_option_a.py",
    },
    "sand_floor.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "images/scenery/sand_floor.png",
        "notice_anchor": "slice_option_a.py",
    },
    "mid_reef.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "images/scenery/mid_reef.png",
        "notice_anchor": "slice_option_a.py",
    },
    "fg_left.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "images/scenery/fg_left.png",
        "notice_anchor": "slice_option_a.py",
    },
    "fg_right.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "images/scenery/fg_right.png",
        "notice_anchor": "slice_option_a.py",
    },
    "caustic_a.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_a2.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_a3.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_a_tw.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_b.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_b2.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_b3.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "caustic_b_tw.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "fish_shadow.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "shafts.png": {
        "license": "MIT-Original",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "Not from photos",
        "notice_anchor": "original procedural artwork",
    },
    "anemone_sheet.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "aiptasia_1.jpg",
        "notice_anchor": "reference-guided generated sprites",
    },
    "limu_a_sheet.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "sargassum_1.jpg",
        "notice_anchor": "reference-guided generated sprites",
    },
    "limu_b_sheet.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "codium_1.jpg",
        "notice_anchor": "reference-guided generated sprites",
    },
    "seagrass_sheet.png": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "seagrass_1.jpg",
        "notice_anchor": "reference-guided generated sprites",
    },
}

CREATURE_PROVENANCE = {
    "garden_eel": {
        "license": "Public-Domain",
        "source_doc": "tools/fish-3d/CREDITS.md",
        "doc_anchor": "garden_eel_luteolus_Almbauer_PD.jpg",
        "notice_anchor": "Marco Almbauer",
        "active": False,  # parked behind creaturesEnabled() = false
    },
}

VISITOR_PROVENANCE = {
    "turtle": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "honu (turtle)",
        "notice_anchor": "Parked Visitor Sprites",
        "active": False,  # rotated out & forbidden in visitorCatalog()
    },
    "eagle_ray": {
        "license": "Project-AI",
        "source_doc": "tools/fish-photo/REFERENCES.md",
        "doc_anchor": "hihimanu (eagle ray)",
        "notice_anchor": "Parked Visitor Sprites",
        "active": False,  # rotated out & forbidden in visitorCatalog()
    },
}

ROOT_IMAGE_PROVENANCE = {
    "icon_hd.png": {
        "license": "MIT-Original",
        "source_doc": "tools/store_branding.py",
        "doc_anchor": "icon_hd.png",
        "notice_anchor": "Icons & Splash Screens",
    },
    "icon_fhd.png": {
        "license": "MIT-Original",
        "source_doc": "tools/store_branding.py",
        "doc_anchor": "icon_fhd.png",
        "notice_anchor": "Icons & Splash Screens",
    },
    "splash_hd.png": {
        "license": "MIT-Original",
        "source_doc": "tools/store_branding.py",
        "doc_anchor": "splash_hd.png",
        "notice_anchor": "Icons & Splash Screens",
    },
    "splash_fhd.png": {
        "license": "MIT-Original",
        "source_doc": "tools/store_branding.py",
        "doc_anchor": "splash_fhd.png",
        "notice_anchor": "Icons & Splash Screens",
    },
}


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def parse_fish_stem(filename):
    """Map images/fish/<filename> -> species stem, or None if invalid naming."""
    if not filename.endswith(".png"):
        return None
    base = filename[:-4]
    if base.endswith("_r") or base.endswith("_l"):
        base = base[:-2]
    else:
        return None
    if base.startswith("turn2_"):
        base = base[len("turn2_"):]
    elif base.startswith("turn_"):
        base = base[len("turn_"):]
    # FM02-RT6 bank-class law: bank_<stem>_{r,l}.png are 2-cell posture stills
    # loaded by name convention (source/main.brs bankArtFor, fw =
    # int(GetWidth()/2)); like turn*/turn2_* sheets they credit under the
    # species entry, and the bake chain is recorded once per family in
    # tools/fish-3d/CREDITS.md (2026-12-10 bank family entry).
    elif base.startswith("bank_"):
        base = base[len("bank_"):]
    return base


def parse_side_stem(filename):
    if not filename.endswith(".png"):
        return None
    base = filename[:-4]
    if base.endswith("_r") or base.endswith("_l"):
        return base[:-2]
    return None


def resolve_asset(rel_path, fish_reg, scenery_reg, creature_reg, visitor_reg, root_reg):
    """Return (entry_dict, active_bool) for a repo-relative images/... PNG, or (None, True)."""
    parts = rel_path.replace("\\", "/").split("/")
    if len(parts) < 2 or parts[0] != "images":
        return None, True
    if len(parts) == 2:
        entry = root_reg.get(parts[1])
        return entry, True
    sub, fname = parts[1], parts[2]
    if sub == "fish":
        stem = parse_fish_stem(fname)
        entry = fish_reg.get(stem) if stem else None
        return entry, True
    if sub == "scenery":
        entry = scenery_reg.get(fname)
        return entry, True
    if sub == "creatures":
        stem = parse_side_stem(fname)
        entry = creature_reg.get(stem) if stem else None
        return entry, bool(entry.get("active", False)) if entry else True
    if sub == "visitors":
        stem = parse_side_stem(fname)
        entry = visitor_reg.get(stem) if stem else None
        return entry, bool(entry.get("active", False)) if entry else True
    return None, True


def audit_tree(
    root=ROOT,
    extra_images=None,
    fish_reg=None,
    scenery_reg=None,
    creature_reg=None,
    visitor_reg=None,
    root_reg=None,
    notice_text_override=None,
    strict_commercial=False,
    check_lib_manifest=True,
):
    """Run the full REL-06 audit. Returns (errors, warnings, summary_dict)."""
    fish_reg = FISH_PROVENANCE if fish_reg is None else fish_reg
    scenery_reg = SCENERY_PROVENANCE if scenery_reg is None else scenery_reg
    creature_reg = CREATURE_PROVENANCE if creature_reg is None else creature_reg
    visitor_reg = VISITOR_PROVENANCE if visitor_reg is None else visitor_reg
    root_reg = ROOT_IMAGE_PROVENANCE if root_reg is None else root_reg

    errors = []
    warnings = []
    doc_cache = {}

    def read_doc(rel):
        if rel not in doc_cache:
            full = os.path.join(root, rel)
            if not os.path.isfile(full):
                doc_cache[rel] = None
            else:
                doc_cache[rel] = open(full, "r", encoding="utf-8", errors="replace").read()
        return doc_cache[rel]

    # 1. Required top-level legal & policy docs
    for req_doc in ("LICENSE", "NOTICE.md", "docs/PRIVACY.md"):
        txt = notice_text_override if (req_doc == "NOTICE.md" and notice_text_override is not None) else read_doc(req_doc)
        if not txt or len(txt.strip()) < 100:
            errors.append("missing or empty required release document: %s" % req_doc)

    notice_txt = notice_text_override if notice_text_override is not None else (read_doc("NOTICE.md") or "")
    notice_norm = " ".join(notice_txt.split())

    # 2. Collect every PNG under images/
    pngs = []
    img_root = os.path.join(root, "images")
    for dirpath, _, names in os.walk(img_root):
        for name in sorted(names):
            if name.lower().endswith(".png"):
                full = os.path.join(dirpath, name)
                rel = os.path.relpath(full, root).replace(os.sep, "/")
                pngs.append(rel)
    if extra_images:
        pngs.extend(extra_images)
    pngs = sorted(set(pngs))

    license_counts = {}
    checked_anchors = set()
    nc_assets = []

    for rel in pngs:
        entry, active = resolve_asset(rel, fish_reg, scenery_reg, creature_reg, visitor_reg, root_reg)
        if entry is None:
            errors.append("uncredited PNG in images/: %s" % rel)
            continue
        lic = entry.get("license", "UNKNOWN")
        license_counts[lic] = license_counts.get(lic, 0) + 1
        if lic in FORBIDDEN_ACTIVE_LICENSES or (active and lic not in ALLOWED_ACTIVE_LICENSES):
            errors.append("incompatible license %r on %s%s" % (lic, "active " if active else "", rel))
        if "NC" in lic:
            nc_assets.append(rel)
            if strict_commercial and active:
                errors.append("non-commercial reference caveat %r on %s (--strict-commercial)" % (lic, rel))

        sdoc = entry.get("source_doc")
        danc = entry.get("doc_anchor")
        key = (sdoc, danc)
        if key not in checked_anchors:
            checked_anchors.add(key)
            txt = read_doc(sdoc) if sdoc else None
            if txt is None:
                errors.append("provenance source_doc missing: %s (for %s)" % (sdoc, rel))
            elif danc and danc not in txt and " ".join(danc.split()) not in " ".join(txt.split()):
                errors.append("provenance doc_anchor %r not found in %s (for %s)" % (danc, sdoc, rel))

        nanc = entry.get("notice_anchor")
        nkey = ("NOTICE.md", nanc)
        if nanc and nkey not in checked_anchors:
            checked_anchors.add(nkey)
            if nanc not in notice_txt and " ".join(nanc.split()) not in notice_norm:
                errors.append("required attribution %r missing from NOTICE.md (for %s)" % (nanc, rel))

    # 3. Cross-check LIB-01 manifest assets against disk & provenance
    lib_checked = 0
    if check_lib_manifest:
        try:
            import lib_manifest_build
            lm = lib_manifest_build.build_lib_manifest()
            lib_files = []
            for stem, fdata in lm.get("fish", {}).items():
                for sk, sdata in fdata.get("sheets", {}).items():
                    lib_files.append((sdata["file"], sdata["sha256"]))
            for k, sdata in lm.get("scenery", {}).items():
                if isinstance(sdata, dict) and "file" in sdata and "sha256" in sdata:
                    lib_files.append((sdata["file"], sdata["sha256"]))
            for k, cdata in lm.get("creatures", {}).items():
                if isinstance(cdata, dict) and "file" in cdata and "sha256" in cdata:
                    lib_files.append((cdata["file"], cdata["sha256"]))
                elif isinstance(cdata, dict) and "sheets" in cdata:
                    for sk, sdata in cdata["sheets"].items():
                        lib_files.append((sdata["file"], sdata["sha256"]))
            for rel, expected_sha in lib_files:
                lib_checked += 1
                full = os.path.join(root, rel)
                if not os.path.isfile(full):
                    errors.append("lib_manifest asset missing on disk: %s" % rel)
                    continue
                actual_sha = sha256_file(full)
                if actual_sha != expected_sha:
                    errors.append("lib_manifest sha256 mismatch on %s" % rel)
                entry, _ = resolve_asset(rel, fish_reg, scenery_reg, creature_reg, visitor_reg, root_reg)
                if entry is None:
                    errors.append("lib_manifest asset uncredited: %s" % rel)
        except Exception as exc:
            errors.append("failed to cross-check lib_manifest_build: %s" % exc)

    # 4. Clean-room boundary check on shipped channel code/manifest
    for rel_dir in ("source", "components"):
        dpath = os.path.join(root, rel_dir)
        if not os.path.isdir(dpath):
            continue
        for dirpath, _, names in os.walk(dpath):
            for name in sorted(names):
                full = os.path.join(dirpath, name)
                txt = open(full, "r", encoding="utf-8", errors="replace").read()
                m = CLEAN_ROOM_FORBIDDEN_RE.search(txt)
                if m:
                    rel = os.path.relpath(full, root).replace(os.sep, "/")
                    errors.append("clean-room violation token %r in %s" % (m.group(0), rel))

    if nc_assets and not strict_commercial:
        warnings.append(
            "%d tang-family PNG(s) carry FLMNH UF:FISH:4456 non-commercial museum citation "
            "(valid for free non-commercial distribution with NOTICE.md ARK citation)" % len(nc_assets)
        )

    summary = {
        "png_count": len(pngs),
        "lib_manifest_checked": lib_checked,
        "license_counts": license_counts,
        "nc_caveat_pngs": len(nc_assets),
        "error_count": len(errors),
        "warning_count": len(warnings),
    }
    return errors, warnings, summary


def run_selftest():
    """Positive control + 5 negative controls proving the gate convicts real defects."""
    print("provenance_audit --selftest:")
    # Positive control on the real repo tree
    errs, warns, summary = audit_tree(ROOT)
    if errs:
        print("  [FAIL] positive control failed:")
        for e in errs:
            print("    -", e)
        return 1
    print("  [PASS] positive control: %d PNGs + %d lib_manifest assets audited, 0 errors"
          % (summary["png_count"], summary["lib_manifest_checked"]))

    # Negative control 1: uncredited PNG in images/
    e1, _, _ = audit_tree(ROOT, extra_images=["images/fish/uncredited_mystery_r.png"], check_lib_manifest=False)
    if not any("uncredited PNG" in e for e in e1):
        print("  [FAIL] neg-1 (uncredited PNG) was NOT caught!")
        return 1
    print("  [PASS] neg-1: uncredited PNG convicted (%s)" % e1[0])

    # Negative control 2: CC-BY-SA contamination on an active shipped asset
    bad_sa = copy.deepcopy(FISH_PROVENANCE)
    bad_sa["spotfin"]["license"] = "CC-BY-SA-4.0"
    e2, _, _ = audit_tree(ROOT, fish_reg=bad_sa, check_lib_manifest=False)
    if not any("incompatible license 'CC-BY-SA-4.0'" in e for e in e2):
        print("  [FAIL] neg-2 (CC-BY-SA active asset) was NOT caught!")
        return 1
    print("  [PASS] neg-2: CC-BY-SA active contamination convicted")

    # Negative control 3: CC-BY-NC contamination on an active shipped asset
    bad_nc = copy.deepcopy(FISH_PROVENANCE)
    bad_nc["flame_angel"]["license"] = "CC-BY-NC"
    e3, _, _ = audit_tree(ROOT, fish_reg=bad_nc, check_lib_manifest=False)
    if not any("incompatible license 'CC-BY-NC'" in e for e in e3):
        print("  [FAIL] neg-3 (CC-BY-NC active asset) was NOT caught!")
        return 1
    print("  [PASS] neg-3: CC-BY-NC active contamination convicted")

    # Negative control 4: missing attribution in NOTICE.md
    notice_stripped = open(os.path.join(ROOT, "NOTICE.md"), encoding="utf-8").read().replace("Andreas März", "REDACTED")
    e4, _, _ = audit_tree(ROOT, notice_text_override=notice_stripped, check_lib_manifest=False)
    if not any("Andreas März" in e for e in e4):
        print("  [FAIL] neg-4 (missing NOTICE.md attribution) was NOT caught!")
        return 1
    print("  [PASS] neg-4: missing NOTICE.md attribution convicted")

    # Negative control 5: broken doc_anchor not in CREDITS.md
    bad_doc = copy.deepcopy(FISH_PROVENANCE)
    bad_doc["pink_maomao"]["doc_anchor"] = "NONEXISTENT_ANCHOR_XYZ_999"
    e5, _, _ = audit_tree(ROOT, fish_reg=bad_doc, check_lib_manifest=False)
    if not any("NONEXISTENT_ANCHOR_XYZ_999" in e for e in e5):
        print("  [FAIL] neg-5 (broken CREDITS.md anchor) was NOT caught!")
        return 1
    print("  [PASS] neg-5: broken CREDITS.md anchor convicted")

    print("PROVENANCE AUDIT SELFTEST: ALL CONTROLS PASSED")
    return 0


def main():
    ap = argparse.ArgumentParser(description="REL-06 provenance, license, and clean-room audit")
    ap.add_argument("--selftest", action="store_true", help="run audit + 5 negative controls")
    ap.add_argument("--strict-commercial", action="store_true", help="fail on non-commercial museum reference caveats")
    ap.add_argument("--json", action="store_true", help="output JSON report")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    errs, warns, summary = audit_tree(ROOT, strict_commercial=args.strict_commercial)
    if args.json:
        print(json.dumps({"ok": not errs, "summary": summary, "warnings": warns, "errors": errs}, indent=2))
        return 0 if not errs else 1

    print("provenance_audit: %d PNGs audited, %d lib_manifest assets checked"
          % (summary["png_count"], summary["lib_manifest_checked"]))
    for lic, cnt in sorted(summary["license_counts"].items()):
        print("  %-26s %d" % (lic, cnt))
    for w in warns:
        print("  WARN:", w)
    if errs:
        print("PROVENANCE AUDIT FAIL (%d errors):" % len(errs))
        for e in errs:
            print("  -", e)
        return 1
    print("PROVENANCE AUDIT PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
