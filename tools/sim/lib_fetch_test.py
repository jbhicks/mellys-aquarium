#!/usr/bin/env python3
"""LIB-02-S2 -- prove the injected-transport fetcher core under brs-node.

Dev-only harness; nothing is deployed and no channel source is touched.
Mirrors tools/sim/sha256_brs_test.py: generate payloads + expected digests in
Python, build a MINIMAL standalone zip (manifest + sha256.brs + lib_fetch.brs
+ generated testmain.brs), run `npx -y brs-node <zip> -a <n> -l <log>`, parse
the printed LIBFETCH lines, and require exact literal equality.

The test main supplies the SIM transport itself (libSimGetBytes): a fresh
roUrlTransfer per call, GetToString, byte rebuild with Asc/Mid.  No AddHeader,
CStr, ReadFromFile or GetToByteArray is used -- those are absent/divergent in
brs-node 2.7.3.  The local HTTP server only ever sends full ASCII bodies.

Usage: .venv/bin/python tools/sim/lib_fetch_test.py
Exit 0 iff all 4 cases (incl. Adler-32 vectors) match exactly.
"""
import hashlib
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
from urllib.parse import parse_qs, unquote, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BRS_SHA = os.path.join(HERE, "bs", "sha256.brs")
BRS_FETCH = os.path.join(HERE, "bs", "lib_fetch.brs")

SEED = 20261129
HOST = "127.0.0.1"
PORT = 8673
BASE = "http://%s:%d" % (HOST, PORT)
FILE_NAMES = ["fish/a.png", "fish/b.png", "coral/c.png", "k.d"]
RUN_SECONDS = 60
ANSI = re.compile(r"\x1b\[[0-9;]*m")
ADL_EXPECT_RE = re.compile(r"\bEXPECT-ADL\s+(\S+)\s+([0-9a-f]{8})\b")

MANIFEST = ("title=SHA256 Fetcher Proof\n"
            "major=1\nminor=0\nbuild=0\n"
            "bsplatform=roku\n")

FILES_BY_PATH = {}


def bs_str(s):
    """Escape a Python string for a BrightScript double-quoted literal."""
    return s.replace('"', '""')


def build_files():
    """4 deterministic printable-ASCII payloads + corrupt/short variants."""
    rng = random.Random(SEED)
    out = []
    for name in FILE_NAMES:
        length = rng.randint(200, 4000)
        data = "".join(chr(rng.randint(32, 126)) for _ in range(length))
        out.append({
            "path": name,
            "data": data,
            "sha": hashlib.sha256(data.encode("ascii")).hexdigest(),
            "adler": format(zlib.adler32(data.encode("ascii")), "08x"),
            "size": len(data),
        })
    # file2: same length, every byte different, still printable
    f2 = out[1]
    f2["corrupt"] = "".join(chr(32 + ((ord(c) - 32 + 1) % 95)) for c in f2["data"])
    # file4: first half only -- sizeBytes stays at FULL length (the guard)
    f4 = out[3]
    f4["short"] = f4["data"][:len(f4["data"]) // 2]
    return out


class PayloadHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self):
        parts = urlsplit(self.path)
        path = unquote(parts.path.lstrip("/"))
        mode = parse_qs(parts.query).get("mode", ["ok"])[0]
        rec = FILES_BY_PATH.get(path)
        if rec is None:
            self.send_error(404)
            return
        body = rec["data"] if mode == "ok" else rec.get(mode)
        if body is None:
            self.send_error(400)
            return
        raw = body.encode("ascii")
        self.send_response(200)
        self.send_header("Content-Type", "application/octet-stream")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, fmt, *args):
        pass


