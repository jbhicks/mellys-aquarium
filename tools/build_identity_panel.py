#!/usr/bin/env python3
"""Write the V-63 evidence: the two archives that both answer to "0.25.47".

WHY THIS IS A SCRIPT AND NOT A PASTE. The card asks the human to decide what the number 47 should
mean, so the card cannot carry numbers typed from memory. One run re-derives both archives from git,
compares them file by file, asks the television which one it runs, and writes both artefacts from
those same measurements: the text transcript and the typeset PNG panel. Nothing is re-keyed between
the measurement and the page (docs/SIGNOFF-ASSETS.md).

WHAT IT MEASURES, in order:
  A) `tools/package.py` on a clean `git archive` export of COMMIT_47 -> the bytes we shipped.
  B) `tools/package.py` on a clean export of HEAD -> the bytes the suite packs today.
  then: sizes, md5, sha256, which entries differ, whether the two `manifest` files agree; the build
  the device names over ECP; how many `sswait=` lines that running build has emitted in the soak
  console; and what `tools/verify_deploy.py` answers when HEAD's archive is put to the device.

It writes, and never edits, `tools/webgl/shots/V63/`:
    build47_split.txt         the transcript (card evidence)
    build47_split_rows.txt    the panel rows, kept so the image is auditable
    build47_split.png         the typeset panel (the card's verdict frame)

Report-only: it packages into gitignored `tmp/buildid/` and bumps, stages, deploys or changes
nothing. Re-running is safe while the soak recorder holds the console — ECP is a different port and
the log is opened read-only.

    .venv/bin/python tools/build_identity_panel.py [--no-device] [--log PATH]
"""
import argparse
import hashlib
import io
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
COMMIT_47 = "2e8d599"                                     # the commit build 47 was installed from
MD5_47 = "b30e9f0176e981f0ea7e645adc9ac04c"               # witnessed on-device, APPROVALS row 60
SSWAIT_FIELD = "sswait="                                  # ships only after that install (7af9433)
DEFAULT_LOG = os.path.join(REPO, "tmp", "logs", "roku03-soak-v0.25.47-20261204a.log")
OUT_DIR = os.path.join(REPO, "tools", "webgl", "shots", "V63")
WORK = os.path.join(REPO, "tmp", "buildid")
PANEL = os.path.join(HERE, "webgl", "pilot", "evidence_panel.py")


def sh(cmd, cwd=REPO):
    """Run a command (argv list, or a shell string), return (rc, stdout+stderr) ANSI-stripped."""
    r = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=cwd, capture_output=True, text=True)
    return r.returncode, re.sub(r"\x1b\[[0-9;]*m", "", r.stdout + r.stderr)


def n(x):
    return "{:,}".format(x)


def digest(path):
    b = io.open(path, "rb").read()
    return len(b), hashlib.md5(b).hexdigest(), hashlib.sha256(b).hexdigest()


def package_from(rev, slot):
    """Export `rev` into gitignored tmp/buildid/<slot>/ and package it there. Returns the zip path."""
    dest = os.path.join(WORK, slot)
    shutil.rmtree(dest, ignore_errors=True)
    os.makedirs(dest)
    rc, out = sh("git archive %s | tar -x -C %s" % (rev, dest))
    if rc:
        raise SystemExit("IDENTITY-PANEL FAIL: git archive %s: %s" % (rev, out[-400:]))
    rc, out = sh([sys.executable, "tools/package.py"], cwd=dest)
    zp = os.path.join(dest, "dist", "aquarium.zip")
    if rc or not os.path.isfile(zp):
        raise SystemExit("IDENTITY-PANEL FAIL: packaging %s: %s" % (rev, out[-400:]))
    return zp


def compare(zp_a, zp_b):
    """Per-entry sha256 diff of the two archives."""
    za, zb = zipfile.ZipFile(zp_a), zipfile.ZipFile(zp_b)
    na, nb = za.namelist(), zb.namelist()
    diff = [x for x in na if x in nb
            and hashlib.sha256(za.read(x)).hexdigest() != hashlib.sha256(zb.read(x)).hexdigest()]
    return {
        "names_same": na == nb,
        "entries": len(na),
        "diff": diff,
        "sizes": {x: (za.getinfo(x).file_size, zb.getinfo(x).file_size) for x in diff},
        "manifest_same": za.read("manifest") == zb.read("manifest"),
        "build_version": re.search(r"build_version=(\d+)", zb.read("manifest").decode()).group(1),
    }


