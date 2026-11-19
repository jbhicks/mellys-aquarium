#!/usr/bin/env python3
"""check_all.py - one blocking pre-flight runner for the aquarium repo.

WHY. The gates live in prose (AGENTS.md / AGENT-RUNBOOK.md) across several
tools; a step can be missed because nobody remembered it. This runner owns the
list and blocks on any failure.

Quick (default): preflight, scenery gates, studio asset audit, zip art verify.
Full (--full): adds the fish gate (topology/photo/tank), turn/identity/parity
checks, the package build twice (byte-identical) and the brs-node sim.

The brs-node sim is reported N/A for this channel: a screensaver-only build has
no Main, so brs-node exits EXIT_USER_NAV. The runtime witness is the device.

Usage: python tools/check_all.py [--full] [--timeout SECONDS]
Run with the project venv python (numpy/scipy/Pillow).
Exit 0 iff every applicable stage passes.
"""
import argparse
import hashlib
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = sys.executable

QUICK = [
    ("preflight", [PY, "tools/preflight.py", "--require", "screensaver_private=0"], 300),
    ("photo-tools", [PY, "tools/fish-photo/test_cutout.py"], 300),
    ("turn-tools", [PY, "tools/fish-photo/test_turn.py"], 300),
    # control for the cutout-fidelity VOID law: runs when a direct-2D candidate is installed, SKIPs otherwise
    ("photo-cutout", [PY, "tools/webgl/pilot/photo_cutout_control.py"], 300),
    # REEF-05 per-band density law: silhouette coverage/gap vs the recorded baseline,
    # and zero repeated silhouettes per band. Judges the shipped scene (probe sets REEF_LOBE=0).
    ("reef-density", [PY, "tools/fish-render/scenery/reef_density_probe.py"], 300),
    # REEF-05 item 6: every graze/hide/cleaner/zone/station anchor must sit on the
    # shipped reef layers (source/reef_anchors.brs is generated, so this also
    # catches a layer change that left the anchors behind).
    ("reef-anchors", [PY, "tools/fish-render/scenery/reef_anchors.py", "--check"], 300),
    ("caustics", [PY, "tools/fish-render/scenery/caustics_gate.py"], 300),
    ("floor", [PY, "tools/fish-render/scenery/floor_gate.py"], 300),
    ("studio-assets", [PY, "tools/webgl/pilot/studio_asset_audit.py"], 120),
    # FISH-ART-01: the asset manifest must be current and every recorded file must resolve
    ("asset-manifest", [PY, "tools/webgl/pilot/manifest_check.py"], 120),
    ("zip-art", [PY, "tools/webgl/pilot/zip_verify_art.py"], 300),
]
FULL = [
    ("fish-gate", [PY, "tools/webgl/pilot/fish_gate.py", "--photo"], 2400),
    ("turn2", [PY, "tools/webgl/pilot/turn2_check.py"], 600),
    ("identity-marks", [PY, "tools/webgl/pilot/identity_mark_check.py"], 600),
    ("v1-parity", [PY, "tools/webgl/pilot/v1_parity_check.py"], 600),
]


def tail(text, n=600):
    text = (text or "").strip()
    return text[-n:] if text else ""


def run_stage(name, cmd, timeout):
    t0 = time.time()
    try:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
        out, err = r.stdout, r.stderr
        code = r.returncode
    except subprocess.TimeoutExpired:
        out, err, code = "", "timeout after %ss" % timeout, 124
    dt = time.time() - t0
    status = "PASS" if code == 0 else "FAIL"
    print("[%s] %-14s %5.1fs  %s" % (status, name, dt, " ".join(cmd[:2])))
    if code != 0:
        print(tail(out + "\n" + err))
    return name, status, dt, code


def package_twice():
    """The release law: package twice and the two zips must be byte-identical."""
    hashes = []
    for i in (1, 2):
        t0 = time.time()
        r = subprocess.run([PY, "tools/package.py"], cwd=ROOT, capture_output=True, text=True, timeout=900)
        if r.returncode != 0:
            print("[FAIL] %-14s %5.1fs  package run %d\n%s" % ("package", time.time() - t0, i, tail(r.stdout + r.stderr)))
            return "package", "FAIL", time.time() - t0, r.returncode
        z = os.path.join(ROOT, "dist", "aquarium.zip")
        hashes.append(hashlib.sha256(open(z, "rb").read()).hexdigest())
    same = hashes[0] == hashes[1]
    print("[%s] %-14s        two runs: %s" % ("PASS" if same else "FAIL", "package", "byte-identical" if same else "DIFFER"))
    return "package", "PASS" if same else "FAIL", 0.0, 0 if same else 1


def brs_sim():
    t0 = time.time()
    r = subprocess.run(["npx", "-y", "brs-node", "dist/aquarium.zip", "-a", "60"],
                       cwd=ROOT, capture_output=True, text=True, timeout=240)
    out = r.stdout + r.stderr
    if "No entry point found" in out:
        print("[N/A ] %-14s %5.1fs  screensaver-only build (no Main); witness on device :8087" % ("brs-sim", time.time() - t0))
        return "brs-sim", "N/A", time.time() - t0, 0
    status = "PASS" if r.returncode == 0 else "FAIL"
    print("[%s] %-14s %5.1fs" % (status, "brs-sim", time.time() - t0))
    if status != "PASS":
        print(tail(out))
    return "brs-sim", status, time.time() - t0, r.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--full", action="store_true", help="include the fish gate, turn/identity/parity, package and brs-node")
    ap.add_argument("--timeout", type=int, default=0, help="override every stage timeout")
    args = ap.parse_args()

    stages = QUICK + (FULL if args.full else [])
    if args.timeout:
        stages = [(n, c, args.timeout) for n, c, _ in stages]
    print("check_all: %s mode, %d stages, python=%s" % ("full" if args.full else "quick", len(stages), PY))
    results = [run_stage(*s) for s in stages]
    if args.full:
        results.append(package_twice())
        results.append(brs_sim())

    fails = [r for r in results if r[1] == "FAIL"]
    print("\n%-16s %-5s %s" % ("stage", "state", "time"))
    for name, status, dt, _ in results:
        print("%-16s %-5s %5.1fs" % (name, status, dt))
    print("\ncheck_all: %s (%d pass, %d fail, %d n/a)" % (
        "PASS" if not fails else "FAIL",
        sum(1 for r in results if r[1] == "PASS"),
        len(fails),
        sum(1 for r in results if r[1] == "N/A")))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
