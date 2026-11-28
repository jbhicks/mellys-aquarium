#!/usr/bin/env python3
"""REEF-04 bubbles evidence harness (dev-only, NEVER deploys anything).

History note (2026-11-28 refresh): the original A/B ran 2026-11-27 while the
candidate was uncommitted; e28e17c then committed it AND added size-
proportional buoyancy + wobble. The rim/glint paint law and the two-plume
recycle law are unchanged, so the BEFORE baseline evidence stands while the
AFTER frames/telemetry are re-shot against the current tip. BEFORE is pinned
to BEFORE_REF (the exact tree the original baseline was measured on), NOT to
HEAD, which now contains the AFTER code.

  1. BUBBLE-LAW NUMBERS - Python/PIL arithmetic replica of the BEFORE
     (BEFORE_REF snapshot) and AFTER (worktree) init paint code. LABELLED A
     REPLICA on purpose: the brs engine v2.7.2 (measured 2026-11-27)
     implements no roBitmap pixel getters (GetPxl/GetPixel2 -> UNK_FUNC), so
     the numbers are computed in Python from the identical integer
     arithmetic; the runtime boot witness in stage 2 proves the real code
     executes.
  2. RECYCLE LAW - instrumented BEFORE/AFTER zips in /tmp, run under brs-node;
     every recycle prints `[bubdbg] rec vent|tank x y` (AFTER also sz/rise for
     the e28e17c buoyancy law). AFTER must be 100% vent-column; BEFORE must
     show tank-wide recycles (evidence must bite).
  3. FROZEN A/B SHOTS - dt pinned to 0 and the seed loop overridden with fixed
     coordinates (BEFORE: tank-wide scatter per old semantics; AFTER: the two
     plume columns), 1280x720 Ctrl-S via pty. The AFTER shot is captured twice
     and the frozen seed dumps compared byte-wise for determinism. NOTE
     (measured 2026-11-28): the engine's Rnd stream is NOT stable across
     processes, so determinism lines carry only seed-constant fields
     (x/y/size/wobFreq/wobAmp); Rnd-derived rise values ride in the recycle
     telemetry as distributions, never as byte comparisons.

Writes tools/webgl/shots/REEF04-BUBBLES/{bub_law_before_after.json,
law_before_log.txt,law_after_log.txt,AB_before_frozen.png,AB_after_frozen.png,
AB_after_frozen2.png,bubble_contact_sheet.png,determinism.txt}
Usage: python tools/sim/reef04_bubbles_ab.py [--skip-runtime] [--after-only]
  --after-only: regenerate all AFTER evidence + contact sheet + JSON against
  the current tip, keeping the BEFORE baseline files untouched (numbers for
  recycle_law.before are merged from the existing JSON).
Exit 0 iff replica law passes AFTER, AFTER recycles are all vent and BEFORE
shows tank-wide recycles.
"""
import json
import math
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EV = os.path.join(ROOT, "tools", "webgl", "shots", "REEF04-BUBBLES")

# The BEFORE baseline is pinned to the tree the original 2026-11-27 A/B
# measured against: parent of candidate commit 63df946 (whose bubble code
# still had the old solid-dot paint + tank-wide recycle semantics). HEAD has
# since absorbed the AFTER code, so "HEAD" is no longer a valid BEFORE ref.
BEFORE_REF = "63df946^"


