"""Phase-2b corpus pull (local-only, gitignored).

1. Download cdoty/SuperPlayExtended zipball; keep Roku's own build files
   (Roku/Roku4.mk, Roku/rules.mk, Makefile.roku, Shared/Roku/*, Src/Roku/*,
   Roku/assets/*) under tools/revndk/idk-build/ for analysis, plus a few
   docs (README) - these carry "Copyright Roku" headers so they stay out of
   git; our note files reference them.
2. Rate-limit-friendlier Wayback CDX sweep: old IDK docs paths + any
   archived copy of the toolchain tarball / sample .squashfs.bin files.
3. Forum category + thread recon via Discourse JSON API.

Writes: tools/revndk/idk-build/**, tools/revndk/apps/cdx_phase2.txt
"""
import io
import json
import re
import time
import urllib.error
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (revndk research)"}


def get(url, timeout=60, binary=False):
    req = urllib.request.Request(url, headers=UA)
    r = urllib.request.urlopen(req, timeout=timeout)
    d = r.read()
    return d if binary else d.decode("utf-8", "replace")


# ---------- 1. SuperPlayExtended Roku build system ----------
import zipfile

print("== SuperPlayExtended zipball ==")
zp = zipfile.ZipFile(io.BytesIO(get(
    "https://api.github.com/repos/cdoty/SuperPlayExtended/zipball/main", 120, True)))
keep = []
for n in zp.namelist():
    if re.search(r"(Roku/|Shared/Roku/|Src/Roku/|Makefile\.roku|README\.md)", n):
        keep.append(n)
root = "tools/revndk/idk-build/"
import os
os.makedirs(root, exist_ok=True)
for n in keep:
    data = zp.read(n)
    tail = n.split("/", 1)[1]              # strip repo-prefix dir
    dest = os.path.join(root, tail.replace("/", "__"))
    open(dest, "wb").write(data)
    print("  saved %-52s %6d" % (dest, len(data)))

# ---------- 2. Wayback CDX sweep ----------
print("\n== CDX sweep ==")
lines = []


def cdx(url, prefix=True, flt=None):
    u = ("http://web.archive.org/cdx/search/cdx?url=%s&output=text&limit=200"
         "&collapse=urlkey" % url)
    if prefix:
        u += "&matchType=prefix"
    if flt:
        u += "&filter=" + flt
    for attempt in range(4):
        try:
            return get(u, 60)
        except Exception as e:
            code = getattr(e, "code", 0)
            if code == 503:
                time.sleep(25)
                continue
            return "ERR %s" % e
    return "ERR retries"


targets = [
    ("docs-old-idk", "https://developer.roku.com/en-gb/docs/developer-guide/idk"),
    ("docs-idk-any", "https://developer.roku.com/docs/developer-guide/idk"),
    ("tarball", "https://rokudev-roku-com.s3.amazonaws.com/idk"),
    ("godl", "https://go.roku.com/idk-download"),
    ("idkdocs", "https://idkdocs.roku.com"),
]
for name, u in targets:
    r = cdx(u)
    lines.append("=== %s (%s)\n%s" % (name, u, r))
    print("%-14s %s" % (name, (r[:120].replace("\n", " | ") if r else "(empty)")))
    time.sleep(12)
open("tools/revndk/apps/cdx_phase2.txt", "w", encoding="utf-8").write("\n".join(lines))

# ---------- 3. forum recon ----------
print("\n== forum ==")
try:
    cats = json.loads(get("https://forum.developer.roku.com/categories.json"))
    for c in cats["category_list"]["categories"]:
        if "idk" in c["slug"] or "independent" in c["name"].lower():
            print("CATEGORY", c["id"], c["slug"], c["topic_count"], "topics")
            t = json.loads(get("https://forum.developer.roku.com/c/%s.json" % c["id"]))
            for top in t["topic_list"]["topics"]:
                print("  %-90s posts=%d views=%d" % (top["title"][:90], top["posts_count"],
                                                     top["views"]))
except Exception as e:
    print("forum ERR", e)
open("tools/revndk/apps/cdx_phase2.txt", "a", encoding="utf-8").write("\n== done ==")
