#!/usr/bin/env python3
"""Pin the V-71 school spacing floors in shipped fish.js.

VERIFY-71 (SIGNED) raised the same-school floor to ~1 body length and then
shipped candidate #2: a camera-aware LATERAL floor that runs every frame
(unconditional — not an else-branch of the 3D floor). A real-JS sim
(tmp/v71/candidate2_sim.mjs) measured why the else shape fails: sight-line
pairs re-enter the 3D branch every frame and starve the lateral pass; near-
stacked pairs need a deterministic view-plane fallback axis.

Browser fusion visits re-measured the behaviour. This stage keeps the
SHIPPED SOURCE from silently regressing to 0.75 BL or an else-branch without
reddening the suite (the live probe is not a check_all stage).

Usage:
  python tools/webgl/pilot/school_lateral_floor_check.py
  python tools/webgl/pilot/school_lateral_floor_check.py --selftest
"""
from __future__ import annotations

import argparse
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
FISH_JS = os.path.join(ROOT, "tools", "webgl", "fish.js")

# 3D floor: minD = Math.max(a.len, b.len) * 1.0
FLOOR_1BL_RE = re.compile(
    r"Math\.max\s*\(\s*a\.len\s*,\s*b\.len\s*\)\s*\*\s*1\.0\b"
)
# Pre-fix regression class (must NOT be the floor multiplier).
FLOOR_075_RE = re.compile(
    r"Math\.max\s*\(\s*a\.len\s*,\s*b\.len\s*\)\s*\*\s*0\.75\b"
)
# Function present and called from the update path.
FN_RE = re.compile(r"function\s+schoolSpacingConstraint\s*\(")
CALL_RE = re.compile(r"schoolSpacingConstraint\s*\(\s*\)\s*;")
# Camera direction scratch used by the lateral floor.
VDIR_RE = re.compile(r"__v71Vdir")
# Deterministic sight-line fallback parity (candidate #2).
PARITY_RE = re.compile(r"\(\s*\(\s*i\s*\+\s*j\s*\)\s*%\s*2\s*===\s*0\s*\)")
# View-plane residual: dd = dx*vx + dy*vy + dz*vz then lx = dx - vx*dd …
LATERAL_DOT_RE = re.compile(
    r"const\s+dd\s*=\s*dx\s*\*\s*vx\s*\+\s*dy\s*\*\s*vy\s*\+\s*dz\s*\*\s*vz\s*;"
)


