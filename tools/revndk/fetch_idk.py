"""Fetch IDK-era artifacts into tools/revndk/apps/ (kept out of git)."""
import json
import os
import urllib.request

OUT = os.path.join(os.path.dirname(__file__), "apps")
UA = {"User-Agent": "Mozilla/5.0"}

BASE = "https://raw.githubusercontent.com/Matt-Moores/Roku_IDK_shaders/main/"
FILES = [
    "README.md",
    "idk_ShaderDemo_1.squashfs.bin",
    "idk_ShaderDemo_refract.squashfs.bin",
    "idk_ShaderDemo_smake.squashfs.bin",
]

GH_SEARCH = [
    "https://api.github.com/search/repositories?q=squashfs+roku&per_page=20",
    "https://api.github.com/search/repositories?q=roku+gles2&per_page=20",
    "https://api.github.com/search/repositories?q=%22IDK%22+roku+in:name,description&per_page=20",
]


def dl(url, name):
    dest = os.path.join(OUT, name)
    req = urllib.request.Request(url, headers=UA)
    data = urllib.request.urlopen(req, timeout=60).read()
    open(dest, "wb").write(data)
    print("%-40s %9d  magic=%r" % (name, len(data), data[:8]))


def search(url):
    try:
        req = urllib.request.Request(url, headers=UA)
        j = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
        for it in j.get("items", []):
            print("%6d  %-45s %s" % (it["stargazers_count"], it["full_name"],
                                     (it.get("description") or "")[:80]))
    except Exception as e:
        print("ERR", url, e)


if __name__ == "__main__":
    import sys
    os.makedirs(OUT, exist_ok=True)
    if not sys.argv[1:]:
        for f in FILES:
            dl(BASE + f, f)
        print("\n== github repo search ==")
        for s in GH_SEARCH:
            print("--", s)
            search(s)
