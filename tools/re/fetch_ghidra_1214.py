"""Fetch the exact Ghidra 12.1.4 release REA's bridge is pinned to.

REA 6.8.0 refuses any Ghidra outside the verified 12.1.x line (its release
policy is a hard ``unsupported_version`` gate, no override), so the existing
12.2 install stays for the DumpRender scripts and 12.1.4 lands next to it at
tools/re/ghidra-12.1.4 for REA to use.

Usage: python tools/re/fetch_ghidra_1214.py
"""
import json
import os
import shutil
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
API = ("https://api.github.com/repos/NationalSecurityAgency/ghidra/"
       "releases/tags/Ghidra_12.1.4_build")


def main():
    dest = os.path.join(HERE, "ghidra-12.1.4")
    if os.path.isdir(dest):
        print("already have", dest)
        return 0
    req = urllib.request.Request(API, headers={"User-Agent": "aquarium-re"})
    rel = json.loads(urllib.request.urlopen(req, timeout=30).read().decode())
    url = next(a["browser_download_url"] for a in rel["assets"]
               if a["name"].endswith(".zip"))
    print("downloading", url)
    zip_path = os.path.join(HERE, "ghidra_12.1.4.zip")
    if not os.path.exists(zip_path):
        with urllib.request.urlopen(url, timeout=1200) as r, open(zip_path, "wb") as f:
            shutil.copyfileobj(r, f, length=1 << 22)
    print("extracting...")
    with zipfile.ZipFile(zip_path) as z:
        top = os.path.commonpath(z.namelist())
        z.extractall(HERE)
    os.remove(zip_path)
    os.rename(os.path.join(HERE, top), dest)
    print("ghidra 12.1.4 at", dest)
    return 0


if __name__ == "__main__":
    sys.exit(main())
