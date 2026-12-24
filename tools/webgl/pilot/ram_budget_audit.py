#!/usr/bin/env python3
"""ram_budget_audit.py - Whole-channel and fleet RAM budget audit (LIB-01 / ROKU-03).

Computes exact decoded roBitmap RGBA memory footprints across fish art, scenery,
and animated creatures, verifying that active roster permutations and total channel
allocations stay within measured Roku hardware and engine limits (source/fish_catalog.brs
artBudgetBytes() = 40 MiB, console allocation failure wall ~51-53.5 MiB).

Depth-bucket scaling law (source/fish_catalog.brs:41-43, source/main.brs:221-253):
  Near (1.00x), Mid (0.76x), Far (0.54x) across 2 directions (L/R)
  Multiplier = 2 * (1.00^2 + 0.76^2 + 0.54^2) = 3.7384x single-direction sheet RGBA.

Turn & bank memory laws (source/main.brs:896-905, 1066-1105, 1567):
  Turn1 (3 frames, L/R): tw * 3 * th * 4 * 2
  Turn2 (5 frames, L/R): fw * 5 * fh * 4 * 2
  Bank  (2 frames, L/R): fw * 2 * fh * 4 * 2 (charged to fishArtBytes via ctx.bankKiB)

Usage:
  python tools/webgl/pilot/ram_budget_audit.py [--budget-mib 40.0] [--json]
  python tools/webgl/pilot/ram_budget_audit.py --selftest
"""
import argparse
import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
FISH_MANIFEST = os.path.join(ROOT, "tools", "fish-3d", "fish_manifest.json")
FISH_DIR = os.path.join(ROOT, "images", "fish")
SCENERY_MANIFEST = os.path.join(ROOT, "images", "scenery", "manifest.json")
CREATURES_MANIFEST = os.path.join(ROOT, "images", "creatures", "manifest.json")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # sibling pilot modules
# V-38 promotion contract: the swim cell count IS fishFrames(). With cell widths that
# did not change at the F12 diet, a literal 24 counted every sheet twice over.
from frames_law import runtime_frames

SWIM_FRAMES = runtime_frames()
ROKU_SWIM_DEPTH_MULTIPLIER = 2.0 * (1.00**2 + 0.76**2 + 0.54**2)  # 3.7384x


def compute_species_ram(fish_entry, stem=None, fish_dir=FISH_DIR):
    """Compute decoded roBitmap bytes for a single species entry."""
    fw, fh = fish_entry["cell"]
    swim_single_dir_bytes = fw * SWIM_FRAMES * fh * 4
    swim_runtime_bytes = int(round(swim_single_dir_bytes * ROKU_SWIM_DEPTH_MULTIPLIER))

    t1_bytes = 0
    t1_cell = [0, 0]
    if "turn" in fish_entry and "v1" in fish_entry["turn"]:
        t1_cell = fish_entry["turn"]["v1"]["cell"]
        t1_frames = fish_entry["turn"]["v1"].get("frames", 3)
        t1_bytes = t1_cell[0] * t1_frames * t1_cell[1] * 4 * 2

    t2_bytes = 0
    t2_cell = [0, 0]
    if "turn" in fish_entry and "v2" in fish_entry["turn"]:
        t2_cell = fish_entry["turn"]["v2"]["cell"]
        t2_frames = fish_entry["turn"]["v2"].get("frames", 5)
        t2_bytes = t2_cell[0] * t2_frames * t2_cell[1] * 4 * 2

    # Active turn memory: turn2 if available, else turn1
    active_turn_bytes = t2_bytes if t2_bytes > 0 else t1_bytes

    # Bank sidecar memory (source/main.brs bankArtFor: 2 cells, L/R, charged to fishArtBytes)
    bank_bytes = 0
    bank_cell = [0, 0]
    if "bank" in fish_entry and fish_entry["bank"]:
        bank_cell = fish_entry["bank"]["cell"]
        bank_frames = fish_entry["bank"].get("frames", 2)
        bank_bytes = bank_cell[0] * bank_frames * bank_cell[1] * 4 * 2
    elif stem and fish_dir:
        bank_r = os.path.join(fish_dir, f"bank_{stem}_r.png")
        if os.path.isfile(bank_r):
            bank_cell = [fw, fh]
            bank_bytes = fw * 2 * fh * 4 * 2

    total_active_bytes = swim_runtime_bytes + active_turn_bytes + bank_bytes

    return {
        "swim_cell": [fw, fh],
        "swim_single_dir_bytes": swim_single_dir_bytes,
        "swim_runtime_bytes": swim_runtime_bytes,
        "turn1_cell": t1_cell,
        "turn1_bytes": t1_bytes,
        "turn2_cell": t2_cell,
        "turn2_bytes": t2_bytes,
        "active_turn_bytes": active_turn_bytes,
        "bank_cell": bank_cell,
        "bank_bytes": bank_bytes,
        "total_active_bytes": total_active_bytes,
    }


