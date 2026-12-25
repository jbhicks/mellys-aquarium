#!/usr/bin/env python3
"""rc_preflight.py - Automated Release Candidate (REL-07) Readiness Gate & Report.

Read-only (writes nothing to dist/ or the repo; uses a temporary directory for
CDN bundle verification). Verifies every locally checkable M6 Release Readiness
and Art Library contract in one run:

  1. Dev manifest, release-default hooks, catalog law, Static Analysis (`preflight.py`)
  2. Store archive manifest (Req 4.5), releaseMode flip, SceneGraph XML, size <= 3.9 MB,
     V-47 standing headroom floor (>= 200 KiB), byte-determinism, and starter-species
     contract (`package.py --store` + `preflight.check_store`)
  3. Channel Store branding sizes & 250 KiB budget (`store_branding.py`)
  4. CDN art library bundle build + verify in temp dir (`lib_cdn_bundle.py`)
  5. LIB-01 manifest integrity & ROKU-03 RAM budget (`lib_manifest_build.py`, `ram_budget_audit.py`)
  6. Legal provenance, license & clean-room audit (`provenance_audit.py`)
  7. Repository hygiene & secret-leak scan (`repo_hygiene.py`)
  8. Required release documentation & portal kit presence (`LICENSE`, `NOTICE.md`,
     `docs/PRIVACY.md`, `docs/RELEASE-RUNBOOK.md`, `docs/store-assets/LISTING.md`, posters)

Also prints the explicit remaining hardware / portal blockers so nothing is hidden.

Usage:
  python tools/rc_preflight.py [--json]
  python tools/rc_preflight.py --selftest
"""
import argparse
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile

TOOLS_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(TOOLS_DIR)
PILOT_DIR = os.path.join(TOOLS_DIR, "webgl", "pilot")
for _p in (TOOLS_DIR, PILOT_DIR):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import lib_cdn_bundle  # noqa: E402
import lib_manifest_build  # noqa: E402
import package  # noqa: E402
import preflight  # noqa: E402
import provenance_audit  # noqa: E402
import ram_budget_audit  # noqa: E402
import repo_hygiene  # noqa: E402

REQUIRED_RELEASE_DOCS = [
    "LICENSE",
    "NOTICE.md",
    "docs/PRIVACY.md",
    "docs/RELEASE-RUNBOOK.md",
    "docs/store-assets/LISTING.md",
    "docs/store-assets/README.md",
    "docs/store-assets/poster_540x405.png",
    "docs/store-assets/poster_1920x1080.png",
    "components/SettingsScene.xml",
    "components/SettingsScene.brs",
]

HARDWARE_BLOCKERS = [
    "Roku genkey offline DevID + ROKU_PKG_PASSWORD backup confirmation & signed .pkg archive (do NOT re-run genkey; APPROVALS 119, REL-07)",
    "Roku hardware < 2.5 s cold-boot timing witness, SettingsScene click-through & reboot persistence (REL-03 / REL-04)",
    "Roku hardware LIB-02 S3b-dev GetToFile binary witness + 24h RC soak on test-only CDN variant zip (APPROVALS 34/118, LIB-02 / REL-02 / REL-07)",
    "Roku Partner Dashboard review outcome for channel 902033 + explicit v1.0.0 tag / Store launch word (APPROVALS 120, REL-07)",
]

CLOSED_PORTAL_GATES = [
    "Roku Developer Dashboard Static Analysis on channel 902033: 0 errors / 1 immutable channel-type warning (CLOSED 2026-12-09, REL-03 / REL-07)",
    "Public HTTPS CDN hosting on orphan origin/cdn branch (raw + jsdelivr, anon HTTP/2 200; 47 files / 3,008,330 B, library.json sha12 166dc0c7b99a) (CLOSED 2026-12-09, refreshed 2026-12-24, LIB-01 / LIB-02 / REL-02)",
    "Store listing, poster v2, and 5 graded screenshots uploaded on channel 902033 (CLOSED 2026-12-09, REL-05; optional v0.25.50 refresh only if resubmitting)",
    "Public HTTPS Privacy Policy & Terms URLs live on public GitHub repo and submitted with channel 902033 (CLOSED 2026-12-09, REL-06)",
]


