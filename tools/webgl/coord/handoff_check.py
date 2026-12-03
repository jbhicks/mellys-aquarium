#!/usr/bin/env python3
"""Handoff gate (coord protocol v2.3, INCIDENTS #11): did a landing day write a journal line?

The 2026-12-02 batch put +5,750 lines on `main` between 07:23 and 07:52 with no section 6 handoff
entry. B's journal's last line was 06:08, so the record said the lane was idle while it landed five
thousand lines. Nothing in the repo could answer "is further work gated by human review?" without a
chat transcript. So the rule stops being prose: work that lands with no handoff line is not mergeable,
and the duty holder sends it back for the line.

Why the check keys on DAYS and not on authors. Commit subjects here carry story ids (`(HUB-PLAIN-1)`),
and every commit is authored by the same person, so git cannot tell you which slot landed a change:
measured on the last 12 commits, 0 of 12 name a slot. The journal is the only place a slot signs its
work, which is exactly why the journal line is the gate. So the check is: every day that lands commits
must appear in at least one coord journal, or it landed blind.

    .venv/bin/python tools/webgl/coord/handoff_check.py --since 2026-12-01
    .venv/bin/python tools/webgl/coord/handoff_check.py --range 46df0f2..97ef397   # the batch, guilty
    .venv/bin/python tools/webgl/coord/handoff_check.py --selftest

Known limit, on purpose: the gate is per DAY, so one slot's line clears a silent batch from another
slot on the same day (measured: `46df0f2..97ef397`, B's 5,750-line batch, passes now that A has written
today's line). Git cannot attribute a commit to a slot, so an finer rule would be a guess. The floor it
does enforce is the one that failed: nobody wrote anything at all about a day that landed thousands of
lines. A duty holder who sees a foreign batch with no journal entry records it in their own journal as
`re: <slot>` (README section 6 allows exactly that) rather than editing someone else's.
"""
import argparse
import os
import re
import subprocess
import sys
import tempfile

COORD = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(COORD, "..", "..", ".."))
NOT_JOURNALS = {"README.md", "BOARD.md", "INCIDENTS.md", "TEMPLATE.md"}
# A slot signs `<slot>-<name>` (README section 1). The lowercase second word matters: without it
# the story ids in subjects (`V-40`, `HUB-PLAIN-1`) read as slot names, and the tool printed a
# confident wrong attribution - the exact class of defect the sign-off standard is about.
SLOT_IN_SUBJECT = re.compile(r"\(([A-Z]-[a-z][A-Za-z0-9]*)\)")


def journals():
    """journal stem -> path. Every coord markdown file that is not the protocol, the board, the
    incident log or the template is some slot's journal. Slot letters come from `<slot>-<name>.md`,
    but slot A's lineage keeps the older plain names (`kilo.md`, `opencode.md`), and a day recorded in
    one of those is still a recorded day -- an early version of this gate scanned only the lettered
    files and convicted slot A for a handoff line it had just written."""
    out = {}
    for name in sorted(os.listdir(COORD)):
        if name.endswith(".md") and name not in NOT_JOURNALS:
            out[name[:-3].lower()] = os.path.join(COORD, name)
    return out


def git(*args):
    return subprocess.run(["git", "-C", REPO] + list(args), capture_output=True, text=True).stdout


def commits(rng=None, since=None):
    fmt = "%h\x1f%ad\x1f%s"
    args = ["log", "--format=" + fmt, "--date=short"]
    if rng:
        args.append(rng)
    elif since:
        args += ["--since=%s 00:00" % since]
    else:
        args += ["-30"]
    out = []
    for line in git(*args).splitlines():
        if line.strip():
            h, date, subject = line.split("\x1f", 2)
            out.append((h, date, subject))
    return out


def days_with_entries(jmap):
    """Every date any journal mentions, mapped to the slot that mentioned it first."""
    seen = {}
    for slot, path in jmap.items():
        for line in open(path, encoding="utf-8", errors="replace"):
            for date in re.findall(r"\d{4}-\d{2}-\d{2}", line):
                seen.setdefault(date, []).append(slot)
    return seen


def check(items, entries):
    """-> list of landing days with no journal entry. Merge/integration commits still count: someone
    pushed them, and a merge with no journal line is precisely the 2026-12-02 shape."""
    by_day = {}
    for h, date, subject in items:
        rec = by_day.setdefault(date, {"n": 0, "slots": set(), "sample": subject})
        rec["n"] += 1
        m = SLOT_IN_SUBJECT.search(subject)
        if m:
            rec["slots"].add(m.group(1))
    return [(d, r["n"], sorted(r["slots"]), r["sample"]) for d, r in sorted(by_day.items())
            if d not in entries]


def selftest(jmap, entries):
    """It must convict a planted fault, or it is decoration."""
    guilty = [("deadbeef", "2099-01-01", "feat(REEF-99): planted batch, no journal line")]
    if len(check(guilty, entries)) != 1:
        return "FAIL  negative control did not convict a journal-less landing day"
    with tempfile.NamedTemporaryFile("w", suffix="-note.md", delete=False) as fh:
        fh.write("## 2099-01-02 07:00 — handoff: lane done, next is REL-03 preflight\n")
        jmap2 = dict(jmap)
        jmap2["z"] = fh.name
    ok = check([("cafe123", "2099-01-02", "feat(REEF-98): planted batch with a handoff line")],
               days_with_entries(jmap2))
    if ok:
        return "FAIL  positive control convicted: %r" % (ok,)
    return ("PASS  a journal-less landing day convicts, and a dated handoff line clears; "
            "the gate is not one-way")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--range", dest="rng", help="git rev range, e.g. 46df0f2..97ef397")
    ap.add_argument("--since", help="YYYY-MM-DD")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    jmap = journals()
    if not jmap:
        sys.exit("no slot journals in %s - the gate has nothing to measure" % COORD)
    entries = days_with_entries(jmap)
    items = commits(a.rng, a.since)
    if not items:
        print("handoff: nothing in range, nothing to check")
        return 0
    bad = check(items, entries)
    days = len({d for _, d, _ in items})
    print("handoff check: %d commit(s) over %d day(s); journals %s"
          % (len(items), days, ", ".join(sorted(s.upper() for s in jmap))))
    for date, n, slots, sample in bad:
        print("  NO HANDOFF LINE  %s  %d commit(s)%s  e.g. %s"
              % (date, n, (" named " + ",".join(slots)) if slots else "  (git names no slot)",
                 sample[:56]))
    if a.selftest:
        print("selftest-handoff: %s" % selftest(jmap, entries))
    print("handoff: %s (%d landing day(s) unrecorded)" % ("FAIL" if bad else "PASS", len(bad)))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
