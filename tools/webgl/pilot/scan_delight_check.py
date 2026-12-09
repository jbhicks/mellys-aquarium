#!/usr/bin/env python3
"""Pin the REEF-03 scan de-light / no-albedo-as-height law in coral.js.

REEF-03 (DECISION-LOG 2026-11-19, measured via delit_ab.py): photogrammetric
albedo carries baked capture shading. tuneScanMaterial (a) divides out the
map's LOW-FREQUENCY luma in-shader — textureLod(map, vMapUv, 4.0), gain
clamped 0.45..2.2, raised to scanDelit so 0 restores the old law — and (b)
drops albedo-as-height: bumpScale 0 (bumpMap kept only for the probe).

A silent return to bumpScale > 0 doubles scan shadows as fake relief; a
silent scanDelit default of 0 (or missing mip-4 path) restores the old pow
LIFT without reddening the suite. Nothing else in check_all pins these.

This stage keeps the SHIPPED SOURCE:

  * tools/webgl/coral.js — export const scanDelit = { value: 1.0 }
  * tools/webgl/coral.js — tuneScanMaterial: bumpScale = 0
  * tools/webgl/coral.js — textureLod(map, vMapUv, 4.0) de-light
  * tools/webgl/reef.js  — scan loader still calls tuneScanMaterial(m) (fallback main.js)

Live browser delit A/B stays hand-run. Hero-asset replacement / soft-life
art batches remain separate REEF-03 clauses (not this pin).

Usage:
  python tools/webgl/pilot/scan_delight_check.py
  python tools/webgl/pilot/scan_delight_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CORAL_JS = os.path.join(ROOT, "tools", "webgl", "coral.js")
REEF_JS = os.path.join(ROOT, "tools", "webgl", "reef.js")
MAIN_JS = os.path.join(ROOT, "tools", "webgl", "main.js")

SCAN_DELIT_RE = re.compile(
    r"export\s+const\s+scanDelit\s*=\s*\{\s*value\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*\}\s*;"
)
# Bound to tuneScanMaterial so kit coral / vendor bumpScale cannot satisfy.
TUNE_FN_RE = re.compile(
    r"export\s+function\s+tuneScanMaterial\s*\(\s*m\s*\)\s*\{",
)
BUMP_SCALE_RE = re.compile(r"\bm\.bumpScale\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*;")
TEXTURE_LOD_RE = re.compile(
    r"textureLod\s*\(\s*map\s*,\s*vMapUv\s*,\s*4(?:\.0)?\s*\)"
)
GAIN_CLAMP_RE = re.compile(
    r"clamp\s*\([^;]*?,\s*0\.45\s*,\s*2\.2\s*\)"
)
VERTEX_COLORS_OFF_RE = re.compile(r"\bm\.vertexColors\s*=\s*false\s*;")
MAIN_TUNE_CALL_RE = re.compile(r"\btuneScanMaterial\s*\(\s*m\s*\)\s*;")


def extract_tune_body(src: str) -> str | None:
    m = TUNE_FN_RE.search(src)
    if not m:
        return None
    start = m.end()
    # Next top-level export after the function opens.
    end_m = re.search(r"\nexport\s+(?:function|const|let|var|class)\b", src[start:])
    end = start + end_m.start() if end_m else len(src)
    return src[start:end]


def check_coral(src: str, label: str) -> list[str]:
    errors: list[str] = []

    dm = SCAN_DELIT_RE.search(src)
    if not dm:
        errors.append(
            "%s: export const scanDelit = { value: 1.0 } missing" % label
        )
    else:
        val = dm.group(1)
        if val != "1.0" and val != "1":
            errors.append(
                "%s: scanDelit default is %s (REEF-03 pin is 1.0; "
                "0 restores the old pow-lift law)" % (label, val)
            )

    body = extract_tune_body(src)
    if body is None:
        errors.append("%s: export function tuneScanMaterial(m) missing" % label)
        return errors

    bm = BUMP_SCALE_RE.search(body)
    if not bm:
        errors.append(
            "%s: tuneScanMaterial m.bumpScale = 0 missing "
            "(albedo-as-height ban)" % label
        )
    else:
        scale = bm.group(1)
        if scale != "0" and scale != "0.0":
            errors.append(
                "%s: tuneScanMaterial bumpScale is %s "
                "(REEF-03 pin is 0; pigment is not height)" % (label, scale)
            )

    if not TEXTURE_LOD_RE.search(body):
        errors.append(
            "%s: textureLod(map, vMapUv, 4.0) mip-4 de-light missing" % label
        )
    if not GAIN_CLAMP_RE.search(body):
        errors.append(
            "%s: de-light gain clamp 0.45..2.2 missing" % label
        )
    if not VERTEX_COLORS_OFF_RE.search(body):
        errors.append(
            "%s: m.vertexColors = false missing "
            "(capture-residue COLOR_0 must not veto texture)" % label
        )
    return errors


def check_main(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not MAIN_TUNE_CALL_RE.search(src):
        errors.append(
            "%s: tuneScanMaterial(m) call missing "
            "(scan loader must apply the de-light law)" % label
        )
    return errors


def selftest() -> int:
    """Plant forged snippets: each regression class must be caught."""
    bad = 0
    n = 0

    def one(label: str, errs: list[str], expect_fail: bool):
        nonlocal bad, n
        n += 1
        failed = bool(errs)
        ok = failed == expect_fail
        print(
            "%-6s %-55s expect_fail=%s got_fail=%s errs=%d"
            % ("ok" if ok else "BROKEN", label, expect_fail, failed, len(errs))
        )
        if not ok:
            bad += 1
            for e in errs:
                print("        -", e)

    good_coral = """
