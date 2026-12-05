#!/usr/bin/env python3
"""Stalled-lane gate (coord protocol v2.4): does every in-flight row say what happens next?

The 2026-12-04 round ended twice on a stated intent -- "doing that now" -- and then stopped, with
nothing in the repo that could tell the human the difference between a lane that had run out of
road and a lane whose agent had simply lost the thread. `handoff_check.py` already proves a day that
landed commits was written up; nothing proved that a row which CLAIMS to be in flight has an action.
So the rule stops being prose: an in-flight row must name its next action, and a row that names a
command must keep moving.

    .venv/bin/python tools/webgl/coord/stalled_lane_check.py
    .venv/bin/python tools/webgl/coord/stalled_lane_check.py --limit-hours 12 --selftest

Two rules, and they are deliberately different in strength.

**`NEXT:` is a hard rule with no time limit.** An in-flight row whose text carries no `NEXT:` fails,
instantly and always. That is the exact defect the round produced: work in flight, no stated next
action. It is a string test, so it cannot disagree with itself.

**Age only convicts a lane that said it was running.** A `NEXT:` that OPENS by naming a human word (the
phrase `human word` in its first clause) is BLOCKED and never ages out: a lane waiting on a verdict is
not a stalled lane, and overnight silence is what a waiting room looks like. A `NEXT:` naming a command
is RUNNING, and it fails past `--limit-hours` (default 26, generous by design). Movement means the newest
commit that touched any path the row itself cites, or the board, or this lineage's journal.

Known limits, on purpose. (1) Git cannot attribute a commit to a slot -- `handoff_check.py` measures
0 of 12 subjects naming a slot -- so a foreign row can supply this row's movement evidence if it
cites the same file; the floor it enforces is "the board moved", not "this slot moved". (2) Only rows
claimed by `--lineage` (default `A-opencode`) can fail; every other lineage is printed as ADVISORY
and cannot redden another slot's suite, because a claim marker is a courtesy, not a lock. (3) A
command `NEXT:` whose command is a long human-paced build still ages out; raise `--limit-hours` or
restate the row as BLOCKED with the word it waits for. (4) The path regex reads cited paths as text:
a row citing a file that no longer exists contributes no evidence and so fails as stalled, which is
the right answer for a row pointing at a deleted artifact.

Report-only: it writes nothing, edits nothing, and cannot change what any other gate judges.
"""
import argparse
import os
import re
import subprocess
import sys

COORD = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(COORD, "..", "..", ".."))
BLOCK_PHRASE = "human word"
ROW_START = re.compile(r"^- \[( |~|x)\]")
CLAIM = re.compile(r"\[~([^\]]+)\]")
CITED_PATH = re.compile(r"[\w./-]+\.(?:png|py|js|json|md|blend|glb|zip)")
NEXT_MARK = "NEXT:"
# How far into a NEXT clause the BLOCKED phrase may appear and still mean "this lane waits on a verdict".
# Measured: every real blocked row on the 2026-12-04 board opens with the words it awaits inside 40 chars,
# while running rows mention owed words only after their command.
ACTION_WINDOW = 72


