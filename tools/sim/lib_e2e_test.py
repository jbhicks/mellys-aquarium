#!/usr/bin/env python3
"""LIB-01/LIB-02/REL-02 — End-to-end brs-node integration test against shipped source/lib_*.brs.

Exercises the ACTUAL production BrightScript files (source/lib_flag.brs,
source/lib_boot.brs, source/lib_fetch.brs, source/lib_sha256.brs) under brs-node:
  1. RAM-tier ordering (low -> medium -> high) & skipBundled for embedded starter art
  2. Atomic .part -> fs.Rename promotion into cachefs:/aquarium/lib/ + index.json persistence
  3. libResolveArtPath() priority: cachefs:/ > pkg:/ > "" (absent offline species)
  4. Relaunch resume-by-skip (cache index reloaded from disk -> fetched=0, skipped=3)
  5. Cache eviction recovery (file deleted from cachefs:/ -> immediate fallback, next sync re-fetches 1)
  6. Corrupt payload rejection (SHA-256 + Adler-32 mismatch -> no file promoted, clean fallback)
  7. Incompatible manifest rejection (bad schema, bad version "2.0", mismatched swim_frames 24 vs 12)
  8. Offline/unreachable server fallback (zero crashes, starter pkg:/ art still resolves)
  9. Native roEVPDigest vs pure-BrightScript sha256BytesHex() parity against Python hashlib

Usage: /home/josh/.venvs/aquarium/bin/python tools/sim/lib_e2e_test.py
Exit 0 iff every E2E assertion matches exact expected output with zero errors.
"""
import hashlib
import json
import os
import random
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import zipfile
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "source")

HOST = "127.0.0.1"
SEED = 20261202
RUN_SECONDS = 45
ANSI = re.compile(r"\x1b\[[0-9;]*m")

MANIFEST = (
    "screensaver_title=LIB E2E Proof\n"
    "major_version=1\n"
    "minor_version=0\n"
    "build_version=0\n"
)

SERVE = {}


class FixtureHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        rel = unquote(urlsplit(self.path).path).lstrip("/")
        body = SERVE.get(rel)
        if body is None:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, fmt, *args):
        pass


def _make_payload(rng, length):
    text = "".join(chr(rng.randint(32, 126)) for _ in range(length))
    raw = text.encode("ascii")
    return {
        "raw": raw,
        "size": len(raw),
        "sha": hashlib.sha256(raw).hexdigest(),
        "adler": format(zlib.adler32(raw) & 0xFFFFFFFF, "08x"),
    }


