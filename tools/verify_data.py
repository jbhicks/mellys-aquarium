#!/usr/bin/env python3
"""Read-only JSON feed of OPEN sign-offs for the roadmap signoff dialog.

Prints {"open": [...]} ONLY (stdout, valid JSON, nothing else). Source is the
structured registry in tools/review_page.py (VERIFY-registry law 2026-11-23):
curated_entries() for hub-facing ask/evidence, merged with the VERIFY table for
vid/short/stories/unblocks. Evidence paths are resolved to real local image
files via review_page.ROUTES; non-images and missing files are dropped.
Never mutates anything — read-only by design.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import review_page as rp  # noqa: E402  (import is the point: reuse the registry)


def local_evidence(evidence_pairs):
    """Map curated (url, ok) pairs to existing local image files."""
    out = []
    for url, ok in evidence_pairs:
        if not ok or not url.startswith("/"):
            continue
        for prefix, dirrel in rp.ROUTES:
            if url == prefix or url.startswith(prefix + "/"):
                rel = url[len(prefix):].lstrip("/")
                p = (rp.REPO / dirrel / rel).resolve()
                if p.is_file() and p.suffix.lower() in rp.IMG_EXT:
                    out.append({"url": url, "caption": rp.caption_for(url), "path": str(p)})
                break
    return out


def main():
    by_vid = {v["vid"].upper(): v for v in rp.VERIFY}
    seen_vids = set()
    open_entries = []
    for e in rp.curated_entries():
        if e.get("status") != "open":
            continue
        v = by_vid.get((e.get("vid") or "").upper(), {})
        seen_vids.add(e.get("vid"))
        open_entries.append({
            "vid": e.get("vid"),
            "short": v.get("short") or e["title"],
            "title": e["title"],
            "ask": e["ask"],
            "stories": list(v.get("stories", [])),
            "unblocks": list(v.get("unblocks", [])),
            # The sidebar renders these as its sign buttons. Without them the human has to type a
            # verdict the hub already knows, and the card's YOUR CALL options live only in prose.
            "options": [
                {"label": str(o.get("label") or o.get("verdict", "")), "verdict": str(o.get("verdict", ""))}
                for o in v.get("options", [])
                if isinstance(o, dict) and o.get("verdict")
            ],
            "evidence": local_evidence(e["evidence"]),
        })
    # Open VERIFY items whose card has no CURATED row still owe a verdict
    # (verify.html renders them too); include them with empty evidence.
    for v in rp.VERIFY:
        if v["status"] != "open" or v["vid"] in seen_vids:
            continue
        open_entries.append({
            "vid": v["vid"],
            "short": v.get("short") or v["title"],
            "title": v["title"],
            "ask": v.get("ask", ""),
            "stories": list(v.get("stories", [])),
            "unblocks": list(v.get("unblocks", [])),
            "options": [
                {"label": str(o.get("label") or o.get("verdict", "")), "verdict": str(o.get("verdict", ""))}
                for o in v.get("options", [])
                if isinstance(o, dict) and o.get("verdict")
            ],
            "evidence": [],
        })
    json.dump({"open": open_entries}, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