def start_server(files):
    global FILES_BY_PATH
    FILES_BY_PATH = {rec["path"]: rec for rec in files}
    server = ThreadingHTTPServer((HOST, PORT), PayloadHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, thread


def stop_server(server, thread):
    server.shutdown()
    server.server_close()
    thread.join(timeout=5)


def _entry(rec, url):
    return ('        { path: "%s", url: "%s", sha256: "%s", adler32: "%s", sizeBytes: %d }'
            % (bs_str(rec["path"]), bs_str(url), rec["sha"], rec["adler"], rec["size"]))


def adl_expectations(files):
    """S1-style: zlib-computed expected hex, embedded into generated brs."""
    out = {"f%d" % (i + 1): r["adler"] for i, r in enumerate(files)}
    out["empty"] = format(zlib.adler32(b""), "08x")
    assert out["empty"] == "00000001", "empty adler literal drifted"
    return out


def make_testmain(files):
    """Generated Main: SIM transport, two manifests, two caches, 3 cases."""
    healthy_urls = [BASE + "/" + r["path"] + "?mode=ok" for r in files]
    degraded_urls = [
        healthy_urls[0],
        BASE + "/" + files[1]["path"] + "?mode=corrupt",
        "http://127.0.0.1:1/dead",
        BASE + "/" + files[3]["path"] + "?mode=short",
    ]
    adl = adl_expectations(files)
    lines = [
        "' LIB-02-S3a generated test main -- transport lives here, not in the core",
        "' Adler-32 expected values from Python zlib (byte-exact):",
    ]
    lines += ["' EXPECT-ADL %s %s" % (k, adl[k]) for k in ("f1", "f2", "f3", "f4", "empty")]
    lines += [
        "function libSimGetBytes(url as string) as object",
        "    tf = CreateObject(\"roUrlTransfer\")",
        "    tf.SetUrl(url)",
        "    body = tf.GetToString()",
        "    ba = CreateObject(\"roByteArray\")",
        "    if Type(body) = \"String\" then",
        "        n = Len(body)",
        "        for i = 1 to n",
        "            ba.Push(Asc(Mid(body, i, 1)))",
        "        end for",
        "    end if",
        "    return ba",
        "end function",
        "",
        "sub Main()",
        "    tr = { getBytes: libSimGetBytes }",
        "    emptyCache = { paths: {} }",
        "    hfiles = [",
        ",\n".join(_entry(r, u) for r, u in zip(files, healthy_urls)),
        "    ]",
        "    healthy = { files: hfiles }",
        "    dfiles = [",
        ",\n".join(_entry(r, u) for r, u in zip(files, degraded_urls)),
        "    ]",
        "    degraded = { files: dfiles }",
        "    fullPaths = {",
        ",\n".join('        "%s": "%s"' % (bs_str(r["path"]), r["sha"]) for r in files),
        "    }",
        "    fullCache = { paths: fullPaths }",
    ]
    for num, man in (("1", "healthy"), ("2", "healthy"), ("3", "degraded")):
        cache = "emptyCache" if num != "2" else "fullCache"
        lines += [
            "    r%s = libSyncLibrary(%s, %s, tr)" % (num, man, cache),
            '    print "LIBFETCH CASE%s fetched="; Mid(Str(r%s.fetched), 2); " skipped="; Mid(Str(r%s.skipped), 2); " failed="; Mid(Str(r%s.failed), 2)'
            % (num, num, num, num),
        ]
    # CASE4: adler32 vectors -- four bodies via mode=ok + the empty-string case
    for idx, url in enumerate(healthy_urls, 1):
        lines += [
            '    ab%d = libSimGetBytes("%s")' % (idx, bs_str(url)),
            '    print "LIBFETCH ADL f%d "; adler32Hex(ab%d)' % (idx, idx),
        ]
    lines += [
        "    eb = CreateObject(\"roByteArray\")",
        '    print "LIBFETCH ADL empty "; adler32Hex(eb)',
        "end sub",
    ]
    return "\n".join(lines) + "\n"


def build_zip(out_zip, testmain):
    work = tempfile.mkdtemp(prefix="lib_fetch_")
    try:
        open(os.path.join(work, "manifest"), "w", encoding="utf-8",
             newline="").write(MANIFEST)
        os.makedirs(os.path.join(work, "source"))
        shutil.copyfile(BRS_SHA, os.path.join(work, "source", "sha256.brs"))
        shutil.copyfile(BRS_FETCH, os.path.join(work, "source", "lib_fetch.brs"))
        open(os.path.join(work, "source", "testmain.brs"), "w", encoding="utf-8",
             newline="").write(testmain)
        with zipfile_module.ZipFile(out_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
            for base, _, files in os.walk(work):
                for fn in files:
                    fp = os.path.join(base, fn)
                    zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    finally:
        shutil.rmtree(work)
    return out_zip


def run_brs(zip_path, log_path, seconds):
    """Mirrors sha256_brs_test.run_brs(): own process group, hard kill."""
    if os.path.exists(log_path):
        os.remove(log_path)
    cmd = ["npx", "-y", "brs-node", zip_path, "-a", str(seconds), "-l", log_path]
    t0 = time.time()
    p = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT,
                         start_new_session=True)
    natural = True
    try:
        p.wait(timeout=seconds + 20)
    except subprocess.TimeoutExpired:
        natural = False
        os.killpg(p.pid, signal.SIGKILL)
        p.wait()
    elapsed = time.time() - t0
    text = ""
    if os.path.exists(log_path):
        text = ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural, elapsed


def expected_lines(files, adl):
    a, b, c, d = files
    # libSyncLibrary prints per-file lines while it runs; Main prints the CASE
    # line after the call returns, so file lines precede their CASE line.
    return [
        "LIBFETCH file=%s result=ok reason= bytes=%d" % (a["path"], a["size"]),
        "LIBFETCH file=%s result=ok reason= bytes=%d" % (b["path"], b["size"]),
        "LIBFETCH file=%s result=ok reason= bytes=%d" % (c["path"], c["size"]),
        "LIBFETCH file=%s result=ok reason= bytes=%d" % (d["path"], d["size"]),
        "LIBFETCH CASE1 fetched=4 skipped=0 failed=0",
        "LIBFETCH CASE2 fetched=0 skipped=4 failed=0",
        "LIBFETCH file=%s result=ok reason= bytes=%d" % (a["path"], a["size"]),
        "LIBFETCH file=%s result=failed reason=checksum bytes=%d" % (b["path"], b["size"]),
        "LIBFETCH file=%s result=failed reason=transport bytes=0" % c["path"],
        "LIBFETCH file=%s result=failed reason=transport bytes=%d" % (d["path"], len(d["short"])),
        "LIBFETCH CASE3 fetched=1 skipped=0 failed=3",
    ] + [
        "LIBFETCH ADL %s %s" % (label, adl[label])
        for label in ("f1", "f2", "f3", "f4", "empty")
    ]


def error_lines(text):
    return [ln for ln in text.splitlines()
            if re.search("error", ln, re.I) and not ln.lstrip().startswith("npm ")]


def judge(text, brs_text, files, natural):
    py_adl = adl_expectations(files)
    embedded = {}
    for label, hexv in ADL_EXPECT_RE.findall(brs_text):
        embedded.setdefault(label, hexv)
    want = expected_lines(files, embedded)
    got = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("LIBFETCH ")]
    diffs = []
    if embedded != py_adl:
        diffs.append(("EXPECT-ADL embed matches zlib", "got %s" % embedded))
    for i in range(max(len(want), len(got))):
        w = want[i] if i < len(want) else "<EXTRA>"
        g = got[i] if i < len(got) else "<MISSING>"
        if w != g:
            diffs.append((w, g))
    errors = error_lines(text)
    return {
        "want": want, "got": got, "diffs": diffs, "errors": errors[:8],
        "natural_exit": natural,
        "all_match": not diffs and not errors and natural,
    }


def main():
    files = build_files()
    server, thread = start_server(files)
    tmp = tempfile.mkdtemp(prefix="lib_fetch_proof_")
    try:
        testmain = make_testmain(files)
        zip_path = build_zip(os.path.join(tmp, "lib_fetch.zip"), testmain)
        log_path = os.path.join(tmp, "lib_fetch.log")
        text, natural, elapsed = run_brs(zip_path, log_path, RUN_SECONDS)
        result = judge(text, testmain, files, natural)
    finally:
        stop_server(server, thread)
        shutil.rmtree(tmp, ignore_errors=True)

    for line in result["got"]:
        print("TEST " + line)
    for want, got in result["diffs"]:
        print("DIFF expected=%s got=%s" % (want, got))
    for err in result["errors"]:
        print("ERROR " + err)
    if not result["natural_exit"]:
        print("ERROR brs-node timed out after %ds" % RUN_SECONDS)
    print("RUN %.2fs" % elapsed)

    ok = result["all_match"]
    print("LIBFETCH %s (4 cases)" % ("PASS" if ok else "FAIL"))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