def build_fixtures():
    rng = random.Random(SEED)
    # 4 species: starter (bundled in pkg:/), plus high / low / medium CDN species
    # Intentionally listed out of tier order in dict keys to prove tier sorting works.
    p_starter = _make_payload(rng, 256)
    p_high = _make_payload(rng, 900)
    p_low = _make_payload(rng, 450)
    p_med = _make_payload(rng, 650)
    p_bad = _make_payload(rng, 512)
    p_bad_corrupt = bytes(32 + ((b - 32 + 1) % 95) for b in p_bad["raw"])

    manifest_ok = {
        "schema": "lib-01",
        "version": "1.0",
        "engine_laws": {"swim_frames": 12},
        "fish": {
            "aaa_high": {
                "stem": "aaa_high",
                "tier": "high",
                "sheets": {
                    "r": {
                        "file": "images/fish/cdn_high_r.png",
                        "disk_bytes": p_high["size"],
                        "sha256": p_high["sha"],
                        "adler32": p_high["adler"],
                    }
                },
            },
            "bbb_starter": {
                "stem": "bbb_starter",
                "tier": "low",
                "sheets": {
                    "r": {
                        "file": "images/fish/starter_r.png",
                        "disk_bytes": p_starter["size"],
                        "sha256": p_starter["sha"],
                        "adler32": p_starter["adler"],
                    }
                },
            },
            "ccc_med": {
                "stem": "ccc_med",
                "tier": "medium",
                "sheets": {
                    "r": {
                        "file": "images/fish/cdn_med_r.png",
                        "disk_bytes": p_med["size"],
                        "sha256": p_med["sha"],
                        "adler32": p_med["adler"],
                    }
                },
            },
            "zzz_low": {
                "stem": "zzz_low",
                "tier": "low",
                "sheets": {
                    "r": {
                        "file": "images/fish/cdn_low_r.png",
                        "disk_bytes": p_low["size"],
                        "sha256": p_low["sha"],
                        "adler32": p_low["adler"],
                    }
                },
            },
        },
    }

    manifest_corrupt = {
        "schema": "lib-01",
        "version": "1.0",
        "engine_laws": {"swim_frames": 12},
        "fish": {
            "bad_fish": {
                "stem": "bad_fish",
                "tier": "low",
                "sheets": {
                    "r": {
                        "file": "images/fish/cdn_bad_r.png",
                        "disk_bytes": p_bad["size"],
                        "sha256": p_bad["sha"],
                        "adler32": p_bad["adler"],
                    }
                },
            }
        },
    }

    serve = {
        "library.json": json.dumps(manifest_ok, sort_keys=True).encode("ascii"),
        "library_corrupt.json": json.dumps(manifest_corrupt, sort_keys=True).encode("ascii"),
        "images/fish/cdn_high_r.png": p_high["raw"],
        "images/fish/cdn_med_r.png": p_med["raw"],
        "images/fish/cdn_low_r.png": p_low["raw"],
        "images/fish/cdn_bad_r.png": p_bad_corrupt,
    }
    return serve, p_starter["raw"], p_low


