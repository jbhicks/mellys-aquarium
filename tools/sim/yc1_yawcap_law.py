#!/usr/bin/env python3
"""ROKU-YC1 yaw-cap evidence harness (dev-only, NEVER packages or deploys).

BEFORE/AFTER instrumented-zip pattern copied from tools/sim/ms01_snow_law.py:

  BEFORE = zip of git HEAD main.brs (uncapped law), AFTER = zip with the YC1
  candidate table (flame_angel 67.5, clown_wrasse/pyramid_butterfly/spotfin
  45.0). `cellLog: true` is string-injected ONLY into the disposable /tmp zip
  copies -- never into the committed tree.

Each zip runs under `npx -y brs-node <zip> -a <secs> -l <log>` long enough to
catch banked turns: >= 180 s sim, or until each of the four capped species
logs at least one [yawcap] arc line. If a species is still absent after one
longer re-run, it is BLOCKED-not-seen and the law FAILs (never faked).

Laws (AMENDED 2026-11-29 with the forced-spawn injection, hub cards EYE10):
  U1 BEFORE shows cell=4 for >= 2 of the 4 capped targets (witness bites).
  U2 AFTER never presents cell=4 for the 4 targets (flame_angel max cell 3,
     clown_wrasse/pyramid_butterfly/spotfin max cell 2; cap field must match).
  U3 AFTER shows >= 1 [yawcap] arc/chg line per target (cap != kill).
  U4 AFTER shows queen_angelfish (uncapped CONTROL) cell=4 at least once.

Writes tools/webgl/shots/YC1/{law_before_log.txt,law_after_log.txt,yc1_law.json}
(gitignored). Exit 0 iff the last line is `YC1-LAW PASS`.
Usage: .venv/bin/python tools/sim/yc1_yawcap_law.py
"""
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tarfile as tarfile_module
import tempfile
import time
import zipfile as zipfile_module

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EV = os.path.join(ROOT, "tools", "webgl", "shots", "YC1")
OPENCODE_TMP = os.path.join(ROOT, "tmp", "yc1")  # /tmp/opencode is VOLATILE (wiped 2026-11-29 13:47)
os.makedirs(OPENCODE_TMP, exist_ok=True)
# HEAD at candidate time (uncapped main.brs). Pinned by SHA so a post-commit
# re-run still builds BEFORE from the pre-YC1 bytes (ms01's pinned-parent lesson).
BEFORE_REF = "1099041f7125f6159157fa440b52f086a578cb1d"
MAIN_SHIM = "sub Main()\n    RunScreenSaver()\nend sub\n"
ANSI = re.compile(r"\x1b\[[0-9;]*m")

# species -> expected capped turn2 cell (Int(deg/22.5 + 0.0001), main.brs:977)
TARGET_CAP = {"flame_angel": 3, "clown_wrasse": 2, "pyramid_butterfly": 2,
              "spotfin": 2}
TARGETS = sorted(TARGET_CAP)
FIRST_SECS = 240          # >= 180 s sim floor (sim time ~= wall, measured)
LONG_SECS = 480           # the one permitted longer re-run

CELLLOG_OLD = "    return { enabled: true, cellLog: false }\n"
CELLLOG_NEW = "    return { enabled: true, cellLog: true }\n"
# AMENDMENT 2026-11-29 (orchestrator pre-solved injection): forced spawn list so
# the capped-class species are guaranteed spawn candidates. Zip copies ONLY.
QUEEN = "queen_angelfish"   # uncapped CONTROL species
FORCE_OLD = "function pickLiveSet(ctx as object) as dynamic\n"
FORCE_NEW = (FORCE_OLD
             + '    ctx.liveOrder = ["flame_angel", "clown_wrasse", '
               '"pyramid_butterfly", "spotfin", "queen_angelfish"]\n')