export const scanDelit = { value: 1.0 };

export function tuneScanMaterial(m) {
  m.vertexColors = false;
  if (m.map) {
    m.bumpMap = m.map;
    m.bumpScale = 0; // clause: pigment is not height
  }
  m.onBeforeCompile = (sh) => {
    sh.fragmentShader = sh.fragmentShader.replace(
      '#include <map_fragment>',
      `#include <map_fragment>
      float _lowL = dot(textureLod(map, vMapUv, 4.0).rgb, vec3(0.299, 0.587, 0.114));
      diffuseColor.rgb *= pow(clamp(mean / max(_lowL, 0.05), 0.45, 2.2), scanDelit);`);
  };
}

export function buildCorals(scene, sharedUniforms) {
  // kit path must not satisfy the scan pin
  m.bumpScale = 0.35;
}
"""
    one("shipped coral.js shape PASSES", check_coral(good_coral, "plant"), False)

    retired_delit = good_coral.replace(
        "export const scanDelit = { value: 1.0 };",
        "export const scanDelit = { value: 0.0 };",
    )
    one("scanDelit default 0 FAILS", check_coral(retired_delit, "plant"), True)

    bump_on = good_coral.replace("m.bumpScale = 0;", "m.bumpScale = 0.08;")
    one("bumpScale > 0 FAILS", check_coral(bump_on, "plant"), True)

    no_bump = good_coral.replace("m.bumpScale = 0; // clause: pigment is not height\n", "")
    one("missing bumpScale FAILS", check_coral(no_bump, "plant"), True)

    no_lod = good_coral.replace("textureLod(map, vMapUv, 4.0)", "texture2D(map, vMapUv)")
    one("missing mip-4 textureLod FAILS", check_coral(no_lod, "plant"), True)

    no_clamp = good_coral.replace("0.45, 2.2", "0.1, 4.0")
    one("gain clamp drift FAILS", check_coral(no_clamp, "plant"), True)

    vc_on = good_coral.replace("m.vertexColors = false;", "m.vertexColors = true;")
    one("vertexColors true FAILS", check_coral(vc_on, "plant"), True)

    no_fn = """
export const scanDelit = { value: 1.0 };
export function other(m) { m.bumpScale = 0; }
"""
    one("missing tuneScanMaterial FAILS", check_coral(no_fn, "plant"), True)

    # Kit-path bumpScale outside tuneScanMaterial must not clear a missing pin.
    kit_only = """
export const scanDelit = { value: 1.0 };
export function tuneScanMaterial(m) {
  m.vertexColors = false;
  float _lowL = textureLod(map, vMapUv, 4.0);
  clamp(x, 0.45, 2.2);
}
export function buildCorals() { m.bumpScale = 0; }
"""
    one("kit bumpScale cannot satisfy tune pin", check_coral(kit_only, "plant"), True)

    good_main = """
      for (const m of mats) if (m) tuneScanMaterial(m);
"""
    one("shipped main.js call PASSES", check_main(good_main, "plant"), False)

    no_call = """
      for (const m of mats) if (m) patchCausticField(m, shared);
"""
    one("missing tuneScanMaterial call FAILS", check_main(no_call, "plant"), True)

    print(
        "scan_delight_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read coral.js / main.js",
    )
    ap.add_argument(
        "--coral",
        default=CORAL_JS,
        help="coral.js path (default: shipped tools/webgl/coral.js)",
    )
    ap.add_argument(
        "--main",
        default=REEF_JS if os.path.isfile(REEF_JS) else MAIN_JS,
        help="scan loader JS path (default: shipped tools/webgl/reef.js, fallback main.js)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    for path, label in ((args.coral, "coral"), (args.main, "main")):
        if not os.path.isfile(path):
            print("scan-delight FAIL: missing %s" % path)
            return 2

    coral_src = open(args.coral, encoding="utf-8").read()
    main_src = open(args.main, encoding="utf-8").read()
    errors = check_coral(coral_src, args.coral) + check_main(main_src, args.main)

    if errors:
        print("scan-delight FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("scan-delight PASS")
    print("  coral=%s" % args.coral)
    print("  main=%s" % args.main)
    print("  scanDelit=1.0 bumpScale=0 textureLod mip=4 gain=0.45..2.2")
    return 0


if __name__ == "__main__":
    sys.exit(main())
