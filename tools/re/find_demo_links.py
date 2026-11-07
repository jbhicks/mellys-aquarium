"""Find the Marine Aquarium demo download links on serenescreen.com.

SereneScreen's own site offers a free demo of Marine Aquarium (the
original real-time 3D aquarium by Jim Sachs - the renderer Roku licensed
for Aquatic Life). This script just lists the links it offers, so the
right one can be fetched for static analysis.

Usage: python tools/re/find_demo_links.py
"""
import re
import sys
import urllib.request

PAGES = [
    "https://www.serenescreen.com/index.html",
    "https://www.serenescreen.com/download.html",
    "https://www.serenescreen.com/faq.html",
]

PAT = re.compile(r"href=[\"']([^\"']+)[\"']", re.I)
KEEP = re.compile(r"(demo|download|\.exe|\.dmg|\.zip|\.scr)", re.I)


def main():
    seen = set()
    for page in PAGES:
        try:
            req = urllib.request.Request(page, headers={"User-Agent": "Mozilla/5.0"})
            html = urllib.request.urlopen(req, timeout=30).read().decode(errors="replace")
        except Exception as e:
            print("skip", page, str(e)[:60])
            continue
        print("---", page, len(html), "bytes")
        for href in PAT.findall(html):
            if KEEP.search(href) and href not in seen:
                seen.add(href)
                print("   ", href)
    return 0


if __name__ == "__main__":
    sys.exit(main())
