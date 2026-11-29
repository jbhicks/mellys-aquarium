#!/usr/bin/env python3
"""LIB-02-S3b -- spike proof: flag-gated boot flow + flag-off whole-channel boot.

Dev-only harness; no packaging-for-deploy and no device contact.  Mirrors
tools/sim/ms01_snow_law.py: build minimal variant zips, run brs-node with
`-a <secs> -l <log>`, parse the log, require exact literal lines.

Two variant zips inject a printable-ASCII fixture library over the repo's real
lib_fetch.brs core; the DEVICE transport file is never executed here (its APIs
are absent from the sim).  The whole-channel flag-off witness packages twice
and boots dist/aquarium.zip with a Main shim to prove the spike is dormant.

Usage: .venv/bin/python tools/sim/lib02_s3b_sim.py
Exit 0 iff both modes and the flag-off boot match their literals.
"""
import hashlib
import io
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
import time
import zipfile as zipfile_module
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
PILOT = os.path.join(ROOT, "tools", "webgl", "pilot")
SRC = os.path.join(ROOT, "source")
BS = os.path.join(HERE, "bs")
DIST_ZIP = os.path.join(ROOT, "dist", "aquarium.zip")

HOST = "127.0.0.1"
PORT = 8676
BASE = "http://%s:%d" % (HOST, PORT)
SEED = 20261129
SIZES = [500, 2000, 5000]          # fixture payload sizes, ~500/2000/5000
SECS = 60
BOOT_SECS = 45
MAIN_SHIM = "sub Main()\n    RunScreenSaver()\nend sub\n"
ANSI = re.compile(r"\x1b\[[0-9;]*m")

MANIFEST = ("title=SHA256 Fetcher Proof\n"
            "major=1\nminor=0\nbuild=0\n"
            "bsplatform=roku\n")

SERVE = {}   # (tree, path) -> bytes


def patch_once(text, old, new, tag):
    assert text.count(old) == 1, "anchor %s hit %d times" % (tag, text.count(old))
    return text.replace(old, new)


def bs_str(s):
    return s.replace('"', '""')


# ------------------------------------------------------- real-manifest mirror
def real_first_three():
    """Mirror lib_boot.brs: sorted fish keys, then sorted sheet keys, first 3.

    lib_manifest_build.py inserts sheets sorted, and roAssociativeArray.keys()
    returns them sorted under brs-node (probed), so this walk picks exactly the
    same three entries the boot code will pick.
    """
    sys.path.insert(0, PILOT)
    import lib_manifest_build as LMB
    man = LMB.build_lib_manifest()
    chosen = []
    for stem in man["fish"].keys():
        for sk in man["fish"][stem]["sheets"].keys():
            chosen.append((stem, sk))
            if len(chosen) == 3:
                break
        if len(chosen) == 3:
            break
    assert len(chosen) == 3, "fewer than 3 sheets in real manifest"
    stems = sorted(set(stem for stem, _ in chosen))
    print("STEMS " + " ".join(stems))
    assert len(stems) == 1, "first three sheets span stems; mirror needs grouping"
    return chosen, stems[0]


# ------------------------------------------------------------ fixture payloads
def build_fixtures():
    rng = random.Random(SEED)
    out = []
    for size in SIZES:
        data = "".join(chr(rng.randint(32, 126)) for _ in range(size))
        raw = data.encode("ascii")
        out.append({
            "data": data, "size": size,
            "sha": hashlib.sha256(raw).hexdigest(),
            "adler": format(zlib.adler32(raw) & 0xFFFFFFFF, "08x"),
        })
    # payload #2 (index 1 -> spike/f1.bin) corrupted, same length, printable
    out[1]["corrupt"] = "".join(
        chr(32 + ((ord(c) - 32 + 1) % 95)) for c in out[1]["data"])
    return out


