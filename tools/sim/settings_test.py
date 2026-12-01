#!/usr/bin/env python3
"""REL-04 — prove the settings decision functions under brs-node.

Minimal zip: manifest + source/settings.brs + a generated Main(). No list
screen, no registry, no channel art. The cases are the pure functions
aquariumSettingsFrom / applyUserLighting / aquariumChoiceSpec.

Usage: .venv/bin/python tools/sim/settings_test.py
Exit 0 iff every SETTINGS/APPLY/CHOICE line matches.
"""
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
BRS = os.path.join(ROOT, "source", "settings.brs")
ANSI = re.compile(r"\x1b\[[0-9;]*m")
RUN_SECONDS = 25

MANIFEST = (
    "title=Settings Proof\n"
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

    night = {}
    night["lighting"] = "always-night"
    sn = aquariumSettingsFrom(night)
    pinned = { forceHour: 12.0, hoursPerSecond: 0.0 }
    d1 = applyUserLighting(pinned, sn)
    print "APPLY pinned forceHour="; aquariumFmtNum(d1.forceHour); " hps="; aquariumFmtNum(d1.hoursPerSecond)

    openDbg = { forceHour: -1.0, hoursPerSecond: 0.0 }
    d2 = applyUserLighting(openDbg, sn)
    print "APPLY night forceHour="; aquariumFmtNum(d2.forceHour); " hps="; aquariumFmtNum(d2.hoursPerSecond)

    spec = aquariumChoiceSpec(0)
    print "CHOICE0 lighting="; spec.lighting; " zone="; spec.zone
    print "SETTINGS DONE"
end sub
"""

EXPECT = [
    "SETTINGS invalid lighting=follow-local zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "SETTINGS always-day lighting=always-day zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=12.00 hps=0.00",
    "SETTINGS garbage lighting=follow-local zone=mountain clock=24 zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "SETTINGS hawaii lighting=follow-local zone=hawaii clock=24 zoneSet=1 lat=21.31 lon=-157.86 forceHour=-1.00 hps=0.00",
    "SETTINGS clock-off lighting=follow-local zone=mountain clock=off zoneSet=0 lat=33.45 lon=-112.07 forceHour=-1.00 hps=0.00",
    "APPLY pinned forceHour=12.00 hps=0.00",
    "APPLY night forceHour=22.00 hps=0.00",
    "CHOICE0 lighting=follow-local zone=hawaii",
    "SETTINGS DONE",
]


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
    tmp = tempfile.mkdtemp(prefix="settings_proof_")
    try:
        zpath = os.path.join(tmp, "settings.zip")
        build_zip(zpath)
        text, natural = run_brs(zpath, os.path.join(tmp, "settings.log"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    got = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("SETTINGS ") or s.startswith("APPLY ") or s.startswith("CHOICE0 "):
            got.append(s)
    if not text.strip():
        print("SETTINGS FAIL empty brs-node capture (npm stall or no engine output)")
        return 1
    diffs = []
    for i in range(max(len(EXPECT), len(got))):
        w = EXPECT[i] if i < len(EXPECT) else "<EXTRA>"
        g = got[i] if i < len(got) else "<MISSING>"
        if w != g:
            diffs.append((w, g))
    crash = ("EXIT_BRIGHTSCRIPT_CRASH" in text or "Syntax Error" in text or "Runtime Error" in text)
    for w, g in diffs:
        print("DIFF expected=%s" % w)
        print("     got=%s" % g)
    if crash:
        tail = text.strip()[-800:]
        print(tail)
        print("SETTINGS FAIL brs crash")
        return 1
    if not natural and diffs:
        print("SETTINGS FAIL brs-node did not exit and lines mismatched")
        return 1
    if diffs:
        print("SETTINGS FAIL (%d line mismatch)" % len(diffs))
        return 1
    print("SETTINGS PASS (%d lines, natural=%s)" % (len(got), natural))
    return 0


if __name__ == "__main__":
    sys.exit(main())
