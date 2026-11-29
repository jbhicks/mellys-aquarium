#!/usr/bin/env python3
"""Selftest for species_eviction_gate — locks committed V-30 evidence."""
import os, re, sys, subprocess, tempfile, shutil

GATE_PATH = os.path.join(os.path.dirname(__file__), 'species_eviction_gate.py')
FIXTURE   = os.path.join(os.path.dirname(__file__), 'fixtures', 'v30-console-night.log')
REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))


def run(argv):
    return subprocess.run([sys.executable, GATE_PATH] + argv,
                          capture_output=True, text=True, timeout=120, cwd=REPO_ROOT)


if not os.path.isfile(GATE_PATH) or not os.path.isfile(FIXTURE):
    print("SELFTEST FAIL: gate or fixture missing")
    sys.exit(3)

EXPECTED = ["EVICTED convict_tang", "EVICTED parrotfish", "EVICTED spotfin",
            "EVICTED yellow_tang", "OVER-BY 8419KiB", "GATE FAIL: fish art exceeded budget"]


def fail(n, msg):
    print(f"SELFTEST FAIL: control {n} — {msg}")
    sys.exit(1)


# CONTROL 1 — evidence path must stay exactly as recorded
r = run([])
if r.returncode != 1:
    fail(1, f"expected rc=1 got {r.returncode}")
out = r.stdout.splitlines()
if out != EXPECTED:
    lines = "\n".join(out[:3])
    fail(1, f"got rc={r.returncode} output:\n{lines}")

# CONTROL 2 — gate passes when over-budget lines are removed
tmpdir = tempfile.mkdtemp()
try:
    filtered = os.path.join(tmpdir, 'v30-console-night.filtered.log')
    with open(FIXTURE) as f:
        with open(filtered, 'w') as out:
            for line in f:
                if 'over budget' not in line:
                    out.write(line)
    r = run([filtered])
    if r.returncode != 0:
        fail(2, f"expected rc=0 got {r.returncode} output:\n{r.stdout.splitlines()[:3]}")
    if r.stdout.strip() != "GATE PASS":
        fail(2, f"expected 'GATE PASS' got {r.stdout.strip()}")
finally:
    shutil.rmtree(tmpdir, ignore_errors=True)

# CONTROL 3 — usage errors are loud
r = run(['/nonexistent/v30-no-such-log.log'])
if r.returncode != 2:
    fail(3, f"expected rc=2 got {r.returncode}")

print("ALL CONTROLS PASSED")
sys.exit(0)