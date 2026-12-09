#!/usr/bin/env python3
"""Gate: a fleet-evidence instrument must DEFAULT to a snapshot that is TRACKED IN GIT.

WHY THIS EXISTS. On 2026-12-03 an exhibit went in front of the human stating that the anthias was a
defect; the amended gate had already cleared it. The instrument that drew the sheet had defaulted to
tmp/eye4/fleet_ev.json - scratch bytes, not in git at all, so no other tree or person can reproduce
the evidence the hub cites, and left over from the previous day, superseded by the aim fix. Diffed
against the tracked published snapshot it disagreed on 14 of 21 species' measured dots. Eight tracked
instruments carried that default, two of them named in the signed V-44 card as "run it yourself".

THE RULE. For an instrument in the fleet-evidence lane (one that mentions the fleet snapshot or the
shared resolver), the path it reads WHEN NOT TOLD OTHERWISE must resolve to a tracked file. Passing an
explicit path is still legitimate work - replaying a candidate is how evidence gets checked - and
writing scratch output anywhere is fine. What is forbidden is a DEFAULT INPUT in untracked bytes,
because that silently turns yesterday's run into today's verdict.

SCOPE IS DELIBERATE, NOT AN OVERSIGHT. The first draft of this guard text-matched every string ending
in a scratch .json path, and it convicted a review-hub CARD for listing its own evidence paths in
prose, plus transient probes that read back the report they just wrote. Those are not this class. The
guard therefore inspects only default-input positions in fleet-evidence code, and --selftest plants
both the crime and the two near-misses it must not touch.

WHY AST AND NOT GREP. History prose has to stay on the page: the instruments now explain this incident
in their docstrings, naming the exact path, so a text scan convicts its own documentation.

Usage: .venv/bin/python tools/webgl/pilot/evidence_source_guard.py            # scan the tree
       .venv/bin/python tools/webgl/pilot/evidence_source_guard.py --selftest  # the guard has teeth
"""
import argparse
import ast
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
PROBE = "eye_readability_probe.py"
SNAPSHOT = "eye_readability_probe.json"
# What marks a file as part of the fleet-evidence lane: it reads the snapshot or the resolver.
LANE_MARKS = ("fleet_ev", "eye_readability_probe.json", "load_fleet")


def _docstring_ids(tree):
    """String constants that are docstrings: narrative, never an input path."""
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", None)
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                out.add(id(body[0].value))
    return out


def _parts(node, here):
    """The components a path expression is built from, or None when it is not statically knowable.

    Each component stays LITERAL. An earlier draft resolved every string against ROOT, which silently
    rewrote join(ROOT, "tmp", "eye4", "fleet_ev.json") into <ROOT>/fleet_ev.json - it deleted the very
    scratch segment the guard exists to convict, and both planted crimes walked free.
    """
    if isinstance(node, ast.Constant):
        return [node.value] if isinstance(node.value, str) else None
    if isinstance(node, ast.Name):
        if node.id == "ROOT":
            return [ROOT]
        if node.id == "HERE":
            return [here]
        return None
    if isinstance(node, ast.Call) and (getattr(node.func, "attr", "") or
                                       getattr(node.func, "id", "")) == "join":
        acc = []
        for a in node.args:
            p = _parts(a, here)
            if p is None:
                return None
            acc.extend(p)
        return acc or None
    return None


