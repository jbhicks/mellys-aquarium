#!/usr/bin/env python3
"""Pin the witness-list living-light / caustics audit dials in shipped source.

The "alive" witness list (AGENTS.md) includes caustics/wet-specular living
light. The re-runnable probe is tools/webgl/pilot/caustics_audit.js (fetch+eval
on the live studio, then window.__causticsAudit()). Laws:

  1. sand dapple moves; cfade taper intact (far ~0, near alive)
  2. fish carry the dapple via uCaustic (0.93 + 0.14 * caustic)
  3. wet fish / matte coral, zero clipped highlight pixels
  4. solids share the field with orientation pow(N.y, uCFExp)

Those laws were stamped DONE on BOARD and re-verified 2026-11-18/19
(DECISION-LOG). The dials that produce them live in water.js /
fish-shader.js / coral.js — but nothing in check_all pinned them, so a
silent return to a dead field (amp 0, missing patchCausticField, retired
fish multiply, matte fish / shiny coral) would not redden the suite.

This stage keeps the SHIPPED SOURCE and attests the measured fixture:

  * tools/webgl/water.js — uField 1.0, uCFExp 2.0, amp 0.085, cfade 0.016,
    pow(max(vWn.y,0), uCFExp), export patchCausticField
  * tools/webgl/fish-shader.js — 0.93 + 0.14 * caustic; wet PhysicalMaterial
    (roughness 0.55, clearcoat 0.3, metalness 0.0)
  * tools/webgl/coral.js — coralMat roughness 0.92
  * tools/webgl/pilot/caustics_audit.js — probe still exports __causticsAudit
  * pilot/fixtures/living_light_caustics_v1.txt — measured 2026-11-19 numbers

Live browser caustics_audit stays hand-run. No look change.

Usage:
  python tools/webgl/pilot/living_light_check.py
  python tools/webgl/pilot/living_light_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
WATER_JS = os.path.join(ROOT, "tools", "webgl", "water.js")
FISH_SHADER = os.path.join(ROOT, "tools", "webgl", "fish-shader.js")
CORAL_JS = os.path.join(ROOT, "tools", "webgl", "coral.js")
AUDIT_JS = os.path.join(HERE, "caustics_audit.js")
FIXTURES = os.path.join(HERE, "fixtures")
LIVING_FIXTURE = os.path.join(FIXTURES, "living_light_caustics_v1.txt")

PIN_AMP = "0.085"
PIN_CFADE = "0.016"
PIN_CFEXP = "2.0"
PIN_FIELD = "1.0"
PIN_FISH_BASE = "0.93"
PIN_FISH_GAIN = "0.14"
PIN_FISH_ROUGH = "0.55"
PIN_FISH_CC = "0.3"
PIN_CORAL_ROUGH = "0.92"

UFIELD_RE = re.compile(
    r"shared\.uField\s*=\s*\{\s*value\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*\}\s*;"
)
UCFEXP_RE = re.compile(
    r"shared\.uCFExp\s*=\s*\{\s*value\s*:\s*([0-9]+(?:\.[0-9]+)?)\s*\}\s*;"
)
# Bound amp to the field paint term so shaft/other floats cannot satisfy.
AMP_RE = re.compile(
    r"caustics\s*\*\s*([0-9]+(?:\.[0-9]+)?)\s*\*\s*cfade\s*\*\s*uField"
)
CFADE_RE = re.compile(
    r"cfade\s*=\s*exp\s*\(\s*-length\s*\(\s*vWpos\s*-\s*cameraPosition\s*\)"
    r"\s*\*\s*([0-9]+(?:\.[0-9]+)?)\s*\)"
)
ORIENT_RE = re.compile(
    r"pow\s*\(\s*max\s*\(\s*vWn\.y\s*,\s*0(?:\.0)?\s*\)\s*,\s*uCFExp\s*\)"
)
PATCH_EXPORT_RE = re.compile(
    r"export\s+function\s+patchCausticField\s*\(\s*material\s*,\s*shared\s*\)"
)
CAUSTIC_A_RE = re.compile(r"caustic_a\.png")
CAUSTIC_B_RE = re.compile(r"caustic_b\.png")

FISH_DAPPLE_RE = re.compile(
    r"diffuseColor\.rgb\s*\*=\s*0\.93\s*\+\s*0\.14\s*\*\s*caustic\s*;"
)
FISH_MAT_RE = re.compile(
    r"new\s+THREE\.MeshPhysicalMaterial\s*\(\s*\{(.*?)\}\s*\)\s*;",
    re.DOTALL,
)
ROUGH_RE = re.compile(r"\broughness\s*:\s*([0-9]+(?:\.[0-9]+)?)\b")
CC_RE = re.compile(r"\bclearcoat\s*:\s*([0-9]+(?:\.[0-9]+)?)\b")
METAL_RE = re.compile(r"\bmetalness\s*:\s*([0-9]+(?:\.[0-9]+)?)\b")

CORAL_MAT_RE = re.compile(
    r"const\s+coralMat\s*=\s*new\s+THREE\.MeshStandardMaterial\s*\(\s*\{(.*?)\}\s*\)\s*;",
    re.DOTALL,
)

AUDIT_HOOK_RE = re.compile(r"window\.__causticsAudit\s*=")


def check_water(src: str, label: str) -> list[str]:
    errors: list[str] = []

    fm = UFIELD_RE.search(src)
    if not fm:
        errors.append("%s: shared.uField = { value: 1.0 } missing" % label)
    else:
        val = fm.group(1)
        if val != PIN_FIELD and val != "1":
            errors.append(
                "%s: uField default is %s (living-light pin is %s)"
                % (label, val, PIN_FIELD)
            )

    em = UCFEXP_RE.search(src)
    if not em:
        errors.append("%s: shared.uCFExp = { value: 2.0 } missing" % label)
    else:
        val = em.group(1)
        if val != PIN_CFEXP and val != "2":
            errors.append(
                "%s: uCFExp production is %s (living-light pin is %s; "
                "0 is witness-only A/B)" % (label, val, PIN_CFEXP)
            )

    am = AMP_RE.search(src)
    if not am:
        errors.append(
            "%s: caustics * <amp> * cfade * uField paint term missing" % label
        )
    else:
        amp = am.group(1)
        if amp != PIN_AMP:
            errors.append(
                "%s: field amp is %s (living-light pin is %s)"
                % (label, amp, PIN_AMP)
            )
        if amp in ("0", "0.0", "0.00"):
            errors.append(
                "%s: field amp is dead (0) — silent no-caustics regression"
                % label
            )

    cm = CFADE_RE.search(src)
    if not cm:
        errors.append(
            "%s: cfade = exp(-length(vWpos - cameraPosition) * 0.016) missing"
            % label
        )
    else:
        fade = cm.group(1)
        if fade != PIN_CFADE:
            errors.append(
                "%s: cfade distance scale is %s (living-light pin is %s)"
                % (label, fade, PIN_CFADE)
            )

    if not ORIENT_RE.search(src):
        errors.append(
            "%s: pow(max(vWn.y, 0.0), uCFExp) orientation law missing" % label
        )
    if not PATCH_EXPORT_RE.search(src):
        errors.append(
            "%s: export function patchCausticField(material, shared) missing"
            % label
        )
    if not CAUSTIC_A_RE.search(src):
        errors.append("%s: caustic_a.png load missing" % label)
    if not CAUSTIC_B_RE.search(src):
        errors.append("%s: caustic_b.png load missing" % label)
    return errors


def check_fish_shader(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not FISH_DAPPLE_RE.search(src):
        errors.append(
            "%s: diffuseColor.rgb *= 0.93 + 0.14 * caustic missing "
            "(fish dapple law)" % label
        )

    mm = FISH_MAT_RE.search(src)
    if not mm:
        errors.append(
            "%s: MeshPhysicalMaterial(...) fishMaterial assignment missing"
            % label
        )
        return errors
    body = mm.group(1)
    rough = ROUGH_RE.search(body)
    cc = CC_RE.search(body)
    metal = METAL_RE.search(body)
    if not rough or rough.group(1) != PIN_FISH_ROUGH:
        errors.append(
            "%s: fish roughness is %s (wet pin is %s)"
            % (label, rough.group(1) if rough else "missing", PIN_FISH_ROUGH)
        )
    if not cc or cc.group(1) != PIN_FISH_CC:
        errors.append(
            "%s: fish clearcoat is %s (wet pin is %s)"
            % (label, cc.group(1) if cc else "missing", PIN_FISH_CC)
        )
    if not metal or metal.group(1) not in ("0", "0.0"):
        errors.append(
            "%s: fish metalness is %s (wet pin is 0.0)"
            % (label, metal.group(1) if metal else "missing")
        )
    return errors


def check_coral(src: str, label: str) -> list[str]:
    errors: list[str] = []
    mm = CORAL_MAT_RE.search(src)
    if not mm:
        errors.append(
            "%s: coralMat MeshStandardMaterial(...) assignment missing" % label
        )
        return errors
    body = mm.group(1)
    rough = ROUGH_RE.search(body)
    if not rough or rough.group(1) != PIN_CORAL_ROUGH:
        errors.append(
            "%s: coralMat roughness is %s (matte pin is %s)"
            % (label, rough.group(1) if rough else "missing", PIN_CORAL_ROUGH)
        )
    return errors


def check_audit(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not AUDIT_HOOK_RE.search(src):
        errors.append(
            "%s: window.__causticsAudit = ... missing "
            "(living-light probe hook)" % label
        )
    for needle in (
        "SAND DAPPLE",
        "FISH CARRY",
        "WET, NOT CLIPPED",
        "uField",
        "uCFExp",
    ):
        if needle not in src:
            errors.append("%s: probe text missing %r" % (label, needle))
    return errors


def check_fixture(text: str, label: str) -> list[str]:
    """Measured witness rows the durability stage attests."""
    errors: list[str] = []
    need = [
        r"band dPct far->near:\s*0\.2\s*/\s*0\.8\s*/\s*2\.3\s*/\s*5\.5\s*/\s*5\.0\s*/\s*3\.7",
        r"shader:\s*diffuseColor\.rgb\s*\*=\s*0\.93\s*\+\s*0\.14\s*\*\s*caustic",
        r"field amp:\s*caustics\s*\*\s*0\.085\s*\*\s*cfade\s*\*\s*uField",
        r"cfade:\s*exp\(-length\(vWpos - cameraPosition\) \* 0\.016\)",
        r"uCFExp production:\s*2\.0",
        r"fish materials:\s*clearcoat 0\.3\s*/\s*roughness 0\.55\s*/\s*metalness 0\.0",
        r"coral kit:\s*roughness 0\.92",
        r"rock crown retention:\s*0\.93-0\.96",
        r"clipped pixels:\s*0",
        r"VERDICT:\s*AUDIT PASSES",
    ]
    for pat in need:
        if not re.search(pat, text):
            errors.append("%s: missing measured row matching /%s/" % (label, pat))
    return errors


def selftest() -> int:
    """Plant forged snippets / fixture text: each regression class must be caught."""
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

    good_water = """
  shared.uCausticA = { value: causticA };
  shared.uCausticB = { value: causticB };
  shared.uField = { value: 1.0 };
  shared.uCFExp = { value: 2.0 };
  const causticA = texLoader.load('/images/scenery/caustic_a.png');
  const causticB = texLoader.load('/images/scenery/caustic_b.png');