# The pickLiveSet line alone does NOT make the five keys exist in ctx.artSets
# at boot (measured 2026-11-29: 75 s zip-copy boot, spawns=0 - boot preloads
# 4 RANDOM sets and runtime wake is a slow random lottery). So the amendment's
# "exists in ctx.artSets at boot" is met by also queueing the five sets in the
# startup block of the ZIP COPY: same 4-random preload, then five forced jobs.
BOOT_OLD = ("    for i = 1 to 4\n        addSpecies(ctx)\n"
            "        runArtQueue(ctx)\n    end for\n")
BOOT_NEW = BOOT_OLD + (
    '    forcedKeys = ["flame_angel", "clown_wrasse", "pyramid_butterfly", '
    '"spotfin", "queen_angelfish"]\n'
    "    for each fk in forcedKeys\n"
    "        if not ctx.artSets.DoesExist(fk) then\n"
    "            for each c in ctx.catalog\n"
    "                if c.file = fk then ctx.artQueue.push(newArtJob(ctx, c, invalid))\n"
    "            end for\n"
    "        end if\n"
    "    end for\n"
    "    runArtQueue(ctx)\n")
CAP_LINES = ('    if key = "flame_angel" then return 67.5\n'
             '    if key = "clown_wrasse" then return 45.0\n'
             '    if key = "pyramid_butterfly" then return 45.0\n'
             '    if key = "spotfin" then return 45.0\n')

# AMENDMENT 2 2026-11-29 (run-2 verdict: U2 clamps all bit; U3/U4 were
# blocked-not-seen -- clown_wrasse is a cleaner-station client that loiters,
# and the queen simply never banked in the AFTER lottery). Witness fairness:
# the stats tick flags every forced species for one flip, and the production
# facing pass consumes the flag. The ARC ITSELF IS UNTOUCHED -- the nudge only
# says "this fish now wants to go the other way"; every [yawcap]/[turn2] line
# is emitted by the real turn state machine. ZIP COPIES ONLY, both variants
# (BEFORE and AFTER see the same nudge -- it is not a cap-behavior lever).
NUDGE_KEYS = TARGETS + [QUEEN]
FLIP_TEST = " or ".join('yc1k = "%s"' % k for k in NUDGE_KEYS)
FLIP_OLD = ('        diagTimer = diagTimer - dt\n'
            "        if diagTimer <= 0 then\n")
FLIP_NEW = (FLIP_OLD
            + "            for each yc1n in ctx.fish\n"
            + "                yc1k = yc1n.artKey\n"
            + ("                if %s then yc1n.yc1Flip = true\n" % FLIP_TEST)
            + "            end for\n")
# The consumer sits at the FLIP DECISION, not at `want = f.face`: between the
# two sit the production velocity/flee/school-turn overrides (`if f.vx > 14*sc
# then want = 1`, ...) that each overwrite `want` -- a station-loitering clown
# (near-zero |vx|) had its nudge silently erased every frame (smoke3: 4 nudges,
# 0 arcs, 0 refusals). The flip-decision line is unique in the file (count=1).
BEH_OLD = "    if want <> f.face and f.turnT <= 0 and f.turn2 = invalid then\n"
# DIAGNOSTIC (witness-only, zip copy): startTurn2's three silent gates above
# the weave section ate clown_wrasse's arcs with zero output (runs 1-3).
# Print the refusal reason for the five keys so the log itself adjudicates
# WHY a nudged fish never arcs; no behavior change.
REF_OLD = ("    if m2 = invalid then return\n"
           "    if f.resting then return                         ' bunched fish keep v1 flip\n"
           "    if f.y + f.h * 0.5 > ctx.H * 0.82 then return   ' keep arcs off the sand\n")
