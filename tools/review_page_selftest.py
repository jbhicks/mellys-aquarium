#!/usr/bin/env python3
"""review_page_selftest.py - the hub must serve THE FILE A CARD CITES, or say so.

The hub is the human's only window into verdict evidence, and the law is that verdict
frames reach them as clickable links. Two ways that silently stopped being true, both
found 2026-11-30 while wiring the VERIFY-40 card's digest:

  1. DROPPED. The evidence token regex admitted images and `.py` only, so every written
     digest a card cited (`shots/**/digest.txt`, `*-SUMMARY.md`, `MEASURE.json`) was
     filtered out with no marker. 18 links were invisible on 66 cards.
  2. WRONG FILE. The token class excluded `/`, so a qualified citation like
     `shots/F12-LM/digest.txt` was captured as the bare name `digest.txt`, resolved by
     ROUTES-order rglob, first match wins. Measured: 4 distinct citations served a
     different file than they named - VERIFY-40 was handed another round's digest
     (`shots/DIET-F12/digest.txt`), and three gate scripts resolved INTO A STALE SANDBOX
     COPY frozen under `shots/queen-r2/E2/sandbox/`. A wrong link is worse than a dead
     one: it looks verified.

Run: python tools/review_page_selftest.py
"""
import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("hub", os.path.join(HERE, "review_page.py"))
hub = importlib.util.module_from_spec(_spec)
sys.modules["hub"] = hub
_spec.loader.exec_module(hub)

fails = []


def check(ok, name, detail=""):
    print("%-4s %s%s" % ("PASS" if ok else "FAIL", name, (" | " + detail) if detail else ""))
    if not ok:
        fails.append(name)


print("== A: the exact collisions that were live (cited path must win over basename guess) ==")
EXACT = [
    ("shots/F12-LM/digest.txt", "/shots/F12-LM/digest.txt"),
    ("tools/webgl/shots/F12-LM/digest.txt", "/shots/F12-LM/digest.txt"),
    ("tools/webgl/pilot/fish_gate.py", "/pilot/fish_gate.py"),
    ("tools/webgl/pilot/pigment_landmarks.py", "/pilot/pigment_landmarks.py"),
    ("shots/direct2d/pink_maomao_motion.gif", "/shots/direct2d/pink_maomao_motion.gif"),
]
for tok, want in EXACT:
    got = hub.resolve_token(tok)
    check(got == want, "A: %s" % tok, "got %s%s" % (got, "" if got == want else "  (WANT %s)" % want))
    check(got is not None and "sandbox" not in got, "A: %s is not served from a frozen sandbox copy" % tok)

print("\n== A2: the FULL card pipeline, not just the resolver (extraction is where the bug lived) ==")
# `pink_maomao_motion.gif` exists BOTH at the shots root and under shots/direct2d/, so a
# path-blind extractor lands on the root copy and the card silently shows the wrong take.
card_ev = "shots/direct2d/pink_maomao_candidate.png shots/direct2d/pink_maomao_motion.gif LEGEND-sheets.png"
got = [u for u, ok in hub.resolve_evidence(card_ev) if ok]
check("/shots/direct2d/pink_maomao_motion.gif" in got,
      "A2: a qualified .gif citation survives extraction", str(got))
check(not any(u == "/shots/pink_maomao_motion.gif" for u in got),
      "A2: the root-level lookalike is NOT substituted", str(got))

print("\n== B: no served URL anywhere on the hub may come from a sandbox snapshot ==")
served_urls = []
for e in hub.CURATED:
    if not isinstance(e[4], str):
        continue
    ev = " ".join(hub.EXTRA_PATHS.get(t, t) for t in e[4].split())
    served_urls += [(e[0], u) for u, ok in hub.resolve_evidence(ev) if ok]
stale = [(cid, u) for cid, u in served_urls if "/sandbox/" in u or "/tmp/" in u]
check(not stale, "B: all %d served evidence URLs across %d cards are outside frozen snapshots"
      % (len(served_urls), len(hub.CURATED)), str(stale[:3]))

print("\n== C: written digests are links, not dropped text (the 18 invisible links) ==")
ev = hub.resolve_evidence("shots/F12-LM/digest.txt shots/LEGEND-sheets.png")
urls = [u for u, ok in ev if ok]
check("/shots/F12-LM/digest.txt" in urls, "C: digest.txt becomes a served link", str(urls))
check(any(u.endswith(".md") or u.endswith(".txt") for u, ok in
          hub.resolve_evidence("shots/REEF07/REEF07-SUMMARY.md shots/LEGEND-sheets.png")),
      "C: a SUMMARY.md is served too")
check(hub.resolve_evidence("shots/F12-LM/digest.txt")[0][1] is True, "C: resolves as present, not off-disk")

print("\n== D: evidence that should be on the hub but is not is REPORTED, never vanished ==")
gone = hub.resolve_evidence("shots/F12-LM/this-digest-does-not-exist.png shots/LEGEND-sheets.png")
check(any(ok is False for _, ok in gone), "D: a missing file in a mounted dir is marked off-disk",
      str(gone))
gone_txt = hub.resolve_evidence("shots/F12-LM/this-digest-does-not-exist.txt shots/LEGEND-sheets.png")
check(any(ok is False for _, ok in gone_txt), "D: same for a missing .txt digest", str(gone_txt))
docs = hub.resolve_evidence("docs/APPROVALS.md row 46 shots/LEGEND-sheets.png")
check(not any(ok is False for _, ok in docs), "D: a repo citation the hub never mounts stays text",
      str(docs))

print("\n== E: the law is single-sourced, not patched at the call site ==")
src = open(os.path.join(HERE, "review_page.py"), encoding="utf-8").read()
check(src.count('r"(?:[A-Za-z0-9_.{}-]+/)*') == 2,
      "E: both token regexes are path-aware (exactly IMG + TEXT_EVIDENCE)",
      "found %d" % src.count('r"(?:[A-Za-z0-9_.{}-]+/)*'))
check('r"[A-Za-z0-9_.{}-]+\\.(?:txt|md|json|log)' not in src
      and 'r"[A-Za-z0-9_.{}-]+\\.(?:png|jpg' not in src,
      "E: no path-blind token regex survives (the collision class)", "")

print("\n== F: card prose is RENDERED, not printed with its markdown markers ==")
check("<strong>x</strong>" in hub.prose("**x**"), "F: **bold** renders")
check("<code>x</code>" in hub.prose("`x`"), "F: `code` renders")
check("<em>any</em>" in hub.prose("*any*"), "F: *em* renders")
check("a * b = c * d" == hub.prose("a * b = c * d"),
      "F: arithmetic asterisks are left alone", hub.prose("a * b = c * d"))
esc = hub.prose("<script>**a**</script>")
check("&lt;script&gt;" in esc and "<script>" not in esc,
      "F: escaping happens BEFORE formatting (no markup from card text)", esc)
check("**unbalanced" in hub.prose("**unbalanced"),
      "F: an unbalanced marker stays visible instead of mangling the rest")
# the law at the data, not at the call site: no card may ship literal bold markers
fields = ([c[1] + "\n" + c[2] for c in hub.CURATED]
          + [v.get("ask", "") + "\n" + v.get("signed", "") for v in hub.VERIFY])
unrendered = [f[:48] for f in fields if "**" in hub.prose(f)]
check(not unrendered, "F: every card/VERIFY field renders its bold markers",
      "; ".join(unrendered[:3]))

print()
if fails:
    print("review_page selftest: %d FAILURE(S) - %s" % (len(fails), ", ".join(fails)))
    sys.exit(1)
print("review_page selftest: ALL CONTROLS PASSED")