def make_testmain(base_url, sample_sha):
    return f"""
function libSimGetBytes(url as string) as object
    tf = CreateObject("roUrlTransfer")
    tf.SetUrl(url)
    body = tf.GetToString()
    ba = CreateObject("roByteArray")
    if Type(body) = "String" then
        for i = 1 to Len(body)
            ba.Push(Asc(Mid(body, i, 1)))
        end for
    end if
    return ba
end function

sub Main()
    tr = {{ getBytes: libSimGetBytes }}
    base = "{base_url}/"
    fs = CreateObject("roFileSystem")

    ' 1. Fetch & parse manifest, verify tier ordering (low -> medium -> high) & skipBundled
    mba = tr.getBytes(base + "library.json")
    man = ParseJSON(libBytesToAscii(mba))
    ordered = libCollectManifestEntries(man, base, 0, true, true)
    orderStr = ""
    for i = 0 to ordered.Count() - 1
        if i > 0 then orderStr = orderStr + ","
        orderStr = orderStr + ordered[i].path
    end for
    print "E2E ORDER "; orderStr

    ' 2. Pass 1 sync: downloads 3 CDN sheets, skips bundled starter, promotes atomically to cachefs:/
    r1 = libSyncFromManifest(man, base, tr, {{ wantFrames: 12, skipBundled: true, tierOrder: true }})
    print "E2E PASS1 ok="; r1.ok; " fetched="; Mid(Str(r1.fetched), 2); " skipped="; Mid(Str(r1.skipped), 2); " failed="; Mid(Str(r1.failed), 2)
    print "E2E RESOLVE_LOW "; libResolveArtPath("images/fish/cdn_low_r.png")
    print "E2E RESOLVE_STARTER "; libResolveArtPath("images/fish/starter_r.png")
    print "E2E RESOLVE_MISSING "; libResolveArtPath("images/fish/does_not_exist_r.png")
    partLeft = fs.Exists("cachefs:/aquarium/lib/images/fish/cdn_low_r.png.part")
    print "E2E PART_LEFT "; partLeft

    ' 3. Relaunch simulation: clear memoized cache index so index.json is reloaded from cachefs:/
    libResetCacheIndexMemo()
    r2 = libSyncFromManifest(man, base, tr, {{ wantFrames: 12, skipBundled: true, tierOrder: true }})
    print "E2E PASS2 ok="; r2.ok; " fetched="; Mid(Str(r2.fetched), 2); " skipped="; Mid(Str(r2.skipped), 2); " failed="; Mid(Str(r2.failed), 2)

    ' 4. Cache eviction recovery: delete 1 file under cachefs:/ -> fallback immediate, next sync re-fetches 1
    fs.Delete("cachefs:/aquarium/lib/images/fish/cdn_med_r.png")
    print "E2E EVICTED_RESOLVE "; libResolveArtPath("images/fish/cdn_med_r.png")
    r3 = libSyncFromManifest(man, base, tr, {{ wantFrames: 12, skipBundled: true, tierOrder: true }})
    print "E2E EVICT_RECOVER ok="; r3.ok; " fetched="; Mid(Str(r3.fetched), 2); " skipped="; Mid(Str(r3.skipped), 2); " failed="; Mid(Str(r3.failed), 2)
    print "E2E RECOVERED_RESOLVE "; libResolveArtPath("images/fish/cdn_med_r.png")

    ' 5. Corrupt payload rejection: must fail checksum, never promote to cachefs:/, fall back cleanly
    cba = tr.getBytes(base + "library_corrupt.json")
    cman = ParseJSON(libBytesToAscii(cba))
    r4 = libSyncFromManifest(cman, base, tr, {{ wantFrames: 12, skipBundled: true, tierOrder: true }})
    print "E2E CORRUPT ok="; r4.ok; " fetched="; Mid(Str(r4.fetched), 2); " failed="; Mid(Str(r4.failed), 2); " cached="; fs.Exists("cachefs:/aquarium/lib/images/fish/cdn_bad_r.png")

    ' 6. Incompatible manifest controls: bad schema, version 2.0, swim_frames 24 vs 12,
    '    plus non-string schema / non-numeric swim_frames type-mismatch guards (V-48)
    badSchema = {{ schema: "lib-99", version: "1.0", fish: {{}} }}
    badVer = {{ schema: "lib-01", version: "2.0", fish: {{}} }}
    badFrames = {{ schema: "lib-01", version: "1.0", engine_laws: {{ swim_frames: 24 }}, fish: {{}} }}
    badSchemaType = {{ schema: 123, version: "1.0", fish: {{}} }}
    badFramesType = {{ schema: "lib-01", version: "1.0", engine_laws: {{ swim_frames: "twelve" }}, fish: {{}} }}
    rb1 = libSyncFromManifest(badSchema, base, tr, {{ wantFrames: 12 }})
    rb2 = libSyncFromManifest(badVer, base, tr, {{ wantFrames: 12 }})
    rb3 = libSyncFromManifest(badFrames, base, tr, {{ wantFrames: 12 }})
    rb4 = libSyncFromManifest(badSchemaType, base, tr, {{ wantFrames: 12 }})
    rb5 = libSyncFromManifest(badFramesType, base, tr, {{ wantFrames: 12 }})
    print "E2E INCOMPAT schema="; rb1.reason; " ver="; rb2.reason; " frames="; rb3.reason; " stype="; rb4.reason; " ftype="; rb5.reason

    ' 6b. V-48 edge cases: invalid species slot under tierOrder=true, unsafe cachefs paths, null manifest in libSyncLibrary
    nullSpMan = {{ schema: "lib-01", version: "1.0", fish: {{ bad_slot: invalid }} }}
    nullEntries = libCollectManifestEntries(nullSpMan, base, 0, false, true)
    lbaProbe = CreateObject("roByteArray")
    lbaProbe.Push(65)
    travWrite = libWriteCacheFile("../escape.png", lbaProbe)
    absWrite = libWriteCacheFile("/escape.png", lbaProbe)
    colWrite = libWriteCacheFile("pkg:/escape.png", lbaProbe)
    travRes = libResolveArtPath("../escape.png")
    nullSync = libSyncLibrary(invalid, invalid, tr)
    print "E2E V48_EDGE null_entries="; Mid(Str(nullEntries.Count()), 2); " travW="; travWrite; " absW="; absWrite; " colW="; colWrite; " travR_empty="; (travRes = ""); " nullSync="; Mid(Str(nullSync.skipped), 2)

    ' 6c. V-48 roByteArray.ReadFile sanity (real Roku OS 16 ifByteArray method used by lib_dev_transport.brs)
    rfPath = "cachefs:/aquarium/rf_probe.bin"
    lbaProbe.WriteFile(rfPath)
    rfRead = CreateObject("roByteArray")
    rfOk = rfRead.ReadFile(rfPath)
    fs.Delete(rfPath)
    print "E2E READFILE ok="; rfOk; " len="; Mid(Str(rfRead.Count()), 2)

    ' 7. Offline / unreachable server fallback
    rOff = libSyncFromManifest(cman, "http://127.0.0.1:1/", tr, {{ wantFrames: 12 }})
    print "E2E OFFLINE ok="; rOff.ok; " fetched="; Mid(Str(rOff.fetched), 2); " failed="; Mid(Str(rOff.failed), 2); " starter="; libResolveArtPath("images/fish/starter_r.png")

    ' 8. Native roEVPDigest vs pure-BS sha256BytesHex parity
    lba = tr.getBytes(base + "images/fish/cdn_low_r.png")
    hNative = libSha256BytesHex(lba)
    hPure = sha256BytesHex(lba)
    print "E2E SHA_PARITY match="; (hNative = hPure and hNative = "{sample_sha}")
    print "E2E DONE"
end sub
"""