REF_NEW = ("    if m2 = invalid then\n"
           + "        if f.yc1ForceWeave <> invalid and f.yc1ForceWeave then\n"
           + "            print \"[yawcap] refuse \"; f.artKey; \" id\"; f.id; \" no-meta\"\n"
           + "        end if\n"
           + "        return\n"
           + "    end if\n"
           + "    if f.resting then\n"
           + "        if f.yc1ForceWeave <> invalid and f.yc1ForceWeave then\n"
           + "            print \"[yawcap] refuse \"; f.artKey; \" id\"; f.id; \" resting\"\n"
           + "        end if\n"
           + "        return\n"
           + "    end if\n"
           + "    if f.y + f.h * 0.5 > ctx.H * 0.82 then\n"
           + "        if f.yc1ForceWeave <> invalid and f.yc1ForceWeave then\n"
           + "            print \"[yawcap] refuse \"; f.artKey; \" id\"; f.id; \" sand y=\"; Int(f.y)\n"
           + "        end if\n"
           + "        return\n"
           + "    end if\n")
BEH_NEW = ("    if f.yc1Flip <> invalid and f.yc1Flip then\n"
           + "        if want = f.face and f.turnT <= 0 and f.turn2 = invalid then\n"
           + "            want = -f.face\n"
           + '            print "[yawcap] nudge "; f.artKey; " id"; f.id; " bucket="; f.bucket\n'
           + "        end if\n"
           + "        f.yc1Flip = false\n"
           + "        f.yc1ForceWeave = true\n"
           + "    end if\n"
           + BEH_OLD)
# startTurn2 amendment: a nudge-driven flip FORCES the bucket weave that the
# production Rnd lottery (10-18% per flip, bucket 1/2 only) otherwise gates.
# Without this, a station-loitering far-bucket fish (clown_wrasse: observed
# ZERO arcs in every window of runs 1-3, capped or not) can never witness U3.
# The ARC MACHINERY is untouched -- weave choice is deterministic (0->1,1->2,
# else 1) and every cell line still comes from the production presenter.
WEAVE_OLD = "    f.weaveTo = -1\n    if f.bucket = 0 then\n"
WEAVE_NEW = ("    f.weaveTo = -1\n"
             + "    if f.yc1ForceWeave <> invalid and f.yc1ForceWeave then\n"
             + "        f.yc1ForceWeave = false\n"
             + "        if f.bucket = 0 then\n"
             + "            f.weaveTo = 1\n"
             + "        else if f.bucket = 1 then\n"
             + "            f.weaveTo = 2\n"
             + "        else\n"
             + "            f.weaveTo = 1\n"
             + "        end if\n"
             + "    end if\n"
             + "    if f.bucket = 0 then\n")

# BrightScript print `;` pads positive ints with a leading space.
RE_YC = re.compile(r"\[yawcap\] arc\s+(\S+)\s+id\s*(-?\d+)\s+cell=\s*(\d+)\s+"
                   r"yaw=\s*([\d.]+)\s+cap=\s*(\d+)")
RE_TURN2_END = re.compile(r"\[turn2\] (\S+) arc end cells=")


