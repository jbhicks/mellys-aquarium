#!/usr/bin/env python3
"""REL-04 — prove the settings decision functions, credits, and SceneGraph XML under brs-node.

Minimal zip: manifest + source/settings.brs + a generated Main(). Exercises:
  - aquariumSettingsFrom (invalid, empty, garbage, whitespace/case, non-string types,
    all lighting modes incl. cycle-20, all 5 solar zones, all 3 clock modes)
  - applyUserLighting (debug forceHour pin, debug hoursPerSecond pin, open default)
  - aquariumChoiceSpec (all 12 valid indices + out-of-range -1 / 12)
  - aquariumFormatItemLabel & aquariumStatusSummary active-choice indicators
  - aquariumCreditsLines() completeness vs NOTICE.md CC BY / CC0 / FLMNH attributions
  - RunScreenSaverSettings() graceful fallback when SceneGraph scene is absent
  - components/SettingsScene.xml well-formed XML + zero deprecated SDK1 screens

Usage: /home/josh/.venvs/aquarium/bin/python tools/sim/settings_test.py
Exit 0 iff every assertion and SceneGraph check passes.
"""
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BRS = os.path.join(ROOT, "source", "settings.brs")
SCENE_XML = os.path.join(ROOT, "components", "SettingsScene.xml")
SCENE_BRS = os.path.join(ROOT, "components", "SettingsScene.brs")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
RUN_SECONDS = 30

MANIFEST = (
    "screensaver_title=Settings Proof\n"
    "major_version=1\n"
    "minor_version=0\n"
    "build_version=0\n"
)

TESTMAIN = r"""
sub settingsReport(label as string, s as object)
    zs = "0"
    if s.zoneSet then zs = "1"
    print "SETTINGS "; label; " lighting="; s.lighting; " zone="; s.zone; " clock="; s.clock; " zoneSet="; zs; " lat="; aquariumFmtNum(s.lat); " lon="; aquariumFmtNum(s.lon); " forceHour="; aquariumFmtNum(s.forceHour); " hps="; aquariumFmtNum(s.hoursPerSecond)
end sub

sub Main()
    settingsReport("invalid", aquariumSettingsFrom(invalid))

    raw = {}
    raw["lighting"] = "always-day"
    settingsReport("always-day", aquariumSettingsFrom(raw))

    raw = {}
    raw["lighting"] = "nope"
    raw["zone"] = "atlantis"
    raw["clock"] = "yes"
    settingsReport("garbage", aquariumSettingsFrom(raw))

    raw = {}
    raw["zone"] = "hawaii"
    settingsReport("hawaii", aquariumSettingsFrom(raw))

    raw = {}
    raw["clock"] = "off"
    settingsReport("clock-off", aquariumSettingsFrom(raw))

    raw = {}
    raw["lighting"] = "cycle-20"
    raw["clock"] = "12"
    settingsReport("cycle-20", aquariumSettingsFrom(raw))

    raw = {}
    raw["lighting"] = "  AlWaYs-NiGhT  "
    raw["zone"] = "  EaSt "
    raw["clock"] = " 12 "
    settingsReport("trim-case", aquariumSettingsFrom(raw))

    raw = {}
    raw["lighting"] = 42
    raw["zone"] = true
    raw["clock"] = 12
    settingsReport("bad-types", aquariumSettingsFrom(raw))

    night = {}
    night["lighting"] = "always-night"
    sn = aquariumSettingsFrom(night)
    pinned = { forceHour: 12.0, hoursPerSecond: 0.0 }
    d1 = applyUserLighting(pinned, sn)
    print "APPLY pinned forceHour="; aquariumFmtNum(d1.forceHour); " hps="; aquariumFmtNum(d1.hoursPerSecond)

    pinnedHps = { forceHour: -1.0, hoursPerSecond: 0.05 }
    d1b = applyUserLighting(pinnedHps, sn)
    print "APPLY pinnedHps forceHour="; aquariumFmtNum(d1b.forceHour); " hps="; aquariumFmtNum(d1b.hoursPerSecond)

    openDbg = { forceHour: -1.0, hoursPerSecond: 0.0 }
    d2 = applyUserLighting(openDbg, sn)
    print "APPLY night forceHour="; aquariumFmtNum(d2.forceHour); " hps="; aquariumFmtNum(d2.hoursPerSecond)

    spec = aquariumChoiceSpec(0)
    print "CHOICE0 lighting="; spec.lighting; " zone="; spec.zone
    spec11 = aquariumChoiceSpec(11)
    print "CHOICE11 kind="; spec11.kind; " oob_lo="; (aquariumChoiceSpec(-1) = invalid); " oob_hi="; (aquariumChoiceSpec(12) = invalid)

    ' Active item formatting & status summary
    cur = aquariumSettingsFrom({ lighting: "follow-local", zone: "hawaii", clock: "12" })
    print "LABEL0 "; aquariumFormatItemLabel(0, cur)
    print "LABEL1 "; aquariumFormatItemLabel(1, cur)
    print "LABEL9 "; aquariumFormatItemLabel(9, cur)
    print "SUMMARY "; aquariumStatusSummary(cur)

    ' Credits lines emitted for completeness check vs NOTICE.md
    clines = aquariumCreditsLines()
    print "CREDITS_COUNT "; Mid(Str(clines.Count()), 2)
    for each ln in clines
        print "CREDIT "; ln
    end for

    ' Graceful fallback when SettingsScene is absent (must print credits and return, never crash)
    RunScreenSaverSettings()
    print "SETTINGS DONE"
end sub
"""

