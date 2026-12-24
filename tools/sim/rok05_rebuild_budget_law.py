#!/usr/bin/env python3
"""ROK05-BUDGET: real-BrS witness for the light-rebuild fish-art budget law.

Closes the ROKU-05 gap: light-bucket rebuild jobs (job.replaces <> invalid)
install new art sets without ever running the V-36 40 MiB trigger -> 37 MiB
target retirement sweep. Two arms:

1. Static wiring contract on source/main.brs (no brs-node needed): the sweep
   lives in its own sub `enforceFishArtBudget(ctx as object)` and BOTH
   replaces-completion sites (runArtQueue, artMaintenance) call it.
2. Runtime witness: pack source/*.brs + a test Main into a zip, run it with
   brs-node (the REAL production enforceFishArtBudget retires mock art sets
   seeded on a plain-AA ctx mock), and cross-instrument the output with the
   same regex species_eviction_gate.py uses.

Negative controls (each must be CAUGHT):
- target-to-trigger  : sweep stops at the trigger instead of the target ->
  case 1 runtime law must FAIL (its own zip, its own brs-node pass).
- drop-replaces-guards: remove both replaces guards -> check_wiring convicts.

Final line: ROK05_REBUILD_BUDGET PASS (exit 0) or FAIL (exit 1).
Stdlib only; runnable by system python3. Pattern follows fish_motion_laws.py.

Wiring-note on W04: the sweep body carries the historical `do while` rejection
comment (device OS 16.0.4 incident dc3c4ef), so the no-`do while` check runs
on comment-stripped code lines - a real `do while` loop form still convicts,
the comment about it cannot false-convict the shipped bytes.
"""

import glob
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC_DIR = os.path.join(ROOT, "source")

ANSI = re.compile(r"\x1b\[[0-9;]*m")
RUN_SECONDS = 30

MANIFEST = (
    "title=ROK05 Rebuild Budget Proof\n"
    "major_version=1\n"
    "minor_version=0\n"
    "build_version=0\n"
)

SUB_DEF = "sub enforceFishArtBudget(ctx as object)"
GUARD_LINE = "if not job.failed and job.replaces <> invalid then enforceFishArtBudget(ctx)"
PRINT_LINE = ('print "[aquarium] fish art: over budget "; int(fishArtBytes(ctx) / 1024); '
              '"KiB, retiring "; ctx.liveOrder[0]')
# The cross-instrument literal from tools/webgl/pilot/species_eviction_gate.py:22.
OVER_BUDGET_RE = re.compile(r"fish art: over budget\s+(\d+)KiB, retiring\s+([a-z0-9_]+)")

CASES = ("replace-multi-retire", "replace-under-budget", "floor-4-preserved")


def load_brs():
    """Read source/*.brs into {repo-relative path: text}."""
    files = {}
    for fp in sorted(glob.glob(os.path.join(SRC_DIR, "*.brs"))):
        with open(fp, encoding="utf-8") as fh:
            rel = os.path.relpath(fp, ROOT).replace("\\", "/")
            files[rel] = fh.read()
    return files


def check_wiring(text_by_rel):
    """Static contract on the .brs bytes; returns a list of failure strings."""
    fails = []
    main = text_by_rel.get("source/main.brs", "")
    n = main.count(SUB_DEF)
    if n != 1:
        fails.append("W01 sub definition %r count=%d expected 1" % (SUB_DEF, n))
    n = main.count(GUARD_LINE)
    if n != 2:
        fails.append("W02 replaces guard %r count=%d expected 2" % (GUARD_LINE, n))
    n = main.count("enforceFishArtBudget(ctx)")
    if n != 3:
        fails.append("W03 call substring 'enforceFishArtBudget(ctx)' count=%d expected 3 "
                     "(1 activateSpecies + 2 replaces guards)" % n)
    if "sub enforceFishArtBudget(" in main:
        i = main.index("sub enforceFishArtBudget(")
        body = main[i:main.index("end sub", i)]
        code = "\n".join(ln for ln in body.splitlines() if not ln.strip().startswith("'"))
        if "do while" in code:
            fails.append("W04 sweep body contains a `do while` code form")
        if PRINT_LINE not in code:
            fails.append("W05 sweep body missing the over-budget print line")
    else:
        fails.append("W06 no 'sub enforceFishArtBudget(' found in source/main.brs")
    n = main.count(PRINT_LINE)
    if n != 1:
        fails.append("W07 over-budget print line count=%d expected 1" % n)
    return fails


