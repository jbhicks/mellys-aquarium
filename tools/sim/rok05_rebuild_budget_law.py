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
- drop-idle-sweep-call: remove maintainFishArtBudget(ctx) from dayMaintenance ->
  check_wiring convicts (W09).
- idle-rate-gate-always: turn the 1800-frame rate gate into mod 1 (every frame) ->
  idle-busy-job-and-rate-gate runtime case must FAIL (its own brs-node pass).

Extended 2026-12-24 (human word, walk item 2/6) for lazy-sidecar overage measured
live on v0.25.49 (fishArtKiB 38,435 -> 41,161 after all 23 species resident):
maintainFishArtBudget runs from dayMaintenance before artMaintenance, rate-gated
every 1800 frames, idle-only (no artJob, empty queue), frees non-live refs=0 cached
sets first, then retires at most ONE oldest species per pass (floor 4).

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

IDLE_SUB_DEF = "sub maintainFishArtBudget(ctx as object)"
IDLE_CALL = "maintainFishArtBudget(ctx)"
IDLE_MOD_TOKEN = "(ctx.budgetFrameN mod 1800)"
ENV_CALL_LINE = "    maintainFishArtBudget(ctx)\n"

CASES = (
    "replace-multi-retire", "replace-under-budget", "floor-4-preserved",
    "idle-lazy-sidecar-immediate", "idle-lazy-sidecar-refs-drain",
    "idle-orphan-cache-freed", "idle-under-budget-and-floor4",
    "idle-busy-job-and-rate-gate",
)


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
    # W08-W10: idle lazy-sidecar maintenance sweep wiring
    n = main.count(IDLE_SUB_DEF)
    if n != 1:
        fails.append("W08 idle sub definition %r count=%d expected 1" % (IDLE_SUB_DEF, n))
    env = text_by_rel.get("source/environment.brs", "")
    n_env = env.count(ENV_CALL_LINE)
    if n_env != 1 or env.count(IDLE_CALL) != 1:
        fails.append("W09 dayMaintenance idle sweep call count=%d expected 1" % env.count(IDLE_CALL))
    elif "dayMaintenance(ctx as object)" not in env:
        fails.append("W09 dayMaintenance sub header missing in environment.brs")
    else:
        dm = env.index("sub dayMaintenance(ctx as object)")
        dm_end = env.index("end sub", dm)
        seg = env[dm:dm_end]
        if IDLE_CALL not in seg or "artMaintenance(ctx)" not in seg or seg.index(IDLE_CALL) > seg.index("artMaintenance(ctx)"):
            fails.append("W09 idle sweep call must sit inside dayMaintenance before artMaintenance(ctx)")
    if IDLE_MOD_TOKEN not in main:
        fails.append("W10 idle rate-gate token %r missing in main.brs" % IDLE_MOD_TOKEN)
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
    return { artSets: {}, liveOrder: [], artDrops: 0, turn2Art: {}, turn2KiB: 0, turnArt: {}, turnKiB: 0, bankArt: {}, bankKiB: 0, fish: [], artQueue: [], artJob: invalid, budgetFrameN: 0 }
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

