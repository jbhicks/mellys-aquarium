#!/usr/bin/env python3
"""card_number_audit.py - prove every number a hub card quotes appears in the evidence it cites.

WHY. The measured-numbers law (AGENTS.md, 2026-11-29) says a card may quote only script-measured values. Until 2026-12-06
the only enforcement was me copying the right run into the right line. Then a served-page grep caught a card still
quoting an earlier session's geometry after the authoritative run had moved, because one number in one wrapped source
line was missed by an editing script that had aborted halfway through. `review_page.py --check` cannot see that: the prose
bar scores English, not agreement with evidence.

METHOD. Take every bare number out of the card (after stripping dates, versions, paths and code spans, which are
identifiers rather than measurements) and require it to appear as a number in the cited evidence. Numeric comparison, not
string: a log writes 69.0 where the card writes 69. Honest rounding and unit changes (402 for 401.8; "12 percent" for a
measured 0.12) PASS and are PRINTED, never absorbed - a reader must see that the card restated something.

This is REPORT-ONLY, like the other law instruments (`plane_edge_trace.py`, `shadow_depth_audit.py`, `bg_sheet_facts.py`,
`plane_edge_trace.py --cost-ab`): wiring a new gate into the suite is a human word (hub V-67 is exactly that question).

usage (from the repo root; it reads tools/review_page.py):
    .venv/bin/python tools/webgl/pilot/card_number_audit.py --sweep
    .venv/bin/python tools/webgl/pilot/card_number_audit.py --selftest
    .venv/bin/python tools/webgl/pilot/card_number_audit.py fish-shadow-depth-69 \
        tools/webgl/shots/V69/shadow_audit.log tools/webgl/pilot/fixtures/shadow_geom_v1.txt

Exit codes: 0 when every checked card is clean, 1 when any card quotes a number its own evidence does not contain. A
card that cites only images reports N/A and does NOT count as clean (the dead-instrument law). `--selftest` plants two
numbers that are not in its own evidence file and requires the sweep to catch both: a checker that cannot say FAIL is
the same dead instrument in a different costume.
"""
import argparse
import importlib.util
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
_RP = os.path.join(REPO, "tools", "review_page.py")
spec = importlib.util.spec_from_file_location("rp", _RP)
rp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rp)

STRIP = [
    (r"`[^`]*`", " "),                      # a command line is a recipe, not a measurement
    (r"\b\d{4}-\d{2}-\d{2}\b", " "),        # dates
    (r"\b(19|20)\d{2}\b", " "),             # bare years ("the 2026 figure")
    (r"\bv?\d+\.\d+\.\d+\b", " "),          # version strings (v0.25.47)
    (r"\b(?=[0-9a-f]{6,}\b)[0-9a-f]*[a-f][0-9a-f]*\b", " "),  # hex-ish hashes (md5/git): a letter marks them (measured 2026-12-08)
    (r"\b0x[0-9a-fA-F]+\b", " "),           # hex literals (uTop 0x8630f0)
    (r"\bmd5\b", " "),                      # the word itself carries a phantom "5"
    (r"[\w/.-]+\.(?:png|jpg|json|py|txt|log|md|js|brs|glb|gltf)\b", " "),   # paths and filenames
    (r"https?://\S+", " "),
]

TEXTY = (".log", ".txt", ".json", ".md", ".csv")
IMGY = ("png", "jpg", "jpeg", "gif", "webp")