def build_zip(out_zip, base_url, starter_bytes, sample_sha):
    work = tempfile.mkdtemp(prefix="lib_e2e_zip_")
    try:
        open(os.path.join(work, "manifest"), "w", encoding="utf-8", newline="").write(MANIFEST)
        os.makedirs(os.path.join(work, "source"))
        os.makedirs(os.path.join(work, "images", "fish"))
        open(os.path.join(work, "images", "fish", "starter_r.png"), "wb").write(starter_bytes)

        flag = open(os.path.join(SRC, "lib_flag.brs"), encoding="utf-8").read()
        flag = flag.replace('    return ""', f'    return "{base_url}/"', 1)
        open(os.path.join(work, "source", "lib_flag.brs"), "w", encoding="utf-8", newline="").write(flag)

        for name in ("lib_boot.brs", "lib_fetch.brs", "lib_sha256.brs"):
            shutil.copyfile(os.path.join(SRC, name), os.path.join(work, "source", name))
        open(os.path.join(work, "source", "e2emain.brs"), "w", encoding="utf-8", newline="").write(
            make_testmain(base_url, sample_sha)
        )

        with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            for dp, _, names in os.walk(work):
                for fn in sorted(names):
                    fp = os.path.join(dp, fn)
                    zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    finally:
        shutil.rmtree(work)


def run_brs(zip_path, log_path):
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(RUN_SECONDS), "-l", log_path]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, start_new_session=True)
    natural = True
    try:
        out, _ = p.communicate(timeout=RUN_SECONDS + 25)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        out, _ = p.communicate()
    text = ANSI.sub("", (out or b"").decode("utf-8", "replace"))
    if os.path.exists(log_path):
        text += "\n" + ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural


