#!/usr/bin/env python3
"""hub_text_integrity.py - report-only scan for two fault classes inside the hub's own prose pipeline.

WHY THIS EXISTS. Both classes shipped in front of the human on 2026-12-04 while `review_page --check` reported
nothing, and both were found in text I had written that round:

  1. WORD GLUE. A CURATED card body is a list of adjacent string literals, and the rendered page joins them with
     no space of its own. So a continuation line that ends on a bare word mangles the sentence:
     `"…are yours."` + `"I have not…"` served as `are yours.I have not`.
  2. UNRUNNABLE COMMANDS. A card told the human to run `python3 tools/webgl/pilot/eye_anchor_record_check.py`.
     That interpreter has no imaging library on this host, so the instruction fails on its first line with
     `ModuleNotFoundError: No module named 'PIL'` while `.venv/bin/python` on the same file exits 0.

THE THREE LAWS.
  1. A continuation line may end only in a space, an explicit `\n`, `/` or `-`, and only when the NEXT line is also
     a continuation (that last clause is what makes the rule safe: paths are split at `/` and hyphenated compounds
     at `-` on purpose, and a card's final line has nothing after it. An earlier draft of this law convicted four
     sites and three of them were correct text).
  2. Every command a card offers must resolve from the repo root, and the interpreter it names must be able to
     import every third-party module the target script needs.
  3. A markdown table row is ONE physical line. Measured 2026-12-05: my own record edits put hard newlines inside
     seven rows across `docs/APPROVALS.md`, `docs/stories/README.md`, `docs/stories/release-readiness.md` and
     `docs/HANDOFF.md`. That is how the roadmap sidebar lost `ROKU-03`: the plugin read a continuation line as a
     row, so the story rendered with an empty title and no status badge at all. A record that does not display is
     a record that lies, so the shape is now checked, not remembered.

SCOPE IS DELIBERATE, NOT AN OVERSIGHT. Evidence resolution and the "every verdict card needs an image" rule are
already blocking in `review_page.py --check` and are not re-implemented here. Row *widths* are report-only: 15
`APPROVALS` rows have always carried 3 cells in a 4-column table - 29 such rows repo-wide, measured 2026-12-05
after the broken rows were re-flowed - and a law that is born red only trains everyone to ignore red.

WIRED 2026-12-05. `APPROVALS` row 73 (the human's word, same walk as V-62) put this file's `--selftest` in the
QUICK stages of `check_all.py`, so all three laws run on every suite pass instead of on my memory. To re-run
by hand:

    .venv/bin/python tools/hub_text_integrity.py            # scan the hub and the docs as they stand
    .venv/bin/python tools/hub_text_integrity.py --selftest  # prove the scanner bites

Exit 0 means no site convicted; exit 1 names every site. `--selftest` exits 1 if a planted fake is missed.
"""
import argparse
import io
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
HUB = os.path.join(REPO, "tools", "review_page.py")
DOCS = os.path.join(REPO, "docs")

# what a continuation line may end in before the join is safe (see the docstring's law)
SAFE_ENDS = (" ", "\\n", "/", "-")
THIRD_PARTY = ("PIL", "numpy", "scipy")
CMD_RE = re.compile(r"`(\.venv/bin/python|python3|python)\s+(\S+?\.py)")


def _is_cont(line):
    """A line that is one string literal inside a CURATED tuple or a VERIFY dict."""
    b = line.rstrip("\n")
    return (b.startswith('     "') or b.startswith('      "')) and b.endswith('"')


def _is_literal(line):
    """An open literal, or a field's closing one (which ends in a comma).

    A comma closes a field, so a bare word at the end of a comma-less literal glues onto the next
    literal whether that one closes the field or not. `scan_glue` used to require the RIGHT-hand
    line to be an open literal, which made every glue site in front of a field boundary invisible
    - exactly the shape the wrap-proof card emitter writes, where only the last literal carries a
    comma. The left-hand line still has to be comma-less, because that is what makes it a join.
    """
    b = line.rstrip("\n")
    closed = (b.startswith('     "') or b.startswith('      "')) and b.endswith('",')
    return _is_cont(b) or closed


def _body(line):
    b = line.rstrip("\n").rstrip()
    if b.endswith(","):
        b = b[:-1]
    return b[b.index('"') + 1:-1]