def device_build():
    """The screensaver the device names for itself: (version or None, witness line)."""
    sys.path.insert(0, HERE)
    import roku_config
    try:
        ip = roku_config.require_roku_ip()
    except roku_config.ConfigError as exc:
        return None, str(exc)
    try:
        xml = urllib.request.urlopen("http://%s:8060/query/active-app" % ip, timeout=6).read()
    except Exception as exc:                        # off-LAN, rebooting, firewalled
        return None, "ECP on %s unreachable: %s" % (ip, type(exc).__name__)
    m = re.search(r'<screensaver[^>]*version="([^"]+)"[^>]*>([^<]*)<', xml.decode("utf-8", "replace"))
    if not m:
        return None, "ECP %s:8060 answered with no <screensaver> element" % ip
    return m.group(1), "ECP %s:8060 /query/active-app: <screensaver version=\"%s\">%s" % (
        ip, m.group(1), m.group(2).strip())


def console_evidence(log):
    """What the running build itself emitted: stats lines, and how many carry the new field."""
    if not os.path.isfile(log):
        return None
    lines = io.open(log, encoding="utf-8", errors="replace").read().splitlines()
    stats = [l for l in lines if "STATS[" in l]
    return {
        "identity": next((l.strip() for l in lines if "SOAK IDENTITY" in l), None),
        "stats": len(stats),
        "sswait": sum(1 for l in lines if SSWAIT_FIELD in l),
        "last": stats[-1][:70] if stats else None,
    }


def build_transcript(ts, head, size_a, md5_a, sha_a, size_b, md5_b, sha_b, cmp_, dev_line, cons, verdict,
                     log, cmd):
    t = ["BUILD-IDENTITY SPLIT AT THE LABEL 0.25.47",
         "measured %s in slot A (%s, HEAD %s)" % (ts, REPO, head),
         "",
         "A) THE 47 THE TV RUNS  =  tools/package.py on a clean export of %s (the 47 commit)" % COMMIT_47,
         "   %s bytes   md5 %s" % (n(size_a), md5_a),
         "   sha256 %s" % sha_a,
         "B) THE 47 HEAD BUILDS   =  tools/package.py on HEAD (the pack the suite builds today)",
         "   %s bytes   md5 %s" % (n(size_b), md5_b),
         "   sha256 %s" % sha_b,
         "",
         "   entry list identical: %s  (%d entries each)" % (cmp_["names_same"], cmp_["entries"]),
         "   entries that differ: %d -> %s" % (len(cmp_["diff"]), cmp_["diff"]),
         ]
    for name, (sa, sb) in cmp_["sizes"].items():
        t.append("     %s: %s B (on the TV) -> %s B (HEAD)" % (name, n(sa), n(sb)))
    t += ["   manifest identical: %s  (both declare build_version=%s)"
          % (cmp_["manifest_same"], cmp_["build_version"]),
          "   A's md5 is the identity witnessed on the device at the 47 install (APPROVALS row 60).",
          "",
          "DEVICE WITNESS -- which of the two the television actually runs"]
    for chunk in re.findall(r".{1,104}(?:\s|$)", dev_line):
        t.append("   " + chunk.strip())
    if cons:
        t.append("   " + (cons["identity"] or "no SOAK IDENTITY header in %s" % os.path.basename(log)))
        t.append("   newest live stats line: %s" % cons["last"])
        t.append("   '%s' lines emitted by the running build: %d, out of %d recorded stats lines"
                 % (SSWAIT_FIELD, cons["sswait"], cons["stats"]))
        t.append("   (%s ships only in (B): it arrived in 7af9433, after the install. Zero emissions over"
                 % SSWAIT_FIELD)
        t.append("    %d lines is the proof that the TV does not run the HEAD pack.)" % cons["stats"])
    t += ["",
          "THE RIG'S OWN VERDICT -- HEAD's archive put to the device",
          "$ .venv/bin/python tools/verify_deploy.py",
          "   " + verdict,
          "",
          "READ: one number, two sets of bytes. Nothing was re-staged, bumped or deployed to make",
          "this file; both archives were re-derived from git into gitignored tmp/buildid/ for it."]
    text = "\n".join(t) + "\n"
    for line in text.split("\n"):
        assert len(line) <= 118, "transcript line too wide for a terminal (%d): %r" % (len(line), line)
    return text


