#!/usr/bin/env python3
"""Pin the REEF-03 sea-fan soft-body sway law in coral.js.

REEF-03 (DECISION-LOG 2026-11-19): kit sea-fan motion used to rotate each
fan's WHOLE mesh (~+-0.012 rad/frame). A rigid rotation displaces the stalk
embedded in the colony, so the base slides and reads as dead plastic.

The shipped fix is a per-fan material clone with a vertex bend in the
standard-material vertex shader:

  fsw = clamp((y - y0) / (y1 - y0), 0, 1)^2          # base-still by construction
  famp = (y1 - y0) * 0.022                           # 2.2% of fan height
  dx = (sin(t*0.55+ph)*0.6 + sin(t*1.31+ph*2)*0.4) * famp * fsw
  dz = sin(t*0.41+ph*0.7) * famp * 0.5 * fsw         # traveling cross-axis

Live studio witness: tip motion real (2758 px production / 4605 px at 5x
calibration amplitude). Base-still stands on the geometry argument (zero
offset at fsw=0). Production amplitude kept at 2.2%.

A silent return to rigid whole-mesh rotation, a linear (not quadratic)
height profile, or a drifted amplitude undoes the soft-life acceptance law
without reddening the suite. Nothing else in check_all pins these
literals. Scan de-light / bumpScale=0 is a sibling pin (`scan-delight`).

This stage keeps the SHIPPED SOURCE:

  * tools/webgl/coral.js — famp = (uFanY1 - uFanY0) * 0.022
  * tools/webgl/coral.js — fsw = fsw * fsw (quadratic height)
  * tools/webgl/coral.js — two-frequency X bend (0.55/0.6 + 1.31/0.4)
  * tools/webgl/coral.js — cross-axis Z bend (0.41 * 0.5)

Live sway-on vs sway-OFF browser re-probe stays hand-run. Hero-asset
replacement / far-fan cutouts / V-72 ship remain separate REEF-03/05 clauses.

Usage:
  python tools/webgl/pilot/soft_life_sway_check.py
  python tools/webgl/pilot/soft_life_sway_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
CORAL_JS = os.path.join(ROOT, "tools", "webgl", "coral.js")

PIN_AMP = "0.022"

# Bound pins to the fan-sway uniforms / fsw profile so kit bendX/bendZ
# geometry and unrelated 0.55 floats cannot satisfy by coincidence.
FAMP_RE = re.compile(
    r"float\s+famp\s*=\s*\(\s*uFanY1\s*-\s*uFanY0\s*\)\s*\*\s*"
    r"([0-9]+(?:\.[0-9]+)?)\s*;"
)
FSW_CLAMP_RE = re.compile(
    r"float\s+fsw\s*=\s*clamp\s*\(\s*\(\s*transformed\.y\s*-\s*uFanY0\s*\)\s*/"
    r"\s*max\s*\(\s*uFanY1\s*-\s*uFanY0\s*,\s*0\.01\s*\)\s*,\s*"
    r"0(?:\.0)?\s*,\s*1(?:\.0)?\s*\)\s*;"
)
FSW_QUAD_RE = re.compile(r"\bfsw\s*=\s*fsw\s*\*\s*fsw\s*;")
X_BEND_RE = re.compile(
    r"transformed\.x\s*\+=\s*\(\s*"
    r"sin\s*\(\s*uFanTime\s*\*\s*0\.55\s*\+\s*uFanPhase\s*\)\s*\*\s*0\.6\s*"
    r"\+\s*"
    r"sin\s*\(\s*uFanTime\s*\*\s*1\.31\s*\+\s*uFanPhase\s*\*\s*2(?:\.0)?\s*\)"
    r"\s*\*\s*0\.4\s*\)\s*\*\s*famp\s*\*\s*fsw\s*;"
)
Z_BEND_RE = re.compile(
    r"transformed\.z\s*\+=\s*"
    r"sin\s*\(\s*uFanTime\s*\*\s*0\.41\s*\+\s*uFanPhase\s*\*\s*0\.7\s*\)\s*"
    r"\*\s*famp\s*\*\s*0\.5\s*\*\s*fsw\s*;"
)
# Retired rigid whole-mesh spin class (main.js ~+-0.012 rad/frame).
RIGID_FAN_SPIN_RE = re.compile(
    r"(?:reefFans|swayers)\b[^;]{0,120}\.rotation\.[xyz]\s*[+\-]?=",
    re.I,
)


def check_coral(src: str, label: str) -> list[str]:
    errors: list[str] = []

    am = FAMP_RE.search(src)
    if not am:
        errors.append(
            "%s: float famp = (uFanY1 - uFanY0) * 0.022 missing "
            "(REEF-03 soft-life tip amplitude)" % label
        )
    else:
        amp = am.group(1)
        if amp != PIN_AMP:
            errors.append(
                "%s: famp scale is %s (REEF-03 pin is %s = 2.2%% of fan height)"
                % (label, amp, PIN_AMP)
            )

    if not FSW_CLAMP_RE.search(src):
        errors.append(
            "%s: fsw height clamp from uFanY0/uFanY1 missing "
            "(base-anchored soft-life profile)" % label
        )
    if not FSW_QUAD_RE.search(src):
        errors.append(
            "%s: fsw = fsw * fsw quadratic missing "
            "(linear height re-slides the stalk)" % label
        )
    if not X_BEND_RE.search(src):
        errors.append(
            "%s: two-frequency X bend "
            "(sin(t*0.55+ph)*0.6 + sin(t*1.31+ph*2)*0.4) * famp * fsw missing"
            % label
        )
    if not Z_BEND_RE.search(src):
        errors.append(
            "%s: cross-axis Z bend "
            "sin(t*0.41+ph*0.7) * famp * 0.5 * fsw missing" % label
        )
    if RIGID_FAN_SPIN_RE.search(src):
        errors.append(
            "%s: rigid reefFans/swayers .rotation spin detected "
            "(retired whole-mesh law slides the base)" % label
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

    good = """
        fanMat.onBeforeCompile = (shader) => {
          shader.uniforms.uFanTime = sharedUniforms.uTime;
          shader.uniforms.uFanPhase = { value: phase };
          shader.uniforms.uFanY0 = { value: fm.boundingBox.min.y };
          shader.uniforms.uFanY1 = { value: fm.boundingBox.max.y };
          shader.vertexShader = shader.vertexShader.replace(
            '#include <begin_vertex>', `#include <begin_vertex>
              float fsw = clamp((transformed.y - uFanY0) / max(uFanY1 - uFanY0, 0.01), 0.0, 1.0);
              fsw = fsw * fsw;
              float famp = (uFanY1 - uFanY0) * 0.022;
              transformed.x += (sin(uFanTime * 0.55 + uFanPhase) * 0.6
                              + sin(uFanTime * 1.31 + uFanPhase * 2.0) * 0.4) * famp * fsw;
              transformed.z += sin(uFanTime * 0.41 + uFanPhase * 0.7) * famp * 0.5 * fsw;`);
        };
        // kit geometry bend must not satisfy the soft-life pin
        const bendX = crand(-0.28, 0.28) * h;
