"""GATE-COV-01 probe: measure the shipped species the fleet tone gate does NOT cover.

tools/webgl/pilot/fish_photo_fidelity.py's CATALOG is 16 names; images/fish ships 24
species _r sheets, all 24 with photos in tools/fish-photo/src (measured 2026-12-07).
This driver execs the gate (same namespace trick as tmp/v6465/tone/probe_candidate_tone.py,
validated 21:07) and measures every UNLISTED species against its own photo with the
gate's own functions, then reports the what-if median of extending the roster:
- per unlisted species: robust ratio, mean/ph, green_frac, cutout fidelity;
- combined-24 median and which species (listed or not) would sit >1.5x off it, i.e.
  which would make the gate exit 1 the day the CATALOG is extended.
JUDGEMENT IS ROOT'S. Usage (repo root):
    .venv/bin/python tools/webgl/pilot/gate_coverage_probe.py
"""
import io
import os
import contextlib

GATE = "tools/webgl/pilot/fish_photo_fidelity.py"
if not os.path.exists(GATE):
    raise SystemExit("run from repo root (gate not found: %s)" % GATE)

src = open(GATE, encoding="utf8").read()
ns = {"__file__": os.path.abspath(GATE), "__name__": "gate_exec"}
buf = io.StringIO()
gate_rc = "no-exit"
try:
    with contextlib.redirect_stdout(buf):
        exec(compile(src, GATE, "exec"), ns)
except SystemExit as e:
    gate_rc = e.code

import numpy as np

QS, FISH, PHOTO = ns["QS"], ns["FISH"], ns["PHOTO"]
CATALOG, ALIAS = ns["CATALOG"], ns["PHOTO_ALIAS"]

sheets = sorted(f[:-6] for f in os.listdir(FISH)
                if f.endswith("_r.png") and not f.startswith(("turn", "turn2_")))
listed = [s for s in sheets if s in CATALOG]
unlisted = [s for s in sheets if s not in CATALOG]
print("gate_rc=%s listed=%d unlisted=%d" % (gate_rc, len(listed), len(unlisted)))


def photo_of(stem):
    return os.path.join(PHOTO, ALIAS.get(stem, stem) + ".jpg")


def robust(sh, pq):
    return float(np.median(np.percentile(sh, QS) / np.maximum(pq, 1e-6)))


def measure(stem):
    pp = photo_of(stem)
    if not os.path.exists(pp):
        return {"stem": stem, "err": "NO_PHOTO_FILE"}
    sub = ns["photo_subject"](pp)
    if sub is None:
        return {"stem": stem, "err": "PHOTO_MASK_FAIL"}
    ph = ns["lum"](sub)
    pq = np.percentile(ph, QS)
    sh = ns["sheet_luminance"](os.path.join(FISH, stem + "_r.png"), 24)
    if sh is None:
        return {"stem": stem, "err": "SHEET_MASK_FAIL"}
    keep = sub[~ns["green_pixels"](sub)]
    robg = (robust(sh, np.percentile(ns["lum"](keep), QS)) if len(keep) > 200 else None)
    cf = ns["cutout_fidelity"](stem, sh)
    return {"stem": stem, "rob": robust(sh, pq), "mean": float(sh.mean() / ph.mean()),
            "green": ns["mask_green_frac"](sub), "robg": robg,
            "cf": cf, "px": len(sh)}


print("== UNLISTED species, measured with the gate's own functions:")
new_rows = []
for stem in unlisted:
    r = measure(stem)
    if "err" in r:
        print("%-24s %s" % (stem, r["err"]))
        continue
    new_rows.append(r)
    cf = "None" if r["cf"] is None else "g=%.3f med=%.3f" % r["cf"]
    print("%-24s robust=%.3f mean/ph=%.3f green=%.3f rob_g=%s px=%d cutout(%s)"
          % (stem, r["rob"], r["mean"], r["green"],
             "None" if r["robg"] is None else "%.3f" % r["robg"], r["px"], cf))

# what-if: extend the roster. Use the gate's convention: green-rejected ratio when present.
old = [(r[0], (r[18] if r[18] is not None else r[4])) for r in ns["rows"]]
med_old = float(np.median([v for _, v in old]))
combined = old + [(r["stem"], r["robg"] if r["robg"] is not None else r["rob"]) for r in new_rows]
med_new = float(np.median([v for _, v in combined]))
print("== what-if extend: med16=%.3f med%d=%.3f" % (med_old, len(combined), med_new))
off = sorted((stem, val / med_new) for stem, val in combined if val / med_new > 1.5 or val / med_new < 1 / 1.5)
if off:
    print("OFF-BAND vs combined median (would exit 1):")
    for stem, ratio in off:
        print("  %-24s ratio_to_median=%.3f" % (stem, ratio))
else:
    print("combined median: every species within 1.5x - extension would keep the gate green")