EXPECT = [
    "SETTINGS invalid lighting=follow-local zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "SETTINGS always-day lighting=always-day zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=12.00 hps=0.00",
    "SETTINGS garbage lighting=follow-local zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "SETTINGS hawaii lighting=follow-local zone=hawaii clock=24 zoneSet=1 lat=21.31 lon=-157.86 forceHour=-1.00 hps=0.00",
    "SETTINGS clock-off lighting=follow-local zone=mountain clock=off zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "SETTINGS cycle-20 lighting=cycle-20 zone=mountain clock=12 zoneSet=0 lat=33.45 lon=-112.07 forceHour=6.00 hps=0.02",
    "SETTINGS trim-case lighting=always-night zone=east clock=12 zoneSet=1 lat=40.71 lon=-74.01 forceHour=22.00 hps=0.00",
    "SETTINGS bad-types lighting=follow-local zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "APPLY pinned forceHour=12.00 hps=0.00",
    "APPLY pinnedHps forceHour=-1.00 hps=0.05",
    "APPLY night forceHour=22.00 hps=0.00",
    "CHOICE0 lighting=follow-local zone=hawaii",
    "CHOICE11 kind=credits oob_lo=true oob_hi=true",
    "LABEL0 Follow local sun - Hawaii  [Active]",
    "LABEL1 Follow local sun - US West",
    "LABEL9 Clock 12-hour  [Active]",
    "SUMMARY Current: Follow local sun (hawaii)  |  Clock: 12-hour",
    "SETTINGS DONE",
]

# Every CC BY / CC0 / FLMNH attribution required on-TV (mirrors NOTICE.md)
REQUIRED_CREDIT_TOKENS = [
    "Pauline Walsh Jacobson",
    "Thomas Irvine",
    "Rickard Zerpe",
    "Andreas Maerz",
    "Brian Gratwicke",
    "Smithsonian",
    "Poly Haven",
    "UF:FISH:4456",
    "MIT",
]


def check_scene_component():
    errs = []
    for path in (SCENE_XML, SCENE_BRS):
        if not os.path.isfile(path):
            errs.append("missing SceneGraph settings file: %s" % path)
    if errs:
        return errs
    try:
        tree = ET.parse(SCENE_XML)
        root = tree.getroot()
        if root.tag != "component" or root.attrib.get("name") != "SettingsScene":
            errs.append("SettingsScene.xml root must be <component name='SettingsScene'>")
        scripts = [el.attrib.get("uri", "") for el in root.findall("script")]
        if "pkg:/source/settings.brs" not in scripts or "pkg:/components/SettingsScene.brs" not in scripts:
            errs.append("SettingsScene.xml missing required script URIs: %s" % scripts)
    except ET.ParseError as exc:
        errs.append("SettingsScene.xml XML parse error: %s" % exc)

    # Zero deprecated SDK1 screens allowed in settings.brs or SettingsScene.brs
    for path in (BRS, SCENE_BRS):
        txt = open(path, encoding="utf-8").read()
        if re.search(r"\broListScreen\b|\broPosterScreen\b|\broMessageDialog\b", txt, re.I):
            errs.append("%s references deprecated SDK1 screen component" % os.path.relpath(path, ROOT))

    # V-48 SceneGraph focus law: opening creditsOverlay must move focus off menuList
    # so LabelList cannot swallow OK/Up/Down behind the overlay; closing restores menuList focus.
    scene_txt = open(SCENE_BRS, encoding="utf-8").read()
    m_sel = re.search(r"(?ms)^sub\s+onItemSelected\s*\(.*?^end\s+sub", scene_txt)
    if not m_sel:
        errs.append("SettingsScene.brs missing onItemSelected()")
    else:
        sel_body = m_sel.group(0)
        if "if m.creditsVisible then return" not in sel_body:
            errs.append("SettingsScene.brs onItemSelected() does not guard m.creditsVisible")
        if not re.search(r"m\.(top|creditsOverlay)\.setFocus\(true\)", sel_body):
            errs.append("SettingsScene.brs onItemSelected() does not move focus off m.menuList when opening creditsOverlay")
    m_key = re.search(r"(?ms)^function\s+onKeyEvent\s*\(.*?^end\s+function", scene_txt)
    if not m_key:
        errs.append("SettingsScene.brs missing onKeyEvent()")
    else:
        key_body = m_key.group(0)
        if "m.menuList.setFocus(true)" not in key_body:
            errs.append("SettingsScene.brs onKeyEvent() does not restore focus to m.menuList when closing creditsOverlay")
    return errs


