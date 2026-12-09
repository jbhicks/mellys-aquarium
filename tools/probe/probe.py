"""Probe the Roku's component surface for 3D-capable components.

Roku's own Aquatic Life screensaver is a native OpenGL app, but a
sideloaded BrightScript channel only sees what the scripting layer
exposes. The Roku developer forum mentions `CreateObject("roScreen3D")`
- a component that is not in the public SDK reference - so it is worth
finding out what the firmware actually exposes to a channel.

How it works: this script builds a tiny probe channel that prints
"TRY <component>" to the debug console *before* creating each candidate
and "OK <component>" after. A component that does not exist raises a
runtime error and ends the channel, so the console tells us exactly
where it stopped. The probe keeps a cursor in the device registry so the
next run resumes after the one that killed it.

It is a discovery exercise against hardware we own: it only *calls*
documented-ish component factories and prints what happens. It does not
touch Roku's assets, firmware, or signing.

Usage:
  python tools/probe/probe.py [ip] [--keep]

At the end it reinstalls the aquarium build so the device is left alone.
"""
import os
import subprocess
import sys
import time
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import roku_config as _rcfg  # noqa: E402

_positional = [a for a in sys.argv[1:] if not a.startswith("--")]
IP = _positional[0] if _positional else _rcfg.die_if_missing_ip("probe.py")

CANDIDATES = [
    # the forum's guess and close relatives
    "roScreen3D", "ro3DScreen", "roSGScreen3D", "roGL3DScreen", "roScene3D",
    "roRenderer3D", "roGLRenderer", "roGLRenderer3D", "ro3DRenderer",
    "roGLContext", "roGLContext2", "roGL", "roOpenGL", "roEGL", "roGLES",
    "roShader", "roShaderProgram", "roGLShader", "roGLProgram", "roEffect3D",
    "roGLTexture", "roGLTexture2D", "roGLBuffer", "roGLMesh", "roMesh",
    "roGeometry", "roVertexBuffer", "roGPU", "roHardwareGL",
    # SceneGraph node types that might carry 3D
    "roSGNode", "roSGCanvas", "roSGRectangle", "roSGPoster", "roSGText",
    "roSGImage", "roSGVideo", "roSGAnimation", "roSGScene", "roSGGroup",
    "roSGScreenStack", "roSGLabel", "roSGPanel", "roSGPath", "roSGShader",
    "roSGRadialGradient", "roSGMarkupList", "roSGList",
    # documented 2D ones, as controls
    "roCanvas", "roImageCanvas", "roBitmap", "roTextureRequest",
    "roCompositor", "roSGScreen", "roVideoPlayer", "roAudioPlayer",
    "roDeviceInfo", "roAppInfo", "roRegistrySection", "roTimespan",
]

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
    ' resume where the last run died (the cursor lives in the device registry)
    n = 0
    sec = CreateObject("roRegistrySection", "aquarium_probe")
    if sec <> invalid then
        v = sec.Read("idx")
        if v <> invalid and v <> "" then n = val(v)
    end if
    if {start} >= 0 then
        n = {start}
        if sec <> invalid then sec.Write("idx", stri(n))
    end if
    print "PROBE: starting at index "; n
    names = [{comp}]
    for i = n to names.count() - 1
        print "TRY "; names[i]
        o = invalid
        o = CreateObject(names[i])
        if o <> invalid then
            print "OK "; names[i]
            if sec <> invalid then sec.Write("idx", stri(i + 1))
        else
            print "NULL "; names[i]
            if sec <> invalid then sec.Write("idx", stri(i + 1))
        end if
    end for
    print "PROBE: done"
end sub
"""


def build_probe(start=0):
    names = ", ".join('"%s"' % c for c in CANDIDATES)
    src = MAIN.replace("{comp}", names).replace("{start}", str(int(start)))
    path = os.path.join(ROOT, "dist", "probe.zip")
    os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("manifest", MANIFEST)
        z.writestr("source/main.brs", src)
    return path


def install(zippath, ip):
    import keyring
    pwd = keyring.get_password("roku_dev", "api")
    r = subprocess.run(
        ["curl.exe", "-sS", "--max-time", "120", "--digest", "-u", "rokudev:" + pwd,
         "-F", "mysubmit=Install", "-F", "archive=@" + zippath,
         "http://%s/plugin_install" % ip],
        capture_output=True, text=True, encoding="utf8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    return ("Install Success" in out) or ("Identical to previous" in out)


def launch(ip):
    subprocess.run(["curl.exe", "-s", "-X", "--max-time", "8",
                    "http://%s:8060/launch/dev" % ip], capture_output=True)


def read_console(ip, seconds=22):
    import socket
    buf = b""
    t0 = time.time()
    lines = []
    try:
        s = socket.create_connection((ip, 8085), timeout=12)
        s.settimeout(6)
        while time.time() - t0 < seconds:
            try:
                d = s.recv(65536)
            except socket.timeout:
                continue
            if not d:
                break
            buf += d
            for ln in buf.decode(errors="replace").splitlines():
                ln = ln.strip()
                if ("PROBE:" in ln or ln.startswith("TRY ") or ln.startswith("OK ")
                        or ln.startswith("NULL ") or "BENCH:" in ln or "VIDEO:" in ln
                        or "Invalid create" in ln
                        or ln[:3] in ("V1:", "V2:", "V3:", "V4:", "V5:", "V6:")):
                    if ln not in lines:
                        lines.append(ln)
        s.close()
    except Exception as e:
        lines.append("console error: " + str(e)[:80])
    return lines


def main():
    global IP
    args = sys.argv[1:]
    if args and not args[0].startswith("--"):
        IP = args[0]
    keep = "--keep" in args

    # The channel dies when it hits a component it cannot create, so the
    # resume point is tracked here on the host, not in the device registry.
    start = 0
    for attempt in range(len(CANDIDATES) + 2):
        zp = build_probe(start)
        if not install(zp, IP):
            print("probe install failed")
            return 1
        launch(IP)
        time.sleep(4)
        lines = read_console(IP, 20)
        print("--- run %d (from index %d) ---" % (attempt, start), flush=True)
        for ln in lines:
            print("   ", ln, flush=True)
        if any("PROBE: done" in l for l in lines):
            break
        # find the last component we tried: the channel died there
        idx = start
        for ln in lines:
            if ln.startswith("TRY "):
                idx = CANDIDATES.index(ln[4:].strip()) + 1
        if idx == start:
            print("no probe output; aborting")
            break
        print("   -> resuming after", CANDIDATES[idx - 1], flush=True)
        start = idx

    if not keep:
        print("reinstalling the aquarium build")
        az = os.path.join(ROOT, "dist", "aquarium.zip")
        if os.path.exists(az):
            print("   aquarium install ok:", install(az, IP))
    return 0


if __name__ == "__main__":
    sys.exit(main())