def make_serve_chunks(chosen, stem, fixtures):
    """library.json per tree, with rehashed fixture bodies."""
    sheets = {}
    for idx, ((_, sheet_key), rec) in enumerate(zip(chosen, fixtures)):
        sheets[sheet_key] = {
            "file": "spike/f%d.bin" % idx,
            "sha256": rec["sha"],
            "adler32": rec["adler"],
            "disk_bytes": rec["size"],
        }
    lib = {"schema": "lib-01", "fish": {stem: {"sheets": sheets}}}
    js = json.dumps(lib, indent=2).encode("ascii")
    serve = {}
    for tree in ("A", "B"):
        serve[(tree, "library.json")] = js
        for idx, rec in enumerate(fixtures):
            body = rec["corrupt"] if (tree == "B" and idx == 1) else rec["data"]
            serve[(tree, "spike/f%d.bin" % idx)] = body.encode("ascii")
    return serve


class ChunkHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        parts = urlsplit(self.path)
        rel = unquote(parts.path).lstrip("/")
        if "/" in rel:
            tree, name = rel.split("/", 1)
        else:
            tree, name = rel, ""
        body = SERVE.get((tree, name))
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


def start_server(chunks):
    global SERVE
    SERVE = chunks
    srv = ThreadingHTTPServer((HOST, PORT), ChunkHandler)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, th


def stop_server(srv, th):
    srv.shutdown()
    srv.server_close()
    th.join(timeout=5)


# ------------------------------------------------------------- variant zips
def make_simtr():
    return '''function libSimGetBytes(url as string) as object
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

function libSimTransport() as object
    return { getBytes: libSimGetBytes }
end function
'''


def make_s3bmain():
    return "sub Main()\n    libSpikeRun(libSimTransport())\nend sub\n"


def build_variant(out_zip, mode):
    work = tempfile.mkdtemp(prefix="s3b_variant_")
    try:
        open(os.path.join(work, "manifest"), "w", encoding="utf-8",
             newline="").write(MANIFEST)
        os.makedirs(os.path.join(work, "source"))
        dest = os.path.join(work, "source")
        flag = open(os.path.join(SRC, "lib_flag.brs"), encoding="utf-8").read()
        flag = patch_once(flag, '    return ""',
                          '    return "%s/%s/"' % (BASE, mode), "flag URL")
        open(os.path.join(dest, "lib_flag.brs"), "w", encoding="utf-8",
             newline="").write(flag)
        for name, origin in (
            ("lib_boot.brs", os.path.join(SRC, "lib_boot.brs")),
            ("lib_fetch.brs", os.path.join(BS, "lib_fetch.brs")),
            ("sha256.brs", os.path.join(BS, "sha256.brs")),
        ):
            shutil.copyfile(origin, os.path.join(dest, name))
        open(os.path.join(dest, "lib_simtr.brs"), "w", encoding="utf-8",
             newline="").write(make_simtr())
        open(os.path.join(dest, "s3bmain.brs"), "w", encoding="utf-8",
             newline="").write(make_s3bmain())
        with zipfile_module.ZipFile(out_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
            for base, _, names in os.walk(work):
                for fn in names:
                    fp = os.path.join(base, fn)
                    zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    finally:
        shutil.rmtree(work)
    return out_zip


# ------------------------------------------------------------------ run/parse
def run_brs(zip_path, log_path, seconds):
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(seconds), "-l", log_path]
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                         start_new_session=True)
    natural = True
    try:
        p.wait(timeout=seconds + 25)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
    text = ""
    if os.path.exists(log_path):
        text = ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural


def error_lines(text):
    return [ln for ln in text.splitlines()
            if re.search("error", ln, re.I) and not ln.lstrip().startswith("npm ")]


def mode_lines(text):
    return [ln.strip() for ln in text.splitlines()
            if ln.strip().startswith("[lib] ") or ln.strip().startswith("LIBFETCH ")]


def expected_mode(mode):
    """lib_boot prints ONLY [lib] lines; libFetchFile itself is silent."""
    start = "[lib] spike start %s/%s/" % (BASE, mode)
    if mode == "A":
        return [start,
                "[lib] pass1 ok=3 of 3",
                "[lib] pass2 plan=0"]
    return [start,
            "[lib] fallback spike/f1.bin checksum",
            "[lib] pass1 ok=2 of 3",
            "[lib] pass2 plan=1"]