def parse_board(path):
    """-> list of (state, header, body). A row is a `- [s]` line plus every following two-space line."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    i = 0
    while i < len(lines):
        m = ROW_START.match(lines[i])
        if not m:
            i += 1
            continue
        header, body = lines[i], []
        i += 1
        while i < len(lines) and lines[i].startswith("  "):
            body.append(lines[i])
            i += 1
        rows.append((m.group(1), header, "\n".join(body)))
    return rows


def claim_of(header):
    m = CLAIM.search(header)
    return m.group(1) if m else ""


def next_text(row_body, header):
    """The text after the first literal `NEXT:` in the row, or None."""
    text = header + "\n" + row_body
    i = text.find(NEXT_MARK)
    if i < 0:
        return None
    return text[i + len(NEXT_MARK):].strip()


def next_action(text):
    """The ACTION CLAUSE: the first ACTION_WINDOW characters of the NEXT text, whitespace collapsed.

    Blocking is decided on this window alone, because a running lane's row legitimately goes on to list
    other people's outstanding words ("still owed: the deploy word"), and a substring test over the
    whole row turned that into a permanent age exemption -- measured on the 2026-12-04 board, where the
    in-flight row names a command and mentions owed words four lines later.
    """
    return " ".join(text.split())[:ACTION_WINDOW]


def git_epoch(path):
    """Commit epoch for the last change to `path`, or None."""
    p = subprocess.run(["git", "-C", REPO, "log", "-1", "--format=%ct", "--", path],
                       capture_output=True, text=True)
    out = p.stdout.strip().splitlines()
    if out and out[0].strip().isdigit():
        return int(out[0].strip())
    return None


def resolve_cited(token):
    """A cited path token -> a repo-relative path that exists, or None.

    `pilot/...` is relative to `tools/webgl/`, the way the pilot scripts write it; anything else is
    repo-relative.
    """
    token = token.lstrip("./")
    cands = [os.path.join("tools", "webgl", token)] if token.startswith("pilot/") else [token]
    for c in cands:
        if os.path.exists(os.path.join(REPO, c)):
            return c
    return None


def movement_epoch(row, repo, lineage):
    """Newest commit epoch behind a row: any path it cites, the board, or this lineage's journal."""
    header, body = row
    epochs = []
    for token in set(CITED_PATH.findall(header + "\n" + body)):
        path = resolve_cited(token)
        if path:
            e = git_epoch(path)
            if e:
                epochs.append(e)
    for e in (git_epoch(os.path.relpath(os.path.join(COORD, "BOARD.md"), REPO)), journal_of(lineage)):
        if e:
            epochs.append(e)
    return max(epochs) if epochs else None


def journal_of(lineage):
    """This lineage's journal epoch, or None. `A-opencode` keeps the older plain name `opencode.md`."""
    stem = lineage.lower()
    if stem.startswith("a-"):
        stem = stem[2:]
    return git_epoch(os.path.join("tools", "webgl", "coord", stem + ".md"))


def short(header):
    """Row header with its checkbox and claim marker stripped, to 60 columns -- the label a human
    scans. Both were already printed as their own fields, so leaving them in just pushed the part
    that matters off the end of the line."""
    text = ROW_START.sub("", header).strip()
    text = re.sub(r"^\[[^\]]+\]\s*", "", text)
    return text.lstrip("*").strip()[:60]


def evaluate(rows, lineage, now, limit, movement):
    """-> (lines, n_pass, n_fail, n_inflight, n_advisory). `movement` is the evidence callable."""
    lines, n_pass = [], 0
    n_fail = n_flight = n_adv = 0
    for state, header, body in rows:
        if state != "~":
            continue
        n_flight += 1
        claim = claim_of(header)
        mine = claim.lower() == lineage.lower()
        nt = next_text(body, header)
        blocked = nt is not None and BLOCK_PHRASE in next_action(nt).lower()
        age = None
        verdict, why = "FAIL", "no NEXT action"
        if nt:
            if blocked:
                verdict, why = "PASS", "BLOCKED"
            else:
                epoch = movement((header, body), REPO, claim or lineage)
                if epoch is None:
                    verdict, why = "FAIL", "no movement evidence"
                else:
                    age = round((now - epoch) / 3600.0, 1)
                    if age > limit:
                        verdict, why = "FAIL", "stalled %sh" % age
                    else:
                        verdict, why = "PASS", "RUNNING %sh" % age
        if not mine:
            n_adv += 1
            suffix = "" if verdict == "PASS" else " (not this lineage)"
            label = why if verdict == "PASS" or age is None else "RUNNING %sh" % age
            lines.append("ADVISORY %s | %s | %s%s" % (claim or "-", short(header), label, suffix))
            continue
        if verdict == "PASS":
            n_pass += 1
        else:
            n_fail += 1
        lines.append("%-5s %s | %s | %s" % (verdict, claim or "-", short(header), why))
    return lines, n_pass, n_fail, n_flight, n_adv


def run_check(board, lineage, limit, now, movement, out=sys.stdout):
    lines, n_pass, n_fail, n_flight, n_adv = evaluate(parse_board(board), lineage, now, limit, movement)
    for ln in lines:
        print(ln, file=out)
    print("stalled-lane check: %d pass, %d fail (%d in flight, %d advisory)"
          % (n_pass, n_fail, n_flight, n_adv), file=out)
    out.flush()
    return n_fail