def _resolve(node, here):
    """Best-effort path for a default expression (repo-relative when it is not absolute), else None.

    Only .json inputs are of interest: an argparse --out default is a directory this tool WRITES, and
    a guard that convicts outputs is a guard people switch off.
    """
    parts = _parts(node, here)
    if not parts:
        return None
    p = os.path.normpath(os.path.join(*parts))
    if not p.endswith(".json"):
        return None
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def default_inputs(src, path):
    """The paths this code reads when given no argument, plus which language feature supplied them."""
    here = os.path.dirname(os.path.abspath(path))
    tree = ast.parse(src, filename=path)
    skip = _docstring_ids(tree)
    found = []

    def note(node, how):
        p = _resolve(node, here)
        if p:
            found.append((p, how))

    for node in ast.walk(tree):
        # ternary default: `js = sys.argv[1] if len(sys.argv) > 1 else <PATH>`. The argv reference in
        # the test is required: an earlier draft accepted ANY comparison against 1, which read the
        # digest's prose ternaries as input paths and convicted the string "are".
        if isinstance(node, ast.IfExp) and isinstance(node.test, ast.Compare) \
                and any(isinstance(x, ast.Name) and x.id in ("argv", "sys")
                        for x in ast.walk(node.test)):
            tail = node.orelse
            if isinstance(tail, (ast.Constant, ast.Call, ast.Name)):
                note(tail, "argv fallback")
        # argparse default, whether written as ap.add_argument(...) or a bare add_argument(...)
        if isinstance(node, ast.Call) and (getattr(node.func, "attr", "") or
                                           getattr(node.func, "id", "")) == "add_argument":
            for kw in node.keywords:
                if kw.arg == "default":
                    note(kw.value, "argparse default")
        # unconditional read: json.load(open(<PATH>)) / open(<PATH>)
        if isinstance(node, ast.Call) and (getattr(node.func, "attr", "") or
                                           getattr(node.func, "id", "")) in ("open", "load"):
            for a in node.args:
                if isinstance(a, ast.Call) and getattr(a.func, "attr", "") == "open" and a.args:
                    first = a.args[0]
                    if not (isinstance(first, ast.Name) and first.id == "sys"):
                        note(first, "unconditional open")
                elif isinstance(a, ast.Constant) and isinstance(a.value, str) \
                        and a.value.endswith(".json") and id(a) not in skip:
                    note(a, "literal path")
    return found, tree


def tracked_paths():
    out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z"], capture_output=True)
    return set(p.decode("utf-8", "replace") for p in out.stdout.split(b"\0") if p)


def lane_files(tracked):
    """Tracked tools only, bounded by git ls-files: a recursive walk here takes minutes on the venv,
    and a guard that never finishes is not a guard (the same reasoning as panel_font.guard)."""
    for rel in sorted(tracked):
        if not rel.endswith(".py") or "/.venv/" in rel or "/archive/" in rel:
            continue
        if os.path.basename(rel) == os.path.basename(__file__):
            continue                      # its own planted fakes quote the crime
        path = os.path.join(ROOT, rel)
        if os.path.islink(path) or not os.path.isfile(path):
            continue
        src = open(path, encoding="utf-8-sig", errors="replace").read()
        if any(m in src for m in LANE_MARKS):
            yield rel, path, src


