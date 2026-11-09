"""Vendor the stock Khronos headers our mini-NDK needs (MIT-licensed, (c)
The Khronos Group). The IDK's graphics ABI is these + libGLESv2/libEGL, so
"our own NDK" = these files + roku_input.h + the toolchain recipe.

Usage: python tools/revndk/fetch_khronos.py
Writes tools/revndk/include/{KHR,EGL,GLES2}/*.h with an origin header.
"""
import os
import urllib.request

BASE = "https://raw.githubusercontent.com/KhronosGroup/"
FILES = [
    ("EGL-Registry/master/api/KHR/khrplatform.h", "KHR/khrplatform.h"),
    ("EGL-Registry/master/api/EGL/egl.h", "EGL/egl.h"),
    ("EGL-Registry/master/api/EGL/eglext.h", "EGL/eglext.h"),
    ("EGL-Registry/master/api/EGL/eglplatform.h", "EGL/eglplatform.h"),
    ("OpenGL-Registry/master/api/GLES2/gl2.h", "GLES2/gl2.h"),
    ("OpenGL-Registry/master/api/GLES2/gl2platform.h", "GLES2/gl2platform.h"),
    ("OpenGL-Registry/master/api/GLES2/gl2ext.h", "GLES2/gl2ext.h"),
]
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "include")

for src, dst in FILES:
    url = BASE + src
    data = urllib.request.urlopen(url, timeout=60).read()
    path = os.path.join(OUT, *dst.split("/"))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)
    print("%-22s %7d  %s" % (dst, len(data), url))