def match(card_val, have_vals, shown):
    """True if a card number is the evidence number, or an honest restatement of it.

    Rounding and unit changes are reported, not hidden: 'at 402 faces' quoting a measured 401.8 is fine prose, and '402'
    with no measurement nearby at all is not - those two cases must not print the same way.
    """
    if card_val in have_vals:
        return True
    # Only >= 1 may be "rounded": a candidate of 0 would otherwise sit within 0.5 of every opacity and luma in the
    # file, which is how a checker starts passing things it never measured.
    if card_val >= 1:
        # Same-unit roundings FIRST, then the percent/opacity restatements. The old single loop returned whatever the
        # set happened to yield first, and `have_vals` is an unordered set, so a card figure of 40.2 luma was reported
        # as `<- 0.406` (a saturation, via the x100 branch) when the same cited record also held 40.18. The claim was
        # still attested, but the report proved the wrong thing, which is exactly the ambiguity this file exists to
        # remove. Closest match wins; the unit branch is the fallback, and it says so in the printed pair.
        near = [h for h in have_vals if abs(h - card_val) <= 0.5]
        if near:
            shown.append((card_val, min(near, key=lambda h: abs(h - card_val))))
            return True
        scaled = [h for h in have_vals if h and abs(h * 100.0 - card_val) <= 0.5]
        if scaled:
            # "12 percent strength" quoting a measured opacity of 0.12: same quantity, another unit
            shown.append((card_val, min(scaled, key=lambda h: abs(h * 100.0 - card_val))))
            return True
    return False


def candidates(tok):
    """Every reading of a quoted token, most specific first.

    `120,130,140` is valid thousands syntax AND a list of three widths, and a card contains both kinds: 1,456,770 faces
    is one number while `--widths 120,130,140` is three. So a comma token is checked as the joined value OR as its parts.
    Refusing to guess here would have the checker report a real citation as a fault, which is how instruments stop being
    trusted.
    """
    out = [float(tok.replace(",", ""))]
    if "," in tok:
        out += [float(x) for x in tok.split(",") if x]
    return out


def numbers(text):
    for pat, rep in STRIP:
        text = re.sub(pat, rep, text)
    # not \b-anchored: \b fails inside "57x56" (x is a word character), and dimension numbers are exactly the
    # kind a coverage measurement quotes. Bound on digits and dots instead.
    return [m.group(0) for m in re.finditer(r"(?<![\d.])(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?!\d)(?!\.\d)", text)]


def from_url(url):
    """A hub URL (/shots/..., /pilot/...) back to bytes on disk, or None if it is not a text record."""
    if not url.lower().endswith(TEXTY):
        return None
    for cand in (os.path.join(REPO, "tools", "webgl", url.lstrip("/")),
                 os.path.join(REPO, "tools", url.lstrip("/")),
                 os.path.join(REPO, url.lstrip("/"))):
        if os.path.isfile(cand):
            return cand
    return None


def check_body(body, ev_paths, label, out):
    """One card body against the union of its cited records. Returns the list of unsupported numbers."""
    ev = " ".join(open(f, encoding="utf8", errors="replace").read() for f in ev_paths)
    have = {float(x.replace(",", "")) for x in numbers(ev)}
    rounded, miss = [], []
    for n in numbers(body):
        if any(c in have for c in candidates(n)):
            continue
        if any(match(c, have, rounded) for c in candidates(n)):
            continue
        miss.append(n)
    out.extend(rounded)
    return miss, len(numbers(body))


