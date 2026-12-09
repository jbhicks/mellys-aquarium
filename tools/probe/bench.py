"""Measure what the Roku can actually compute, from inside a channel.

Two questions decide whether "our own 3D renderer" is possible on this box:

1. How fast is the BrightScript interpreter? wasm2brs runs a WebAssembly
   interpreter *written in BrightScript*, so BrightScript's throughput is
   the ceiling for that route.
2. Does roVideoPlayer actually play in a screensaver context? If it does,
   an offline-rendered animation streamed from our own server is a
   completely different (and much higher fidelity) route.

Usage: python tools/probe/bench.py [ip]
"""
import os
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import roku_config as _rcfg
IP = _rcfg.die_if_missing_ip("bench.py")

MANIFEST = """title=Probe
major_version=0
minor_version=1
build_version=0
screensaver_title=Probe
screensaver_private=0
"""

MAIN = """
sub main()
    print "PROBE: alive"
    ' ---- 1. interpreter throughput ----
    ' a tight float loop, like the inner step of a software 3D transform
    timer = CreateObject("roTimespan")
    timer.Mark()
    n = 200000
    x = 1.0
    y = 0.5
    z = 0.25
    for i = 1 to n
        x = x * 0.9999 + y
        y = y + z * 0.0001
        z = z * 0.99999 + 0.0000001
    end for
    ms = timer.TotalMilliseconds()
    print "BENCH: "; n; " iterations in "; ms; " ms -> "; int(1000.0 * n / ms); " iter/s"
    print "BENCH: checksum "; x + y + z
    ' ---- 2. can a video player be created and fed a URL? ----
    vp = invalid
    vp = CreateObject("roVideoPlayer")
    if vp = invalid then
        print "VIDEO: cannot create roVideoPlayer"
    else
        print "VIDEO: created roVideoPlayer"
        vp.SetMessagePort(CreateObject("roMessagePort"))
        vp.SetUri("{url}")
        vp.Play()
        print "VIDEO: Play() called"
    end if
    print "PROBE: done"
end sub
"""


def build(url):
    src = MAIN.replace("{url}", url)
    path = os.path.join(ROOT, "dist", "bench.zip")
    with __import__("zipfile").ZipFile(path, "w", __import__("zipfile").ZIP_DEFLATED) as z:
        z.writestr("manifest", MANIFEST)
        z.writestr("source/main.brs", src)
    return path


def main():
    global IP
    args = sys.argv[1:]
    ip = IP
    url = "http://127.0.0.1:8099/test.mp4"
    for a in args:
        if a.startswith("http"):
            url = a
        else:
            ip = a
    zp = build(url)
    sys.path.insert(0, os.path.join(ROOT, "tools", "probe"))
    from probe import install, launch, read_console
    print("install:", install(zp, ip))
    launch(ip)
    time.sleep(5)
    for ln in read_console(ip, 30):
        print("   ", ln)


if __name__ == "__main__":
    main()