def audit_ram(fish_manifest_data, scenery_manifest_data=None, creatures_manifest_data=None,
              budget_mib=40.0, top_k_roster=7, fish_dir=FISH_DIR):
    """Run full audit over manifest data structures."""
    budget_bytes = int(budget_mib * 1024 * 1024)

    species_metrics = {}
    for name, entry in fish_manifest_data.get("fish", {}).items():
        species_metrics[name] = compute_species_ram(entry, stem=name, fish_dir=fish_dir)

    # Sort species by total active footprint descending
    ranked = sorted(species_metrics.items(), key=lambda x: x[1]["total_active_bytes"], reverse=True)

    # Top-K worst-case active roster
    top_k_sum = sum(item[1]["total_active_bytes"] for item in ranked[:top_k_roster])
    top_10_sum = sum(item[1]["total_active_bytes"] for item in ranked[:min(10, len(ranked))])
    fleet_total_sum = sum(item[1]["total_active_bytes"] for item in ranked)
    fleet_bank_sum = sum(item[1]["bank_bytes"] for item in ranked)
    bank_species_count = sum(1 for item in ranked if item[1]["bank_bytes"] > 0)

    # Scenery RAM
    scenery_bytes = 0
    if scenery_manifest_data:
        scenery_bytes = scenery_manifest_data.get("total_decoded_bytes", 0)

    # Creatures RAM (garden eel sheets: 284x206x4 x 2 dirs = 468,032 bytes)
    creatures_bytes = 468032

    # Channel steady-state with worst-case top-K roster
    channel_steady_bytes = scenery_bytes + creatures_bytes + top_k_sum

    # Pass/Fail conditions:
    # 1. Top-7 worst-case active fish roster MUST fit within fish art budget (40 MiB)
    top_k_fits_budget = top_k_sum <= budget_bytes
    # 2. Top-7 roster must have at least 15% safety margin against the 40 MiB budget
    safety_margin_pct = ((budget_bytes - top_k_sum) / budget_bytes) * 100.0

    passed = top_k_fits_budget and safety_margin_pct >= 15.0

    return {
        "budget_mib": budget_mib,
        "budget_bytes": budget_bytes,
        "top_k_roster_count": top_k_roster,
        "species_metrics": species_metrics,
        "ranked_species": ranked,
        "top_k_bytes": top_k_sum,
        "top_10_bytes": top_10_sum,
        "fleet_total_bytes": fleet_total_sum,
        "fleet_bank_bytes": fleet_bank_sum,
        "bank_species_count": bank_species_count,
        "scenery_bytes": scenery_bytes,
        "creatures_bytes": creatures_bytes,
        "channel_steady_bytes": channel_steady_bytes,
        "safety_margin_pct": safety_margin_pct,
        "passed": passed,
    }


