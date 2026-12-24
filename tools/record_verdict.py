#!/usr/bin/env python3
"""Record a human verdict for an OPEN VERIFY item (roadmap signoff dialog writer).

Usage: python3 tools/record_verdict.py V-NN "verdict text"

Edits ONLY the targeted open VERIFY chunk in tools/review_page.py:
status "open" -> "signed" + a signed="VERDICT YYYY-MM-DD (OpenCode click): ..."
field. Refuses unknown or already-signed ids. Runs the hub generator and
`review_page.py --check` afterwards; on any failure the original
review_page.py is restored byte-for-byte and the exit code is nonzero.
On success appends a dated entry to docs/DECISION-LOG.md and flips that
item's `OPEN` marker to `SIGNED` in docs/APPROVALS.md (if present).
Never commits, never deploys.
"""
import ast
import datetime
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
RP = REPO / "tools" / "review_page.py"
LOG = REPO / "docs" / "DECISION-LOG.md"
APP = REPO / "docs" / "APPROVALS.md"


def find_verify_chunk(source, vid):
    """Return (dict_literal, source_segment) for the VERIFY entry with this vid."""
    tree = ast.parse(source)
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign)
                and any(getattr(t, "id", "") == "VERIFY" for t in node.targets)
                and isinstance(node.value, ast.List)):
            for elt in node.value.elts:
                try:
                    d = ast.literal_eval(elt)
                except (ValueError, TypeError):
                    continue
                if isinstance(d, dict) and d.get("vid") == vid:
                    return d, ast.get_source_segment(source, elt)
    return None, None


def sign_chunk(seg, signed_text):
    """Rewrite one open chunk to signed; return the new chunk text."""
    m_status = re.search(r"""(['"])status\1\s*:\s*(['"])open\2""", seg)
    if m_status is None:
        raise SystemExit("record_verdict: chunk has no open status (refusing)")
    m_signed = re.search(r"""(['"])signed\1\s*:\s*(['"])(.*?)\2""", seg)
    if m_signed and m_signed.group(3).strip():
        raise SystemExit("record_verdict: chunk already has a non-empty signed field (refusing)")
    lit = json.dumps(signed_text, ensure_ascii=False)  # JSON string == valid Python string literal
    new = re.sub(r"""((['"])status\2\s*:\s*)(['"])open\3""", r'\1"signed"', seg, count=1)
    if m_signed:
        new = re.sub(r"""((['"])signed\2\s*:\s*)(['"])\3""", lambda m: m.group(1) + lit, new, count=1)
        return new
    anchor = re.search(r"""((['"])status\2\s*:\s*"signed"\s*,)""", new)
    if anchor is None:
        raise SystemExit("record_verdict: could not anchor signed field insertion")
    pos = anchor.end()
    return new[:pos] + '\n      "signed": ' + lit + "," + new[pos:]


def run_hub():
    """Generate the hub, then run --check. Return (ok, log)."""
    out = []
    for args in ([str(RP)], [str(RP), "--check"]):
        r = subprocess.run([sys.executable] + args, capture_output=True, text=True, cwd=REPO)
        out.append(f"$ {' '.join(args)} -> {r.returncode}\n{r.stdout}{r.stderr}")
        if r.returncode != 0:
            return False, "\n".join(out)
    return True, "\n".join(out)


def main():
    if len(sys.argv) < 3:
        raise SystemExit('usage: record_verdict.py V-NN "verdict text"')
    m = re.fullmatch(r"(?:V|VERIFY)-?(\d+)", sys.argv[1].strip(), re.I)
    if not m:
        raise SystemExit(f"record_verdict: bad id {sys.argv[1]!r} (want V-NN)")
    vid = f"V-{int(m.group(1)):02d}"
    verdict = " ".join(sys.argv[2:]).strip()
    if not verdict:
        raise SystemExit("record_verdict: empty verdict text")

    source = RP.read_text(encoding="utf8")
    entry, seg = find_verify_chunk(source, vid)
    if entry is None:
        raise SystemExit(f"record_verdict: {vid} not found in the VERIFY registry")
    if entry.get("status") != "open":
        raise SystemExit(f"record_verdict: {vid} is not open (status={entry.get('status')!r})")
    if seg is None or source.count(seg) != 1:
        raise SystemExit(f"record_verdict: could not isolate the unique {vid} chunk")

    date = datetime.date.today().isoformat()
    signed = f"VERDICT {date} (OpenCode click): {verdict}"
    RP.write_text(source.replace(seg, sign_chunk(seg, signed), 1), encoding="utf8")

    ok, hublog = run_hub()
    if not ok:
        RP.write_text(source, encoding="utf8")  # restore original bytes
        print(hublog, file=sys.stderr)
        raise SystemExit(f"record_verdict: hub check FAILED after editing {vid}; original review_page.py restored")

    # DECISION-LOG entry (append-only)
    vlabel = "VERIFY-" + vid.split("-")[1]
    LOG.write_text(
        LOG.read_text(encoding="utf8").rstrip("\n") + "\n\n"
        + f"## {date} — {vlabel} verdict (OpenCode click): {verdict} (signed)\n\n"
        + f"- **The word.** Recorded by `tools/record_verdict.py` on {date}: **{verdict}**\n"
        + f"- {vlabel} set to signed in the VERIFY registry (`tools/review_page.py`); hub + verify.html regenerated, "
        + "`review_page.py --check` green. No commit, no deploy.\n",
        encoding="utf8")

    # APPROVALS row marker flip (same-line OPEN -> SIGNED), if the marker exists.
    app = APP.read_text(encoding="utf8")
    flipped = re.sub(rf"({vlabel}[^\n]*?)\bOPEN\b", r"\g<1>SIGNED", app, count=1)
    if flipped != app:
        APP.write_text(flipped, encoding="utf8")
    print(f"record_verdict: {vid} signed ({date}); hub + --check green; "
          f"DECISION-LOG appended; APPROVALS marker {'flipped to SIGNED' if flipped != app else 'not present'}")


if __name__ == "__main__":
    main()