def check_release_docs(root=ROOT, missing_override=None):
    errs = []
    skip = set(missing_override or [])
    for rel in REQUIRED_RELEASE_DOCS:
        if rel in skip or not os.path.isfile(os.path.join(root, rel.replace("/", os.sep))):
            errs.append("missing required release file: %s" % rel)
    return errs


def run_rc_checks(root=ROOT):
    checks = []
    metrics = {}

    def record(name, errs, detail=""):
        checks.append({
            "name": name,
            "status": "PASS" if not errs else "FAIL",
            "detail": detail,
            "errors": list(errs),
        })

    # 1. Dev preflight + release defaults + Static Analysis
    e_dev, fields = preflight.check(root, [("screensaver_private", "0")])
    e_dev += preflight.check_catalog(root, preflight.DEFAULT_CATALOG, preflight.DEFAULT_FORBID, [])
    e_dev += preflight.check_release(root)
    e_dev += preflight.check_static_analysis(root)
    ver = "%s.%s.%s" % (
        fields.get("major_version", "?"),
        fields.get("minor_version", "?"),
        fields.get("build_version", "?"),
    )
    metrics["version"] = ver
    record("preflight-dev", e_dev, "v%s, %d manifest fields, Static Analysis clean" % (ver, len(fields)))

    # 2. Store preflight + in-memory Store archive build (determinism + <= 3.9 MB + V-47 headroom floor + Req 4.5)
    e_store = preflight.check_store(root)
    entries1, _ = package.collect_entries(root, sim_mode=False, store_mode=True)
    entries2, _ = package.collect_entries(root, sim_mode=False, store_mode=True)
    b1, b2 = io.BytesIO(), io.BytesIO()
    package.build_zip(entries1, b1)
    package.build_zip(entries2, b2)
    z1, z2 = b1.getvalue(), b2.getvalue()
    if z1 != z2:
        e_store.append("Store zip is not byte-deterministic across two builds")
    sz_err = package.check_store_size(len(z1))
    if sz_err:
        e_store.append(sz_err)
    hm = package.store_headroom_metrics(len(z1))
    store_md5 = hashlib.md5(z1).hexdigest()
    metrics["store_zip_bytes"] = len(z1)
    metrics["store_zip_max_bytes"] = package.STORE_MAX_BYTES
    metrics["store_headroom_bytes"] = hm["headroom_bytes"]
    metrics["store_headroom_min_bytes"] = package.STORE_HEADROOM_MIN_BYTES
    metrics["store_baseline_bytes"] = package.STORE_BASELINE_BYTES
    metrics["store_delta_vs_baseline_bytes"] = hm["delta_vs_baseline_bytes"]
    metrics["store_zip_md5"] = store_md5
    metrics["store_zip_entries"] = len(entries1)
    record(
        "store-package",
        e_store,
        "%d B (%.2f/%.2f MB), headroom %d B (%.1f KiB >= %.1f KiB floor), %+d B vs V-47, %d entries, md5=%s"
        % (
            len(z1),
            len(z1) / 1e6,
            package.STORE_MAX_BYTES / 1e6,
            hm["headroom_bytes"],
            hm["headroom_kib"],
            hm["min_headroom_kib"],
            hm["delta_vs_baseline_bytes"],
            len(entries1),
            store_md5[:12],
        ),
    )

    # 3. Store branding
    e_brand = preflight.check_brand_images(root)
    brand_bytes = sum(
        os.path.getsize(os.path.join(root, rel.replace("/", os.sep)))
        for rel, _, _ in preflight.STORE_BRAND
        if os.path.isfile(os.path.join(root, rel.replace("/", os.sep)))
    )
    metrics["brand_bytes"] = brand_bytes
    record("store-branding", e_brand, "%d B < %d B budget" % (brand_bytes, preflight.STORE_BRAND_MAX))

    # 4. CDN bundle build & verify (temp dir only)
    tmp = tempfile.mkdtemp(prefix="rc_cdn_")
    try:
        cdn_dir = os.path.join(tmp, "cdn-lib")
        cdn_man, _ = lib_cdn_bundle.write_bundle(cdn_dir, profile="store-delta")
        e_cdn, _ = lib_cdn_bundle.verify_bundle(cdn_dir)
        cdn_meta = cdn_man["cdn"]
        metrics["cdn_species"] = cdn_meta["species_count"]
        metrics["cdn_files"] = cdn_meta["file_count"]
        metrics["cdn_bytes"] = cdn_meta["total_bytes"]
        record(
            "cdn-bundle",
            e_cdn,
            "store-delta %d species, %d files, %d B (%.2f MiB)"
            % (cdn_meta["species_count"], cdn_meta["file_count"], cdn_meta["total_bytes"], cdn_meta["total_mib"]),
        )
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # 5. LIB-01 manifest & RAM budget
    lib_man = lib_manifest_build.build_lib_manifest()
    e_lib = lib_manifest_build.validate_manifest(lib_man)
    sm = lib_man["summary"]
    metrics["catalog_species"] = sm["total_catalog_species"]
    metrics["top7_ram_mib"] = sm["worst_case_top7_active_mib"]
    metrics["steady_ram_mib"] = sm["channel_steady_state_ram_mib"]
    record(
        "lib-manifest-ram",
        e_lib,
        "%d species, %d assets, top-7 %.2f MiB (%.1f%% headroom), steady %.2f MiB"
        % (sm["total_catalog_species"], sm["total_tracked_assets"],
           sm["worst_case_top7_active_mib"], sm["budget_safety_margin_pct"],
           sm["channel_steady_state_ram_mib"]),
    )

    # 6. Provenance audit
    e_prov, _w_prov, prov_summary = provenance_audit.audit_tree(root=root)
    metrics["provenance_images"] = prov_summary["png_count"]
    record(
        "provenance-audit",
        e_prov,
        "%d images + %d LIB-01 assets verified" % (prov_summary["png_count"], prov_summary["lib_manifest_checked"]),
    )

    # 7. Repo hygiene
    e_hyg = repo_hygiene.audit_repo(root=root)
    record("repo-hygiene", e_hyg, "shipped trees clean, active gates clean, 0 secrets")

    # 8. Required release docs & SceneGraph files
    e_docs = check_release_docs(root=root)
    record("release-docs", e_docs, "%d/%d required release files present"
           % (len(REQUIRED_RELEASE_DOCS) - len(e_docs), len(REQUIRED_RELEASE_DOCS)))

    passed = all(c["status"] == "PASS" for c in checks)
    return {
        "passed": passed,
        "checks": checks,
        "metrics": metrics,
        "hardware_blockers": HARDWARE_BLOCKERS,
        "closed_portal_gates": CLOSED_PORTAL_GATES,
    }