def sweep(include_signed=False):
    """Every OPEN card against whatever text evidence it cites, and every open VERIFY entry's own words too.

    Loudly N/A when a card cites only images: "nothing to compare against" must never print as a pass (the
    dead-instrument law).

    The entry pass exists because the hub shows two texts: `verify.html` renders the CURATED card, while the VERIFY
    entry's `ask` and `short` are what gets read in a walk-through and quoted into APPROVALS. Those fields are edited by
    hand in a different place, so a card that agrees with its evidence proves nothing about them. Measured again
    2026-12-06 (the law has now bitten four times): the entry's own words are served NOWHERE - a phrase unique to the
    entry appears on neither `/` nor `/verify.html` - so a FAIL printed here is a fault in the record and the walk
    script, not a broken page, and it is fixed the same round either way.
    """
    bad = skipped = 0
    for e in rp.curated_entries():
        if e.get("status") != "open" and not (include_signed and e.get("status") == "signed"):
            continue
        paths = [p for p in (from_url(u) for u, good in e["evidence"] if good) if p]
        imgs = [u for u, good in e["evidence"]
                if good and u.lower().rsplit(".", 1)[-1] in IMGY]
        if not paths:
            print("N/A    %-32s %s  cites %d image(s), no text evidence to check numbers against"
                  % (e["id"], e.get("vid") or "-", len(imgs)))
            skipped += 1
            continue
        rounded = []
        miss, n = check_body(rp.card_prose(e), paths, e["id"], rounded)
        print("%-6s %-32s %2d numbers vs %s%s%s"
              % ("FAIL" if miss else "pass", e["id"], n,
                 ", ".join(os.path.basename(f) for f in paths),
                 "" if not miss else "   <-- absent: " + ", ".join(sorted(set(miss))),
                 ("   [rounded: %s]" % ", ".join("%s<-%s" % (c, h) for c, h in rounded) if rounded else "")))
        bad += bool(miss)
        # ...and the same test on the entry the human is walked through
        ent = [v for v in rp.VERIFY if v.get("card") == e["id"] and v.get("status") == "open"]
        for v in ent:
            rounded2 = []
            miss2, n2 = check_body("%s. %s %s" % (v["title"], v.get("short", ""), v.get("ask", "")),
                                   paths, v["vid"], rounded2)
            print("       %-28s entry %s: %d numbers%s%s"
                  % ("", v["vid"], n2,
                     "" if not miss2 else "  <-- absent: " + ", ".join(sorted(set(miss2))),
                     ("  [restated: %s]" % ", ".join("%s<-%s" % (c, h) for c, h in rounded2) if rounded2 else "")))
            bad += bool(miss2)
    print("number-vs-evidence sweep: %d open card(s) quote a number their own cited evidence does not contain, "
          "%d could not be checked at all" % (bad, skipped))
    if include_signed:
        print("  (report-only: SIGNED cards carry history prose; a FAIL there is a triage queue, "
              "not a gate - the verdict itself was signed on other grounds)")
        return 0
    return 1 if bad or skipped else 0


def one(card_id, evidence):
    card = [c for c in rp.CURATED if c[0] == card_id]
    if not card:
        print("no card %r; known ids: %s" % (card_id, ", ".join(c[0] for c in rp.CURATED)), file=sys.stderr)
        return 2
    body = rp.card_prose({"title": card[0][1], "ask": card[0][2]})
    missing, quoted = [], []
    for tok in numbers(body):
        quoted.append(tok)
    rounded = []
    miss, _ = check_body(body, evidence, card_id, rounded)
    missing = miss
    print("card %s: %d quoted numbers checked against %s" % (card_id, len(quoted), ", ".join(evidence)))
    print("   quoted: %s" % " ".join(quoted))
    if rounded:
        print("   restated (allowed, shown): %s" % ", ".join("%s<-%s" % (c, h) for c, h in rounded))
    if missing:
        print("FAIL - quoted by the card, absent from the cited evidence: %s" % ", ".join(sorted(set(missing))))
        print("       (either the card is stale or the wrong file is cited - fix before this page is read)")
        return 1
    print("PASS - every number in the card appears in the evidence it cites")
    return 0