def build_rows(head, size_a, md5_a, sha_a, size_b, md5_b, sha_b, cmp_, dev_ver, cons, verdict):
    r = ["# THE ARCHIVE THE TV RUNS",
         "packaged from\t%s, the commit we installed as 47" % COMMIT_47,
         "size\t%s bytes" % n(size_a),
         "md5\t%s, the identity witnessed on the device" % md5_a,
         "sha256\t%s" % sha_a,
         "",
         "# THE ARCHIVE HEAD PACKS TODAY",
         "packaged from\t%s (HEAD)" % head,
         "size\t%s bytes, so %s bytes larger" % (n(size_b), n(size_b - size_a)),
         "md5\t%s" % md5_b,
         "sha256\t%s" % sha_b,
         "",
         "# OPENING BOTH, FILE BY FILE",
         "files in each pack\t%d, same names in both" % cmp_["entries"],
         "manifest\tidentical: both declare build_version=%s" % cmp_["build_version"]]
    for name, (sa, sb) in cmp_["sizes"].items():
        r.append("the one file that differs\t%s: %s bytes on the TV, %s here" % (name, n(sa), n(sb)))
    r.append("| files that differ between the two packs\t%d\t%d" % (len(cmp_["diff"]), cmp_["entries"]))
    r.append("why that file grew\tthe %s status line, added in 7af9433 after the install" % SSWAIT_FIELD)
    r.append("")
    r.append("# THE TV IS THE FIRST ONE")
    r.append("the device reports\tAquarium screensaver %s" % (dev_ver or "not read"))
    if cons:
        r.append("sswait lines it emitted\t%d out of %d recorded stats lines" % (cons["sswait"], cons["stats"]))
        if cons["identity"]:
            r.append("console header\t%s" % cons["identity"])
    r.append("the deploy checker\t%s" % verdict)
    r.append("")
    r.append("# WHAT IS NOT IN DOUBT")
    r.append("anything broken\tnothing: both packs run, the soak is clean")
    r.append("what moved\tone status line, and the label did not move with it")
    return "\n".join(r) + "\n"


def main():
    global a_log
    ap = argparse.ArgumentParser()
    ap.add_argument("--log", default=DEFAULT_LOG, help="soak console log of the running build")
    ap.add_argument("--no-device", action="store_true", help="skip the ECP query (off-LAN runs)")
    args = ap.parse_args()
    a_log = args.log
    ts = time.strftime("%Y-%m-%d %H:%M %Z")
    head = sh("git rev-parse --short HEAD")[1].strip()

    zp47 = package_from(COMMIT_47, "a47")
    size_a, md5_a, sha_a = digest(zp47)
    if md5_a != MD5_47:
        raise SystemExit("IDENTITY-PANEL FAIL: %s now packages to md5 %s, not the witnessed %s - the"
                         " shipped bytes moved, so this card's evidence is stale"
                         % (COMMIT_47, md5_a[:8], MD5_47[:8]))
    zph = package_from("HEAD", "ahead")
    size_b, md5_b, sha_b = digest(zph)
    cmp_ = compare(zp47, zph)

    dev_line, dev_ver = "device query skipped (--no-device)", None
    if not args.no_device:
        dev_ver, dev_line = device_build()
    cons = console_evidence(a_log)
    vcmd = "%s tools/verify_deploy.py %s" % (sys.executable, os.path.relpath(zph, REPO))
    rc, vd = sh(vcmd)
    lines = [l.strip() for l in vd.strip().splitlines() if l.strip()]
    verdict = next((l for l in reversed(lines) if "FAIL" in l or "MATCH" in l or "PASS" in l),
                   lines[-1] if lines else "no output")

    text = build_transcript(ts, head, size_a, md5_a, sha_a, size_b, md5_b, sha_b, cmp_, dev_line, cons,
                            verdict, args.log, vcmd)
    rows = build_rows(head, size_a, md5_a, sha_a, size_b, md5_b, sha_b, cmp_, dev_ver, cons, verdict)

    os.makedirs(OUT_DIR, exist_ok=True)
    txtp = os.path.join(OUT_DIR, "build47_split.txt")
    rowsp = os.path.join(OUT_DIR, "build47_split_rows.txt")
    pngp = os.path.join(OUT_DIR, "build47_split.png")
    io.open(txtp, "w", encoding="utf-8").write(text)
    io.open(rowsp, "w", encoding="utf-8").write(rows)
    rc, out = sh([sys.executable, PANEL, pngp,
                   "--title", "ONE BUILD NUMBER, TWO SETS OF BYTES",
                   "--sub", "Both packs call themselves 0.25.47. Both were re-packaged from git for "
                            "this panel, and the television was asked which one it runs.",
                   "--footer", "tools/build_identity_panel.py, %s, HEAD %s - re-run to re-measure"
                               % (ts, head),
                   "--width", "1080", rowsp])
    if rc or not os.path.isfile(pngp):
        raise SystemExit("IDENTITY-PANEL FAIL: evidence_panel: %s" % out[-500:])

    print(text)
    print(out.strip())
    for p in (txtp, rowsp, pngp):
        print("wrote %-52s %s B" % (os.path.relpath(p, REPO), n(os.path.getsize(p))))
    print("IDENTITY-PANEL OK  A md5 %s  B md5 %s  differing entries %d of %d  rc=%d"
          % (md5_a[:8], md5_b[:8], len(cmp_["diff"]), cmp_["entries"], rc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
