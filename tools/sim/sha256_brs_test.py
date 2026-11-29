#!/usr/bin/env python3
"""LIB-02-S1 -- prove tools/sim/bs/sha256.brs byte-exact against Python hashlib.

Dev-only proof harness; nothing is deployed and no channel source is touched.
Mechanics mirror tools/sim/ms01_snow_law.py: build a MINIMAL standalone zip
(generated manifest + source/sha256.brs + generated source/testmain.brs), run
`npx -y brs-node <zip> -a 120 -l <log>`, parse the log, and judge byte-exact
equality of every `SHAKAT <label> <hex>` line against the hex embedded in the
generated BrightScript at generation time.

The test zip intentionally contains NO channel files: just the manifest, the
SHA-256 module, and a Main that prints the digests.  A 262144-byte stress
string is included and the whole brs-node wall time is recorded.

Usage: python3 tools/sim/sha256_brs_test.py
Exit 0 iff every vector matches exactly; nonzero with the diffs shown.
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
import time
import zipfile as zipfile_module

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BRS_MODULE = os.path.join(HERE, "bs", "sha256.brs")

SEED = 20261129
# 24 seeded ASCII lengths spanning 0..4000, with multi-word strings.
VECTOR_LENGTHS = [0, 1, 2, 3, 7, 13, 31, 55, 64, 65, 100, 127,
                  128, 255, 256, 511, 512, 777, 1000, 1024, 2047, 2048, 3000, 4000]
ALPHABET = ("abcdefghijklmnopqrstuvwxyz"
            "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
            "0123456789 !@#$%^&*()_+-=[]{};:',./?")   # no " or \ -> literal-safe
PHRASE = "The quick brown fox 0123456789!"
BIG_LEN = 262144
RUN_SECONDS = 120
ANSI = re.compile(r"\x1b\[[0-9;]*m")
SHAKAT_RE = re.compile(r"\bSHAKAT\s+(\S+)\s+([0-9a-fA-F]{64})\b")
EXPECT_RE = re.compile(r"\bEXPECT\s+(\S+)\s+([0-9a-fA-F]{64})\b")

MANIFEST = ("title=SHA256 BRS Proof\n"
            "major=1\nminor=0\nbuild=0\n"
            "bsplatform=roku\n")


def hexof(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def build_vectors():
    """[(label, text, expected_hex)] -- expected computed here, never in brs."""
    vectors = [
        ("fixed_empty", "", "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"),
        ("fixed_abc", "abc", "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"),
    ]
    assert vectors[0][2] == hexof(vectors[0][1]), "empty vector literal typo"
    assert vectors[1][2] == hexof(vectors[1][1]), "abc vector literal typo"
    rng = random.Random(SEED)
    for idx, length in enumerate(VECTOR_LENGTHS):
        text = "".join(rng.choice(ALPHABET) for _ in range(length))
        assert '"' not in text and "\\" not in text
        vectors.append(("r%02d" % idx, text, hexof(text)))
    big = (PHRASE * (BIG_LEN // len(PHRASE) + 1))[:BIG_LEN]
    vectors.append(("big", big, hexof(big)))
    return vectors


def chunks(text, size):
    return [text[i:i + size] for i in range(0, len(text), size)]


def make_testmain(vectors):
    """Generate a tiny Main that prints SHAKAT <label> <hex> for each vector.

    The hashlib-computed expected digests are embedded in this generated brs
    as EXPECT comment lines; the harness re-reads them from these bytes and
    compares them to what brs-node actually printed.
    """
    lines = ["' SHA256-BRS proof vectors -- expected hex from Python hashlib"]
    for label, _, hexv in vectors:
        lines.append("' EXPECT %s %s" % (label, hexv))
    lines += ["sub Main()", '    print "SHA256-BRS begin"']
    for label, text, _ in vectors:
        # no line-continuation syntax in brs-node: use repeated + assignments
        lines.append("    dig$ = \"\"")
        for piece in chunks(text, 110):
            lines.append('    dig$ = dig$ + "' + piece + '"')
        lines.append('    print "SHAKAT ' + label + ' " + sha256Hex(dig$)')
    lines.append('    print "SHA256-BRS end"')
    lines.append("end sub")
    return "\n".join(lines) + "\n"


def build_zip(out_zip, vectors):
    testmain = make_testmain(vectors)
    work = tempfile.mkdtemp(prefix="sha256_brs_")
    try:
        open(os.path.join(work, "manifest"), "w", encoding="utf-8",
             newline="").write(MANIFEST)
        os.makedirs(os.path.join(work, "source"))
        shutil.copyfile(BRS_MODULE, os.path.join(work, "source", "sha256.brs"))
        open(os.path.join(work, "source", "testmain.brs"), "w", encoding="utf-8",
             newline="").write(testmain)
        with zipfile_module.ZipFile(out_zip, "w", zipfile_module.ZIP_DEFLATED) as zf:
            for base, _, files in os.walk(work):
                for fn in files:
                    fp = os.path.join(base, fn)
                    zf.write(fp, os.path.relpath(fp, work).replace("\\", "/"))
    finally:
        shutil.rmtree(work)
    return out_zip, testmain


def run_brs(zip_path, log_path, seconds):
    """Mirrors ms01_snow_law.run_law(): own process group, hard kill on timeout."""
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
        os.killpg(p.pid, signal.SIGKILL)     # npx's child survives plain p.kill()
        p.wait()
    elapsed = time.time() - t0
    text = ""
    if os.path.exists(log_path):
        text = ANSI.sub("", open(log_path, "rb").read().decode("utf-8", "replace"))
    return text, natural, elapsed


def error_lines(text):
    return [ln for ln in text.splitlines()
            if re.search("error", ln, re.I) and not ln.lstrip().startswith("npm ")]


def judge(text, brs_text, vectors, natural):
    """Compare printed digests to the EXPECT values embedded in testmain.brs."""
    embedded = {}
    for label, hexv in EXPECT_RE.findall(brs_text):
        embedded.setdefault(label, hexv)
    py_expected = {label: hexv for label, _, hexv in vectors}
    generation_ok = (embedded == py_expected)
    found = {}
    for label, hexv in SHAKAT_RE.findall(text):
        found.setdefault(label, hexv)
    mismatches = []
    if not generation_ok:
        mismatches.append((-1, "EXPECT-EMBED", str(py_expected), str(embedded)))
    for label, text_in, hexv in vectors:
        got = found.get(label)
        want = embedded.get(label, hexv)
        if got is None:
            mismatches.append((len(text_in), label, want, "<MISSING>"))
        elif got.lower() != want:
            mismatches.append((len(text_in), label, want, got))
    errors = error_lines(text)
    return {
        "found": found,
        "embedded": embedded,
        "mismatches": sorted(mismatches),
        "errors": errors[:8],
        "error_count": len(errors),
        "natural_exit": natural,
        "all_match": (not mismatches and not errors and natural
                      and len(found) == len(vectors)
                      and "SHA256-BRS end" in text),
    }


def main():
    vectors = build_vectors()
    tmp = tempfile.mkdtemp(prefix="sha256_brs_proof_")
    try:
        zip_path, brs_text = build_zip(os.path.join(tmp, "sha256_proof.zip"), vectors)
        log_path = os.path.join(tmp, "sha256_brs.log")
        text, natural, elapsed = run_brs(zip_path, log_path, RUN_SECONDS)
        result = judge(text, brs_text, vectors, natural)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    for line in [ln for ln in text.splitlines() if ln.strip()][-5:]:
        print("TEST " + line)

    for length, label, want, got in result["mismatches"]:
        print("DIFF %s len=%d expected=%s got=%s" % (label, length, want, got))
    for err in result["errors"]:
        print("ERROR " + err)
    if not result["natural_exit"]:
        print("ERROR brs-node timed out after %ds" % RUN_SECONDS)
    if len(result["found"]) != len(vectors) and not result["mismatches"]:
        print("ERROR SHAKAT line count %d != %d" % (len(result["found"]), len(vectors)))

    ok = result["all_match"]
    print("SHA256-BRS %s (%d vectors, run %.2fs)" % (
        "PASS" if ok else "FAIL", len(vectors), elapsed))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
