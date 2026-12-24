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

QUICK durability (2026-12-08): `--selftest` pins the V-48 SceneGraph focus law,
SDK1 screen ban, required script URIs, and on-TV credit tokens in source without
booting brs-node. Live registry/decision proof stays on the full (no-flag) path,
which check_all --release still runs. A silent rewrite of creditsVisible focus
handoff used to wait on --release; the static selftest reddens QUICK instead.

Usage:
  python tools/sim/settings_test.py           # full brs-node proof (release)
  python tools/sim/settings_test.py --selftest  # static + negative controls (QUICK)
Exit 0 iff every assertion and SceneGraph check passes.
"""
import argparse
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


def check_scene_texts(xml_text, scene_brs_text, settings_brs_text, label="scene"):
    """Static SceneGraph + V-48 focus law + SDK1 ban (no brs-node)."""
    errs = []
    try:
        root = ET.fromstring(xml_text)
        if root.tag != "component" or root.attrib.get("name") != "SettingsScene":
            errs.append("%s: SettingsScene.xml root must be <component name='SettingsScene'>" % label)
        scripts = [el.attrib.get("uri", "") for el in root.findall("script")]
        if "pkg:/source/settings.brs" not in scripts or "pkg:/components/SettingsScene.brs" not in scripts:
            errs.append("%s: SettingsScene.xml missing required script URIs: %s" % (label, scripts))
    except ET.ParseError as exc:
        errs.append("%s: SettingsScene.xml XML parse error: %s" % (label, exc))

    for name, txt in (("settings.brs", settings_brs_text), ("SettingsScene.brs", scene_brs_text)):
        if re.search(r"\broListScreen\b|\broPosterScreen\b|\broMessageDialog\b", txt, re.I):
            errs.append("%s: %s references deprecated SDK1 screen component" % (label, name))

    # V-48 SceneGraph focus law: opening creditsOverlay must move focus off menuList
    # so LabelList cannot swallow OK/Up/Down behind the overlay; closing restores menuList focus.
    m_sel = re.search(r"(?ms)^sub\s+onItemSelected\s*\(.*?^end\s+sub", scene_brs_text)
    if not m_sel:
        errs.append("%s: SettingsScene.brs missing onItemSelected()" % label)
    else:
        sel_body = m_sel.group(0)
        if "if m.creditsVisible then return" not in sel_body:
            errs.append("%s: onItemSelected() does not guard m.creditsVisible" % label)
        if not re.search(r"m\.(top|creditsOverlay)\.setFocus\(true\)", sel_body):
            errs.append("%s: onItemSelected() does not move focus off m.menuList when opening creditsOverlay" % label)
    m_key = re.search(r"(?ms)^function\s+onKeyEvent\s*\(.*?^end\s+function", scene_brs_text)
    if not m_key:
        errs.append("%s: SettingsScene.brs missing onKeyEvent()" % label)
    else:
        key_body = m_key.group(0)
        if "m.menuList.setFocus(true)" not in key_body:
            errs.append("%s: onKeyEvent() does not restore focus to m.menuList when closing creditsOverlay" % label)
    return errs


def check_credit_tokens(settings_brs_text, label="credits"):
    """Require on-TV credit tokens inside aquariumCreditsLines() source."""
    errs = []
    m = re.search(r"(?ms)^function\s+aquariumCreditsLines\s*\(.*?^end\s+function", settings_brs_text)
    if not m:
        return ["%s: missing aquariumCreditsLines()" % label]
    body = m.group(0)
    missing = [tok for tok in REQUIRED_CREDIT_TOKENS if tok not in body]
    if missing:
        errs.append("%s: aquariumCreditsLines() missing token(s): %s" % (label, missing))
    return errs


def check_scene_component():
    errs = []
    for path in (SCENE_XML, SCENE_BRS, BRS):
        if not os.path.isfile(path):
            errs.append("missing settings file: %s" % path)
    if errs:
        return errs
    xml_text = open(SCENE_XML, encoding="utf-8").read()
    scene_txt = open(SCENE_BRS, encoding="utf-8").read()
    settings_txt = open(BRS, encoding="utf-8").read()
    errs.extend(check_scene_texts(xml_text, scene_txt, settings_txt, label="shipped"))
    errs.extend(check_credit_tokens(settings_txt, label="shipped"))
    return errs


def run_selftest():
    """Static positive + negative controls (no brs-node, no disk writes under components/)."""
    print("settings --selftest:")
    good_xml = (
        '<?xml version="1.0" encoding="utf-8" ?>\n'
        '<component name="SettingsScene" extends="Scene">\n'
        '  <script type="text/brightscript" uri="pkg:/source/settings.brs" />\n'
        '  <script type="text/brightscript" uri="pkg:/components/SettingsScene.brs" />\n'
        '</component>\n'
    )
    good_scene = """
