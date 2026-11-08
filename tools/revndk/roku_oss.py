"""Browser for Roku's official open-source firmware drops (rokU.com/ossfiles).

Discovery notes (2026-11-08, see DEVLOG 18y-revndk):

- https://www.roku.com/ossfiles is a JS app; the raw HTML has no links. It is
  backed by a plain JSON API, no auth:
      GET https://www.roku.com/ossfiles/api/1.0/getFilesInfo?folderPath=<path>
  Paths look like "OSS", "oss-files/v15.2.0", "oss-files/v15.2.0/<platform>".
  (Top level answers under key "OSS"; deep paths answer with the whole tree
  rooted at OSS, so we walk to the requested node by name.)
- Each <platform>/vX folder holds MANIFEST.txt + licenses/ + sources/.
  sources/<pkg>/<pkg>.tar.zst are stock upstream GPL packages, one per line of
  the manifest. Nothing Roku-written and no kernel/u-boot is in any drop we
  checked (SS4K_2019 50 pkgs, Ultra_2020 52, TV_Damon 52 - all third-party).
- Downloads live in a public S3 bucket: https://roku-oss-prod.s3.amazonaws.com/
  Individual object GETs are allowed; bucket LISTING returns 403, so this
  script walks the JSON API instead of the bucket.

Usage:
    python tools/revndk/roku_oss.py ls                      # OS version folders
    python tools/revndk/roku_oss.py ls v15.2.0              # platforms in a drop
    python tools/revndk/roku_oss.py ls v15.2.0 OSS-RokuSS4K_2019
    python tools/revndk/roku_oss.py urls v15.2.0 OSS-RokuSS4K_2019   # all tarballs
    python tools/revndk/roku_oss.py get v15.2.0 OSS-RokuSS4K_2019 ffmpeg-4.3.2 [outdir]
"""
import json
import os
import sys
import urllib.parse
import urllib.request

API = "https://www.roku.com/ossfiles/api/1.0/getFilesInfo?folderPath="
UA = {"User-Agent": "Mozilla/5.0"}


def get_json(folder_path):
    u = API + urllib.parse.quote(folder_path)
    req = urllib.request.Request(u, headers=UA)
    return json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8"))


def find_node(node, name):
    if node.get("name") == name:
        return node
    for child in (node.get("children") or {}).values():
        hit = find_node(child, name)
        if hit:
            return hit
    return None


def resolve(folder_path):
    """folder_path like 'v15.2.0/OSS-RokuSS4K_2019' -> node."""
    last = folder_path.rstrip("/").split("/")[-1]
    tree = get_json("oss-files/" + folder_path)["filesInfo"]["OSS"]
    node = find_node(tree, last)
    if node is None:
        raise SystemExit("node %r not found under %r" % (last, folder_path))
    return node


def walk_files(node, prefix=""):
    out = []
    for name, child in sorted((node.get("children") or {}).items()):
        if child.get("type") == "folder":
            out += walk_files(child, prefix + name + "/")
        else:
            out.append((prefix + name, child.get("size"), child.get("url")))
    return out


def main(argv):
    cmd = argv[1] if len(argv) > 1 else "ls"
    if cmd == "ls":
        path = argv[2] if len(argv) > 2 else ""
        node = find_node(get_json("OSS")["filesInfo"]["OSS"], "OSS") if not path \
            else resolve(path)
        kids = sorted((node.get("children") or {}).values(), key=lambda c: c["name"])
        for c in kids:
            n = len(c.get("children") or {})
            print("%-42s %s%s" % (c["name"], "dir" if c["type"] == "folder" else "file",
                                  (" (%d)" % n) if n else ""))
    elif cmd == "urls":
        path = argv[2] if len(argv) > 2 else "v15.2.0"
        for name, size, url in walk_files(resolve(path)):
            print("%12s  %s" % (size if size else "-", url))
    elif cmd == "get":
        ver, platform, pkg = argv[2], argv[3], argv[4]
        outdir = argv[5] if len(argv) > 5 else "downloads"
        node = resolve("%s/%s/sources/%s" % (ver, platform, pkg))
        for name, _size, url in walk_files(node):
            dest = os.path.join(outdir, name)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            print("get", url)
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    f.write(chunk)
            print("  ->", dest, os.path.getsize(dest), "bytes")
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