def run_selftest():
    print("rc_preflight --selftest:")
    report = run_rc_checks(ROOT)
    if not report["passed"]:
        print("  [FAIL] positive control failed:")
        for c in report["checks"]:
            if c["status"] != "PASS":
                print("    -", c["name"], c["errors"])
        return 1
    print(
        "  [PASS] positive control: %d/%d RC checks PASS (store=%d B, headroom=%d B >= %d B floor, cdn=%d B)"
        % (
            len(report["checks"]),
            len(report["checks"]),
            report["metrics"]["store_zip_bytes"],
            report["metrics"]["store_headroom_bytes"],
            report["metrics"]["store_headroom_min_bytes"],
            report["metrics"]["cdn_bytes"],
        )
    )

    # Negative control 1: missing required release doc must fail check_release_docs
    e_neg = check_release_docs(ROOT, missing_override=["docs/RELEASE-RUNBOOK.md"])
    if not any("docs/RELEASE-RUNBOOK.md" in e for e in e_neg):
        print("  [FAIL] neg-1: missing release doc was not caught")
        return 1
    print("  [PASS] neg-1: missing required release doc caught")

    # Negative control 2 (V-47): breaching STORE_HEADROOM_MIN_BYTES while <= STORE_MAX_BYTES must fail
    breach_sz = package.STORE_MAX_BYTES - package.STORE_HEADROOM_MIN_BYTES + 1
    e_floor = package.check_store_size(breach_sz)
    if not e_floor or "headroom" not in e_floor.lower():
        print("  [FAIL] neg-2: Store headroom floor breach (%d B) was not caught (got=%r)" % (breach_sz, e_floor))
        return 1
    print("  [PASS] neg-2: Store headroom floor breach caught (%d B <= %d B ceiling)" % (breach_sz, package.STORE_MAX_BYTES))

    # Negative control 3: exceeding STORE_MAX_BYTES must fail
    e_ceil = package.check_store_size(package.STORE_MAX_BYTES + 1)
    if not e_ceil or "exceeds hard ceiling" not in e_ceil:
        print("  [FAIL] neg-3: Store ceiling overflow was not caught (got=%r)" % (e_ceil,))
        return 1
    print("  [PASS] neg-3: Store hard ceiling overflow caught")

    # Control 4: closed portal/CDN/privacy items must not reappear as [BLOCKED]
    stale_tokens = (
        "Static Analysis dry-run",
        "public HTTPS CDN hosting",
        "Public HTTPS Privacy Policy URL",
        "Live Roku hardware Store screenshots",
    )
    stale_hits = [
        tok for tok in stale_tokens
        if any(tok.lower() in b.lower() for b in report["hardware_blockers"])
    ]
    if stale_hits or not report["hardware_blockers"] or len(report["closed_portal_gates"]) < 4:
        print("  [FAIL] ctrl-4: stale closed portal items in hardware_blockers: %r" % (stale_hits,))
        return 1
    print("  [PASS] ctrl-4: %d open hardware/portal blockers, %d closed portal gates (0 stale [BLOCKED] items)" % (
        len(report["hardware_blockers"]), len(report["closed_portal_gates"]),
    ))
    print("RC PREFLIGHT SELFTEST: ALL CONTROLS PASSED")
    return 0


