#!/usr/bin/env python3
"""Pin the V-73 fogged-exclusion GTAO wiring in shipped main.js.

VERIFY-73 (SIGNED, option A) shipped the probe state `4_gtao_exclude_plus_fog`
into production studio bytes: transparent backdrop/reef sheets
(`depthWrite === false`) are hidden from the GTAO depth prepass, and the AO
term fades with view distance so exposed far sand is not shelved dark.

The live browser probe stays hand-run. This stage keeps the SHIPPED SOURCE
from silently dropping the wrap or the fog patch without reddening the suite,
and attests the measured fixtures that priced the fix:

  * pilot/fixtures/gtao_horizon_seam_v2.txt — candidate PASS (seam deltas,
    far-clip shelf erased, coral AO 3.422 vs 1.5 floor)
  * pilot/fixtures/gtao_seam_shipped_wired_v1.txt — post-promotion witness
    (cert CLEAN / exit 0; VERDICT FAIL "band never had the fault" is the
    expected wired-page signal)

Usage:
  python tools/webgl/pilot/gtao_wire_check.py
  python tools/webgl/pilot/gtao_wire_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
MAIN_JS = os.path.join(ROOT, "tools", "webgl", "main.js")
FIXTURES = os.path.join(HERE, "fixtures")
V2_FIXTURE = os.path.join(FIXTURES, "gtao_horizon_seam_v2.txt")
SHIPPED_FIXTURE = os.path.join(FIXTURES, "gtao_seam_shipped_wired_v1.txt")

# Production wiring literals (must match probe SET_STATE for state 4).
ADD_PASS_RE = re.compile(r"composer\.addPass\s*\(\s*gtao\s*\)\s*;")
OVERRIDE_WRAP_RE = re.compile(
    r"gtao\._overrideVisibility\s*=\s*function\s*\("
)
DEPTH_EXCLUDE_RE = re.compile(
    r"depthWrite\s*===\s*false"
)
VIS_CACHE_PUSH_RE = re.compile(r"_visibilityCache|cache\.push\s*\(")
FOG_PATCH_RE = re.compile(
    r"ao\s*=\s*mix\s*\(\s*1\.0\s*,\s*ao\s*,\s*"
    r"exp\s*\(\s*-pow\s*\(\s*0\.010\s*\*\s*length\s*\(\s*viewPos\s*\)\s*,\s*2\.0\s*\)\s*\)\s*\)"
)
FRAG_ANCHOR_RE = re.compile(r"gl_FragColor\s*=\s*FRAGMENT_OUTPUT\s*;")
NEEDS_UPDATE_RE = re.compile(r"needsUpdate\s*=\s*true")
GTAO_MATERIAL_RE = re.compile(r"gtao\.gtaoMaterial")


def extract_wire_block(src: str) -> str | None:
    """Return the source after composer.addPass(gtao); through the closing of that setup."""
    m = ADD_PASS_RE.search(src)
    if not m:
        return None
    # Prefer the comment-marked V-73 block when present; else take a window after addPass.
    start = m.end()
    # Cap at the next top-level composer.addPass / OutputPass / water setup.
    end_m = re.search(
        r"composer\.addPass\s*\(\s*new\s+OutputPass|// ---- water:",
        src[start:],
    )
    end = start + end_m.start() if end_m else min(len(src), start + 2500)
    return src[start:end]


def check_main(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not ADD_PASS_RE.search(src):
        errors.append("%s: composer.addPass(gtao) missing" % label)
        return errors
    block = extract_wire_block(src)
    if block is None:
        errors.append("%s: could not locate post-addPass GTAO wire window" % label)
        return errors
    scope = block if block.strip() else src
    # Wiring must live AFTER addPass (permanent production pin, not probe-only).
    if not OVERRIDE_WRAP_RE.search(scope):
        errors.append(
            "%s: gtao._overrideVisibility wrap missing after addPass(gtao)" % label
        )
    if not DEPTH_EXCLUDE_RE.search(scope):
        errors.append(
            "%s: depthWrite === false sheet exclusion missing after addPass(gtao)"
            % label
        )
    if not VIS_CACHE_PUSH_RE.search(scope):
        errors.append(
            "%s: _visibilityCache push for excluded sheets missing" % label
        )
    if not GTAO_MATERIAL_RE.search(scope):
        errors.append("%s: gtao.gtaoMaterial fog patch target missing" % label)
    if not FOG_PATCH_RE.search(scope):
        errors.append(
            "%s: distance-fog AO patch "
            "(ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0)))) missing"
            % label
        )
    if not FRAG_ANCHOR_RE.search(scope):
        errors.append(
            "%s: FRAGMENT_OUTPUT shader replace anchor missing" % label
        )
    if not NEEDS_UPDATE_RE.search(scope):
        errors.append("%s: aoMat.needsUpdate = true missing" % label)
    return errors


def check_v2_fixture(text: str, label: str) -> list[str]:
    errors: list[str] = []
    if "PAGE LOADS at close: 1" not in text or "CLEAN:" not in text:
        errors.append("%s: missing CLEAN page-load certificate" % label)
    if "-> exit 0" not in text:
        errors.append("%s: missing exit 0 criteria line" % label)
    if not re.search(r"VERDICT[^:\n]*:\s*PASS\b", text):
        errors.append("%s: missing VERDICT PASS (candidate measurement)" % label)
    if "3.422" not in text:
        errors.append(
            "%s: missing measured foreground coral AO 3.422 luma claim" % label
        )
    if "4_gtao_exclude_plus_fog" not in text:
        errors.append("%s: missing state 4_gtao_exclude_plus_fog" % label)
    return errors


def check_shipped_fixture(text: str, label: str) -> list[str]:
    """Post-promotion witness: cert CLEAN / exit 0; 'never had the fault' is expected."""
    errors: list[str] = []
    if "PAGE LOADS at close: 1" not in text or "CLEAN:" not in text:
        errors.append("%s: missing CLEAN page-load certificate" % label)
    if "-> exit 0" not in text:
        errors.append("%s: missing exit 0 criteria line" % label)
    if "band never had the fault" not in text:
        errors.append(
            "%s: missing expected wired-page signal "
            "('band never had the fault')" % label
        )
    if "4_gtao_exclude_plus_fog" not in text:
        errors.append("%s: missing state 4_gtao_exclude_plus_fog" % label)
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

    good_main = """