"""
    one("shipped coral.js shape PASSES", check_coral(good, "plant"), False)

    amp_drift = good.replace("* 0.022;", "* 0.05;")
    one("famp drift FAILS", check_coral(amp_drift, "plant"), True)

    no_amp = good.replace("float famp = (uFanY1 - uFanY0) * 0.022;\n", "")
    one("missing famp FAILS", check_coral(no_amp, "plant"), True)

    no_quad = good.replace("fsw = fsw * fsw;\n", "")
    one("missing quadratic fsw FAILS", check_coral(no_quad, "plant"), True)

    linear = good.replace(
        "float fsw = clamp((transformed.y - uFanY0) / max(uFanY1 - uFanY0, 0.01), 0.0, 1.0);",
        "float fsw = (transformed.y - uFanY0) / (uFanY1 - uFanY0);",
    )
    one("missing fsw clamp FAILS", check_coral(linear, "plant"), True)

    one_freq = good.replace(
        "(sin(uFanTime * 0.55 + uFanPhase) * 0.6\n"
        "                              + sin(uFanTime * 1.31 + uFanPhase * 2.0) * 0.4)",
        "sin(uFanTime * 0.55 + uFanPhase)",
    )
    one("single-frequency X FAILS", check_coral(one_freq, "plant"), True)

    no_z = good.replace(
        "transformed.z += sin(uFanTime * 0.41 + uFanPhase * 0.7) * famp * 0.5 * fsw;",
        "",
    )
    one("missing Z cross-axis FAILS", check_coral(no_z, "plant"), True)

    rigid = good + "\n        for (const f of swayers) f.rotation.y += 0.012;\n"
    one("rigid swayers.rotation spin FAILS", check_coral(rigid, "plant"), True)

    # Unrelated 0.55 / kit bendX must not clear a missing soft-life block.
    decoy = """
      g.scale(0.55 * scale, 0.55 * scale, 0.55 * scale);
      const bendX = crand(-0.28, 0.28) * h;
      float cm = cnoise(vCW * 3.1) * 0.55;
"""
    one("decoy 0.55 / kit bendX FAILS", check_coral(decoy, "plant"), True)

    print(
        "soft_life_sway_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read coral.js",
    )
    ap.add_argument(
        "--coral",
        default=CORAL_JS,
        help="coral.js path (default: shipped tools/webgl/coral.js)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    path = args.coral
    if not os.path.isfile(path):
        print("soft-life-sway FAIL: missing %s" % path)
        return 2

    src = open(path, encoding="utf-8").read()
    errors = check_coral(src, path)

    if errors:
        print("soft-life-sway FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("soft-life-sway PASS")
    print("  coral=%s" % path)
    print("  famp=0.022 quadratic-fsw X(0.55/0.6+1.31/0.4) Z(0.41*0.5)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