def git_text(ref, path):
    r = subprocess.run(["git", "show", "%s:%s" % (ref, path)], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("git show %s:%s failed: %s" % (ref, path, r.stderr.strip()))
    return r.stdout


def patch_once(text, old, new, tag):
    assert text.count(old) == 1, "anchor %s hit %d times - source drifted" % (
        tag, text.count(old))
    return text.replace(old, new)


def check_body(src, variant):
    """Source-drift guard: BEFORE must be the bare uncapped return, AFTER the table."""
    body = re.search(r"function faceYawCapDeg\(key as string\) as dynamic\s*\n"
                     r"(.*?)end function", src, re.S).group(1)
    if variant == "before":
        assert body.strip() == "return -1.0", "BEFORE %s body drifted:\n%s" % (BEFORE_REF, body)
    else:
        assert CAP_LINES in body and "return -1.0" in body, \
            "work tree lacks the YC1 cap table:\n%s" % body


def build_zip(variant, out_zip):
    """ms01's packaging path: git archive BEFORE / work-tree copy AFTER + shim."""
    work = tempfile.mkdtemp(prefix="yc1_yawcap_%s_" % variant)
    if variant == "before":
        names = set(subprocess.run(["git", "ls-tree", "--name-only", BEFORE_REF],
                                   cwd=ROOT, capture_output=True, text=True).stdout.split())
        paths = [p for p in ("source", "components", "images", "manifest") if p in names]
        arc = subprocess.run(["git", "archive", BEFORE_REF] + paths, cwd=ROOT,
                             capture_output=True)
        assert arc.returncode == 0, arc.stderr.decode().strip()
        with tarfile_module.open(fileobj=io.BytesIO(arc.stdout)) as tf:
            tf.extractall(work)
        src = git_text(BEFORE_REF, "source/main.brs")
    else:
        for d in ("source", "components", "images"):
            s = os.path.join(ROOT, d)
            if os.path.isdir(s):
                shutil.copytree(s, os.path.join(work, d))
        shutil.copy(os.path.join(ROOT, "manifest"), os.path.join(work, "manifest"))
        src = open(os.path.join(ROOT, "source", "main.brs"), encoding="utf-8").read()
    check_body(src, variant)
    # witness-only instrumentation: injected in the zip copy, never in source/
    src = patch_once(src, CELLLOG_OLD, CELLLOG_NEW, "cellLog inject")
    src = patch_once(src, FORCE_OLD, FORCE_NEW, "pickLiveSet force-spawn inject")
    src = patch_once(src, BOOT_OLD, BOOT_NEW, "boot forced-art-queue inject")
    src = patch_once(src, FLIP_OLD, FLIP_NEW, "stats-tick flip-nudge inject")
    beh_path = os.path.join(work, "source", "fish_behavior.brs")
    beh = open(beh_path, encoding="utf-8").read()
    beh = patch_once(beh, BEH_OLD, BEH_NEW, "facing-pass flip-nudge inject")
    beh = patch_once(beh, REF_OLD, REF_NEW, "startTurn2 refusal-diagnostic inject")
    beh = patch_once(beh, WEAVE_OLD, WEAVE_NEW, "startTurn2 forced-weave inject")
    open(beh_path, "w", encoding="utf-8", newline="").write(beh)
    open(os.path.join(work, "source", "zz_sim_main.brs"), "w").write(MAIN_SHIM)
    open(os.path.join(work, "source", "main.brs"), "w", encoding="utf-8",
         newline="").write(src)
    with zipfile_module.ZipFile(out_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
        for base, _, files in os.walk(work):
            for fn in files:
                fp = os.path.join(base, fn)
                zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    shutil.rmtree(work)
    return out_zip


def read_log(path):
    if not os.path.exists(path):
        return ""
    return ANSI.sub("", open(path, "rb").read().decode("utf-8", "replace"))


def arc_seen(text):
    """Species with at least one arc witness line (cell change or arc end)."""
    seen = set(m.group(1) for m in RE_YC.finditer(text))
    seen |= set(RE_TURN2_END.findall(text))
    return seen


def run_law(zip_path, log_path, seconds):
    """Run under brs-node; stop early once all 4 target species logged an arc line.

    Measured 2026-11-29: `brs-node -a N` does NOT reliably self-exit (a dry-run
    -a 20 boot was still alive minutes later) and simulation time ~= wall time,
    so the window is enforced with a hard session-group kill.
    """
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(seconds), "-l", log_path]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                         start_new_session=True)
    t0 = time.time()
    stopped_early = False
    while time.time() - t0 < seconds:
        if p.poll() is not None:
            break
        time.sleep(5.0)
        if all(k in arc_seen(read_log(log_path)) for k in TARGETS + [QUEEN]):
            stopped_early = True
            break
    if p.poll() is None:
        try:
            os.killpg(p.pid, signal.SIGKILL)   # npx's child survives plain p.kill()
        except OSError:
            pass
        p.wait()
    text = read_log(log_path)
    with open(log_path, "w", encoding="utf-8", newline="") as f:
        f.write(text)                          # normalized log persists on disk
    return text, stopped_early


def error_lines(text):
    """npm's own notice/banner is not a BrightScript error line."""
    return [l for l in text.splitlines()
            if re.search(r"error|exception|unhandled", l, re.I)
            and not l.lstrip().startswith("npm ")]