def scan_glue(text):
    """Sites where a continuation line would glue onto the next one in the rendered page."""
    lines = text.split("\n")
    hits = []
    for i, line in enumerate(lines):
        if not _is_cont(line):
            continue
        if i + 1 >= len(lines) or not _is_literal(lines[i + 1]):
            continue                      # nothing follows: a card's last line is not a join
        body = _body(line)
        if not body or body.endswith(SAFE_ENDS):
            continue
        hits.append((i + 1, body[-42:], _body(lines[i + 1])[:28]))
    return hits


def _resolve(script):
    """The hub writes `pilot/x.py` for tools/webgl/pilot/x.py, the form the gate docs use."""
    cands = [script] if script.startswith("tools/") else []
    cands += [os.path.join("tools", "webgl", script),
              os.path.join("tools", "webgl", "pilot", os.path.basename(script)),
              os.path.join("tools", "webgl", script)]
    for c in cands:
        if os.path.exists(os.path.join(REPO, c)):
            return c
    return None


def _interp_exe(interpreter):
    """Resolve a hub-quoted interpreter to a real executable path.

    Hub cards quote ``.venv/bin/python`` (POSIX). On Windows the same venv lives
    at ``.venv/Scripts/python.exe`` (same layout deploy_roku._venv_python uses).
    Falling through to the literal POSIX path would false-convict every card
    command on a healthy Windows checkout.
    """
    if not interpreter.startswith(".venv"):
        return interpreter
    if os.name == "nt":
        win = os.path.join(REPO, ".venv", "Scripts", "python.exe")
        if os.path.isfile(win):
            return win
    return os.path.join(REPO, interpreter)


def _missing_modules(interpreter, cache={}):
    """Which imaging/numeric modules this interpreter cannot import (probed once per interpreter)."""
    if interpreter not in cache:
        miss = []
        exe = _interp_exe(interpreter)
        for mod in THIRD_PARTY:
            try:
                r = subprocess.run([exe, "-c", "import %s" % mod], capture_output=True, text=True, cwd=REPO)
            except OSError:
                miss.extend(THIRD_PARTY)    # the interpreter itself is absent: nothing can run
                break
            if r.returncode:
                miss.append(mod)
        cache[interpreter] = miss
    return cache[interpreter]


def scan_commands(text):
    """Commands the hub offers the human that cannot run: bad path, or an interpreter missing a dependency."""
    hits = []
    seen = set()
    for interp, script in CMD_RE.findall(text):
        if (interp, script) in seen:
            continue
        seen.add((interp, script))
        rel = _resolve(script)
        if rel is None:
            hits.append((interp, script, "path does not resolve from the repo root"))
            continue
        need = set(re.findall(r"^\s*(?:import|from)\s+(%s)" % "|".join(THIRD_PARTY),
                              io.open(os.path.join(REPO, rel), encoding="utf-8").read(), re.M))
        lack = sorted(need & set(_missing_modules(interp)))
        if lack:
            hits.append((interp, script, "%s not importable under %s" % (",".join(lack), interp)))
    return sorted(hits), len(seen)


def _docs_markdown():
    """Every markdown file under docs/, fences and all, as (relative path, text).

    Keys are always `/`-separated so selftest and callers can look up
    ``docs/stories/README.md`` on Windows too (os.path.relpath yields ``\\``
    there; measured KeyError on josh-desktop 2026-12-08).
    """
    out = []
    for root, dirs, files in os.walk(DOCS):
        dirs[:] = [d for d in sorted(dirs) if not d.startswith(".")]
        for name in sorted(files):
            if name.endswith(".md"):
                fp = os.path.join(root, name)
                out.append((os.path.relpath(fp, REPO).replace("\\", "/"),
                            io.open(fp, encoding="utf-8").read()))
    return out


def _whole_row(s):
    return s.startswith("|") and s.rstrip().endswith("|") and s.count("|") >= 2


