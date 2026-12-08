#!/usr/bin/env python3
"""Pin the REEF-09 / V-72 fan cutout GLB to tracked bytes.

The mid-fan cutouts shipped while FAN_FAR_CARD_URL still pointed at
gitignored /tmp/v66/fan_far_card.glb — studio_asset_audit never saw it, and a
missing file silently fell back to the 72k-face scan. This stage refuses:

  * a URL under /tmp/
  * a missing tracked file
  * a sha256 that is not the measured V-66 rebuild pin
  * a GLB that is not the 8-tri / 4-BLEND crossed-card contract

Usage:
  python tools/webgl/pilot/fan_card_asset_check.py
  python tools/webgl/pilot/fan_card_asset_check.py --json
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
MAIN = os.path.join(ROOT, "tools", "webgl", "main.js")
# Measured V-66 fixed rebuild (not the half-size 244d047f… bake). Same pin as
# pilot/fixtures/reef09_mid_fan_v{1,3}.txt and media/reef09 recovery.
PIN_SHA256 = "f376a8a569f40e01f32708799026aef007487f37b01afe44fad75fcd92048063"
PIN_TRIS = 8
PIN_MESHES = 4
URL_RE = re.compile(
    r"const\s+FAN_FAR_CARD_URL\s*=\s*['\"]([^'\"]+)['\"]\s*;"
)
CUTOUT_XZ_RE = re.compile(
    r"\{\s*x:\s*(-?\d+(?:\.\d+)?)\s*,\s*z:\s*(-?\d+(?:\.\d+)?)"
    r"[^}]*cutout:\s*true\s*\}",
    re.S,
)
# Far places accepted by V-72 option E + mid mop-up PASS set.
REQUIRED_CUTOUT_XZ = {
    (11.0, -11.0),
    (24.0, -2.0),
    (-20.0, 12.0),
    (-6.0, -16.0),
    (-8.0, -30.0),
    (14.0, -28.0),
}
NEAR_KEEP_XZ = (3.0, 26.0)


def read_url(main_src: str) -> str:
    m = URL_RE.search(main_src)
    if not m:
        raise SystemExit("FAN_FAR_CARD_URL assignment missing from main.js")
    return m.group(1)


def glb_contract(path: str) -> dict:
    with open(path, "rb") as f:
        magic, version, _length = struct.unpack("<4sII", f.read(12))
        if magic != b"glTF":
            raise ValueError("not a GLB (bad magic)")
        chunk_len, chunk_type = struct.unpack("<I4s", f.read(8))
        if chunk_type != b"JSON":
            raise ValueError("GLB first chunk is not JSON")
        js = json.loads(f.read(chunk_len))
    meshes = js.get("meshes") or []
    tris = 0
    for mesh in meshes:
        for prim in mesh.get("primitives") or []:
            mode = prim.get("mode", 4)  # TRIANGLES
            if "indices" not in prim:
                continue
            acc = js["accessors"][prim["indices"]]
            n = acc["count"]
            if mode == 4:
                tris += n // 3
    mats = js.get("materials") or []
    return {
        "version": version,
        "meshes": len(meshes),
        "tris": tris,
        "alphaMode": [m.get("alphaMode") for m in mats],
        "doubleSided": [m.get("doubleSided") for m in mats],
    }


def cutout_xz(main_src: str) -> set[tuple[float, float]]:
    # Restrict to the fan_med places block so other cutout:true cannot confuse.
    block_m = re.search(
        r"file:\s*'fan_med/fan_coral_med_small\.glb'.*?places:\s*\[(.*?)\n\s*\]\s*\}",
        main_src,
        re.S,
    )
    if not block_m:
        raise SystemExit("fan_med places block not found in main.js")
    block = block_m.group(1)
    out: set[tuple[float, float]] = set()
    for m in CUTOUT_XZ_RE.finditer(block):
        out.add((float(m.group(1)), float(m.group(2))))
    return out


def main() -> int:
    want_json = "--json" in sys.argv
    src = open(MAIN, encoding="utf-8").read()
    url = read_url(src)
    report: dict = {"url": url, "ok": True, "errors": []}

    if url.startswith("/tmp/") or "/tmp/" in url:
        report["ok"] = False
        report["errors"].append("FAN_FAR_CARD_URL must not live under /tmp/ (got %r)" % url)
    if not url.startswith("/tools/webgl/"):
        report["ok"] = False
        report["errors"].append("FAN_FAR_CARD_URL must be under /tools/webgl/ (got %r)" % url)

    rel = url.lstrip("/")
    path = os.path.join(ROOT, rel)
    report["path"] = path
    if not os.path.isfile(path):
        report["ok"] = False
        report["errors"].append("missing tracked cutout GLB: %s" % rel)
        if want_json:
            print(json.dumps(report, indent=2))
        else:
            print("fan-card-asset FAIL")
            for e in report["errors"]:
                print(" -", e)
        return 1

    digest = hashlib.sha256(open(path, "rb").read()).hexdigest()
    report["sha256"] = digest
    report["sha256_pin"] = PIN_SHA256
    if digest != PIN_SHA256:
        report["ok"] = False
        report["errors"].append(
            "sha256 mismatch: got %s want %s" % (digest, PIN_SHA256)
        )

    try:
        contract = glb_contract(path)
    except Exception as e:
        report["ok"] = False
        report["errors"].append("GLB parse failed: %s" % e)
        contract = {}
    report["contract"] = contract
    if contract.get("tris") != PIN_TRIS:
        report["ok"] = False
        report["errors"].append(
            "tris %r != pin %d" % (contract.get("tris"), PIN_TRIS)
        )
    if contract.get("meshes") != PIN_MESHES:
        report["ok"] = False
        report["errors"].append(
            "meshes %r != pin %d" % (contract.get("meshes"), PIN_MESHES)
        )
    alphas = contract.get("alphaMode") or []
    if alphas and any(a != "BLEND" for a in alphas):
        report["ok"] = False
        report["errors"].append("expected all materials alphaMode=BLEND, got %r" % alphas)
    sides = contract.get("doubleSided") or []
    if sides and any(s is not True for s in sides):
        report["ok"] = False
        report["errors"].append("expected all materials doubleSided=true, got %r" % sides)

    found = cutout_xz(src)
    report["cutout_xz"] = sorted(found)
    missing = sorted(REQUIRED_CUTOUT_XZ - found)
    if missing:
        report["ok"] = False
        report["errors"].append("missing cutout:true places %s" % missing)
    # Near keep must NOT be cutout.
    if NEAR_KEEP_XZ in found:
        report["ok"] = False
        report["errors"].append(
            "near keep %s must remain a full scan (cutout:true found)" % (NEAR_KEEP_XZ,)
        )

    if want_json:
        print(json.dumps(report, indent=2))
    else:
        print("fan-card-asset:", "PASS" if report["ok"] else "FAIL")
        print("  url=%s" % url)
        print("  sha256=%s" % digest)
        if contract:
            print("  tris=%s meshes=%s" % (contract.get("tris"), contract.get("meshes")))
        print("  cutout_xz=%s" % sorted(found))
        for e in report["errors"]:
            print(" -", e)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