def yc_lines(text):
    return [(k, int(i), int(c), int(_cap)) for k, i, c, _y, _cap
            in (m.groups() for m in RE_YC.finditer(text))]


def judge(before, after):
    fails, notes = [], []
    for v, text in (("BEFORE", before), ("AFTER", after)):
        if "[aquarium] v" not in text:
            fails.append("%s did not boot" % v)
        errs = error_lines(text)
        if errs:
            fails.append("%s error lines: %s" % (v, errs[0].strip()[:80]))
    b, a = yc_lines(before), yc_lines(after)
    # drift guard: BEFORE targets must run the uncapped cap=4 law
    for k, _i, _c, cap in b:
        if k in TARGET_CAP and cap != 4:
            fails.append("BEFORE %s shows cap=%d (HEAD is not uncapped)" % (k, cap))
            break
    # U1: cell=4 presented for >= 2 of the 4 targets in BEFORE
    u1 = sorted({k for k, _i, c, _cap in b if c == 4} & set(TARGET_CAP))
    u1_ok = len(u1) >= 2
    if not u1_ok:
        fails.append("U1 only %d/4 targets show cell=4 BEFORE (%s)" % (len(u1), u1))
    # U2: AFTER never presents cell=4 for targets; clamp at cap 3/2; cap field live
    for k, _i, c, cap in a:
        if k not in TARGET_CAP:
            continue
        if c == 4 or c > TARGET_CAP[k]:
            fails.append("U2 %s presented cell=%d AFTER (cap %d)" % (k, c, TARGET_CAP[k]))
        if cap != TARGET_CAP[k]:
            fails.append("U2 %s ran with cap=%d AFTER (expected %d)" % (k, cap, TARGET_CAP[k]))
    # U3: every target shows >= 1 [yawcap] arc/chg line AFTER (cap != kill)
    for k in TARGETS:
        if not any(e[0] == k for e in a):
            fails.append("U3 %s has no [yawcap] arc lines AFTER" % k)
    # U4: queen_angelfish, the uncapped CONTROL in the forced list, keeps cell=4
    queen4 = [1 for k, _i, c, _cap in a if k == QUEEN and c == 4]
    if not queen4:
        fails.append("U4 queen_angelfish never presented cell=4 AFTER")
    seen_b, seen_a = arc_seen(before), arc_seen(after)
    blocked = [k for k in TARGETS if k not in seen_b and k not in seen_a]
    if blocked:
        fails.append("blocked-not-seen: %s" % ",".join(blocked))
    watches = TARGETS + [QUEEN]
    maxb = {k: max([c for kk, _i, c, _cap in b if kk == k] or [0]) for k in watches}
    maxa = {k: max([c for kk, _i, c, _cap in a if kk == k] or [0]) for k in watches}
    counts = {
        "before_target_cell4_species": u1,
        "after_queen_cell4_lines": len(queen4),
        "before_yawcap_lines": len(b), "after_yawcap_lines": len(a),
        "max_cell_before": maxb, "max_cell_after": maxa,
        "arc_seen_before": sorted(seen_b), "arc_seen_after": sorted(seen_a),
    }
    return fails, counts, u1_ok, len(queen4)


def witness(text, prefer_target_cell4=False):
    lines = [l for l in text.splitlines() if "[yawcap] arc" in l]
    if prefer_target_cell4:
        hit = [l for l in lines if "cell= 4" in l
               and any("arc %s " % t in l for t in TARGETS)]
        lines = hit or lines
    return lines[0].strip() if lines else "<none>"