const gtao = new GTAOPass(scene, camera);
gtao.output = GTAOPass.OUTPUT.Default;
composer.addPass(gtao);
{
  const origOverride = gtao._overrideVisibility;
  gtao._overrideVisibility = function () {
    origOverride.call(this);
    const cache = this._visibilityCache;
    this.scene.traverse((o) => {
      if (o.isMesh && o.material && o.material.depthWrite === false && o.visible) {
        o.visible = false;
        cache.push(o);
      }
    });
  };
  const aoMat = gtao.gtaoMaterial;
  if (aoMat && aoMat.fragmentShader.indexOf('gl_FragColor = FRAGMENT_OUTPUT;') >= 0) {
    aoMat.fragmentShader = aoMat.fragmentShader.replace('gl_FragColor = FRAGMENT_OUTPUT;',
      'ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0))); gl_FragColor = FRAGMENT_OUTPUT;');
    aoMat.needsUpdate = true;
  }
}
composer.addPass(new OutputPass());
"""
    one("shipped main.js shape PASSES", check_main(good_main, "plant"), False)

    no_wrap = good_main.replace(
        "gtao._overrideVisibility = function ()",
        "/* no wrap */ function unused ()",
    )
    one("missing _overrideVisibility wrap FAILS", check_main(no_wrap, "plant"), True)

    no_depth = good_main.replace("depthWrite === false", "transparent === true")
    one("missing depthWrite exclusion FAILS", check_main(no_depth, "plant"), True)

    no_fog = good_main.replace(
        "ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0))); ",
        "",
    )
    one("missing fog AO patch FAILS", check_main(no_fog, "plant"), True)

    # Wiring only before addPass (probe-style / never production) must fail.
    before_only = """
gtao._overrideVisibility = function () {
  const cache = this._visibilityCache;
  if (o.material.depthWrite === false) cache.push(o);
};
aoMat.fragmentShader = aoMat.fragmentShader.replace('gl_FragColor = FRAGMENT_OUTPUT;',
  'ao = mix(1.0, ao, exp(-pow(0.010 * length(viewPos), 2.0))); gl_FragColor = FRAGMENT_OUTPUT;');
aoMat.needsUpdate = true;
composer.addPass(gtao);
composer.addPass(new OutputPass());
"""
    one(
        "wire before addPass only FAILS",
        check_main(before_only, "plant"),
        True,
    )

    good_v2 = (
        "state 4_gtao_exclude_plus_fog\n"
        "fogged state vs GTAO off, same box: mean |d| 3.422\n"
        "VERDICT (both views): PASS: the fogged planes-exclusion state sits within 1.0 luma\n"
        "PAGE LOADS at close: 1 (browser opens with the first load). CLEAN: one load\n"
        "exit criteria: navs_close==1 True -> exit 0\n"
    )
    one("v2 fixture PASSES", check_v2_fixture(good_v2, "plant"), False)

    bad_v2 = good_v2.replace("PASS:", "FAIL:").replace("3.422", "0.100")
    one("v2 fixture without PASS/3.422 FAILS", check_v2_fixture(bad_v2, "plant"), True)

    good_shipped = (
        "state 4_gtao_exclude_plus_fog\n"
        "VERDICT: FAIL: the band never had the fault, so it proves nothing about the fog\n"
        "PAGE LOADS at close: 1 (browser opens with the first load). CLEAN: one load\n"
        "exit criteria: navs_close==1 True -> exit 0\n"
    )
    one(
        "shipped-wired fixture PASSES",
        check_shipped_fixture(good_shipped, "plant"),
        False,
    )

    no_signal = good_shipped.replace("band never had the fault", "generic fail")
    one(
        "shipped fixture missing wired signal FAILS",
        check_shipped_fixture(no_signal, "plant"),
        True,
    )

    print(
        "gtao_wire_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read main.js / fixtures",
    )
    ap.add_argument(
        "--path",
        default=MAIN_JS,
        help="main.js path (default: shipped tools/webgl/main.js)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    rc = selftest()
    if rc != 0:
        return rc
    print("---")

    errors: list[str] = []
    path = args.path
    if not os.path.isfile(path):
        print("gtao-wire FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors.extend(check_main(src, path))

    for fix_path, checker in (
        (V2_FIXTURE, check_v2_fixture),
        (SHIPPED_FIXTURE, check_shipped_fixture),
    ):
        if not os.path.isfile(fix_path):
            errors.append("missing fixture %s" % fix_path)
            continue
        text = open(fix_path, encoding="utf-8").read()
        errors.extend(checker(text, fix_path))

    if errors:
        print("gtao-wire FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("gtao-wire PASS")
    print("  path=%s" % path)
    print("  exclude=depthWrite===false; fog=0.010*viewPos; fixtures=v2+shipped-wired")
    return 0


if __name__ == "__main__":
    sys.exit(main())