def judge_mode(text, mode, natural):
    want = expected_mode(mode)
    got = mode_lines(text)
    diffs = []
    for i in range(max(len(want), len(got))):
        w = want[i] if i < len(want) else "<EXTRA>"
        g = got[i] if i < len(got) else "<MISSING>"
        if w != g:
            diffs.append((w, g))
    errors = error_lines(text)
    return {"want": want, "got": got, "diffs": diffs, "errors": errors,
            "natural": natural,
            "ok": not diffs and not errors and natural}


# ------------------------------------------------------------- flag-off boot
def flag_off_witness(tmp):
    blobs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, "tools/package.py"], cwd=ROOT,
                           capture_output=True, text=True)
        if r.returncode != 0:
            return {"ok": False, "errors": ["package.py failed: " + r.stderr[-400:]]}
        blobs.append(open(DIST_ZIP, "rb").read())
    md5s = [hashlib.md5(b).hexdigest() for b in blobs]
    sizes = [len(b) for b in blobs]
    identical = blobs[0] == blobs[1]

    work = os.path.join(tmp, "whole")
    with zipfile_module.ZipFile(io.BytesIO(blobs[0])) as zf:
        zf.extractall(work)
    open(os.path.join(work, "source", "simmain.brs"), "w", encoding="utf-8",
         newline="").write(MAIN_SHIM)
    boot_zip = os.path.join(tmp, "whole_boot.zip")
    with zipfile_module.ZipFile(boot_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
        for base, _, names in os.walk(work):
            for fn in names:
                fp = os.path.join(base, fn)
                zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    text, natural = run_brs(boot_zip, os.path.join(tmp, "whole_boot.log"), BOOT_SECS)
    aquarium = [ln.strip() for ln in text.splitlines() if "[aquarium]" in ln]
    lib_lines = mode_lines(text)
    errors = error_lines(text)
    return {
        # The screensaver keeps running by design; only the LOG assertions are
        # required here (a killed process after a complete boot is not a fail).
        "ok": identical and bool(aquarium) and not lib_lines and not errors,
        "md5s": md5s, "sizes": sizes, "identical": identical,
        "aquarium": aquarium[:2], "lib_count": len(lib_lines),
        "lib_lines": lib_lines[:5], "errors": errors[:6], "natural": natural,
    }


def main():
    chosen, stem = real_first_three()
    fixtures = build_fixtures()
    chunks = make_serve_chunks(chosen, stem, fixtures)
    srv, th = start_server(chunks)
    tmp = tempfile.mkdtemp(prefix="lib02_s3b_")
    modes = {}
    try:
        for mode in ("A", "B"):
            zp = build_variant(os.path.join(tmp, "mode_%s.zip" % mode), mode)
            text, natural = run_brs(zp, os.path.join(tmp, "mode_%s.log" % mode), SECS)
            modes[mode] = judge_mode(text, mode, natural)
            modes[mode]["text"] = text
        flag = flag_off_witness(tmp)
    finally:
        stop_server(srv, th)
        shutil.rmtree(tmp, ignore_errors=True)

    for mode in ("A", "B"):
        res = modes[mode]
        for line in res["got"]:
            print("SPIKE %s %s" % (mode, line))
        for w, g in res["diffs"]:
            print("DIFF %s expected=%s got=%s" % (mode, w, g))
        for err in res["errors"]:
            print("ERROR %s %s" % (mode, err))
    print("PKG md5=%s size=%d md5_2=%s size_2=%d identical=%s" % (
        flag.get("md5s", ["?", "?"])[0], flag.get("sizes", [0, 0])[0],
        flag.get("md5s", ["?", "?"])[1], flag.get("sizes", [0, 0])[1],
        flag.get("identical")))
    print("DIAG natural A=%s B=%s boot=%s" % (
        modes["A"].get("natural"), modes["B"].get("natural"), flag.get("natural")))
    print("BOOTOFF aquarium=%s lib_count=%d error_count=%d" % (
        flag.get("aquarium"), flag.get("lib_count"), len(flag.get("errors", []))))
    for err in flag.get("errors", []):
        print("ERROR bootoff " + err)

    ok = modes["A"]["ok"] and modes["B"]["ok"] and flag["ok"]
    print("S3B-SPIKE %s (2 modes + flag-off boot)" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