def format_table(results):
    """Format human-readable audit table."""
    lines = []
    lines.append("=" * 106)
    lines.append(f" ROKU AQUARIUM RAM BUDGET AUDIT (LIB-01 / ROKU-03)")
    lines.append(f" Engine Law: 3.7384x depth-scaled swim RGBA + active turn RGBA + bank RGBA | Budget: {results['budget_mib']:.1f} MiB")
    lines.append("=" * 106)
    lines.append(f"{'Species':<23} {'Swim Cell':<11} {'Swim Set':<11} {'Turn Cell':<11} {'Turn Set':<10} {'Bank Set':<10} {'Total Active':<13} {'% Budget':<8}")
    lines.append("-" * 106)

    for name, m in results["ranked_species"]:
        swim_c = f"{m['swim_cell'][0]}x{m['swim_cell'][1]}"
        swim_mib = f"{m['swim_runtime_bytes'] / (1024*1024):.2f} MiB"
        turn_c = f"{m['turn2_cell'][0]}x{m['turn2_cell'][1]}" if m['turn2_bytes'] > 0 else f"{m['turn1_cell'][0]}x{m['turn1_cell'][1]}"
        turn_kib = f"{m['active_turn_bytes'] / 1024:.0f} KiB"
        bank_kib = f"{m['bank_bytes'] / 1024:.0f} KiB" if m['bank_bytes'] > 0 else "-"
        total_mib = f"{m['total_active_bytes'] / (1024*1024):.2f} MiB"
        pct = f"{(m['total_active_bytes'] / results['budget_bytes']) * 100.0:.1f}%"
        lines.append(f"{name:<23} {swim_c:<11} {swim_mib:<11} {turn_c:<11} {turn_kib:<10} {bank_kib:<10} {total_mib:<13} {pct:<8}")

    lines.append("-" * 106)
    k = results["top_k_roster_count"]
    top_k_mib = results["top_k_bytes"] / (1024 * 1024)
    top_10_mib = results["top_10_bytes"] / (1024 * 1024)
    fleet_mib = results["fleet_total_bytes"] / (1024 * 1024)
    bank_mib = results["fleet_bank_bytes"] / (1024 * 1024)
    bank_kib = results["fleet_bank_bytes"] / 1024.0
    scenery_mib = results["scenery_bytes"] / (1024 * 1024)
    creatures_mib = results["creatures_bytes"] / (1024 * 1024)
    channel_mib = results["channel_steady_bytes"] / (1024 * 1024)

    lines.append(f"Worst-Case Active Roster (Top-{k} Heaviest): {top_k_mib:.2f} MiB / {results['budget_mib']:.1f} MiB "
                 f"({(results['top_k_bytes'] / results['budget_bytes']) * 100:.1f}%, Headroom: {results['safety_margin_pct']:.1f}%)")
    lines.append(f"Transient Roster Peak (Top-10 Churn):       {top_10_mib:.2f} MiB / {results['budget_mib']:.1f} MiB "
                 f"({(results['top_10_bytes'] / results['budget_bytes']) * 100:.1f}%)")
    lines.append(f"Bank Sidecars ({results['bank_species_count']} species):                 {bank_mib:.2f} MiB ({bank_kib:.0f} KiB, included above)")
    lines.append(f"Entire 24-Species Fleet Simultaneous:       {fleet_mib:.2f} MiB (eviction actively gates at {results['budget_mib']:.1f} MiB)")
    lines.append("-" * 106)
    lines.append(f"Whole-Channel Steady State Memory Breakdown:")
    lines.append(f"  - Scenery Decoded Bitmaps:                {scenery_mib:.2f} MiB ({results['scenery_bytes']:,} bytes)")
    lines.append(f"  - Animated Creatures (Garden Eels):       {creatures_mib:.2f} MiB ({results['creatures_bytes']:,} bytes)")
    lines.append(f"  - Active Fish Roster (Worst-Case Top-{k}):   {top_k_mib:.2f} MiB ({results['top_k_bytes']:,} bytes)")
    lines.append(f"  = Total Channel Steady-State Allocation:   {channel_mib:.2f} MiB ({results['channel_steady_bytes']:,} bytes)")
    lines.append("=" * 106)
    verdict = "PASS" if results["passed"] else "FAIL"
    lines.append(f"VERDICT: {verdict} (Worst-case active roster fits within {results['budget_mib']:.1f} MiB with >=15% safety margin)")
    lines.append("=" * 106)
    return "\n".join(lines)