def guard(verbose=False):
    """The standing scan: every default input of a fleet-evidence instrument must be a tracked file."""
    tracked = tracked_paths()
    hits, unparsable, checked = [], [], 0
    for rel, path, src in lane_files(tracked):
        try:
            found, _ = default_inputs(src, path)
        except SyntaxError as exc:
            # It is in the lane and we cannot read its intent. Say so rather than pass silently.
            unparsable.append("%s (%s)" % (rel, exc.msg))
            continue
        checked += 1
        for p, how in found:
            # git ls-files is always `/`-separated; os.path.relpath on Windows yields `\`.
            # Compare in git's alphabet so a tracked snapshot is never a false untracked
            # (measured josh-desktop 2026-12-08 on eye_readability_probe.json).
            relp = os.path.relpath(p, ROOT).replace("\\", "/")
            if verbose:
                print("  read  %-46s %-18s %s" % (rel, how, "tracked" if relp in tracked else "UNTRACKED"))
            if relp not in tracked:
                hits.append((rel, how, relp))
    # The positive duty: one shared resolver, and the snapshot it defaults to is itself tracked. If
    # PUBLISHED_JSON ever moves to scratch, every instrument following it goes stale together, silently.
    probe_src = open(os.path.join(HERE, PROBE), encoding="utf-8-sig", errors="replace").read()
    if "def load_fleet(" not in probe_src or "PUBLISHED_JSON" not in probe_src:
        hits.append((PROBE, "resolver", "load_fleet()/PUBLISHED_JSON missing"))
    snap = os.path.join(HERE, SNAPSHOT)
    snap_rel = os.path.relpath(snap, ROOT).replace("\\", "/")
    if snap_rel not in tracked:
        hits.append((snap_rel, "resolver", "the snapshot every instrument defaults to is untracked"))
    for u in unparsable:
        hits.append((u, "parse", "lane instrument cannot be parsed, so its default source is unknown"))
    if hits:
        print("evidence-source-guard: FAIL  %d site(s):" % len(hits))
        for rel, how, detail in hits[:12]:
            print("  - %s  [%s]  %s" % (rel, how, detail))
        return 1
    print("evidence-source-guard: PASS  %d fleet-evidence instrument(s) scanned; every default input "
          "is tracked (%s), resolver present" % (checked, snap_rel))
    return 0


def selftest():
    """Prove the guard refuses the shape that shipped, and stays out of the two shapes that did not:
    an instrument that only reads the tracked snapshot, and prose that merely names a scratch path."""
    msgs = []
    cases = [
        ("the shipped crime (argv fallback to scratch)",
         'import os\nROOT = "/r"\njs = sys.argv[1] if len(sys.argv) > 1 else os.path.join(\n'
         '    ROOT, "tmp", "eye4", "fleet_ev.json")\nsp = erp.load_fleet(js)["species"]\n', True),
        ("same crime via argparse",
         'import os\nROOT = "/r"\nadd_argument("--json", default=os.path.join(ROOT, "tmp", "eye4",\n'
         '    "fleet_ev.json"))\n', True),
        ("the fix: resolver with no default",
         'fleet = erp.load_fleet()\nsp = fleet["species"]\n', False),
        ("explicit candidate replay is legitimate",
         'import sys\nd = erp.load_fleet(sys.argv[1])\n', False),
        ("naming the path in a docstring is documentation",
         '"""This used to read tmp/eye4/fleet_ev.json, which is why this guard exists."""\n'
         'fleet = erp.load_fleet()\n', False),
        ("card prose listing evidence paths is not an input",
         'CARD = ["evidence: /tmp/opencode/oneoff/report.json", "see also docs/X.md"]\n'
         'fleet = erp.load_fleet()\n', False),
    ]
    for label, src, want in cases:
        try:
            found, _ = default_inputs(src, os.path.join(ROOT, "tools", "webgl", "pilot", "x.py"))
        except SyntaxError as exc:
            msgs.append("FAIL  %-46s unparsable (%s)" % (label, exc.msg))
            continue
        scratch = [p for p, _ in found if "tmp" in p.replace("\\", "/")]
        if want and scratch:
            msgs.append("PASS  %-46s convicted %s" % (label, os.path.basename(scratch[0])))
        elif want:
            msgs.append("FAIL  %-46s would ship unnoticed" % label)
        elif scratch:
            msgs.append("FAIL  %-46s false positive: %s" % (label, scratch[0]))
        else:
            msgs.append("PASS  %-46s clean" % label)
    print("evidence-source-guard selftest: " + " | ".join(msgs))
    return 1 if any(m.startswith("FAIL") for m in msgs) else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--selftest", action="store_true", help="prove the guard convicts the old shape")
    ap.add_argument("--verbose", action="store_true", help="print every default input it resolved")
    ap.add_argument("--guard", action="store_true", help="the standing scan (the default)")
    a = ap.parse_args()
    return selftest() if a.selftest else guard(a.verbose)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (BrokenPipeError, KeyboardInterrupt):
        sys.exit(1)