export function patchCausticField(material, shared) {
        caustics *= pow(max(vWn.y, 0.0), uCFExp);
        float cfade = exp(-length(vWpos - cameraPosition) * 0.016);
        diffuseColor.rgb += vec3(0.62, 1.0, 0.90) * caustics * 0.085 * cfade * uField;`);
}
"""
    one("shipped water.js shape PASSES", check_water(good_water, "plant"), False)

    dead_amp = good_water.replace("0.085", "0.0")
    one("field amp 0.0 FAILS", check_water(dead_amp, "plant"), True)

    other_amp = good_water.replace("0.085", "0.200")
    one("field amp other value FAILS", check_water(other_amp, "plant"), True)

    bad_fade = good_water.replace("0.016", "0.050")
    one("cfade scale drift FAILS", check_water(bad_fade, "plant"), True)

    bad_exp = good_water.replace("uCFExp = { value: 2.0 }", "uCFExp = { value: 0.0 }")
    one("uCFExp production 0 FAILS", check_water(bad_exp, "plant"), True)

    no_orient = good_water.replace(
        "pow(max(vWn.y, 0.0), uCFExp)", "/* no orient */"
    )
    one("missing orientation pow FAILS", check_water(no_orient, "plant"), True)

    no_patch = good_water.replace(
        "export function patchCausticField(material, shared)",
        "function patchCausticField(material, shared)",
    )
    one("missing patchCausticField export FAILS", check_water(no_patch, "plant"), True)

    # Decoy amp elsewhere must not satisfy the paint-term pin.
    decoy = """
  shared.uField = { value: 1.0 };
  shared.uCFExp = { value: 2.0 };
  const other = 0.085;
  export function patchCausticField(material, shared) {
        caustics *= pow(max(vWn.y, 0.0), uCFExp);
        float cfade = exp(-length(vWpos - cameraPosition) * 0.016);
  }
  caustic_a.png caustic_b.png
"""
    one("decoy 0.085 without paint term FAILS", check_water(decoy, "plant"), True)

    good_fish = """
export function fishMaterial(skin, uniforms, flip, shared, bakeId, emis = 0.7, dif = null) {
  const mat = new THREE.MeshPhysicalMaterial({
    map: skin,
    roughness: 0.55,
    metalness: 0.0,
    clearcoat: 0.3,
    clearcoatRoughness: 0.5,
    color: 0x666666,
  });
}
        diffuseColor.rgb *= 0.93 + 0.14 * caustic;
"""
    one("shipped fish-shader shape PASSES", check_fish_shader(good_fish, "plant"), False)

    retired_dapple = good_fish.replace(
        "0.93 + 0.14 * caustic", "1.0 + 0.0 * caustic"
    )
    one("fish dapple retired FAILS", check_fish_shader(retired_dapple, "plant"), True)

    matte_fish = good_fish.replace("clearcoat: 0.3", "clearcoat: 0.0")
    one("fish clearcoat 0 FAILS", check_fish_shader(matte_fish, "plant"), True)

    rough_fish = good_fish.replace("roughness: 0.55", "roughness: 0.95")
    one("fish roughness 0.95 FAILS", check_fish_shader(rough_fish, "plant"), True)

    good_coral = """
  const coralMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.92, metalness: 0.0 });
"""
    one("shipped coralMat PASSES", check_coral(good_coral, "plant"), False)

    shiny_coral = good_coral.replace("0.92", "0.20")
    one("coral roughness 0.20 FAILS", check_coral(shiny_coral, "plant"), True)

    good_audit = """
//  1. SAND DAPPLE MOVES
//  2. FISH CARRY THE DAPPLE
//  3. WET, NOT CLIPPED
  if (SH && SH.uField) { SH.uField.value = 0; }
  if (SH && SH.uCFExp) { SH.uCFExp.value = 0; }
window.__causticsAudit = async () => { return window.__causticsAuditResult; };
"""
    one("shipped caustics_audit hook PASSES", check_audit(good_audit, "plant"), False)

    no_hook = good_audit.replace("window.__causticsAudit =", "window.__other =")
    one("missing __causticsAudit FAILS", check_audit(no_hook, "plant"), True)

    good_fix = (
        "band dPct far->near: 0.2 / 0.8 / 2.3 / 5.5 / 5.0 / 3.7\n"
        "shader: diffuseColor.rgb *= 0.93 + 0.14 * caustic\n"
        "field amp: caustics * 0.085 * cfade * uField\n"
        "cfade: exp(-length(vWpos - cameraPosition) * 0.016)\n"
        "uCFExp production: 2.0\n"
        "fish materials: clearcoat 0.3 / roughness 0.55 / metalness 0.0\n"
        "coral kit: roughness 0.92\n"
        "rock crown retention: 0.93-0.96\n"
        "clipped pixels: 0\n"
        "VERDICT: AUDIT PASSES on production bytes\n"
    )
    one("fixture rows PASS", check_fixture(good_fix, "plant"), False)

    no_bands = good_fix.replace(
        "0.2 / 0.8 / 2.3 / 5.5 / 5.0 / 3.7",
        "0.0 / 0.0 / 0.0 / 0.0 / 0.0 / 0.0",
    )
    one("fixture without measured bands FAILS", check_fixture(no_bands, "plant"), True)

    print(
        "living_light_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read shipped sources/fixtures",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    errors: list[str] = []
    for path, checker in (
        (WATER_JS, check_water),
        (FISH_SHADER, check_fish_shader),
        (CORAL_JS, check_coral),
        (AUDIT_JS, check_audit),
    ):
        if not os.path.isfile(path):
            errors.append("missing %s" % path)
            continue
        src = open(path, encoding="utf-8").read()
        errors.extend(checker(src, path))

    if not os.path.isfile(LIVING_FIXTURE):
        errors.append("missing fixture %s" % LIVING_FIXTURE)
    else:
        text = open(LIVING_FIXTURE, encoding="utf-8").read()
        errors.extend(check_fixture(text, LIVING_FIXTURE))

    if errors:
        print("living-light FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("living-light PASS")
    print("  water.js field amp=%s cfade=%s uCFExp=%s" % (PIN_AMP, PIN_CFADE, PIN_CFEXP))
    print(
        "  fish-shader dapple=%s+%s*c wet rough=%s cc=%s"
        % (PIN_FISH_BASE, PIN_FISH_GAIN, PIN_FISH_ROUGH, PIN_FISH_CC)
    )
    print("  coralMat roughness=%s; fixture=living_light_caustics_v1" % PIN_CORAL_ROUGH)
    return 0


if __name__ == "__main__":
    sys.exit(main())
