#!/usr/bin/env python3
"""artifact_census.py - REPORT-ONLY census of the BAKE-03 artifact caches.

Reads the cache roster from tools/artifacts.json (never a remembered list), walks each path
with os.walk, and prints per-entry size, file count, newest/oldest mtime, and how much of the
content the manifest's own rule words call deletable-without-a-verdict ("delete freely",
"safe to delete", "delete after the round's verdict"). It DELETES NOTHING: age-deleting plain
frames under shots/ is gated by the reboot law (lane REPORTS and staged candidate dirs are
authoritative until logged AND promoted/dropped), so the census separates:
  RULE_FREE      - rule text says freely deletable
  RULE_POSTVERDICT - deletable once the round's verdict is logged (verdict state not checked here)
  RULE_GUARDED   - re-downloadable/promoted-only, or no deletion verb: names only
The census writes nothing outside its own stdout.
"""
import glob
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = HERE
while REPO != "/" and not os.path.isfile(os.path.join(REPO, "tools", "artifacts.json")):
    REPO = os.path.dirname(REPO)  # find the repo root by its manifest, not by assumed depth
FREE = re.compile(r"\b(delete freely|safe to delete)\b", re.I)
POSTV = re.compile(r"\bdelete (anything|after)\b", re.I)


def classify(rule):
    if FREE.search(rule):
        return "RULE_FREE"
    if POSTV.search(rule):
        return "RULE_POSTVERDICT"
    return "RULE_GUARDED"


def walk(root):
    n = tot = 0
    newest = oldest = None
    for dp, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d != ".git"]
        for f in files:
            try:
                st = os.stat(os.path.join(dp, f))
            except OSError:
                continue
            n += 1
            tot += st.st_size
            m = st.st_mtime
            newest = m if newest is None or m > newest else newest
            oldest = m if oldest is None or m < oldest else oldest
    return n, tot, newest, oldest


def fmt(t):
    return time.strftime("%Y-%m-%d", time.localtime(t)) if t else "-"


def main():
    man = json.load(open(os.path.join(REPO, "tools", "artifacts.json"), encoding="utf8"))
    print("artifact census - REPORT ONLY, nothing deleted, tree %s" % REPO)
    grand = 0
    for entry in man["caches"]:
        rule = entry.get("rule", "")
        cls = classify(rule)
        for raw in [p.strip() for p in entry["path"].split(",") if p.strip()]:
            pat = raw if os.path.isabs(raw) else os.path.join(REPO, raw.rstrip("/"))
            if any(c in raw for c in "*?["):
                hits = sorted(glob.glob(pat))
            else:
                hits = [pat] if os.path.exists(pat) else []
            if not hits:
                print("%-16s %-52s ABSENT" % (cls, raw))
                continue
            for p in hits:
                label = raw if len(hits) == 1 else "%s (%s)" % (raw, os.path.basename(p))
                n, tot, new, old = walk(p)
                grand += tot
                print("%-16s %-52s %8.1f MiB %7d files  newest %s oldest %s"
                      % (cls, label, tot / 1048576.0, n, fmt(new), fmt(old)))
    print("TOTAL counted: %.1f MiB (overlaps, if a path nests under another, are counted twice)"
          % (grand / 1048576.0))
    print("CENSUS DONE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
