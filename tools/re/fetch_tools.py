"""Fetch the analysis toolchain: a portable JDK and innoextract.

- JDK: Ghidra needs Java, and this box has none and no admin-friendly
  package manager path. Adoptium's zip build is portable.
- innoextract: unpacks Inno Setup installers (Marine Aquarium is one)
  without running them.

Usage: python tools/re/fetch_tools.py
"""
import io
import os
import shutil
import sys
import urllib.request
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))

JDK_URL = ("https://api.adoptium.net/v3/binary/latest/25/ga/windows/x64/jdk/"
           "hotspot/normal/eclipse")
INNO_URL = ("https://github.com/dscharrer/innoextract/releases/download/1.9/"
            "innoextract-1.9-windows.zip")


def fetch(url, dest):
    print("downloading", url[:90], "...")
    req = urllib.request.Request(url, headers={"User-Agent": "aquarium-re"})
    with urllib.request.urlopen(req, timeout=900) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)
    print("   ->", dest, os.path.getsize(dest) // 1024, "KB")


def main():
    jdk_dir = os.path.join(HERE, "jdk")
    if not os.path.isdir(jdk_dir):
        tmp = os.path.join(HERE, "jdk.zip")
        if not os.path.exists(tmp):
            fetch(JDK_URL, tmp)
        print("extracting jdk...")
        with zipfile.ZipFile(tmp) as z:
            z.extractall(HERE)
        os.remove(tmp)
        for d in os.listdir(HERE):
            if d.startswith("jdk-") and os.path.isdir(os.path.join(HERE, d)):
                os.rename(os.path.join(HERE, d), jdk_dir)
                break
    print("jdk at", jdk_dir)

    inno = os.path.join(HERE, "innoextract.exe")
    if not os.path.exists(inno):
        tmp = os.path.join(HERE, "inno.zip")
        fetch(INNO_URL, tmp)
        with zipfile.ZipFile(tmp) as z:
            for n in z.namelist():
                if n.lower().endswith("innoextract.exe"):
                    with z.open(n) as src, open(inno, "wb") as dst:
                        shutil.copyfileobj(src, dst)
        os.remove(tmp)
    print("innoextract at", inno)
    return 0


if __name__ == "__main__":
    sys.exit(main())