def scan_rows(text):
    """Law 3: a table row must end where it began. Convicts only inside a table block.

    The neighbour test is the whole design. A line like `|lag|>=5 convicts, so the reading is...` in
    DECISION-LOG opens on absolute-value bars, so it starts with `|` and does not end with one. A rule
    that looked only at the line itself would convict correct prose; a real row is flanked by rows, and
    selftest uses that very line as its clean control.
    """
    lines = text.split("\n")
    hits, infence = [], False
    for n, line in enumerate(lines, 1):
        if line.lstrip().startswith("```"):
            infence = not infence
            continue
        if infence or not line.startswith("|") or line.rstrip().endswith("|"):
            continue
        if (n > 1 and _whole_row(lines[n - 2])) or (n < len(lines) and _whole_row(lines[n - 1])):
            hits.append((n, line.strip()[:64]))
    return hits


def row_width_drift(text):
    """Report-only: rows whose cell count differs from the header of their own table.

    Kept out of the verdict on purpose - 15 APPROVALS rows have always carried 3 cells in a 4-column
    table, and a law that is born red only trains everyone to ignore red.
    """
    lines = text.split("\n")
    bad, i = 0, 0
    while i < len(lines) - 1:
        sep = lines[i + 1].replace("|", "").replace(" ", "")
        if _whole_row(lines[i]) and sep and set(sep) <= set("-:") and lines[i + 1].count("-") > 2:
            ncol = len(lines[i].split("|")) - 2
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                if len(lines[j].split("|")) - 2 != ncol:
                    bad += 1
                j += 1
            i = j
        else:
            i += 1
    return bad



def run(out=sys.stdout):
    text = io.open(HUB, encoding="utf-8").read()
    glue = scan_glue(text)
    cmds, n_cmds = scan_commands(text)
    rows, widths, n_files = [], 0, 0
    for rel, body_md in _docs_markdown():
        n_files += 1
        widths += row_width_drift(body_md)
        rows += [(rel, n, snip) for n, snip in scan_rows(body_md)]
    for n, cur, nxt in glue:
        print("GLUE       line %d  ...%s  ||  %s..." % (n, cur, nxt), file=out)
    for interp, script, why in cmds:
        print("COMMAND    %s %s  ->  %s" % (interp, script, why), file=out)
    for rel, n, snip in rows:
        print("ROW        %s:%d  opens a row, never closes it: %s..." % (rel, n, snip), file=out)
    print("HUB-TEXT-INTEGRITY %s (%d continuation lines scanned, %d command(s) offered, %d doc file(s) "
          "checked for row shape, %d row(s) off their header width - report only)"
          % ("FAIL" if (glue or cmds or rows) else "OK",
             len([1 for l in text.split(chr(10)) if _is_cont(l)]), n_cmds, n_files, widths),
          file=out)
    return 1 if (glue or cmds or rows) else 0


def _plant_boundary_glue(text):
    """Take a real literal pair that joins right before a field boundary and delete its space.

    This is the shape the wrap-proof card emitter writes: every emitted line is a complete literal
    and only the last one carries the comma, so a glue site can sit in front of a field boundary.
    The old `scan_glue` skipped those because it demanded the right-hand line be an open literal.
    """
    lines = text.split("\n")
    for i in range(len(lines) - 1):
        if not _is_cont(lines[i]) or not lines[i + 1].endswith('",'):
            continue
        left, right = _body(lines[i]), _body(lines[i + 1])
        if not left.endswith(" "):
            continue                      # nothing to remove: not a live join
        if not re.search(r"[.A-Za-z0-9]$", left.rstrip()) or not re.match(r"[A-Za-z]", right):
            continue                      # ends on / or -, or the next part opens a newline: no glue
        planted = lines[i][:-2] + '"'      # drop the space that currently makes the join safe
        return lines[:i] + [planted, lines[i + 1]] + lines[i + 2:], i + 1
    raise SystemExit("selftest: no literal pair ends a field - fix the boundary control, not the scanner")


def _plant_row_break(text):
    """Take a real, well-formed table row and break it across two physical lines.

    This is exactly what my own record edits did on 2026-12-05: a hard newline inside a row, which is how the
    roadmap sidebar lost the ROKU-03 row - the plugin read the continuation as a row and rendered the story
    with no title and no status at all.
    """
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if not _whole_row(line) or len(line) < 120:
            continue
        for k in range(60, len(line) - 10):
            if line[k] != " " or line[k - 1] in "| " or line[k + 1] == "|":
                continue
            head, tail = line[:k], line[k:]
            if head.endswith("|"):
                continue
            return lines[:i] + [head, "  " + tail.strip()] + lines[i + 1:], i + 1
    raise SystemExit("selftest: no row is long enough to break - fix the control, not the scanner")