def extract_fn(src: str) -> str | None:
    m = FN_RE.search(src)
    if not m:
        return None
    # Brace match from the function keyword.
    i = src.find("{", m.start())
    if i < 0:
        return None
    depth = 0
    for j in range(i, len(src)):
        c = src[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return src[m.start() : j + 1]
    return None


def _strip_js_comments(src: str) -> str:
    """Drop // and /* */ comments so prose mentioning 'else-branch' cannot convict."""
    out = []
    i = 0
    n = len(src)
    while i < n:
        if src.startswith("//", i):
            j = src.find("\n", i)
            if j < 0:
                break
            out.append("\n")
            i = j + 1
            continue
        if src.startswith("/*", i):
            j = src.find("*/", i + 2)
            if j < 0:
                break
            out.append(" ")
            i = j + 2
            continue
        out.append(src[i])
        i += 1
    return "".join(out)


def lateral_is_else_branch(fn_src: str) -> bool:
    """True if the lateral block is an else of the 3D floor (starved shape)."""
    # The shipped shape opens a bare block `{` after the 3D `if`, not `else`.
    # Comments in fish.js name the else-branch defect class — strip them first.
    code = _strip_js_comments(fn_src)
    if not LATERAL_DOT_RE.search(code):
        return False
    m3 = re.search(r"if\s*\(\s*d2\s*<\s*minD\s*\*\s*minD\s*\)", code)
    mlat = LATERAL_DOT_RE.search(code)
    if not m3 or not mlat or mlat.start() < m3.start():
        return False
    between = code[m3.start() : mlat.start()]
    return bool(re.search(r"\belse\b", between))


def check_source(src: str, label: str) -> list[str]:
    errors: list[str] = []
    if not FN_RE.search(src):
        errors.append("%s: schoolSpacingConstraint missing" % label)
        return errors
    if not CALL_RE.search(src):
        errors.append("%s: schoolSpacingConstraint() never called" % label)
    if not FLOOR_1BL_RE.search(src):
        errors.append("%s: 1.0 BL floor (Math.max(a.len, b.len) * 1.0) missing" % label)
    if FLOOR_075_RE.search(src):
        errors.append("%s: pre-fix 0.75 BL floor still present" % label)
    if not VDIR_RE.search(src):
        errors.append("%s: __v71Vdir camera scratch missing" % label)
    if not PARITY_RE.search(src):
        errors.append("%s: sight-line fallback parity ((i + j) %% 2) missing" % label)
    fn = extract_fn(src)
    if fn is None:
        errors.append("%s: could not extract schoolSpacingConstraint body" % label)
    else:
        if not LATERAL_DOT_RE.search(fn):
            errors.append("%s: lateral view-plane projection (dd/lx) missing" % label)
        if lateral_is_else_branch(fn):
            errors.append(
                "%s: lateral floor is an else-branch of the 3D floor "
                "(starved shape; must be unconditional)" % label
            )
    return errors


def selftest() -> int:
    """Plant forged snippets: each regression class must be caught."""
    bad = 0
    n = 0

    def one(label: str, src: str, expect_fail: bool):
        nonlocal bad, n
        n += 1
        errs = check_source(src, "plant")
        failed = bool(errs)
        ok = failed == expect_fail
        print(
            "%-6s %-50s expect_fail=%s got_fail=%s errs=%d"
            % ("ok" if ok else "BROKEN", label, expect_fail, failed, len(errs))
        )
        if not ok:
            bad += 1
            for e in errs:
                print("        -", e)

    good = """
function schoolSpacingConstraint() {
  let vx = 0, vy = 0, vz = 1;
  if (window.__camera) {
    window.__camera.getWorldDirection(__v71Vdir);
    vx = __v71Vdir.x; vy = __v71Vdir.y; vz = __v71Vdir.z;
  }
  for (let i = 0; i < fleet.length; i++) {
    const a = fleet[i], sa = a.school;
    if (!sa) continue;
    for (let j = i + 1; j < fleet.length; j++) {
      const b = fleet[j];
      if (b.school !== sa) continue;
      let dx = b.pos.x - a.pos.x, dy = b.pos.y - a.pos.y, dz = b.pos.z - a.pos.z;
      const minD = Math.max(a.len, b.len) * 1.0;
      let d2 = dx * dx + dy * dy + dz * dz;
      if (d2 < minD * minD) {
        const d = Math.sqrt(d2);
        dx = 1; dy = 0; dz = 0;
      }
      {
        const dd = dx * vx + dy * vy + dz * vz;
        let lx = dx - vx * dd, ly = dy - vy * dd, lz = dz - vz * dd;
        let l2 = lx * lx + ly * ly + lz * lz;
        if (l2 >= minD * minD) continue;
        const s = ((i + j) % 2 === 0) ? 1 : -1;
      }
    }
  }
}
fish.update = (dt, elapsedTime) => {
  schoolSpacingConstraint();
};
"""
    one("shipped shape PASSES", good, expect_fail=False)

    old = good.replace("* 1.0", "* 0.75")
    one("0.75 BL floor FAILS", old, expect_fail=True)

    else_shape = good.replace(
        "      {\n        const dd = dx * vx + dy * vy + dz * vz;",
        "      } else {\n        const dd = dx * vx + dy * vy + dz * vz;",
    )
    # The replace above may leave a broken brace if the 3D if already closed —
    # build an explicit starved else instead.
    else_shape = """
function schoolSpacingConstraint() {
  let vx = 0, vy = 0, vz = 1;
  window.__camera.getWorldDirection(__v71Vdir);
  for (let i = 0; i < fleet.length; i++) {
    const a = fleet[i], sa = a.school;
    for (let j = i + 1; j < fleet.length; j++) {
      const b = fleet[j];
      let dx = b.pos.x - a.pos.x, dy = b.pos.y - a.pos.y, dz = b.pos.z - a.pos.z;
      const minD = Math.max(a.len, b.len) * 1.0;
      let d2 = dx * dx + dy * dy + dz * dz;
      if (d2 < minD * minD) {
        dx = 1;
      } else {
        const dd = dx * vx + dy * vy + dz * vz;
        let lx = dx - vx * dd;
        const s = ((i + j) % 2 === 0) ? 1 : -1;
      }
    }
  }
}
schoolSpacingConstraint();
"""
    one("else-branch lateral FAILS", else_shape, expect_fail=True)

    no_parity = good.replace("((i + j) % 2 === 0)", "(true)")
    one("missing sight-line parity FAILS", no_parity, expect_fail=True)

    no_call = good.replace("schoolSpacingConstraint();", "/* not called */")
    one("uncalled constraint FAILS", no_call, expect_fail=True)

    print(
        "school_lateral_floor_check selftest: %s (%d of %d checks)"
        % ("PASS" if bad == 0 else "FAIL", n - bad, n)
    )
    return 0 if bad == 0 else 1


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="plant forged snippets only; do not read fish.js",
    )
    ap.add_argument(
        "--path",
        default=FISH_JS,
        help="fish.js path (default: shipped tools/webgl/fish.js)",
    )
    args = ap.parse_args()
    if args.selftest:
        return selftest()

    # Suite path: planted controls first (a checker that cannot fail is dead),
    # then the live fish.js pin.
    rc = selftest()
    if rc != 0:
        return rc
    print("---")
    path = args.path
    if not os.path.isfile(path):
        print("school-lateral-floor FAIL: missing %s" % path)
        return 2
    src = open(path, encoding="utf-8").read()
    errors = check_source(src, path)
    if errors:
        print("school-lateral-floor FAIL")
        for e in errors:
            print(" -", e)
        return 1
    print("school-lateral-floor PASS")
    print("  path=%s" % path)
    print("  floor=1.0 BL; lateral=unconditional; sight-line fallback=present")
    return 0


if __name__ == "__main__":
    sys.exit(main())
