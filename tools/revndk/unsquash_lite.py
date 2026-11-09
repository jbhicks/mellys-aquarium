"""Unpack an IDK app .squashfs.bin (SquashFS-4-ish, zlib, 128 KiB blocks).

Roku's mksquashfs writes a superblock whose table pointers do not sit on the
bookkeeping-remembered v4 offsets, so discover everything empirically:

- table pointers = u64 slots in the first 96 bytes whose value is inside the
  image or 0xFFFF...FFFF ("unset");
- data region = chain of independent zlib streams starting after the
  superblock, consumed back-to-back (zlib tells us where each stream ends);
- tail metadata streams (the table pointers) are dumped verbatim, inflated,
  for the package-format writeup;
- from the inflated data region, carve ELF files (end from phdr/shdr span),
  PNGs (IEND) and text blobs (NUL/EOF) - enough for the phase-1 API
  inventory; a full inode walk is deliberately NOT re-invented here.

Usage: python tools/revndk/unsquash_lite.py <image.squashfs.bin>
"""
import os
import struct
import sys
import zlib

OUTROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps")


def chain(img, start, stop, maxlen=140000):
    """Inflate consecutive zlib streams from start (metadata blocks carry a
    2-byte length header before the stream; data blocks are bare). Stops at
    the first gap - chains never skip."""
    pos = start
    while pos + 2 < stop:
        got = None
        for skip in (0, 2):
            if img[pos + skip] == 0x78 and img[pos + skip + 1] in (0x01, 0x5E, 0x9C, 0xDA):
                try:
                    out, consumed = _try(img, pos + skip, maxlen)
                except zlib.error:
                    continue
                if out:
                    got = (out, skip + consumed)
                    break
        if got is None:
            # squashfs metadata blocks with the "uncompressed" flag: u16 count
            # then raw bytes; try that before giving up
            cnt = img[pos] | (img[pos + 1] << 8)
            if 2 < cnt <= 140000 and pos + cnt <= stop:
                raw = img[pos + 2:pos + cnt]
                if any(c >= 32 for c in raw):        # plausible table content
                    got = (raw, cnt)
        if got is None or got[1] < 3:
            break
        yield pos, got[0]
        pos += got[1]


def _try(img, pos, maxlen):
    d = zlib.decompressobj()
    out = d.decompress(img[pos:], maxlen)
    if not d.eof or not out:
        return None, 0
    return out, len(img[pos:]) - len(d.unused_data) - 0


def find_tables(hdr):
    out = []
    for off in range(16, 90, 8):
        v = struct.unpack_from("<Q", hdr, off)[0]
        out.append((off, v))
    return out


def elf_span(b, e):
    """Absolute end offset of the ELF file starting at e."""
    ph_off, sh_off = struct.unpack_from("<II", b, e + 28)
    ph_ent, ph_num, sh_ent, sh_num = struct.unpack_from("<HHHH", b, e + 42)
    end = e + ph_off + ph_ent * ph_num
    end = max(end, e + sh_off + sh_ent * sh_num)   # the SHT itself is the tail
    for i in range(min(sh_num, 256)):
        so = e + sh_off + i * sh_ent
        if so + 40 > len(b):
            return len(b)
        _n, _t, _f, _a, offset, size = struct.unpack_from("<IIIIII", b, so)
        end = max(end, e + offset + size)
    return min(end, len(b))


def png_span(b, e):
    p = e + 8
    while p + 8 <= len(b):
        ln = struct.unpack_from("<I", b, p)[0]
        typ = b[p + 4:p + 8]
        if p + 12 + ln > len(b):
            return len(b)
        p += 12 + ln
        if typ == b"IEND":
            return p
    return len(b)


def main(path):
    img = open(path, "rb").read()
    magic, inodes = struct.unpack_from("<II", img, 0)
    assert magic == 0x73717368, "not hsqs: %08x" % magic
    stem = os.path.splitext(os.path.basename(path))[0]
    outdir = os.path.join(OUTROOT, stem)
    os.makedirs(outdir, exist_ok=True)
    print("== %s (%d bytes, %d inodes)" % (stem, len(img), inodes))
    tabs = find_tables(img[:96])
    pointers = [v for _o, v in tabs if 96 < v < len(img)]
    for o, v in tabs:
        tag = "PTR" if 96 < v < len(img) else ("unset" if v == (1 << 64) - 1 else "")
        print("  u64@%-3d = 0x%-16x %s" % (o, v, tag))
    tail = [p for p in pointers if p > 0x10000]
    first_ptr = min(tail)

    # data region: chained zlib streams from right after the superblock
    for probe in range(96, 0x200):
        if img[probe] == 0x78 and img[probe + 1] in (0xDA, 0x9C):
            break
    blocks = list(chain(img, probe, first_ptr))
    data = bytearray()
    for off, out in blocks:
        print("  data stream @0x%05x -> %d bytes, head=%r" % (off, len(out), out[:24]))
        data += out
    print("inflated data: %d bytes from %d streams" % (len(data), len(blocks)))
    open(os.path.join(outdir, "data_region.bin"), "wb").write(data)

    # tail metadata: each table pointer gets its own inflated dump
    for i, p in enumerate(sorted(tail)):
        ms = list(chain(img, p, min(p + 131072, len(img))))
        blob = b"".join(out for _o, out in ms)
        name = os.path.join(outdir, "meta%d_%05x.bin" % (i, p))
        open(name, "wb").write(blob)
        head = blob[:64]
        print("  meta%d @0x%05x -> %d bytes, head=%r" % (i, p, len(blob), head))

    # carve files from the inflated data region
    carved = []
    i = 0
    while i < len(data) - 4:
        nxt = i + 1
        if data[i:i + 4] == b"\x7fELF":
            end = elf_span(data, i)
            carved.append(("elf", i, end))
            nxt = end
        elif data[i:i + 4] == b"\x89PNG":
            end = png_span(data, i)
            carved.append(("png", i, end))
            nxt = end
        i = max(nxt, i + 1)
    for kind, a, b in carved:
        fn = os.path.join(outdir, "%s_%06x.bin" % (kind, a))
        open(fn, "wb").write(bytes(data[a:b]))
        print("  %s @0x%06x..0x%06x (%d bytes) -> %s" % (kind, a, b, b - a, fn))


if __name__ == "__main__":
    main(sys.argv[1])
