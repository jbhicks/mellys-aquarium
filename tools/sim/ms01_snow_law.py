#!/usr/bin/env python3
"""MS-01 marine-snow evidence harness (dev-only, NEVER deploys anything).

Three stages plus a day-frame stage, mirroring tools/sim/reef04_bubbles_ab.py:

  1. LAW REPLICA - pure Python arithmetic, no bitmaps, no zip. particleLook()
     tables are regexed out of git-show HEAD (BEFORE) and the work tree (AFTER);
     the bake arithmetic (size -> sprite px, dim/bright alpha fade) is mirrored
     in Python and asserted per level.
  2. RUNTIME BOOT - instrumented BEFORE/AFTER zips built on the bubbles'
     packaging path (git archive HEAD / work-tree copy + Main shim + string
     injection of [snowdbg] prints), run with `brs-node -a 25 -l <log>`.
  3. FROZEN SHOTS - bubbles-style pty + Ctrl-S at 18 s, 1280x720, then a
     same-window center crop / 4x NEAREST zoom contact sheet.

Writes tools/webgl/shots/MS01/{ms01_law.json,law_before_log.txt,
law_after_log.txt,ms01_before_frozen.png,ms01_after_frozen.png,ms01_zoom.png}.
Usage: .venv/bin/python tools/sim/ms01_snow_law.py
Stage 4 (MS-03) pins the clock to day in a ZIP COPY of environment.brs only.

Exit 0 iff the law replica, both boot witnesses, both shots and the day frames
(PNG > 20 KB + lvl=0 kit lines) pass.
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

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EV = os.path.join(ROOT, "tools", "webgl", "shots", "MS01")
# The MS-01 candidate is now COMMITTED (9a00531), so BEFORE must be its parent:
# HEAD already carries sizes[] and the old "sizes: not in BEFORE" law breaks.
BEFORE_REF = "9a00531^"
MAIN_SHIM = "sub Main()\n    RunScreenSaver()\nend sub\n"
FADE = [0.6, 0.8, 1.0]
EXPECTED_SIZES = {2: [3, 5, 8], 1: [2, 3, 5], 0: [2, 3, 5]}
LEVEL_NAME = {0: "day", 1: "twilight", 2: "night"}
ANSI = re.compile(r"\x1b\[[0-9;]*m")

# MS-03: forceHour >= 0 pins the clock (environment.brs:255-259). Patched only
# in the /tmp variant ZIP copy -- never in source/.
PIN_OLD = "    return { forceHour: -1.0, hoursPerSecond: 0.0 }"
PIN_NEW = "    return { forceHour: 13.0, hoursPerSecond: 0.0 }"


def git_text(ref, path):
    r = subprocess.run(["git", "show", "%s:%s" % (ref, path)], cwd=ROOT,
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("git show %s:%s failed: %s" % (ref, path, r.stderr.strip()))
    return r.stdout


def git_sha(ref):
    return subprocess.run(["git", "rev-parse", ref], cwd=ROOT,
                          capture_output=True, text=True).stdout.strip()


# ------------------------------------------------------------- 1. law replica
FN_RE = re.compile(r"function particleLook\(level as integer\) as object\s*\n(.*?)\nend function", re.S)
RET_RE = re.compile(r"return\s*\{(.*?)\}\s*$")
IF_RE = re.compile(r"(?:else\s+)?if\s+level\s*=\s*(\d+)\s+then")
SIZE_RE = re.compile(r"\bsize\s*:\s*(\d+)")
SIZES_RE = re.compile(r"\bsizes\s*:\s*\[([^\]]*)\]")
DIM_RE = re.compile(r"\bdimA\s*:\s*(\d+)")
BRIGHT_RE = re.compile(r"\bbrightA\s*:\s*(\d+)")


def parse_looks(src):
    """Regex the three particleLook() returns out of one main.brs snapshot."""
    m = FN_RE.search(src)
    assert m, "particleLook() not found in snapshot"
    looks = {}
    level = None
    for line in m.group(1).splitlines():
        hit = IF_RE.search(line)
        if hit:
            level = int(hit.group(1))
        ret = RET_RE.search(line.strip())
        if not ret:
            continue
        body = ret.group(1)
        if level is None:
            level = 0                      # the return after `end if` is the default
        size = int(SIZE_RE.search(body).group(1))
        sm = SIZES_RE.search(body)
        sizes = [int(x.strip()) for x in sm.group(1).split(",")] if sm else [size]
        looks[level] = {
            "size": size, "sizes": sizes,
            "dimA": int(DIM_RE.search(body).group(1)),
            "brightA": int(BRIGHT_RE.search(body).group(1)),
        }
        level = None
    assert sorted(looks) == [0, 1, 2], "particleLook() levels drifted: %s" % sorted(looks)
    return looks


def kit(look, after):
    if after:
        dim_a = [max(8, int(look["dimA"] * f)) for f in FADE]
        bright_a = [int(look["brightA"] * f) for f in FADE]
        return {
            "sizes": list(look["sizes"]), "fades": list(FADE),
            "dim_alpha": dim_a, "bright_alpha": bright_a,
            "regions": len(look["sizes"]) * 2 * 2,
        }
    return {
        "sizes": [look["size"]], "fades": [1.0],
        "dim_alpha": [look["dimA"]], "bright_alpha": [look["brightA"]],
        "regions": 1 * 2 * 2,
    }


def law_table():
    src_before = git_text(BEFORE_REF, "source/main.brs")
    src_after = open(os.path.join(ROOT, "source", "main.brs"), encoding="utf-8").read()
    assert "sizes:" not in src_before, "BEFORE snapshot already has sizes[]"
    assert "sizes:" in src_after, "work tree lacks sizes[]"
    before, after = parse_looks(src_before), parse_looks(src_after)
    levels = []
    for level in (2, 1, 0):
        b, a = before[level], after[level]
        bk, ak = kit(b, False), kit(a, True)
        checks = {
            "three_distinct_sizes": len(ak["sizes"]) == 3 and len(set(ak["sizes"])) == 3,
            "sizes_match_spec": ak["sizes"] == EXPECTED_SIZES[level],
            "dim_fade_monotonic_to_before_dimA": (
                ak["dim_alpha"][0] < ak["dim_alpha"][1]
                < ak["dim_alpha"][2] == bk["dim_alpha"][0]),
            "bright_fade_ends_at_before_brightA": (
                ak["bright_alpha"][2] == bk["bright_alpha"][0]),
            "regions_after_3x_before": ak["regions"] == 3 * bk["regions"],
        }
        levels.append({
            "level": level, "name": LEVEL_NAME[level],
            "before": {"look": b, "kit": bk},
            "after": {"look": a, "kit": ak},
            "checks": checks, "pass": all(checks.values()),
        })
    return levels


# ------------------------------------------------------------ 2. boot witness
def patch_once(text, old, new, tag):
    assert text.count(old) == 1, "anchor %s hit %d times - source drifted" % (
        tag, text.count(old))
    return text.replace(old, new)


def build_zip(variant, out_zip, pin_day=False):
    """Bubbles' packaging path: git archive BEFORE or work-tree copy + shim.

    pin_day patches ONLY the ZIP copy of environment.brs (never source/).
    """
    work = tempfile.mkdtemp(prefix="ms01_snow_%s_" % variant)
    if variant == "before":
        names = set(subprocess.run(["git", "ls-tree", "--name-only", BEFORE_REF], cwd=ROOT,
                                   capture_output=True, text=True).stdout.split())
        paths = [p for p in ("source", "components", "images", "manifest") if p in names]
        arc = subprocess.run(["git", "archive", BEFORE_REF] + paths, cwd=ROOT,
                             capture_output=True)
        assert arc.returncode == 0, arc.stderr.decode().strip()
        with tarfile_module.open(fileobj=io.BytesIO(arc.stdout)) as tf:
            tf.extractall(work)
        # literal BEFORE bytes from git show, same ref as the law replica
        src = git_text(BEFORE_REF, "source/main.brs")
    else:
        for d in ("source", "components", "images"):
            s = os.path.join(ROOT, d)
            if os.path.isdir(s):
                shutil.copytree(s, os.path.join(work, d))
        shutil.copy(os.path.join(ROOT, "manifest"), os.path.join(work, "manifest"))
        src = open(os.path.join(ROOT, "source", "main.brs"), encoding="utf-8").read()

    if variant == "before":
        kit_anchor = "    ctx.particleOn = look.onRate\n"
        kit_print = ('    print "[snowdbg] kit BEFORE dim="; ctx.speckDim.count();'
                     ' " bright="; ctx.speckBright.count()\n')
    else:
        kit_anchor = "    ctx.glowBitmaps = ctx.speckDim.count() + ctx.speckBright.count()\n"
        kit_print = ('    print "[snowdbg] kit lvl="; ctx.glowLevel; " dim=";'
                     ' ctx.speckDim.count(); " bright="; ctx.speckBright.count();'
                     ' " sz="; look.sizes.count()\n')
    src = patch_once(src, kit_anchor, kit_print + kit_anchor, "kit print")

    src = patch_once(src, "    ctx.plankton = []\n",
                     "    ctx.plankton = []\n    nf = 0\n    nn = 0\n", "counters")
    src = patch_once(src, "        if Rnd(3) = 1 then z = 45\n",
                     "        if Rnd(3) = 1 then z = 45\n"
                     "        if z = 4 then nf = nf + 1\n"
                     "        if z = 45 then nn = nn + 1\n", "layer counts")
    tail = "    end for\n    reskinParticles(ctx)\nend sub\n"
    # brs-node v2.7.3 has no CStr(): a literal CStr(nf) print crashes the boot.
    # `;` already stringifies integers, so print nf/nn directly.
    parts_print = ('    print "[snowdbg] parts total="; ctx.plankton.count();'
                   ' " far="; nf; " near="; nn\n')
    src = patch_once(src, tail, "    end for\n" + parts_print
                     + "    reskinParticles(ctx)\nend sub\n", "parts print")

    open(os.path.join(work, "source", "zz_sim_main.brs"), "w").write(MAIN_SHIM)
    open(os.path.join(work, "source", "main.brs"), "w", encoding="utf-8",
         newline="").write(src)
    if pin_day:
        env_path = os.path.join(work, "source", "environment.brs")
        esrc = open(env_path, encoding="utf-8").read()
        esrc = patch_once(esrc, PIN_OLD, PIN_NEW, "day pin")
        open(env_path, "w", encoding="utf-8", newline="").write(esrc)
    with zipfile_module.ZipFile(out_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
        for base, _, files in os.walk(work):
            for fn in files:
                fp = os.path.join(base, fn)
                zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    shutil.rmtree(work)
    return out_zip


def run_law(zip_path, log_path, seconds):
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(seconds), "-l", log_path]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                         start_new_session=True)
    natural_exit = True
    try:
        p.wait(timeout=seconds * 4 + 60)
    except subprocess.TimeoutExpired:
        natural_exit = False
        os.killpg(p.pid, signal.SIGKILL)     # npx's child survives plain p.kill()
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
            os.write(fd, b"\x13")           # Ctrl-S -> brs-node screenshot
            sent = True
    try:
        os.killpg(pid, 9)                   # pty.fork made the child a session leader
        os.waitpid(pid, 0)
    except OSError:
        pass
    log.close()
    return os.path.exists(png_path)


# BrightScript `print` with `;` pads positive integers with a leading space.
RE_KIT_BEFORE = re.compile(r"\[snowdbg\] kit BEFORE dim=\s*(\d+)\s+bright=\s*(\d+)")
RE_KIT_AFTER = re.compile(r"\[snowdbg\] kit lvl=\s*(\d+)\s+dim=\s*(\d+)\s+bright=\s*(\d+)\s+sz=\s*(\d+)")
RE_PARTS = re.compile(r"\[snowdbg\] parts total=\s*(\d+)\s+far=\s*(\d+)\s+near=\s*(\d+)")
# MS-03 day-phase literals: level 0 kit is 4 regions -> 2/2 BEFORE, 12 -> 6/6 AFTER
DAY_KIT_BEFORE = re.compile(r"\[snowdbg\] kit BEFORE dim=\s*2\s+bright=\s*2")
DAY_KIT_AFTER = re.compile(r"\[snowdbg\] kit lvl=\s*0\s+dim=\s*6\s+bright=\s*6\s+sz=\s*3")


def error_lines(text):
    """npm's own notice/banner is not a BrightScript error line."""
    return [l for l in text.splitlines()
            if re.search("error", l, re.I) and not l.lstrip().startswith("npm ")]


