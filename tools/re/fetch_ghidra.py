"""Fetch the latest Ghidra release (headless analyzer) into tools/re/.

Ghidra needs a JDK, which this box does not have yet; the JDK install runs
separately (winget). Once both are in place, Ghidra's analyzeHeadless can
decompile an ARM ELF - which is what "decompile the Roku app" actually
needs.

Usage: python tools/re/fetch_ghidra.py
"""
import json
import os
import re
import shutil
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
DEST = os.path.join(HERE, "ghidra")
API = "https://api.github.com/repos/NationalSecurityAgency/ghidra/releases/latest"


def main():
    if os.path.isdir(DEST):
        print("already have", DEST)
        return 0
    req = urllib.request.Request(API, headers={"User-Agent": "aquarium-re"})
    rel = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    print("latest:", rel["tag_name"])
    url = None
    for a in rel.get("assets", []):
        if re.search(r"_PUBLIC_\d{8}\.zip$", a["name"]):
            url = a["browser_download_url"]
            name = a["name"]
            break
    if not url:
        print("no public zip asset in the release")
        return 1
    zip_path = os.path.join(HERE, name)
    if not os.path.exists(zip_path):
        print("downloading", name, "(%.0f MB)" % (rel["assets"][0]["size"] / 1e6))
        with urllib.request.urlopen(url, timeout=600) as r, open(zip_path, "wb") as f:
            shutil.copyfileobj(r, f)
    print("extracting...")
    import zipfile
    with zipfile.ZipFile(zip_path) as z:
        z.extractall(HERE)
    os.remove(zip_path)
    for d in os.listdir(HERE):
        if d.lower().startswith("ghidra_") and os.path.isdir(os.path.join(HERE, d)):
            if os.path.exists(DEST):
                shutil.rmtree(DEST)
            os.rename(os.path.join(HERE, d), DEST)
            break
    print("ghidra at", DEST)
    return 0


if __name__ == "__main__":
    sys.exit(main())