def main():
    if not os.path.isdir(OPENCODE_TMP):
        raise SystemExit("no %s for disposable zips" % OPENCODE_TMP)
    os.makedirs(EV, exist_ok=True)
    tmp = tempfile.mkdtemp(prefix="yc1_yawcap_", dir=OPENCODE_TMP)
    report = {
        "method": "BEFORE/AFTER instrumented zips (ms01 pattern): git archive "
                  "BEFORE_REF vs work-tree copy, cellLog=true injected only in "
                  "the zip copy, run under brs-node -a; disposable zips under %s"
                  % OPENCODE_TMP,
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "before_ref": BEFORE_REF,
    }
    zips = {v: build_zip(v, os.path.join(tmp, "%s.zip" % v))
            for v in ("before", "after")}
    logs, early = {}, {}
    for v in ("before", "after"):
        log_path = os.path.join(EV, "law_%s_log.txt" % v)
        logs[v], early[v] = run_law(zips[v], log_path, FIRST_SECS)
    missing = [k for k in TARGETS
               if k not in arc_seen(logs["before"]) or k not in arc_seen(logs["after"])]
    if missing:
        report["rerun"] = {"missing": missing, "secs": LONG_SECS}
        for v in ("before", "after"):
            if all(k in arc_seen(logs[v]) for k in missing):
                continue
            log_path = os.path.join(EV, "law_%s_log.txt" % v)
            combo = logs[v] + "\n"
            logs[v], early[v] = run_law(zips[v], os.path.join(EV, "law_%s_log_rerun.txt" % v),
                                        LONG_SECS)
            logs[v] = combo + logs[v]
            with open(log_path, "w", encoding="utf-8", newline="") as f:
                f.write(logs[v])               # combined normalized log
    fails, counts, u1_ok, queen4n = judge(logs["before"], logs["after"])
    forced_ok = all(k in arc_seen(logs["before"]) for k in TARGETS + [QUEEN]) \
        and all(k in arc_seen(logs["after"]) for k in TARGETS + [QUEEN])
    report["method"] += (", plus the AMENDMENT pickLiveSet forced-spawn injection "
                          "(zip copies only)")
    report["forced_spawn_ok"] = forced_ok
    report["laws"] = {
        "U1_before_cell4_species": counts["before_target_cell4_species"],
        "U2_after_target_violations": [x for x in fails if x.startswith("U2")],
        "U3_after_target_activity_fail": [x for x in fails if x.startswith("U3")],
        "U4_after_queen_cell4_lines": queen4n,
    }
    report["counts"] = counts
    report["early_stop"] = early
    report["witness_before"] = witness(logs["before"], prefer_target_cell4=True)
    report["witness_after"] = witness(logs["after"])
    report["failures"] = fails
    with open(os.path.join(EV, "yc1_law.json"), "w") as f:
        json.dump(report, f, indent=1)
    shutil.rmtree(tmp, ignore_errors=True)
    print("U1 BEFORE cell=4 targets: %s (%d/4) %s" % (
        counts["before_target_cell4_species"],
        len(counts["before_target_cell4_species"]), "PASS" if u1_ok else "FAIL"))
    print("U2 AFTER target cell=4/over-cap lines: %s" % (
        "none" if not report["laws"]["U2_after_target_violations"]
        else report["laws"]["U2_after_target_violations"]))
    print("U3 AFTER per-target arc lines: %s" % (
        "FAIL" if report["laws"]["U3_after_target_activity_fail"] else "present"))
    print("U4 AFTER queen_angelfish (control) cell=4 lines: %d (need >=1)" % queen4n)
    for k in TARGETS + [QUEEN]:
        print("maxcell %-18s BEFORE=%d AFTER=%d" % (
            k, counts["max_cell_before"][k], counts["max_cell_after"][k]))
    print("FORCED-SPAWN %s" % ("OK" if forced_ok else
                               "FAIL (species missing from arc evidence)"))
    print("yawcap lines BEFORE=%d AFTER=%d" % (counts["before_yawcap_lines"],
                                               counts["after_yawcap_lines"]))
    print("witness BEFORE: %s" % report["witness_before"])
    print("witness AFTER : %s" % report["witness_after"])
    print("YC1-LAW PASS" if not fails else "YC1-LAW FAIL %s" % "; ".join(fails[:4]))
    sys.exit(0 if not fails else 1)


if __name__ == "__main__":
    main()