def main():
    ap = argparse.ArgumentParser(description="REL-07 automated Release Candidate preflight & readiness report.")
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON report.")
    ap.add_argument("--selftest", action="store_true", help="Run positive + negative control.")
    args = ap.parse_args()

    if args.selftest:
        return run_selftest()

    report = run_rc_checks(ROOT)
    if args.json:
        print(json.dumps(report, indent=2))
        return 0 if report["passed"] else 1

    print("=" * 84)
    print(" AQUARIUM RELEASE CANDIDATE PREFLIGHT (REL-07) — v%s" % report["metrics"]["version"])
    print("=" * 84)
    for c in report["checks"]:
        print("[%s] %-18s %s" % (c["status"], c["name"], c["detail"]))
        for err in c["errors"]:
            print("       ERROR: %s" % err)
    print("-" * 84)
    print("Local RC Readiness: %s (%d/%d PASS)" % (
        "READY (locally)" if report["passed"] else "BLOCKED (local failures)",
        sum(1 for c in report["checks"] if c["status"] == "PASS"),
        len(report["checks"]),
    ))
    print("Closed External / Portal Gates (2026-12-09 E3 / 2026-12-24 CDN refresh):")
    for g in report["closed_portal_gates"]:
        print("  [CLOSED]  %s" % g)
    print("Remaining Hardware / Portal Gates (human-authorized):")
    for b in report["hardware_blockers"]:
        print("  [BLOCKED] %s" % b)
    print("=" * 84)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
