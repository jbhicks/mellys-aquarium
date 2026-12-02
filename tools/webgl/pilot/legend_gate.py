#!/usr/bin/env python3
"""legend_gate.py - gives the fleet-legend LAW a check, so it cannot go unsatisfied in silence.

WHY. The legend law (AGENTS.md: "after any fish model, skin, orientation, material, shader, or
sheet change, generate a labeled contact sheet") was prose only. On 2026-12-02 the gap was
measured: the F12 promotion rewrote 49 shipped sheets at 2026-12-01 04:32, the last legend had
been built 2026-11-30 09:42, and `check_all --full` was GREEN the whole time (34/0). A law with
no check is not a gate.

WHAT IT CHECKS. Not a file mtime - mtimes do not survive a clone, a worktree bootstrap, or a
`cp -a` artifact copy, and they prove nothing about content. Instead the legend run writes a
content attestation (legend_attest.py, tracked next to this gate) naming the runtime cell law
and the SHA-256 of every roster sheet it drew from. The gate then re-derives the roster (the ONE
law: fleet_legend_sheets.stems()), re-hashes the shipped bytes, and FAILs if anything the legend
did not see is now in the fleet. Any cell of any shipped sheet changing invalidates the whole
sheet's hash, so this bites on every promotion that touches legend-relevant art.

Teeth both ways (the pigment_controls precedent): --selftest convicts every injected fault
- stale sheet, added sheet, removed sheet, wrong cell law - and proves the clean tree passes.

usage: legend_gate.py [--selftest]
       legend_gate.py --write          (emit the attestation for the CURRENT bytes)
"""
import hashlib
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from fleet_legend_sheets import PHASE, stems          # noqa: E402  ONE roster law
from frames_law import runtime_frames                 # noqa: E402  ONE cell-count law

ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
ATTEST = os.path.join(HERE, "fixtures", "legend_attestation.json")
SCHEMA = 1


def sheet_files():
    """Every roster sheet the legend is required to draw: _r always, _l when it exists."""
    out = []
    for stem in stems():
        for side in ("r", "l"):
            rel = "%s_%s.png" % (stem, side)
            if os.path.exists(os.path.join(FISH, rel)):
                out.append(rel)
    return out


def hashes():
    return {rel: hashlib.sha256(open(os.path.join(FISH, rel), "rb").read()).hexdigest()
            for rel in sheet_files()}


def build(legend=None):
    return {"schema": SCHEMA,
            "cell_law": runtime_frames(),
            "phase": PHASE,
            "legend_artifact": os.path.basename(legend) if legend else None,
            "sheets": hashes(),
            "note": "Written by fleet_legend_sheets.py when the fleet legend was built; the "
                    "legend PNG itself is a review artifact and stays outside git."}


def write_attestation(legend=None):
    """Emit the attestation for the bytes just drawn by a legend build.

    This attests WHICH bytes were composed into the fleet legend (and therefore which bytes a
    fleet review actually saw); it is not, and cannot be, a human sign-off - verdicts live in
    APPROVALS/DECISION-LOG per the sign-offs-are-VERIFY-items law.
    """
    os.makedirs(os.path.dirname(ATTEST), exist_ok=True)
    data = build(legend)
    with open(ATTEST, "w") as fh:
        json.dump(data, fh, indent=1, sort_keys=True)
        fh.write("\n")
    return "LEGEND ATTEST %s (%d sheets, cell law %d, phase %.2f)" % (
        os.path.relpath(ATTEST, ROOT), len(data["sheets"]), data["cell_law"], data["phase"])


def diff(att):
    """Return (failures, warnings). Failures are the unattested-bytes class."""
    fails = []
    if att.get("schema") != SCHEMA:
        return ["attestation schema %r != %d - rebuild the legend" % (att.get("schema"), SCHEMA)], []
    law = runtime_frames()
    if att.get("cell_law") != law:
        fails.append("legend was drawn at cell law %r, runtime law is now %d "
                     "(fishFrames changed -> the legend's cruise cell is not the runtime's)"
                     % (att.get("cell_law"), law))
    cur = hashes()
    att_sheets = att.get("sheets", {})
    for rel, sha in sorted(cur.items()):
        if rel not in att_sheets:
            fails.append("%s is in the fleet but not in the legend attestation "
                          "(new roster sheet, never reviewed)" % rel)
        elif att_sheets[rel] != sha:
            fails.append("%s bytes changed since the legend was built (attested %s..., now %s...)"
                         % (rel, att_sheets[rel][:12], sha[:12]))
    for rel in sorted(set(att_sheets) - set(cur)):
        fails.append("%s was attested but is no longer a roster sheet (removed or renamed "
                     "without rebuilding the legend)" % rel)
    warn = []
    on_disk = len([f for f in os.listdir(FISH) if f.endswith(".png")])
    if on_disk > len(cur):
        warn.append("%d pngs in images/fish, %d are roster sheets - the rest are out-of-catalog "
                    "art and are not the legend's business" % (on_disk, len(cur)))
    return fails, warn