EXPECT = [
    "E2E ORDER images/fish/cdn_low_r.png,images/fish/cdn_med_r.png,images/fish/cdn_high_r.png",
    "E2E PASS1 ok=true fetched=3 skipped=0 failed=0",
    "E2E RESOLVE_LOW cachefs:/aquarium/lib/images/fish/cdn_low_r.png",
    "E2E RESOLVE_STARTER pkg:/images/fish/starter_r.png",
    "E2E RESOLVE_MISSING",
    "E2E PART_LEFT false",
    "E2E PASS2 ok=true fetched=0 skipped=3 failed=0",
    "E2E EVICTED_RESOLVE",
    "E2E EVICT_RECOVER ok=true fetched=1 skipped=2 failed=0",
    "E2E RECOVERED_RESOLVE cachefs:/aquarium/lib/images/fish/cdn_med_r.png",
    "E2E CORRUPT ok=true fetched=0 failed=1 cached=false",
    "E2E INCOMPAT schema=incompatible-manifest ver=incompatible-manifest frames=incompatible-manifest stype=incompatible-manifest ftype=incompatible-manifest",
    "E2E V48_EDGE null_entries=0 travW=false absW=false colW=false travR_empty=true nullSync=0",
    "E2E READFILE ok=true len=1",
    "E2E OFFLINE ok=true fetched=0 failed=1 starter=pkg:/images/fish/starter_r.png",
    "E2E SHA_PARITY match=true",
    "E2E DONE",
]


def check_dev_transport_contract():
    """V-48: lib_dev_transport.brs must use real Roku OS roByteArray.ReadFile (never ReadFromFile)."""
    p = os.path.join(SRC, "lib_dev_transport.brs")
    txt = open(p, encoding="utf-8").read()
    errs = []
    if "ReadFromFile" in txt:
        errs.append("lib_dev_transport.brs calls non-existent roByteArray.ReadFromFile (Roku OS method is ReadFile)")
    if ".ReadFile(" not in txt:
        errs.append("lib_dev_transport.brs missing roByteArray.ReadFile() call")
    return errs


def main():
    global SERVE
    dt_errs = check_dev_transport_contract()
    if dt_errs:
        for e in dt_errs:
            print("DEV_TRANSPORT FAIL:", e)
        return 1
    SERVE, starter_bytes, p_low = build_fixtures()
    srv = ThreadingHTTPServer((HOST, 0), FixtureHandler)
    port = srv.server_address[1]
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    base_url = f"http://{HOST}:{port}"

    tmp = tempfile.mkdtemp(prefix="lib_e2e_")
    try:
        zp = os.path.join(tmp, "lib_e2e.zip")
        lp = os.path.join(tmp, "lib_e2e.log")
        build_zip(zp, base_url, starter_bytes, p_low["sha"])
        text, natural = run_brs(zp, lp)
    finally:
        srv.shutdown()
        srv.server_close()
        th.join(timeout=5)
        shutil.rmtree(tmp, ignore_errors=True)

    # Deduplicate stdout + -l log capture (brs-node writes prints to both)
    seen_lines = []
    for ln in text.splitlines():
        s = ln.strip()
        if s.startswith("E2E "):
            if not seen_lines or seen_lines[-1] != s:
                seen_lines.append(s)
    # If stdout and log both emitted the full sequence consecutively, take the first block up to E2E DONE
    if "E2E DONE" in seen_lines:
        got = seen_lines[: seen_lines.index("E2E DONE") + 1]
    else:
        got = seen_lines

    crash = "EXIT_BRIGHTSCRIPT_CRASH" in text or "Syntax Error" in text or "Runtime Error" in text
    diffs = []
    for i in range(max(len(EXPECT), len(got))):
        w = EXPECT[i] if i < len(EXPECT) else "<EXTRA>"
        g = got[i] if i < len(got) else "<MISSING>"
        if w != g:
            diffs.append((w, g))

    for ln in got:
        print("  " + ln)
    for w, g in diffs:
        print("DIFF expected=%s" % w)
        print("     got=%s" % g)
    if crash:
        print(text.strip()[-800:])
        print("LIB-E2E FAIL (brs crash)")
        return 1
    if diffs or not natural:
        print("LIB-E2E FAIL (%d diffs, natural=%s)" % (len(diffs), natural))
        return 1
    print("LIB-E2E PASS (%d assertions, natural=%s)" % (len(got), natural))
    return 0


if __name__ == "__main__":
    sys.exit(main())