def apply_mutation(files, name, old, new, expected):
    """Replace `old` with `new` across all .brs texts; a count mismatch raises."""
    total = sum(t.count(old) for t in files.values())
    if total != expected:
        raise RuntimeError(
            "mutation %r target %r matched %d times, expected %d - "
            "the shipped .brs bytes moved; re-author the control" % (name, old, total, expected))
    return {rel: t.replace(old, new) for rel, t in files.items()}


def build_zip(zip_path, files):
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest", MANIFEST)
        for rel in sorted(files):
            z.writestr(rel, files[rel])
        z.writestr("source/zz_rok05_budget.brs", TESTMAIN)


def run_brs(zip_path, log_path):
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(RUN_SECONDS), "-l", log_path]
    p = subprocess.Popen(
        cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True
    )
    natural = True
    try:
        out, _ = p.communicate(timeout=RUN_SECONDS + 30)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
    text = ANSI.sub("", (out or b"").decode("utf-8", "replace"))
    if os.path.exists(log_path):
        with open(log_path, "rb") as fh:
            text += "\n" + ANSI.sub("", fh.read().decode("utf-8", "replace"))
    return text, natural


TESTMAIN = r'''
function rok05FreshCtx() as object
    return { artSets: {}, liveOrder: [], artDrops: 0, turn2Art: {}, turn2KiB: 0, turnArt: {}, turnKiB: 0, bankArt: {}, bankKiB: 0, fish: [] }
end function

sub rok05Seed(ctx as object, n as integer, kibEach as integer, prefix as string)
    for i = 0 to n - 1
        k = i + 10
        key = prefix + k.ToStr().Trim()
        s = {}
        s.key = key
        s.bytes = kibEach * 1024
        s.live = true
        s.refs = 0
        ctx.artSets[key] = s
        ctx.liveOrder.push(key)
    end for
end sub

sub Main()
    passN = 0
    failN = 0

    ' ---- case 1: replace-multi-retire (12 x 3500 KiB = 42000 KiB > 40960 trigger) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 12, 3500, "sp")
    enforceFishArtBudget(ctx)
    ok = true
    msg = ""
    if ctx.artDrops <> 2 then
        ok = false
        msg = msg + "artDrops=" + ctx.artDrops.ToStr().Trim() + " "
    end if
    if fishArtBytes(ctx) <> 35000 * 1024 then
        ok = false
        msg = msg + "bytes=" + fishArtBytes(ctx).ToStr().Trim() + " "
    end if
    if ctx.liveOrder.count() <> 10 then
        ok = false
        msg = msg + "liveCount=" + ctx.liveOrder.count().ToStr().Trim() + " "
    end if
    if ctx.liveOrder[0] <> "sp12" then
        ok = false
        msg = msg + "oldest=" + ctx.liveOrder[0] + " "
    end if
    if ctx.artSets.DoesExist("sp10") then
        ok = false
        msg = msg + "sp10 not dropped "
    end if
    if ctx.artSets.DoesExist("sp11") then
        ok = false
        msg = msg + "sp11 not dropped "
    end if
    if not ctx.artSets.DoesExist("sp12") then
        ok = false
        msg = msg + "sp12 wrongly dropped "
    end if
    if ok then
        passN = passN + 1
        print "ROKLAW replace-multi-retire PASS"
    else
        failN = failN + 1
        print "ROKLAW replace-multi-retire FAIL " + msg
    end if

    ' ---- case 2: replace-under-budget (8 x 4000 KiB = 32000 KiB < trigger) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 8, 4000, "sp")
    enforceFishArtBudget(ctx)
    ok = true
    msg = ""
    if ctx.artDrops <> 0 then
        ok = false
        msg = msg + "artDrops=" + ctx.artDrops.ToStr().Trim() + " "
    end if
    if ctx.liveOrder.count() <> 8 then
        ok = false
        msg = msg + "liveCount=" + ctx.liveOrder.count().ToStr().Trim() + " "
    end if
    if fishArtBytes(ctx) <> 32000 * 1024 then
        ok = false
        msg = msg + "bytes=" + fishArtBytes(ctx).ToStr().Trim() + " "
    end if
    if ok then
        passN = passN + 1
        print "ROKLAW replace-under-budget PASS"
    else
        failN = failN + 1
        print "ROKLAW replace-under-budget FAIL " + msg
    end if

    ' ---- case 3: floor-4-preserved (4 x 12000 KiB = 48000 KiB, floor of 4 wins) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 4, 12000, "sp")
    enforceFishArtBudget(ctx)
    ok = true
    msg = ""
    if ctx.artDrops <> 0 then
        ok = false
        msg = msg + "artDrops=" + ctx.artDrops.ToStr().Trim() + " "
    end if
    if ctx.liveOrder.count() <> 4 then
        ok = false
        msg = msg + "liveCount=" + ctx.liveOrder.count().ToStr().Trim() + " "
    end if
    if ok then
        passN = passN + 1
        print "ROKLAW floor-4-preserved PASS"
    else
        failN = failN + 1
        print "ROKLAW floor-4-preserved FAIL " + msg
    end if

    print "ROK05_LAWS_RESULT pass=" + passN.ToStr().Trim() + " fail=" + failN.ToStr().Trim()
    if failN > 0 then
        print "ROK05_BUDGET_LAWS FAIL"
    else
        print "ROK05_BUDGET_LAWS PASS"
    end if
end sub
'''