def main():
    if "--write" in sys.argv:
        os.makedirs(os.path.dirname(ATTEST), exist_ok=True)
        data = build()
        with open(ATTEST, "w") as fh:
            json.dump(data, fh, indent=1, sort_keys=True)
            fh.write("\n")
        print("LEGEND ATTEST wrote %s (%d sheets, cell law %d)"
              % (os.path.relpath(ATTEST, ROOT), len(data["sheets"]), data["cell_law"]))
        return 0

    if "--selftest" in sys.argv:
        return selftest()

    if "--suite" in sys.argv:
        # check_all runs this: the negative controls (teeth) and the live verdict (current
        # bytes) in one invocation, so a suite PASS means both.
        if selftest():
            print("legend gate lost its teeth - not running the live verdict")
            return 1
        sys.argv.remove("--suite")
        return main()

    if not os.path.exists(ATTEST):
        print("LEGEND STALE - no attestation at %s: the fleet legend has never been built in "
              "this tree, so no shipped sheet has been reviewed as a fleet"
              % os.path.relpath(ATTEST, ROOT))
        return 1
    att = json.load(open(ATTEST))
    fails, warn = diff(att)
    for line in warn:
        print("note: " + line)
    if fails:
        print("LEGEND STALE - the fleet legend does not cover the shipped bytes:")
        for f in fails:
            print("  - " + f)
        print("fix: .venv/bin/python tools/webgl/pilot/fleet_legend_sheets.py "
              "<shots/...png>, review it, then re-run (it re-attests on build)")
        return 1
    print("LEGEND CURRENT - %d roster sheets, cell law %d, phase %.2f: every shipped sheet the "
          "legend must draw is attested byte-for-byte"
          % (len(att["sheets"]), att["cell_law"], att["phase"]))
    return 0


def selftest():
    """Inject each fault class in memory and require the gate to name it."""
    cases = []
    clean = build()
    cases.append(("clean attestation", clean, 0))
    bad = json.loads(json.dumps(clean))
    k = sorted(bad["sheets"])[0]
    bad["sheets"][k] = "0" * 64
    cases.append(("one sheet re-baked after the legend", bad, 1))
    bad = json.loads(json.dumps(clean))
    bad["sheets"].pop("queen_angelfish_r.png")
    cases.append(("new roster sheet never reviewed", bad, 1))
    bad = json.loads(json.dumps(clean))
    bad["sheets"]["ghost_species_r.png"] = "1" * 64
    cases.append(("roster sheet removed from the catalog", bad, 1))
    bad = json.loads(json.dumps(clean))
    bad["cell_law"] = clean["cell_law"] * 2
    cases.append(("legend built under the old cell law", bad, 1))
    bad = json.loads(json.dumps(clean))
    bad["schema"] = 99
    cases.append(("attestation from an older schema", bad, 1))
    nfail = 0
    for label, att, want in cases:
        fails, _ = diff(att)
        got = 1 if fails else 0
        ok = got == want
        nfail += 0 if ok else 1
        print("%-40s expect=%s got=%s %s%s"
              % (label, "FAIL" if want else "PASS", "FAIL" if got else "PASS",
                 "OK" if ok else "WRONG",
                 (" -> " + fails[0][:70]) if fails and ok else ""))
    if nfail:
        print("LEGEND GATE SELFTEST FAILED: %d/%d fault classes mishandled" % (nfail, len(cases)))
        return 1
    print("LEGEND GATE SELFTEST PASS: %d/%d cases (clean passes, every stale-byte class is "
          "named and convicted)" % (len(cases), len(cases)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
