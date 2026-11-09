"""Grep the live developer.roku.com/dev/idk SPA payload for IDK artifacts.

go.roku.com/idk-download still redirects here and the page answers 200 -
is it a tombstone or does the bundle still reference the old tarball /
sample URLs? Prints every idk-ish token + interesting keywords.
"""
import re
import sys
import urllib.request

url = sys.argv[1] if len(sys.argv) > 1 else "https://developer.roku.com/dev/idk"
req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
h = urllib.request.urlopen(req, timeout=45).read().decode("utf-8", "replace")
print(url, "->", len(h), "chars")

pat = re.compile(r"[A-Za-z0-9_./:?=&%-]*[Ii][Dd][Kk][A-Za-z0-9_./:?=&%-]*")
hits = sorted(set(x for x in pat.findall(h) if "DARK" not in x.upper()))
for x in hits[:80]:
    print("HIT", x)
for kw in (".tar", "squashfs", "mksquashfs", "samples", "download", "deprecat",
           "517", "forum"):
    pos = [m.start() for m in re.finditer(re.escape(kw), h)][:4]
    print("%-12s %s" % (kw, pos))
    for p in pos[:2]:
        print("    ...", re.sub(r"\s+", " ", h[max(0, p - 90):p + 130]))