def git_text(ref, path):
    r = subprocess.run(["git", "show", "%s:%s" % (ref, path)], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("git show %s:%s failed: %s" % (ref, path, r.stderr.strip()))
    return r.stdout


def git_sha(ref):
    return subprocess.run(["git", "rev-parse", ref], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()


def git_subject(ref):
    return subprocess.run(["git", "log", "-1", "--format=%h %s", ref], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()

# ---------------------------------------------------------------- 1. replica
BODY_OLD = 0xCFE8FF55   # &HCFE8FF55 (RRGGBBAA: lavender, alpha 0x55)
HL_OLD = 0xFFFFFF88
RIM_NEW = 0xCFE8FF9E
GLINT_NEW = 0xFFFFFFCC


def rgba(c):
    return ((c >> 24) & 0xFF, (c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF)


def fill_ellipse(px, cx, cy, rx, ry, color):
    """Exact mirror of fillEllipse() in source/main.brs (DrawLine = copy)."""
    rx = max(rx, 1)
    ry = max(ry, 1)
    w, h = px.shape[1], px.shape[0]
    for dy in range(-ry, ry + 1):
        yy = cy + dy
        if 0 <= yy <= h - 1:
            t = dy / (ry * 1.0)
            half = int(rx * math.sqrt(max(0.0, 1.0 - t * t)))
            x0, x1 = max(0, cx - half), min(w - 1, cx + half)
            if x1 >= x0:
                px[yy, x0:x1 + 1] = rgba(color)


def line(px, x0, x1, y, color):
    w = px.shape[1]
    x0, x1 = max(0, x0), min(w - 1, x1)
    if x1 >= x0:
        px[y, x0:x1 + 1] = rgba(color)


def paint_before(r):
    w = h = r * 2 + 2
    px = np.zeros((h, w, 4), np.uint8)
    fill_ellipse(px, r + 1, r + 1, r, r, BODY_OLD)
    fill_ellipse(px, r, r, int(r * 0.5), int(r * 0.5), HL_OLD)
    return px


def paint_after(r):
    """Exact mirror of paintBubbleBm() in source/main.brs."""
    w = h = r * 2 + 2
    px = np.zeros((h, w, 4), np.uint8)
    cx = cy = r + 1
    t = 1 + (r // 8)                     # r \\ 8
    inR = r - t
    for dy in range(-r, r + 1):
        tt = dy / (r * 1.0)
        outW = int(r * math.sqrt(max(0.0, 1.0 - tt * tt)))
        inW = -1
        if dy * dy <= inR * inR:
            t2 = dy / (inR * 1.0)
            inW = int(inR * math.sqrt(max(0.0, 1.0 - t2 * t2)))
        yy = cy + dy
        if inW < 0:
            line(px, cx - outW, cx + outW, yy, RIM_NEW)
        elif outW > inW:
            line(px, cx - outW, cx - inW - 1, yy, RIM_NEW)
            line(px, cx + inW + 1, cx + outW, yy, RIM_NEW)
    hcx = cx - int((r - t / 2.0) * 0.7071)
    hcy = cy - int((r - t / 2.0) * 0.7071)
    hlR = 1 + (t // 2)                   # t \\ 2
    fill_ellipse(px, hcx, hcy, hlR, hlR, GLINT_NEW)
    return px


def measure(px, r):
    cx = cy = r + 1
    h, w = px.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    band = (d >= 0.7 * r) & (d <= r + 0.5)
    A = px[..., 3] / 255.0
    C = (0.299 * px[..., 0] + 0.587 * px[..., 1] + 0.114 * px[..., 2]) * A
    m = dict(centre_luma=round(float(C[cy, cx]), 2), rim_luma=round(float(C[band].mean()), 2),
             highlight_luma=round(float(C.max()), 2), centre_alpha=int(px[cy, cx, 3]),
             rim_alpha=round(float(px[..., 3][band].mean()), 1),
             highlight_alpha=int(px[..., 3].max()))
    m["law_centre_lt_rim"] = m["centre_luma"] < m["rim_luma"]
    m["law_highlight_gt_rim"] = m["highlight_luma"] > m["rim_luma"]
    m["law_pass"] = m["law_centre_lt_rim"] and m["law_highlight_gt_rim"]
    return m


def law_tables():
    src_after = open(os.path.join(ROOT, "source", "main.brs"), encoding="utf-8").read()
    src_before = git_text(BEFORE_REF, "source/main.brs")
    assert "paintBubbleBm" in src_after, "worktree main.brs lacks paintBubbleBm"
    assert "paintBubbleBm" not in src_before, "BEFORE snapshot unexpectedly has the new paint"
    # mirror sanity: paint_after() mirrors the exact rim/glint constants of
    # paintBubbleBm; if these drift the replica numbers are stale.
    for c in ("&HCFE8FF9E", "&HFFFFFFCC"):
        assert c in src_after, "paintBubbleBm constants drifted from replica mirror: " + c
    out = []
    for r in (4, 8, 12):
        out.append({"r": r, "before": measure(paint_before(r), r), "after": measure(paint_after(r), r)})
    return out


def contact_sheet(path):
    Z = 12
    sizes = (4, 8, 12)
    cw = (sizes[-1] * 2 + 2) * Z + 24
    ch = (sizes[-1] * 2 + 2) * Z + 30
    img = Image.new("RGB", (cw * 2 + 20, ch), (28, 56, 78))
    dr = ImageDraw.Draw(img)
    for col, (tag, fn) in enumerate((("BEFORE (solid dot)", paint_before), ("AFTER (studio law)", paint_after))):
        x0 = 10 + col * (cw + 10)
        dr.text((x0, 4), tag, fill=(255, 255, 255))
        sx = x0
        for r in sizes:
            px = fn(r)
            a = px[..., 3:4] / 255.0
            rgb = (px[..., :3] * a + np.array([28, 56, 78]) * (1 - a)).astype(np.uint8)
            im = Image.fromarray(rgb).resize(((r * 2 + 2) * Z, (r * 2 + 2) * Z), Image.NEAREST)
            img.paste(im, (sx, 26))
            dr.text((sx, ch - 16), "r=%d" % r, fill=(200, 200, 200))
            sx += im.width + 16
    img.save(path)


# --------------------------------------------------------------- 2. runtime
MAIN_SHIM = "sub Main()\n    RunScreenSaver()\nend sub\n"

DT_BLOCK = ("        dt = (nowMs - lastMs) / 1000.0\n"
            "        if dt > 0.05 then dt = 0.05\n")
REC_BEFORE = """            if b.y < -10 then
                ' most bubbles rise from vents in the reef
                if Rnd(3) > 1 then
                    v = bubbleVents[Rnd(bubbleVents.count()) - 1]
                    b.x = (v.x + Rnd(30) - 15) * scale
                    b.y = v.y * scale
                else
                    b.y = H + 10
                    b.x = Rnd(W) * 1.0
                end if
            end if
"""
REC_AFTER = """            if b.y < -10 then
                ' studio law (REEF-04): bubbles rise from the vent plumes only -
                ' a bubble that leaves the top always re-enters at a plume base
                v = bubbleVents[Rnd(bubbleVents.count()) - 1]
                b.x = (v.x + Rnd(30) - 15) * scale
                b.y = v.y * scale
                sz = b.size
                if sz = invalid then sz = 1
                b.rise = (15.0 + sz * 12.0 + Rnd(14)) * scale
            end if
"""
REC_AFTER_PRINT = """            if b.y < -10 then
                v = bubbleVents[Rnd(bubbleVents.count()) - 1]
                b.x = (v.x + Rnd(30) - 15) * scale
                b.y = v.y * scale
                sz = b.size
                if sz = invalid then sz = 1
                b.rise = (15.0 + sz * 12.0 + Rnd(14)) * scale
                print "[bubdbg] rec vent x"; Int(b.x / scale); " y"; Int(b.y / scale); " sz"; sz; " rise"; Int(b.rise / scale)
            end if
"""
VENTS_BEFORE = ("    bubbleVents = [{ x: 215, y: 560 }, { x: 470, y: 600 }, { x: 760, y: 615 },"
                " { x: 1010, y: 545 }, { x: 1170, y: 590 }]\n")
VENTS_AFTER = "    bubbleVents = [{ x: 215, y: 560 }, { x: 1010, y: 545 }]\n"
SEED_BEFORE = ("    for i = 1 to 8\n"
               "        spawnBubble(ctx, Rnd(W) * 1.0, Rnd(H) * 1.0, Rnd(3) - 1)\n"
               "    end for\n")
SEED_AFTER = ("    for i = 1 to 8\n"
              "        v = bubbleVents[Rnd(bubbleVents.count()) - 1]\n"
              "        ' pre-heat each plume: seed along the water column above the vent\n"
              "        spawnBubble(ctx, (v.x + Rnd(24) - 12) * scale,"
              " (80 + Rnd(int(v.y * scale) - 80)) * 1.0, Rnd(3) - 1)\n"
              "    end for\n")
VENT_PRINT = ("\n    for vv = 0 to bubbleVents.count() - 1\n"
              '        print "[bubdbg] vent " ; bubbleVents[vv].x ; " " ; bubbleVents[vv].y\n'
              "    end for\n")


def patch_once(text, old, new, tag):
    if text.count(old) != 1:
        raise SystemExit("anchor %s hit %d times - source drifted, update harness" % (tag, text.count(old)))
    return text.replace(old, new)


def build_zip(variant, mode, out_zip):
    work = tempfile.mkdtemp(prefix="reef04_bub_%s_%s_" % (variant, mode))
    if variant == "before":
        # exact BEFORE_REF tree, byte-faithful to the original baseline run
        names = set(subprocess.run(["git", "ls-tree", "--name-only", BEFORE_REF], cwd=ROOT,
                                   capture_output=True, text=True).stdout.split())
        paths = [p for p in ("source", "components", "images", "manifest") if p in names]
        arc = subprocess.run(["git", "archive", BEFORE_REF] + paths, cwd=ROOT, capture_output=True)
        if arc.returncode != 0:
            raise SystemExit("git archive %s failed: %s" % (BEFORE_REF, arc.stderr.decode().strip()))
        with tarfile_module.open(fileobj=io.BytesIO(arc.stdout)) as tf:
            tf.extractall(work)
        src = open(os.path.join(work, "source", "main.brs"), encoding="utf-8").read()
    else:
        for d in ("source", "components", "images"):
            s = os.path.join(ROOT, d)
            if os.path.isdir(s):
                shutil.copytree(s, os.path.join(work, d))
        shutil.copy(os.path.join(ROOT, "manifest"), os.path.join(work, "manifest"))
        src = open(os.path.join(ROOT, "source", "main.brs"), encoding="utf-8").read()
    open(os.path.join(work, "source", "zz_sim_main.brs"), "w").write(MAIN_SHIM)
    env_path = os.path.join(work, "source", "environment.brs")
    env = open(env_path, encoding="utf-8").read()
    if mode == "law":
        table = VENTS_BEFORE if variant == "before" else VENTS_AFTER
        src = patch_once(src, table, table + VENT_PRINT, "vents")
        if variant == "before":
            src = patch_once(src, REC_BEFORE, """            if b.y < -10 then
                if Rnd(3) > 1 then
                    v = bubbleVents[Rnd(bubbleVents.count()) - 1]
                    b.x = (v.x + Rnd(30) - 15) * scale
                    b.y = v.y * scale
                    print "[bubdbg] rec vent x"; Int(b.x / scale); " y"; Int(b.y / scale)
                else
                    b.y = H + 10
                    b.x = Rnd(W) * 1.0
                    print "[bubdbg] rec tank x"; Int(b.x / scale); " y"; Int(b.y / scale)
                end if
            end if
""", "rec")
        else:
            src = patch_once(src, REC_AFTER, REC_AFTER_PRINT, "rec")
    else:  # shot
        env = patch_once(env, "return { forceHour: -1.0, hoursPerSecond: 0.0 }",
                         "return { forceHour: 13.0, hoursPerSecond: 0.0 }", "hour")
        if variant == "before":
            seed = ("    bubXY = [[90,120],[640,80],[1150,300],[300,250],[980,180],[460,60],[820,340],[20,420]]\n"
                    "    for i = 0 to 7\n"
                    "        spawnBubble(ctx, bubXY[i][0] * 1.0, bubXY[i][1] * 1.0, i mod 3)\n"
                    "    end for\n")
            src = patch_once(src, SEED_BEFORE, seed, "seed")
        else:
            seed = ("    for i = 1 to 8\n"
                    "        v = bubbleVents[(i - 1) mod 2]\n"
                    "        spawnBubble(ctx, v.x * scale, 100.0 + (i - 1) * 45.0, (i - 1) mod 3)\n"
                    "    end for\n")
            src = patch_once(src, SEED_AFTER, seed, "seed")
        src = patch_once(src, "    lastMs = 0\n",
                         "    lastMs = 0\n    bubShotMark = false\n", "mark")
        src = patch_once(src, DT_BLOCK,
                         "        dt = 0.0\n"
                         "        if not bubShotMark then\n            bubShotMark = true\n"
                         '            print "[bubdbg] FROZEN bubbles="; ctx.bubbles.count()\n'
                         "            for bi = 0 to ctx.bubbles.count() - 1\n                bb = ctx.bubbles[bi]\n"
                         "                bs = bb.size\n                if bs = invalid then bs = -1\n"
                         "                bwf = bb.wobFreq\n                if bwf = invalid then bwf = 0.0\n"
                         "                bwa = bb.wobAmp\n                if bwa = invalid then bwa = 0.0\n"
                         '                print "[bubdbg] seed "; bi; " x"; Int(bb.x); " y"; Int(bb.y);'
                         ' " sz"; bs; " wobF"; Int(bwf * 100); " wobA"; Int(bwa * 100)\n'
                         "            end for\n        end if\n", "dt")
    open(os.path.join(work, "source", "main.brs"), "w", encoding="utf-8", newline="").write(src)
    open(env_path, "w", encoding="utf-8", newline="").write(env)
    with zipfile_module.ZipFile(out_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
        for base, _, files in os.walk(work):
            for fn in files:
                fp = os.path.join(base, fn)
                zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    shutil.rmtree(work)
    return out_zip


import io  # noqa: E402
import tarfile as tarfile_module  # noqa: E402
import zipfile as zipfile_module  # noqa: E402


def run_law(zip_path, log_path, seconds):
    # fresh log: never judge a file that still carries a previous run's bytes
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(seconds), "-l", log_path]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                         start_new_session=True)
    natural_exit = True
    try:
        p.wait(timeout=seconds * 4 + 60)
    except subprocess.TimeoutExpired:
        # kill the WHOLE process group: npx's child (brs-cli) survives plain
        # p.kill() and keeps appending to the log after the harness exits
        # (measured 2026-11-28 - orphan contaminated law_after_log.txt).
        natural_exit = False
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
    text = ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural_exit


def run_shot(zip_path, png_path, log_path, secs_to_shot):
    import pty
    import select
    if os.path.exists(png_path):
        os.remove(png_path)
    pid, fd = pty.fork()
    if pid == 0:
        os.execvp("npx", ["npx", "-y", "brs-node", zip_path, "-s", png_path])
    t0 = time.time()
    sent = False
    log = open(log_path, "wb")
    while time.time() - t0 < secs_to_shot + 90:
        r, _, _ = select.select([fd], [], [], 0.2)
        if r:
            try:
                log.write(os.read(fd, 65536))
            except OSError:
                break
        log.flush()
        if os.path.exists(png_path) and time.time() - t0 > secs_to_shot - 2:
            time.sleep(1.0)
            break
        if not sent and time.time() - t0 > secs_to_shot:
            os.write(fd, b"\x13")
            sent = True
    try:
        os.killpg(pid, 9)  # pty.fork made the child a session leader (pgid == pid)
        os.waitpid(pid, 0)
    except OSError:
        pass
    log.close()
    return os.path.exists(png_path)


RE_REC = re.compile(r"\[bubdbg\] rec (vent|tank)\s+x\s*(-?\d+)\s+y\s*(-?\d+)")
RE_REC_RISE = re.compile(r"\[bubdbg\] rec vent\s+x\s*(-?\d+)\s+y\s*(-?\d+)\s+sz\s+(\d+)\s+rise\s+(\d+)")
RE_VENT = re.compile(r"\[bubdbg\] vent\s+(\d+)\s+(\d+)")
RE_SEED = re.compile(r"\[bubdbg\] seed ")
ANSI = re.compile(r"\x1b\[[0-9;]*m")


def buoyancy_summary(text):
    """Per-size-class rise stats from AFTER recycle telemetry (Rnd-derived,
    so a distribution check, not a determinism check)."""
    per = {}
    for _, _, sz, rise in RE_REC_RISE.findall(text):
        per.setdefault(int(sz), []).append(int(rise))
    return {str(k): {"n": len(v), "rise_min": min(v), "rise_max": max(v),
                     "rise_mean": round(sum(v) / float(len(v)), 1)}
            for k, v in sorted(per.items())}


def judge(text, variant, law_ok_expect_vent_only):
    rec = RE_REC.findall(text)
    vents = [(int(a), int(b)) for a, b in RE_VENT.findall(text)]
    n_vent = sum(1 for k, _, _ in rec if k == "vent")
    n_tank = sum(1 for k, _, _ in rec if k == "tank")
    near = 0
    for k, xs, ys in rec:
        if k != "vent":
            continue
        x, y = int(xs), int(ys)
        if any(abs(x - vx) <= 15 and y == vy for vx, vy in vents):
            near += 1
    off = n_vent - near
    return {"boots": "[aquarium] v" in text, "vents_defined": vents,
            "recycle_vent": n_vent, "recycle_tank": n_tank,
            "recycle_vent_on_plume": near, "recycle_vent_off_plume": off,
            "law_ok": (off == 0 and n_vent > 0 and n_tank == 0) if law_ok_expect_vent_only else (n_tank > 0)}


def main():
    skip_runtime = "--skip-runtime" in sys.argv
    after_only = "--after-only" in sys.argv
    os.makedirs(EV, exist_ok=True)
    laws = law_tables()
    contact_sheet(os.path.join(EV, "bubble_contact_sheet.png"))
    wt_clean = not subprocess.run(["git", "status", "--porcelain", "--", "source", "manifest", "components"],
                                  cwd=ROOT, capture_output=True, text=True).stdout.strip()
    report = {
        "method": "PAINT-LAW NUMBERS ARE AN ARITHMETIC REPLICA: brs-engine v2.7.2 has no "
                  "roBitmap pixel getters (measured GetPxl/GetPixel2 = member-not-found), so "
                  "centre/rim/highlight numbers are computed in Python from the identical "
                  "integer paint arithmetic of each variant's init code; runtime zips prove "
                  "the real code boots and drive the recycle law from live telemetry. "
                  "MOTION UPDATE (e28e17c, after the original 2026-11-27 A/B): size-"
                  "proportional buoyancy and per-size wobble were added; the rim/glint paint "
                  "law and the two-plume recycle law are unchanged, so the BEFORE baseline "
                  "evidence stands while AFTER frames/telemetry are regenerated at the tip. "
                  "The engine's Rnd stream is not stable across processes (measured "
                  "2026-11-28), so determinism compares only seed-constant fields.",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "after_tip": {"sha": git_sha("HEAD"), "subject": git_subject("HEAD"),
                      "worktree_source_clean": wt_clean},
        "before_baseline": {"ref": BEFORE_REF, "sha": git_sha(BEFORE_REF),
                            "subject": git_subject(BEFORE_REF)},
        "bubble_law": laws,
    }
    ok = all(t["after"]["law_pass"] for t in laws) and not all(t["before"]["law_pass"] for t in laws)
    if not skip_runtime:
        tmp = tempfile.mkdtemp(prefix="reef04_bub_")
        exits = {}
        zips = {}
        variants = ("after",) if after_only else ("before", "after")
        for v in variants:
            for m in ("law", "shot"):
                zips[(v, m)] = build_zip(v, m, os.path.join(tmp, "%s_%s.zip" % (v, m)))
        logs = {}
        if "before" in variants:
            logs["before"], exits["before"] = run_law(zips[("before", "law")],
                                                     os.path.join(EV, "law_before_log.txt"), 75)
            rep_b = judge(logs["before"], "before", False)
        else:
            # rebuild the BEFORE judge result from the preserved baseline log
            # (written by the original run; not touched in after-only mode)
            bl = os.path.join(EV, "law_before_log.txt")
            if os.path.exists(bl):
                btext = open(bl, "rb").read().decode("utf-8", "replace")
                rep_b = judge(ANSI.sub("", btext), "before", False)
            else:
                prev_path = os.path.join(EV, "bub_law_before_after.json")
                if not os.path.exists(prev_path):
                    raise SystemExit("--after-only needs law_before_log.txt or the baseline JSON: " + bl)
                rep_b = json.load(open(prev_path))["recycle_law"]["before"]
            report["before_baseline"]["evidence_files"] = "original 2026-11-27 baseline log kept untouched"
        logs["after"], exits["after"] = run_law(zips[("after", "law")],
                                                os.path.join(EV, "law_after_log.txt"), 75)
        rep_a = judge(logs["after"], "after", True)
        by_size = buoyancy_summary(logs["after"])
        report["law_run_natural_exit"] = exits
        means = [by_size[k]["rise_mean"] for k in sorted(by_size, key=int)]
        report["after_buoyancy"] = {
            "law": "rise = (15.0 + 12.0*size + Rnd(14)) * scale px/s; wobble = sin(t*(3.8-0.7*size))"
                   " with amplitude (6.0 - 1.6*size) * scale px (e28e17c)",
            "recycle_rise_by_size": by_size,
            "rise_mean_increases_with_size": len(means) >= 2 and all(b > a for a, b in zip(means, means[1:])),
        }
        shots = {}
        png_b = os.path.join(EV, "AB_before_frozen.png")
        if "before" in variants:
            got = run_shot(zips[("before", "shot")], png_b, os.path.join(EV, "shot_before_log.txt"), 18)
            shots["before"] = png_b if got and os.path.exists(png_b) else "MISSING"
        else:
            shots["before"] = png_b if os.path.exists(png_b) else "MISSING"
        png = os.path.join(EV, "AB_after_frozen.png")
        got = run_shot(zips[("after", "shot")], png, os.path.join(EV, "shot_after_log.txt"), 18)
        shots["after"] = png if got and os.path.exists(png) else "MISSING"
        png2 = os.path.join(EV, "AB_after_frozen2.png")
        run_shot(zips[("after", "shot")], png2, os.path.join(EV, "shot_after_log2.txt"), 18)
        dumps = []
        for lp in (os.path.join(EV, "shot_after_log.txt"), os.path.join(EV, "shot_after_log2.txt")):
            if os.path.exists(lp):
                t = ANSI.sub("", open(lp, "rb").read().decode("utf-8", "replace"))
                dumps.append("\n".join(l for l in t.splitlines() if RE_SEED.search(l) or "FROZEN" in l))
        det = (len(dumps) == 2 and dumps[0] == dumps[1] and len(dumps[0]) > 10
               and " wobA" in dumps[0])
        with open(os.path.join(EV, "determinism.txt"), "w") as f:
            f.write("AFTER frozen seed dump (current tip, with e28e17c buoyancy/wobble fields),"
                    " run 1 == run 2: %s\n\n" % det)
            f.write(dumps[0] if dumps else "(no dumps)")
        sizes = {}
        for k, p in shots.items():
            if p != "MISSING":
                sizes[k] = list(Image.open(p).size)
        report["recycle_law"] = {"before": rep_b, "after": rep_a}
        report["shots"] = {"paths": shots, "sizes_1280x720_ok": all(
            v == [1280, 720] for v in sizes.values()) and len(sizes) == 2, "detail": sizes}
        report["determinism_after_identical_seed_dump"] = det
        ok = ok and rep_a["law_ok"] and rep_b["law_ok"] and report["shots"]["sizes_1280x720_ok"] and det \
            and rep_b["boots"] and rep_a["boots"]
    report["overall"] = "PASS" if ok else "FAIL"
    with open(os.path.join(EV, "bub_law_before_after.json"), "w") as f:
        json.dump(report, f, indent=1)
    for t in laws:
        print("r=%2d BEFORE centre=%6.1f rim=%6.1f hl=%6.1f %s | AFTER centre=%6.1f rim=%6.1f hl=%6.1f %s" % (
            t["r"], t["before"]["centre_luma"], t["before"]["rim_luma"], t["before"]["highlight_luma"],
            "PASS" if t["before"]["law_pass"] else "fail",
            t["after"]["centre_luma"], t["after"]["rim_luma"], t["after"]["highlight_luma"],
            "PASS" if t["after"]["law_pass"] else "fail"))
    if not skip_runtime:
        print("AFTER recycles vent/tank: %d/%d (off-plume %d); BEFORE kept: vent/tank %d/%d | det=%s" % (
            rep_a["recycle_vent"], rep_a["recycle_tank"], rep_a["recycle_vent_off_plume"],
            rep_b["recycle_vent"], rep_b["recycle_tank"], det))
        print("buoyancy rise by size class (px/s): %s monotonic=%s" % (
            json.dumps(report["after_buoyancy"]["recycle_rise_by_size"]),
            report["after_buoyancy"]["rise_mean_increases_with_size"]))
    print("report:", os.path.join(EV, "bub_law_before_after.json"), report["overall"])
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
