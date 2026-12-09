"""Does roVideoPlayer actually work inside a screensaver context?

The component can be created there, but Roku's screensaver docs say a
screensaver "should not ... require ... video playback". This probe
takes one step at a time so the console shows exactly which call is
refused, and listens for the player's messages for a few seconds.

Usage: python tools/probe/video_test.py [ip] [url]
"""
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

MANIFEST = """title=Probe
major_version=0
minor_version=1
build_version=0
screensaver_title=Probe
screensaver_private=0
"""

MANIFEST_NORMAL = """title=Probe
major_version=0
minor_version=1
build_version=0
"""

MAIN = """
sub main()
    port = CreateObject("roMessagePort")
    vp = CreateObject("roVideoPlayer")
    print "V1: created"
    vp.SetMessagePort(port)
    print "V2: message port set"
    vp.SetUri("{url}")
    print "V3: uri set"
    vp.Play()
    print "V4: play called"
    timer = CreateObject("roTimespan")
    timer.Mark()
    while timer.TotalMilliseconds() < 6000
        msg = port.GetMessage()
        if msg = invalid then
            sleep(200)
        else
            print "V5: msg type="; type(msg)
            if msg.IsScreenClosed then
                print "V5: screen closed"
                exit while
            end if
        end if
    end while
    print "V6: done, playState="; vp.GetPlayState()
end sub
"""


def main():
    args = sys.argv[1:]
    sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
    import roku_config as _rcfg
    ip = _rcfg.die_if_missing_ip("video_test.py")
    url = "http://127.0.0.1:8099/test.mp4"
    normal = "--normal" in args
    for a in args:
        if a.startswith("http"):
            url = a
        elif not a.startswith("--"):
            ip = a
    src = MAIN.replace("{url}", url)
    path = os.path.join(ROOT, "dist", "videotest.zip")
    manifest = MANIFEST_NORMAL if normal else MANIFEST
    with __import__("zipfile").ZipFile(path, "w", __import__("zipfile").ZIP_DEFLATED) as z:
        z.writestr("manifest", manifest)
        z.writestr("source/main.brs", src)
    sys.path.insert(0, os.path.join(ROOT, "tools", "probe"))
    from probe import install, launch, read_console
    print("mode:", "normal channel" if normal else "screensaver")
    print("install:", install(path, ip))
    launch(ip)
    time.sleep(5)
    for ln in read_console(ip, 25):
        print("   ", ln)


if __name__ == "__main__":
    main()