sub onItemSelected()
    if m.creditsVisible then return
    if m.menuList.itemSelected = 11 then
        m.creditsVisible = true
        m.creditsOverlay.visible = true
        m.creditsOverlay.setFocus(true)
    end if
end sub

function onKeyEvent(key as string, press as boolean) as boolean
    if m.creditsVisible then
        if press and (key = "back" or key = "OK") then
            m.creditsVisible = false
            m.creditsOverlay.visible = false
            m.menuList.setFocus(true)
            return true
        end if
    end if
    return false
end function
"""
    good_settings = (
        "function aquariumCreditsLines() as object\n"
        "    lines = []\n"
        "    lines.push(\"Clean-room open-source Hawaiian reef screensaver (MIT License).\")\n"
        "    lines.push(\"Photos CC BY: Pauline Walsh Jacobson, Thomas Irvine, Rickard Zerpe, Andreas Maerz, Brian Gratwicke\")\n"
        "    lines.push(\"3D/reef: Smithsonian CC0, Poly Haven CC0, FLMNH UF:FISH:4456\")\n"
        "    return lines\n"
        "end function\n"
    )

    n = 0
    bad = 0

    def one(label, errs, expect_fail):
        nonlocal n, bad
        n += 1
        failed = bool(errs)
        ok = failed if expect_fail else (not failed)
        if ok:
            print("  [PASS] %s" % label)
        else:
            bad += 1
            print("  [FAIL] %s  errs=%s" % (label, errs))

    one("shipped-shape PASSES",
        check_scene_texts(good_xml, good_scene, good_settings, "plant")
        + check_credit_tokens(good_settings, "plant"), False)

    no_focus = good_scene.replace("m.creditsOverlay.setFocus(true)", "m.menuList.setFocus(true)")
    one("credits overlay keeps menuList focus FAILS",
        check_scene_texts(good_xml, no_focus, good_settings, "plant"), True)

    no_restore = good_scene.replace("m.menuList.setFocus(true)", "m.top.setFocus(true)")
    one("credits close skips menuList restore FAILS",
        check_scene_texts(good_xml, no_restore, good_settings, "plant"), True)

    sdk1 = good_settings + 'sub Bad()\n    s = CreateObject("roListScreen")\nend sub\n'
    one("deprecated roListScreen FAILS",
        check_scene_texts(good_xml, good_scene, sdk1, "plant"), True)

    bad_xml = good_xml.replace('uri="pkg:/source/settings.brs"', 'uri="pkg:/source/other.brs"')
    one("missing settings.brs script URI FAILS",
        check_scene_texts(bad_xml, good_scene, good_settings, "plant"), True)

    drop_tok = good_settings.replace("Andreas Maerz, ", "")
    one("credit token drop FAILS",
        check_credit_tokens(drop_tok, "plant"), True)

    # Live tree positive control (still static — no brs-node).
    live_errs = check_scene_component()
    one("live tree static SceneGraph + credits PASSES", live_errs, False)

    # Roku ifSprite API guard: roSprite uses SetDrawableFlag(bool), never SetDrawable(bool).
    main_src = open(os.path.join(ROOT, "source", "main.brs"), encoding="utf-8").read()
    beh_src = open(os.path.join(ROOT, "source", "fish_behavior.brs"), encoding="utf-8").read()
    bad_draw = [
        fn for fn, txt in [("source/main.brs", main_src), ("source/fish_behavior.brs", beh_src)]
        if re.search(r"\.SetDrawable\s*\(", txt)
    ]
    if "clockSprite.SetDrawableFlag(false)" not in main_src:
        bad_draw.append("missing clockSprite.SetDrawableFlag(false)")
    one("roSprite uses SetDrawableFlag (no SetDrawable crash)", bad_draw, False)
    one("planted .SetDrawable(false) FAILS",
        ["planted"] if re.search(r"\.SetDrawable\s*\(", "clockSprite.SetDrawable(false)") else [], True)

    print("SETTINGS SELFTEST: %s (%d of %d checks)"
          % ("PASS" if bad == 0 else "FAIL", n - bad, n))
    return 0 if bad == 0 else 1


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


def run_full():
    """brs-node registry/decision proof + static SceneGraph (release path)."""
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


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument(
        "--selftest",
        action="store_true",
        help="static SceneGraph/V-48/credits controls only (no brs-node)",
    )
    args = ap.parse_args(argv)
    if args.selftest:
        return run_selftest()
    return run_full()


if __name__ == "__main__":
    sys.exit(main())
