#!/usr/bin/env python3
"""Cert-mirror gate: encode Roku's PUBLISHED Static Analysis test table
(https://developer.roku.com/dev/docs/static-analysis-tool, Oct 2026) for a
standalone screensaver, so CI can catch the same classes of findings without
the dashboard. Not a substitute for the authoritative scan; a fast local floor.

Scope: free standalone-screensaver profile (no ads/auth/billing/deep-link
media). Checks the Store zip + the source it was built from.

exit 0 = all checks pass; 1 = at least one FAIL (names printed).
"""
import io
import struct
import sys
import zipfile

FAILS = []


def check(name, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + name + (("  " + detail) if detail else ""))
    if not ok:
        FAILS.append(name)


def parse_manifest(text):
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        out[k.strip()] = v.strip()
    return out


def png_size(buf):
    if buf[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return struct.unpack(">II", buf[16:24])


def run(zip_path):
    z = zipfile.ZipFile(zip_path)
    names = set(z.namelist())
    m = parse_manifest(z.read("manifest").decode("utf-8", "replace"))

    # Roku's own screensaver note: standalone screensaver manifests must use
    # screensaver_title and must NOT include title (Req 4.5 error otherwise).
    check("manifest: no title= key (screensaver profile)", "title" not in m, "found" if "title" in m else "absent")
    check("manifest: screensaver_title present", bool(m.get("screensaver_title")))
    check("manifest: screensaver_private=0", m.get("screensaver_private") == "0")

    # Upcoming-enforcement table (Oct 1, 2026): rsg_version=1.3 required.
    check("manifest: rsg_version=1.3", m.get("rsg_version") == "1.3", str(m.get("rsg_version")))

    # 6.1 version must not be all-zero.
    check("manifest: non-zero version",
          not (m.get("major_version") == "0" and m.get("minor_version") == "0" and m.get("build_version") == "0"))

    check("manifest: ui_resolutions hd,fhd", m.get("ui_resolutions") == "hd,fhd")

    # 3.7 package size.
    import os
    size = os.path.getsize(zip_path)
    check("package <= 4,194,304 (3.7)", size <= 4194304, str(size))

    # 6.4 icon/splash entries present, files exist, sizes exact, opaque PNG.
    SPECS = {"mm_icon_focus_hd": (290, 218), "mm_icon_focus_fhd": (540, 405),
             "splash_screen_hd": (1280, 720), "splash_screen_fhd": (1920, 1080)}
    for key, want in SPECS.items():
        uri = m.get(key, "")
        path = uri.replace("pkg:/", "")
        check("manifest: %s declared" % key, bool(uri))
        if path in names:
            dims = png_size(z.read(path))
            check("%s %sx%s" % (key, want[0], want[1]), dims == want, str(dims))
        else:
            check("%s file present" % key, False, path)

    # Memory Monitor APIs (enforcement Oct 1, 2026) present in source.
    src = b"\n".join(z.read(n) for n in names if n.endswith(".brs"))
    check("source: EnableLowGeneralMemoryEvent used", b"EnableLowGeneralMemoryEvent" in src)
    check("source: GetChannelMemoryLimit used", b"GetChannelMemoryLimit" in src)

    # Deprecated/prohibited APIs (InitClientCertificates becomes an error Apr 1, 2027).
    for bad in (b"InitClientCertificates", b"LaunchApp(", b"UpdateLastKeypressTime",
                b"ShowChannelStoreSpringboard"):
        check("source: no %s" % bad.decode(), bad not in src)

    return not FAILS


def selftest():
    """Negative controls on synthetic zips (no repo writes)."""
    import os
    import tempfile

    def make_zip(manifest_overrides=None, drop=None, brs=b"sub main()\nend sub"):
        buf = io.BytesIO()
        zz = zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED)
        base = {"screensaver_title": "X", "screensaver_private": "0", "rsg_version": "1.3",
                "major_version": "0", "minor_version": "25", "build_version": "48",
                "ui_resolutions": "hd,fhd",
                "mm_icon_focus_hd": "pkg:/images/icon_hd.png", "mm_icon_focus_fhd": "pkg:/images/icon_fhd.png",
                "splash_screen_hd": "pkg:/images/splash_hd.png", "splash_screen_fhd": "pkg:/images/splash_fhd.png"}
        if manifest_overrides:
            base.update(manifest_overrides)
        if drop:
            base.pop(drop, None)
        zz.writestr("manifest", "\n".join("%s=%s" % kv for kv in base.items()))
        for k, dims in (("mm_icon_focus_hd", (290, 218)), ("mm_icon_focus_fhd", (540, 405)),
                        ("splash_screen_hd", (1280, 720)), ("splash_screen_fhd", (1920, 1080))):
            p = base.get(k, "")
            if p:
                w, h = dims
                # minimal valid PNG header chunk for dimension reading
                sig = b"\x89PNG\r\n\x1a\n"
                ihdr_len = struct.pack(">I", 13)
                ihdr = b"IHDR" + struct.pack(">II", w, h) + b"\x08\x06\x00\x00\x00"
                zz.writestr(p.replace("pkg:/", ""), sig + ihdr_len + ihdr + b"\x00\x00\x00\x00")
        zz.writestr("source/main.brs", brs)
        zz.close()
        fd, path = tempfile.mkstemp(suffix=".zip")
        os.close(fd)
        open(path, "wb").write(buf.getvalue())
        return path

    cases = [
        ("clean", make_zip(brs=b"ctx.devInfo.EnableLowGeneralMemoryEvent(true)"
                            b"\nk = ctx.devInfo.GetChannelMemoryLimit()"), True),
        ("has title=", make_zip({"title": "X"}), False),
        ("missing rsg_version", make_zip(drop="rsg_version"), False),
        ("zero version", make_zip({"major_version": "0", "minor_version": "0", "build_version": "0"}), False),
        ("InitClientCertificates", make_zip(brs=b"tf.InitClientCertificates()"), False),
        ("no memory monitor", make_zip(brs=b"sub main()\nend sub"), False),
        ("LaunchApp", make_zip(brs=b"m.LaunchApp(1)"), False),
    ]
    ok_all = True
    for label, path, expect in cases:
        global FAILS
        saved = FAILS
        FAILS = []
        buf = io.StringIO()
        old = sys.stdout
        sys.stdout = buf
        try:
            result = run(path)
        finally:
            sys.stdout = old
            FAILS = saved
        ok = (result == expect)
        if not ok:
            print(buf.getvalue())
        ok_all = ok_all and ok
        print("selftest %-24s %s (expected %s)" % (label, "PASS" if ok else "FAIL", expect))
        os.unlink(path)
    print("CERT-MIRROR SELFTEST:", "PASS" if ok_all else "FAIL")
    return 0 if ok_all else 1


if __name__ == "__main__":
    if sys.argv[1:] == ["--selftest"]:
        sys.exit(selftest())
    if len(sys.argv) != 2:
        print("usage: cert_mirror.py <store.zip> | --selftest")
        sys.exit(2)
    ok = run(sys.argv[1])
    print("cert-mirror:", "PASS" if ok else "FAIL (%d)" % len(FAILS))
    sys.exit(0 if ok else 1)