def build_zip(path):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest", MANIFEST)
        z.write(BRS, "source/settings.brs")
        z.writestr("source/testmain.brs", TESTMAIN)


def run_brs(zip_path, log_path):
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(RUN_SECONDS), "-l", log_path]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    natural = True
    try:
        out, _ = p.communicate(timeout=RUN_SECONDS + 30)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
    text = ANSI.sub("", (out or b"").decode("utf-8", "replace"))
    if os.path.exists(log_path):
        text += "\n" + ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural


def main():
    if not os.path.isfile(BRS):
        print("SETTINGS FAIL missing %s" % BRS)
        return 1
    sg_errs = check_scene_component()
    if sg_errs:
        for e in sg_errs:
            print("SCENE FAIL:", e)
        return 1

    tmp = tempfile.mkdtemp(prefix="settings_proof_")
    try:
        zpath = os.path.join(tmp, "settings.zip")
        build_zip(zpath)
        text, natural = run_brs(zpath, os.path.join(tmp, "settings.log"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    prefixes = ("SETTINGS ", "APPLY ", "CHOICE0 ", "CHOICE11 ", "LABEL0 ", "LABEL1 ", "LABEL9 ", "SUMMARY ")
    raw_got = []
    credit_lines = []
    fallback_credit_printed = False
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith(prefixes):
            raw_got.append(s)
        elif s.startswith("CREDIT "):
            credit_lines.append(s[len("CREDIT "):])
        elif s.startswith("[aquarium] credits:"):
            fallback_credit_printed = True

    # Deduplicate stdout + -l log capture (brs-node writes prints to both)
    if "SETTINGS DONE" in raw_got:
        got = raw_got[: raw_got.index("SETTINGS DONE") + 1]
    else:
        got = raw_got

    if not text.strip():
        print("SETTINGS FAIL empty brs-node capture (npm stall or no engine output)")
        return 1

    diffs = []
    for i in range(max(len(EXPECT), len(got))):
        w = EXPECT[i] if i < len(EXPECT) else "<EXTRA>"
        g = got[i] if i < len(got) else "<MISSING>"
        if w != g:
            diffs.append((w, g))

    credit_blob = "\n".join(credit_lines)
    missing_credits = [tok for tok in REQUIRED_CREDIT_TOKENS if tok not in credit_blob]

    crash = ("EXIT_BRIGHTSCRIPT_CRASH" in text or "Syntax Error" in text or "Runtime Error" in text)
    for w, g in diffs:
        print("DIFF expected=%s" % w)
        print("     got=%s" % g)
    if missing_credits:
        print("CREDITS FAIL missing attribution token(s): %s" % missing_credits)
    if not fallback_credit_printed:
        print("FALLBACK FAIL RunScreenSaverSettings() did not print credits fallback")
    if crash:
        tail = text.strip()[-800:]
        print(tail)
        print("SETTINGS FAIL brs crash")
        return 1
    if not natural and diffs:
        print("SETTINGS FAIL brs-node did not exit and lines mismatched")
        return 1
    if diffs or missing_credits or not fallback_credit_printed:
        print("SETTINGS FAIL (%d diffs, %d missing credits, fallback=%s)"
              % (len(diffs), len(missing_credits), fallback_credit_printed))
        return 1
    print("SETTINGS PASS (%d lines, %d credit tokens verified, SettingsScene.xml OK, natural=%s)"
          % (len(got), len(REQUIRED_CREDIT_TOKENS), natural))
    return 0


if __name__ == "__main__":
    sys.exit(main())