def main():
    files = load_brs()
    fails = check_wiring(files)
    for f in fails:
        print("LAW FAIL WIRING %s" % f)
    if fails:
        print("ROK05_REBUILD_BUDGET FAIL")
        return 1
    print("LAW PASS W01-W07 wiring: sub def=1, replaces guards=2, calls=3, "
          "loop-while idiom, print line=1")

    tmp = tempfile.mkdtemp(prefix="rok05_law_")
    try:
        zpath = os.path.join(tmp, "rok05_budget.zip")
        build_zip(zpath, files)
        text, natural = run_brs(zpath, os.path.join(tmp, "laws.log"))

        # negative control 1: sweep stops at the trigger instead of the target
        nc1_caught = False
        try:
            m1_files = apply_mutation(
                files, "target-to-trigger",
                "fishArtBytes(ctx) <= artRetireTargetBytes()",
                "fishArtBytes(ctx) <= artBudgetBytes()", 1)
            m1 = os.path.join(tmp, "rok05_budget.mut_target-to-trigger.zip")
            build_zip(m1, m1_files)
            mtext, _m1nat = run_brs(m1, os.path.join(tmp, "mut_target-to-trigger.log"))
            nc1_caught = ("ROK05_BUDGET_LAWS FAIL" in mtext) and ("ROK05_BUDGET_LAWS PASS" not in mtext)
        except RuntimeError as exc:
            print("LAW FAIL target-to-trigger mutation: %s" % exc)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # negative control 2: strip both replaces guards -> static contract convicts
    nc2_fails = []
    nc2_caught = False
    try:
        m2_files = apply_mutation(files, "drop-replaces-guards", GUARD_LINE, "", 2)
        nc2_fails = check_wiring(m2_files)
        nc2_caught = len(nc2_fails) > 0
    except RuntimeError as exc:
        print("LAW FAIL drop-replaces-guards mutation: %s" % exc)

    if not text.strip():
        print("LAW FAIL BASELINE empty brs-node capture")
        print("ROK05_REBUILD_BUDGET FAIL")
        return 1

    base_ok = (natural and "ROK05_BUDGET_LAWS PASS" in text
               and "ROK05_BUDGET_LAWS FAIL" not in text
               and "EXIT_BRIGHTSCRIPT_CRASH" not in text)
    for case in CASES:
        if ("ROKLAW %s PASS" % case) not in text:
            base_ok = False
            print("LAW FAIL %s missing 'ROKLAW %s PASS' in brs-node output" % ("RUNTIME", case))
    print("LAW %s R01-BASELINE natural=%s laws=%s" % (
        "PASS" if base_ok else "FAIL", natural,
        "PASS" if "ROK05_BUDGET_LAWS PASS" in text else "FAIL/absent"))

    matches = OVER_BUDGET_RE.findall(text)
    names = set(n for _b, n in matches)
    x_ok = len(matches) >= 2 and "sp10" in names and "sp11" in names
    print("LAW %s R02-CROSS-INSTRUMENT species_eviction_gate regex matches=%d names=%s "
          "(expected >=2 incl. sp10, sp11)" % ("PASS" if x_ok else "FAIL", len(matches), sorted(names)))

    print("NEGATIVE CONTROL target-to-trigger %s (runtime: case 1 must price target vs trigger)"
          % ("CAUGHT" if nc1_caught else "ESCAPED"))
    print("NEGATIVE CONTROL drop-replaces-guards %s (static: check_wiring convicted with %d "
          "W-findings)" % ("CAUGHT" if nc2_caught else "ESCAPED", len(nc2_fails)))

    all_ok = base_ok and x_ok and nc1_caught and nc2_caught
    print("ROK05_REBUILD_BUDGET %s" % ("PASS" if all_ok else "FAIL"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