def selftest(out=sys.stdout):
    """Six planted rows: the two things that must convict, and the four that must not.

    No case touches git: the evidence callable is a stub, so ages are exact and the run cannot drift
    with the real repo's history.
    """
    import tempfile
    now = 1_800_000_000
    stale = 40.0
    fresh = 3.0
    real = "tools/webgl/coord/handoff_check.py"
    cases = [
        ("fresh RUNNING cites a real file",
         "- [~][~A-opencode] **LANE A1.** Cites `%s`\n  NEXT: `.venv/bin/python %s`\n" % (real, real),
         fresh, "PASS", 1, 0),
        ("stale RUNNING",
         "- [~][~A-opencode] **LANE A2.** Cites `%s`\n  NEXT: `.venv/bin/python %s`\n" % (real, real),
         stale, "FAIL", 0, 0),
        ("stale BLOCKED on a human word",
         "- [~][~A-opencode] **LANE A3.**\n  NEXT: human word on V-61 (A/B/C)\n",
         stale, "PASS", 1, 0),
        ("RUNNING command that only LATER mentions owed human words (the 2026-12-04 fault)",
         "- [~][~A-opencode] **LANE A6.** Cites `%s`\n  NEXT: `.venv/bin/python %s` for the three species,\n"
         "  then report. Still owed by the human: the V-61 route word and the deploy word.\n" % (real, real),
         stale, "FAIL", 0, 0),
        ("RUNNING with no NEXT at all",
         "- [~][~A-opencode] **LANE A4.** Cites `%s`\n  did the work, wrote it up.\n" % real,
         fresh, "FAIL", 0, 0),
        ("a done row with no NEXT is not a lane",
         "- [x][~A-opencode] **LANE A5.** Cites `%s`\n  finished.\n" % real,
         fresh, "SKIP", 0, 0),
        ("a foreign lineage is advisory only",
         "- [~][~B] **LANE B1.** Cites `%s`\n  running something.\n" % real,
         stale, "ADVISORY", 0, 0),
    ]
    fails = 0
    for name, text, hours, want, want_pass, want_fail in cases:
        with tempfile.TemporaryDirectory() as td:
            board = os.path.join(td, "BOARD.md")
            with open(board, "w", encoding="utf-8") as fh:
                fh.write(text)
            stub = lambda row, repo, lin: now - int(hours * 3600)
            lines, n_pass, n_fail, n_flight, n_adv = evaluate(parse_board(board), "A-opencode", now,
                                                             26.0, stub)
            joined = "\n".join(lines)
            bad = []
            if want == "SKIP":
                if n_flight or lines:
                    bad.append("evaluated a closed row: %r" % joined)
            elif want == "ADVISORY":
                if not joined.startswith("ADVISORY") or n_fail:
                    bad.append("foreign row convicted: %r fails=%d" % (joined, n_fail))
            elif want == "PASS":
                if not joined.startswith("PASS") or n_fail != want_fail or n_pass != want_pass:
                    bad.append("expected PASS, got %r (%d/%d)" % (joined, n_pass, n_fail))
            elif not joined.startswith("FAIL") or n_fail != 1:
                bad.append("expected FAIL, got %r (%d/%d)" % (joined, n_pass, n_fail))
            reason = joined.split("|")[-1].strip() if joined else ""
            if want == "FAIL":
                want_reason = "no NEXT action" if "no NEXT" in name else "stalled %sh" % hours
                if want_reason not in reason:
                    bad.append("wrong reason %r, wanted %r" % (reason, want_reason))
            print("%-4s %s%s" % ("ok" if not bad else "FAIL", name, "" if not bad else " -> " + "; ".join(bad)),
                  file=out)
            fails += len(bad)
    print("SELFTEST stalled_lane_check: %d fail" % fails, file=out)
    out.flush()
    return fails


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lineage", default="A-opencode", help="the slot whose rows this run may convict")
    ap.add_argument("--board", default=os.path.join(COORD, "BOARD.md"))
    ap.add_argument("--limit-hours", type=float, default=26.0)
    ap.add_argument("--now", type=int, default=None, help="unix seconds, for fixtures")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        return 1 if selftest() else 0
    import time
    return 1 if run_check(a.board, a.lineage, a.limit_hours, a.now or int(time.time()),
                          movement_epoch) else 0


if __name__ == "__main__":
    sys.exit(main())