def judge(text, variant, levels):
    if variant == "before":
        kits = [(int(d), int(b)) for d, b in RE_KIT_BEFORE.findall(text)]
    else:
        kits = [(int(l), int(d), int(b), int(s))
                for l, d, b, s in RE_KIT_AFTER.findall(text)]
    parts = [(int(t), int(f), int(n)) for t, f, n in RE_PARTS.findall(text)]
    # The prescribed print reports per-array counts (speckDim.count() and
    # speckBright.count()); the law table's 4/12 are dim+bright totals, so the
    # per-array expectations are half those numbers.
    before_regions = levels[0]["before"]["kit"]["regions"]
    after_regions = levels[0]["after"]["kit"]["regions"]
    if variant == "before":
        kit_ok = any(d == before_regions // 2 and b == before_regions // 2
                     for d, b in kits)
    else:
        kit_ok = any(l in (0, 1, 2) and d == after_regions // 2
                     and b == after_regions // 2 and s == 3 for l, d, b, s in kits)
    return {
        "boots": "[aquarium] v" in text,
        "kit_lines": kits[:6], "parts_lines": parts[:6],
        "kit_ok": kit_ok,
        "parts_ok": any(t == 26 and f + n == 26 for t, f, n in parts),
        "errors": error_lines(text)[:6],
        "error_count": len(error_lines(text)),
        "law_ok": kit_ok and any(t == 26 and f + n == 26 for t, f, n in parts)
        and "[aquarium] v" in text and not error_lines(text),
    }


def zoom_sheet(before_png, after_png, out_png):
    crop = (320, 180)                       # same center window in both shots
    Z = 4
    panels = []
    for tag, path in (("BEFORE (single size)", before_png),
                      ("AFTER (sizes+depth fade)", after_png)):
        im = Image.open(path).convert("RGB")
        w, h = im.size
        assert (w, h) == (1280, 720), "unexpected shot size %s" % (str((w, h)),)
        x0, y0 = (w - crop[0]) // 2, (h - crop[1]) // 2
        panel = im.crop((x0, y0, x0 + crop[0], y0 + crop[1]))
        panel = panel.resize((crop[0] * Z, crop[1] * Z), Image.NEAREST)
        dr = ImageDraw.Draw(panel)
        dr.rectangle((0, 0, 250, 18), fill=(0, 0, 0))
        dr.text((5, 4), tag, fill=(255, 255, 255))   # plain bitmap font
        panels.append(panel)
    out = Image.new("RGB", (panels[0].width, panels[0].height + panels[1].height),
                    (0, 0, 0))
    out.paste(panels[0], (0, 0))
    out.paste(panels[1], (0, panels[0].height))
    out.save(out_png)


def main():
    os.makedirs(EV, exist_ok=True)
    levels = law_table()
    law_ok = all(t["pass"] for t in levels)
    report = {
        "method": "Stage 1 is an ARITHMETIC REPLICA of particleLook()/buildParticleKit() "
                  "regexed from git-show HEAD and the work tree (no bitmaps, no zip). "
                  "Stage 2 runs real instrumented BrightScript zips under brs-node with "
                  "a Main shim. BEFORE is HEAD because the MS-01 candidate is uncommitted.",
        "generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "before_ref": {"name": BEFORE_REF, "sha": git_sha(BEFORE_REF)},
        "fades": FADE,
        "levels": levels,
    }

    tmp = tempfile.mkdtemp(prefix="ms01_snow_")
    logs, judged, exits = {}, {}, {}
    zips = {}
    for variant in ("before", "after"):
        zips[variant] = build_zip(variant, os.path.join(tmp, "%s.zip" % variant))
        log_path = os.path.join(EV, "law_%s_log.txt" % variant)
        logs[variant], exits[variant] = run_law(zips[variant], log_path, 25)
        judged[variant] = judge(logs[variant], variant, levels)
    report["runtime"] = {
        "cmd": "npx -y brs-node <zip> -a 25 -l <log>",
        "natural_exit": exits,
        "before": judged["before"], "after": judged["after"],
    }
    report["shots"] = {}

    png_before = os.path.join(EV, "ms01_before_frozen.png")
    png_after = os.path.join(EV, "ms01_after_frozen.png")
    got_b = run_shot(zips["before"], png_before,
                     os.path.join(tmp, "shot_before_log.txt"), 18)
    got_a = run_shot(zips["after"], png_after,
                     os.path.join(tmp, "shot_after_log.txt"), 18)
    png_zoom = os.path.join(EV, "ms01_zoom.png")
    if got_b and got_a:
        zoom_sheet(png_before, png_after, png_zoom)
    sizes = {}
    for p in (png_before, png_after, png_zoom):
        if os.path.exists(p):
            sizes[os.path.basename(p)] = list(Image.open(p).size)
    report["shots"] = {
        "method": "pty + Ctrl-S at 18 s, brs-node -s, 1280x720; zoom = same center "
                  "320x180 crop from each shot, 4x NEAREST, stacked with labels",
        "paths": [png_before, png_after, png_zoom],
        "sizes": sizes,
        "sizes_ok": sizes.get("ms01_zoom.png") == [1280, 1440]
        and sizes.get("ms01_before_frozen.png") == [1280, 720]
        and sizes.get("ms01_after_frozen.png") == [1280, 720],
    }
    # ------------------------------------------------- stage 4: day frames
    zips_day = {}
    for variant in ("before", "after"):
        zips_day[variant] = build_zip(
            variant, os.path.join(tmp, "%s_day.zip" % variant), pin_day=True)

    png_before_day = os.path.join(EV, "ms01_before_frozen_day.png")
    png_after_day = os.path.join(EV, "ms01_after_frozen_day.png")
    log_before_day = os.path.join(EV, "law_before_day_log.txt")
    log_after_day = os.path.join(EV, "law_after_day_log.txt")
    got_bd = run_shot(zips_day["before"], png_before_day, log_before_day, 18)
    got_ad = run_shot(zips_day["after"], png_after_day, log_after_day, 18)

    # pty logs carry ANSI colour; normalize on disk so the day logs grep as
    # plain literal kit lines, same as the -l night logs.
    for p in (log_before_day, log_after_day):
        clean = ANSI.sub("", open(p, "rb").read().decode("utf-8", "replace"))
        clean = clean.replace("\r", "")
        open(p, "w", encoding="utf-8", newline="").write(clean)
    txt_bd = open(log_before_day, encoding="utf-8").read()
    txt_ad = open(log_after_day, encoding="utf-8").read()
    kit_bd = bool(DAY_KIT_BEFORE.search(txt_bd))
    kit_ad = bool(DAY_KIT_AFTER.search(txt_ad))
    if not (kit_bd and kit_ad):
        raise SystemExit("MS-03 ABORT: day pin did not take effect: before=%s after=%s" % (
            RE_KIT_BEFORE.findall(txt_bd), RE_KIT_AFTER.findall(txt_ad)))

    png_zoom_day = os.path.join(EV, "ms01_zoom_day.png")
    if got_bd and got_ad:
        zoom_sheet(png_before_day, png_after_day, png_zoom_day)
    day_paths = (png_before_day, png_after_day, png_zoom_day)
    sizes_day = {}
    for p in day_paths:
        if os.path.exists(p):
            sizes_day[os.path.basename(p)] = list(Image.open(p).size)
    big_enough = (all(os.path.exists(p) for p in day_paths)
                  and all(os.path.getsize(p) > 20 * 1024 for p in day_paths))
    shots_day_ok = (got_bd and got_ad and kit_bd and kit_ad and big_enough
                    and sizes_day.get("ms01_zoom_day.png") == [1280, 1440]
                    and sizes_day.get("ms01_before_frozen_day.png") == [1280, 720]
                    and sizes_day.get("ms01_after_frozen_day.png") == [1280, 720])
    report["shots_day"] = {
        "method": "forceHour 13.0 pinned in a ZIP COPY of environment.brs; "
                  "pty + Ctrl-S at 18 s, brs-node -s, 1280x720; same center "
                  "320x180 crop, 4x NEAREST, stacked with labels",
        "paths": list(day_paths),
        "logs": [log_before_day, log_after_day],
        "kit_before": RE_KIT_BEFORE.findall(txt_bd)[:3],
        "kit_after": RE_KIT_AFTER.findall(txt_ad)[:3],
        "kit_ok": kit_bd and kit_ad,
        "sizes": sizes_day,
        "bytes": {os.path.basename(p): os.path.getsize(p)
                  for p in day_paths if os.path.exists(p)},
        "sizes_ok": shots_day_ok,
    }

    report["overall"] = "PASS" if (
        law_ok and judged["before"]["law_ok"] and judged["after"]["law_ok"]
        and report["shots"]["sizes_ok"] and shots_day_ok) else "FAIL"
    with open(os.path.join(EV, "ms01_law.json"), "w") as f:
        json.dump(report, f, indent=1)

    for t in levels:
        print("level=%d %-9s sizes %s | dim before %s -> after %s | bright after %s | "
              "regions %d -> %d | %s" % (
                  t["level"], t["name"], t["after"]["look"]["sizes"],
                  t["before"]["kit"]["dim_alpha"], t["after"]["kit"]["dim_alpha"],
                  t["after"]["kit"]["bright_alpha"],
                  t["before"]["kit"]["regions"], t["after"]["kit"]["regions"],
                  "PASS" if t["pass"] else "FAIL"))
    for variant in ("before", "after"):
        j = judged[variant]
        print("%s: boots=%s kits=%s parts=%s errors=%d %s" % (
            variant.upper(), j["boots"], j["kit_lines"], j["parts_lines"],
            j["error_count"], "PASS" if j["law_ok"] else "FAIL"))
    print("shots: %s" % report["shots"]["sizes"])
    print("shots_day: %s kit_ok=%s" % (report["shots_day"]["sizes"],
                                      report["shots_day"]["kit_ok"]))
    print("MS01-LAW PASS + day frames" if report["overall"] == "PASS"
          else "MS01-LAW FAIL")
    sys.exit(0 if report["overall"] == "PASS" else 1)


if __name__ == "__main__":
    main()
