"""Generate channel icon and splash PNGs (no dependencies).

Draws a simple underwater gradient with a fish silhouette into:
  images/icon_hd.png    336x189
  images/icon_fhd.png   540x405
  images/splash_hd.png  1280x720
  images/splash_fhd.png 1920x1080
"""
import math
import os
import struct
import zlib


def write_png(path, width, height, pixels):
    """pixels: bytearray of RGB rows, top to bottom."""
    def chunk(tag, data):
        c = tag + data
        return struct.pack(">I", len(data)) + c + struct.pack(">I", zlib.crc32(c))

    raw = b"".join(b"\x00" + bytes(pixels[y * width * 3:(y + 1) * width * 3]) for y in range(height))
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def render(width, height):
    px = bytearray(width * height * 3)
    # vertical gradient
    for y in range(height):
        t = y / (height - 1)
        r = int(13 + (2 - 13) * t)
        g = int(71 + (18 - 71) * t)
        b = int(161 + (41 - 161) * t)
        row = y * width * 3
        for x in range(width):
            px[row + x * 3] = r
            px[row + x * 3 + 1] = g
            px[row + x * 3 + 2] = b

    def ellipse(cx, cy, rx, ry, color):
        for yy in range(max(0, int(cy - ry)), min(height, int(cy + ry) + 1)):
            for xx in range(max(0, int(cx - rx)), min(width, int(cx + rx) + 1)):
                if ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1:
                    i = (yy * width + xx) * 3
                    px[i], px[i + 1], px[i + 2] = color

    def triangle(x0, y0, x1, y1, x2, y2, color):
        minx, maxx = int(min(x0, x1, x2)), int(max(x0, x1, x2)) + 1
        miny, maxy = int(min(y0, y1, y2)), int(max(y0, y1, y2)) + 1
        d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if d == 0:
            return
        for yy in range(max(0, miny), min(height, maxy)):
            for xx in range(max(0, minx), min(width, maxx)):
                a = ((y1 - y2) * (xx - x2) + (x2 - x1) * (yy - y2)) / d
                bb = ((y2 - y0) * (xx - x2) + (x0 - x2) * (yy - y2)) / d
                if a >= 0 and bb >= 0 and a + bb <= 1:
                    i = (yy * width + xx) * 3
                    px[i], px[i + 1], px[i + 2] = color

    def fish(cx, cy, s, color, belly, facing_right=True):
        d = 1 if facing_right else -1
        ellipse(cx, cy, 0.34 * s, 0.30 * s, color)
        ellipse(cx, cy + 0.10 * s, 0.24 * s, 0.15 * s, belly)
        tb = cx - d * 0.30 * s
        triangle(tb, cy - 0.28 * s, tb, cy + 0.28 * s, tb - d * 0.24 * s, cy, color)
        ex, ey = cx + d * 0.19 * s, cy - 0.08 * s
        ellipse(ex, ey, 0.05 * s, 0.05 * s, (255, 255, 255))
        ellipse(ex + d * 0.01 * s, ey, 0.027 * s, 0.027 * s, (16, 16, 24))

    s = height * 0.55
    fish(width * 0.5, height * 0.45, s, (232, 115, 12), (247, 183, 51), True)
    fish(width * 0.24, height * 0.72, s * 0.4, (242, 194, 48), (247, 224, 138), False)
    fish(width * 0.78, height * 0.70, s * 0.34, (62, 142, 222), (156, 199, 240), True)
    return px


def main():
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "images")
    os.makedirs(out, exist_ok=True)
    for name, w, h in [("icon_hd.png", 336, 189), ("icon_fhd.png", 540, 405),
                       ("splash_hd.png", 1280, 720), ("splash_fhd.png", 1920, 1080)]:
        path = os.path.join(out, name)
        write_png(path, w, h, render(w, h))
        print("wrote", path, os.path.getsize(path), "bytes")


if __name__ == "__main__":
    main()