sub rok05AttachTurn2(ctx as object, key as string, kib as integer)
    ctx.turn2Art[key] = { kib: kib }
    ctx.turn2KiB = ctx.turn2KiB + kib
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


    ' ---- case 4: idle-lazy-sidecar-immediate (refs=0 oldest set drops with its sidecars; next pass no-op) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 20, 1600, "sp")
    rok05AttachTurn2(ctx, "sp10", 9200)
    ctx.budgetFrameN = 1799
    maintainFishArtBudget(ctx)
    dropsAfter1 = ctx.artDrops
    liveAfter1 = ctx.liveOrder.count()
    ctx.budgetFrameN = 3599
    maintainFishArtBudget(ctx)
    ok = (dropsAfter1 = 1 and liveAfter1 = 19 and ctx.artDrops = 1 and ctx.liveOrder.count() = 19 and fishArtBytes(ctx) = 30400 * 1024 and ctx.turn2KiB = 0 and ctx.artSets.DoesExist("sp10") = false and ctx.turn2Art.DoesExist("sp10") = false and ctx.liveOrder[0] = "sp11")
    if ok then
        passN = passN + 1
        print "ROKLAW idle-lazy-sidecar-immediate PASS"
    else
        failN = failN + 1
        print "ROKLAW idle-lazy-sidecar-immediate FAIL drops=" + ctx.artDrops.ToStr().Trim() + " live=" + ctx.liveOrder.count().ToStr().Trim() + " bytes=" + fishArtBytes(ctx).ToStr().Trim()
    end if

    ' ---- case 5: idle-lazy-sidecar-refs-drain (refs=2: one retirement per pass, bytes free via releaseArt) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 20, 1600, "sp")
    rok05AttachTurn2(ctx, "sp10", 9200)
    ctx.artSets["sp10"].refs = 2
    ctx.budgetFrameN = 1799
    maintainFishArtBudget(ctx)
    setS10 = ctx.artSets["sp10"]
    stillCached = ctx.artSets.DoesExist("sp10")
    liveKept19 = ctx.liveOrder.count()
    dropsMid = ctx.artDrops
    ' two fish leave naturally via real releaseArt
    releaseArt(ctx, setS10)
    releaseArt(ctx, setS10)
    ok = (liveKept19 = 19 and stillCached and dropsMid = 0 and setS10.live = false and ctx.artDrops = 1 and fishArtBytes(ctx) = 30400 * 1024 and ctx.turn2KiB = 0 and ctx.artSets.DoesExist("sp10") = false)
    if ok then
        passN = passN + 1
        print "ROKLAW idle-lazy-sidecar-refs-drain PASS"
    else
        failN = failN + 1
        print "ROKLAW idle-lazy-sidecar-refs-drain FAIL liveAfterRetire=" + liveKept19.ToStr().Trim() + " dropsMid=" + dropsMid.ToStr().Trim() + " finalDrops=" + ctx.artDrops.ToStr().Trim() + " bytes=" + fishArtBytes(ctx).ToStr().Trim()
    end if

    ' ---- case 6: idle-orphan-cache-freed (non-live refs=0 cached set + sidecars freed BEFORE any live species) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 20, 1600, "sp")
    orphan = { key: "sp99", bytes: 3000 * 1024, live: false, refs: 0 }
    ctx.artSets["sp99"] = orphan
    rok05AttachTurn2(ctx, "sp99", 8000)
    ctx.budgetFrameN = 1799
    maintainFishArtBudget(ctx)
    ok = (ctx.liveOrder.count() = 20 and ctx.artDrops = 1 and ctx.artSets.DoesExist("sp99") = false and ctx.artSets.count() = 20 and ctx.turn2KiB = 0 and fishArtBytes(ctx) = 32000 * 1024)
    if ok then
        passN = passN + 1
        print "ROKLAW idle-orphan-cache-freed PASS"
    else
        failN = failN + 1
        print "ROKLAW idle-orphan-cache-freed FAIL live=" + ctx.liveOrder.count().ToStr().Trim() + " drops=" + ctx.artDrops.ToStr().Trim() + " bytes=" + fishArtBytes(ctx).ToStr().Trim()
    end if

    ' ---- case 7: idle-under-budget-and-floor4 ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 20, 1600, "sp")
    ctx.bankKiB = 1000
    ctx.budgetFrameN = 1799
    maintainFishArtBudget(ctx)
    subOkA = (ctx.artDrops = 0 and ctx.liveOrder.count() = 20 and fishArtBytes(ctx) = 33000 * 1024)
    ctx2 = rok05FreshCtx()
    rok05Seed(ctx2, 4, 12000, "sp")
    ctx2.budgetFrameN = 1799
    maintainFishArtBudget(ctx2)
    subOkB = (ctx2.artDrops = 0 and ctx2.liveOrder.count() = 4)
    ok = subOkA and subOkB
    if ok then
        passN = passN + 1
        print "ROKLAW idle-under-budget-and-floor4 PASS"
    else
        failN = failN + 1
        print "ROKLAW idle-under-budget-and-floor4 FAIL A=" + subOkA.ToStr().Trim() + " B=" + subOkB.ToStr().Trim()
    end if

    ' ---- case 8: idle-busy-job-and-rate-gate (rate gate blocks non-multiple frame; artJob/artQueue block when busy) ----
    ctx = rok05FreshCtx()
    rok05Seed(ctx, 12, 3500, "sp")
    ctx.budgetFrameN = 0
    maintainFishArtBudget(ctx)
    rateOk = (ctx.artDrops = 0 and ctx.liveOrder.count() = 12)
    ctx.budgetFrameN = 1799
    ctx.artJob = {}
    maintainFishArtBudget(ctx)
    jobBusyOk = (ctx.artDrops = 0 and ctx.liveOrder.count() = 12)
    ctx.artJob = invalid
    ctx.artQueue.push({ dummy: 1 })
    maintainFishArtBudget(ctx)
    queueBusyOk = (ctx.artDrops = 0 and ctx.liveOrder.count() = 12)
    ok = rateOk and jobBusyOk and queueBusyOk
    if ok then
        passN = passN + 1
        print "ROKLAW idle-busy-job-and-rate-gate PASS"
    else
        failN = failN + 1
        print "ROKLAW idle-busy-job-and-rate-gate FAIL rate=" + rateOk.ToStr().Trim() + " job=" + jobBusyOk.ToStr().Trim() + " queue=" + queueBusyOk.ToStr().Trim() + " drops=" + ctx.artDrops.ToStr().Trim()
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
    print("LAW PASS W01-W10 wiring: enforce sub/calls unchanged (W01-W07), idle sweep "
          "sub=1 + dayMaintenance call before artMaintenance + mod 1800 gate (W08-W10)")

    tmp = tempfile.mkdtemp(prefix="rok05_law_")
    nc4_caught = False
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

        # negative control 4 (runtime): rate gate mod 1800 -> mod 1 fires every frame
        nc4_caught = False
        try:
            m4_files = apply_mutation(
                files, "idle-rate-gate-always", IDLE_MOD_TOKEN, "(ctx.budgetFrameN mod 1)", 1)
            m4 = os.path.join(tmp, "rok05_budget.mut_idle-rate-gate.zip")
            build_zip(m4, m4_files)
            m4text, _m4nat = run_brs(m4, os.path.join(tmp, "mut_idle-rate-gate.log"))
            nc4_caught = ("ROK05_BUDGET_LAWS FAIL" in m4text) and ("ROKLAW idle-busy-job-and-rate-gate FAIL" in m4text)
        except RuntimeError as exc:
            print("LAW FAIL idle-rate-gate-always mutation: %s" % exc)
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

    # negative control 3 (static): strip maintainFishArtBudget(ctx) from dayMaintenance
    nc3_fails = []
    nc3_caught = False
    try:
        m3_files = apply_mutation(files, "drop-idle-maintenance-call", ENV_CALL_LINE, "", 1)
        nc3_fails = check_wiring(m3_files)
        nc3_caught = any("W09" in f for f in nc3_fails)
    except RuntimeError as exc:
        print("LAW FAIL drop-idle-maintenance-call mutation: %s" % exc)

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

    print("NEGATIVE CONTROL drop-idle-maintenance-call %s (static: W09 convicted with %d "
          "W-findings)" % ("CAUGHT" if nc3_caught else "ESCAPED", len(nc3_fails)))
    print("NEGATIVE CONTROL idle-rate-gate-always %s (runtime: idle-busy-job-and-rate-gate "
          "case must FAIL)" % ("CAUGHT" if nc4_caught else "ESCAPED"))

    all_ok = base_ok and x_ok and nc1_caught and nc2_caught and nc3_caught and nc4_caught
    print("ROK05_REBUILD_BUDGET %s" % ("PASS" if all_ok else "FAIL"))
    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