def selftest():
    """Plant one fake per law in a throwaway copy and require the scan to convict, then prove the real hub clean.

    An instrument that has never been shown to bite is decoration: `review_page --check` passed all of the 2026-12-04
    defects, so a green run here means nothing until a known-bad file reddens it.
    """
    real = io.open(HUB, encoding="utf-8").read()
    bad_glue = real.replace('     "one stage guards both the record and the checker. A plain run would need a second line for no gain.\\n\\n"',
                            '     "one stage guards both the record and the checker. A plain run would need a second line for no gain"\n'
                            '     "and that is the whole point.\\n\\n"', 1)
    if bad_glue == real:
        raise SystemExit("selftest: glue control anchor is stale - fix the control, not the scanner")
    bad_cmd = real.replace(".venv/bin/python tools/webgl/pilot/eye_anchor_record_check.py",
                           "python3 tools/webgl/pilot/eye_anchor_record_check.py", 1)
    if bad_cmd == real:
        raise SystemExit("selftest: command control anchor is stale - fix the control, not the scanner")
    bad_boundary, b_line = _plant_boundary_glue(real)

    bad = 0
    g = scan_glue(bad_glue)
    print("  PLANTED a continuation line ending on a bare word      -> %s"
          % ("caught at line %d" % g[0][0] if g else "MISSED - scanner is decorative"))
    bad += 0 if g else 1
    gb = scan_glue("\n".join(bad_boundary))
    print("  PLANTED a join that loses its space at a field boundary -> %s"
          % ("caught at line %d" % gb[0][0] if gb
             else "MISSED - the emitter's own shape escapes the scanner (planted line %d)" % b_line))
    bad += 0 if gb else 1
    c, _ = scan_commands(bad_cmd)
    hit = [x for x in c if "PIL" in x[2] or "importable" in x[2]]
    print("  PLANTED an offered command using plain python3         -> %s"
          % ("caught: %s" % hit[0][2] if hit else "MISSED - scanner is decorative"))
    bad += 0 if hit else 1
    missing = scan_glue(real)
    print("  CONTROL the hub as committed                            -> %s"
          % ("clean" if not missing else "convicted %d site(s): %s" % (len(missing), missing[0])))
    bad += 0 if not missing else 1
    ok, _ = scan_commands(real)
    # ok[0] is a 3-tuple; bare % ok[0] is a TypeError (measured cloud witness 2026-12-08).
    print("  CONTROL every command the hub offers                   -> %s"
          % ("clean" if not ok else "convicted: %s" % (ok[0],)))
    bad += 0 if not ok else 1
    docs = _docs_markdown()
    bad_row, r_line = _plant_row_break(dict(docs)["docs/stories/README.md"])
    r = scan_rows("\n".join(bad_row))
    print("  PLANTED a table row broken across two lines            -> %s"
          % ("caught at line %d" % r[0][0] if r
             else "MISSED - the sidebar would lose that row and nothing would say so (planted line %d)" % r_line))
    bad += 0 if r else 1
    clean_rows = [(rel, hit) for rel, body in docs for hit in scan_rows(body)]
    print("  CONTROL every markdown row in docs/                     -> %s"
          % ("clean (%d files)" % len(docs) if not clean_rows
             else "convicted: %s" % (clean_rows[0],)))
    bad += 0 if not clean_rows else 1
    bars = scan_rows("prose above\n|lag|>=5 convicts, so the reading is neither exoneration nor fault\nprose below")
    print("  CONTROL an absolute-value line that opens on a bar      -> %s"
          % ("not convicted" if not bars else "FALSE POSITIVE: %s" % (bars[0],)))
    bad += 0 if not bars else 1
    print("hub-text-integrity selftest: %s" % ("PASS" if not bad else "FAIL (%d)" % bad))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description="Report-only hub text-integrity scan.")
    ap.add_argument("--selftest", action="store_true", help="plant fakes in a throwaway copy and require a conviction")
    sys.exit(selftest() if ap.parse_args().selftest else run())


if __name__ == "__main__":
    main()