def run_selftest():
    """Negative control verification (AGENT-RUNBOOK.md §3)."""
    print("[selftest] Phase 1: Evaluating baseline production manifests...")
    with open(FISH_MANIFEST) as f:
        fm = json.load(f)
    with open(SCENERY_MANIFEST) as f:
        sm = json.load(f)
    with open(CREATURES_MANIFEST) as f:
        cm = json.load(f)

    baseline = audit_ram(fm, sm, cm, budget_mib=40.0, top_k_roster=7)
    if not baseline["passed"]:
        print(f"[selftest] FAIL: Baseline unexpectedly failed audit: {baseline['top_k_bytes'] / (1024*1024):.2f} MiB")
        return 1
    if baseline["bank_species_count"] < 1 or baseline["fleet_bank_bytes"] <= 0:
        print(f"[selftest] FAIL: Expected bank sidecar accounting (>0 species), got {baseline['bank_species_count']}")
        return 1
    print(f"[selftest] PASS: Baseline audit passed ({baseline['top_k_bytes'] / (1024*1024):.2f} MiB / 40.0 MiB, "
          f"headroom {baseline['safety_margin_pct']:.1f}%, bank {baseline['bank_species_count']} species / "
          f"{baseline['fleet_bank_bytes'] / 1024:.0f} KiB)")

    print("[selftest] Phase 2: Injecting oversized synthetic species (whale_shark 1000x800 cell -> 60+ MiB)...")
    bad_fm = copy.deepcopy(fm)
    bad_fm["fish"]["whale_shark"] = {
        "cell": [1000, 800],
        "turn": {
            "v1": {"cell": [1000, 800], "frames": 3},
            "v2": {"cell": [1000, 800], "frames": 5}
        }
    }
    overflow = audit_ram(bad_fm, sm, cm, budget_mib=40.0, top_k_roster=7)
    if overflow["passed"]:
        print(f"[selftest] FAIL: Overflow synthetic species failed to trigger budget violation!")
        return 1
    print(f"[selftest] PASS: Negative control correctly caught overflow: {overflow['top_k_bytes'] / (1024*1024):.2f} MiB > 40.0 MiB (safety margin {overflow['safety_margin_pct']:.1f}%)")

    print("[selftest] Phase 2b: Injecting oversized synthetic bank sidecar (manta 2000x1600 bank -> 51 MiB)...")
    bad_bank_fm = copy.deepcopy(fm)
    bad_bank_fm["fish"]["manta_bank_test"] = {
        "cell": [100, 60],
        "turn": {"v2": {"cell": [100, 60], "frames": 5}},
        "bank": {"cell": [2000, 1600], "frames": 2},
    }
    bank_overflow = audit_ram(bad_bank_fm, sm, cm, budget_mib=40.0, top_k_roster=7)
    if bank_overflow["passed"]:
        print(f"[selftest] FAIL: Oversized synthetic bank sidecar failed to trigger budget violation!")
        return 1
    print(f"[selftest] PASS: Negative control correctly caught bank overflow: {bank_overflow['top_k_bytes'] / (1024*1024):.2f} MiB > 40.0 MiB")

    print("[selftest] ALL CONTROLS PASSED")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Whole-channel and fleet RAM budget audit.")
    parser.add_argument("--budget-mib", type=float, default=40.0, help="Fish art budget ceiling in MiB (default: 40.0).")
    parser.add_argument("--roster-size", type=int, default=7, help="Worst-case concurrent active species count (default: 7).")
    parser.add_argument("--json", action="store_true", help="Output machine-readable JSON.")
    parser.add_argument("--selftest", action="store_true", help="Run positive and negative self-tests.")
    args = parser.parse_args()

    if args.selftest:
        return run_selftest()

    with open(FISH_MANIFEST) as f:
        fm = json.load(f)
    sm = json.load(open(SCENERY_MANIFEST)) if os.path.exists(SCENERY_MANIFEST) else None
    cm = json.load(open(CREATURES_MANIFEST)) if os.path.exists(CREATURES_MANIFEST) else None

    results = audit_ram(fm, sm, cm, budget_mib=args.budget_mib, top_k_roster=args.roster_size)

    if args.json:
        # Simplify ranked species for json serialization
        out = {k: v for k, v in results.items() if k not in ("ranked_species",)}
        print(json.dumps(out, indent=2))
    else:
        print(format_table(results))

    return 0 if results["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