def selftest():
    """Prove the checker checks. A number-vs-evidence sweep that cannot fail is a dead instrument.

    Three planted fakes plus the tokenizer cases this tool has actually broken on: a thousands value in front of a
    sentence full stop (it once tokenised as a bare `4`, inventing a citation gap), dimensions written `57x56`, and a
    percent restatement of a measured opacity (must PASS and be reported, not silently absorbed).
    """
    import shutil
    import tempfile

    d = tempfile.mkdtemp(prefix="cardnum-selftest-")
    ev_ok = os.path.join(d, "good.txt")
    with open(ev_ok, "w", encoding="utf8") as fh:
        fh.write("settled run: step 0.273 luma, silhouette 4,595 px, opacity 0.12, box 57x56 px, p99 4.1\n")
    cases = [
        ("clean card quotes real numbers", "The step is 0.273 luma across 4,595 px of edge.", [ev_ok], []),
        ("PLANTED stale value", "The step is 0.9 luma across 1,000,000 px of edge.", [ev_ok], ["0.9", "1,000,000"]),
        ("PLANTED wrong sign of magnitude", "The step is 2.73 luma.", [ev_ok], ["2.73"]),
        ("percent restatement of 0.12", "It is drawn at 12 percent strength.", [ev_ok], []),
        ("dimensions with no space", "The fan covers 57x56 px.", [ev_ok], []),
        ("thousands before a full stop", "The area is about 4,595.", [ev_ok], []),
    ]
    bad = 0
    for label, body, paths, want in cases:
        rounded = []
        miss, n = check_body(body, paths, label, rounded)
        got = sorted(set(miss))
        ok = got == sorted(want)
        print("%-6s %-40s %2d numbers, absent %s%s"
              % ("ok" if ok else "BROKEN", label, n, got or "none",
                 "" if ok else "  (expected %s)" % (sorted(want) or "none")))
        if not ok:
            bad += 1
    # the ambiguity the old loop could hide: one card number, two candidate sources, must cite the same-unit one
    ev_both = os.path.join(d, "ambiguous.txt")
    with open(ev_both, "w", encoding="utf8") as fh:
        fh.write("p99.9 40.18 luma; saturation 0.406 on the same band\n")
    rounded = []
    miss, _n = check_body("The band reaches 40.2 luma there.", [ev_both], "ambiguous source", rounded)
    picked = [h for c, h in rounded if c == 40.2]
    ok = (not miss) and picked == [40.18]
    print("%-6s %-40s %s" % ("ok" if ok else "BROKEN", "40.2 cites 40.18 not 0.406",
                             "rounded %s" % (rounded or "none") if ok else
                             "absent %s, rounded %s (want 40.18)" % (miss, rounded)))
    if not ok:
        bad += 1
    tok = {"out of about 4,595.": ["4,595"], "steps 0.33 and 4.1 at the p99": ["0.33", "4.1"],
           "a 57x56 box": ["57", "56"], "widths 120,130,140 sweep": ["120,130,140"]}
    for text, want in tok.items():
        got = numbers(text)
        ok = all(w in got for w in want)
        print("%-6s tokenizer %-27s -> %s" % ("ok" if ok else "BROKEN", text, got))
        if not ok:
            bad += 1
    # a comma run is BOTH one number (1,456,770 faces) and three (the --widths sweep): the checker has to read it
    # both ways, or a real citation gets reported as a fault.
    parts = candidates("120,130,140")
    ok = parts == [120130140.0, 120.0, 130.0, 140.0]
    print("%-6s comma run read both ways       -> %s" % ("ok" if ok else "BROKEN", parts))
    if not ok:
        bad += 1
    # measured 2026-12-08: md5/git-hash citations manufactured phantom "quoted numbers" -
    # the strip must remove ONLY the hash, keeping the real measurement on the same line.
    got = numbers("built at 8ec230d, md5 5ed73bc52bd15932d4b8694b136fb5e, uTop 0x8630f0, step 23.3 px")
    ok = got == ["23.3"]
    print("%-6s hash/hex strip keeps the real number -> %s" % ("ok" if ok else "BROKEN", got))
    if not ok:
        bad += 1
    shutil.rmtree(d, ignore_errors=True)
    print("card_number_audit selftest: %s" % ("PASS" if not bad else "FAIL (%d broken)" % bad))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--sweep", action="store_true", help="every open card, against its own cited evidence")
    ap.add_argument("--selftest", action="store_true", help="planted fakes: prove the sweep can say FAIL")
    ap.add_argument("--sweep-signed", action="store_true", help="audit SIGNED cards too, report-only")
    ap.add_argument("card", nargs="?", help="card id, for one card")
    ap.add_argument("evidence", nargs="*", help="text records that card cites")
    a = ap.parse_args()
    if a.selftest:
        return selftest()
    if a.sweep or a.sweep_signed:
        return sweep(include_signed=a.sweep_signed)
    if not a.card or not a.evidence:
        print("give --sweep, or a card id and at least one text record", file=sys.stderr)
        return 2
    return one(a.card, a.evidence)


if __name__ == "__main__":
    sys.exit(main())
