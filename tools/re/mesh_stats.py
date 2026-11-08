"""Parse the original's embedded .x meshes and report vertex/triangle counts.

The MA3 screensaver keeps every mesh as an RC_DATA resource. Meshes are
either `xof 0303txt` (plain text) or `xof 0303bzip` - the latter is zlib
deflate from the "0032" marker, which decompresses to the text form. This
script pulls each mesh out of the PE via the REA resource inventory
(tools/re/rea/ma3-resources.json), inflates where needed, and counts
vertices/triangles from the Mesh blocks.

Usage: python tools/re/mesh_stats.py   (prints a table + totals)
"""
import json
import os
import re
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
TARGET = os.path.join(HERE, "targets", "ma3", "sys", "MarineAquarium3.scr")
EVIDENCE = os.path.join(HERE, "rea", "ma3-resources.json")

MESH_DATA_GUID = bytes.fromhex("00aef8a351cbd011a350 00a0c922bb02".replace(" ", ""))
MESH16_DATA_GUID = bytes.fromhex("02aef8a351cbd011a35000a0c922bb02")


def _plausible_floats(out, at, n, comp, lim=5.0):
    try:
        vals = struct.unpack_from("<%df" % (n * comp), out, at)
    except struct.error:
        return False
    if n == 0:
        return True
    return all(-lim < v < lim for v in vals)


def parse_binary_x(data):
    """Count verts/tris in the binary-token .x stream inside the bzip
    containers. Each sub-mesh stores three arrays (positions, normals,
    texcoords) whose counts appear as `06 00 01 00 00 00 <count>`; a
    sub-mesh's vertex count is the first of a run of equal counts. Face
    lists appear as `06 00 <nf> 0a 00 00 00`."""
    ARRAY = b"\x06\x00\x01\x00\x00\x00"
    verts = 0
    counts = []
    for m in re.finditer(re.escape(ARRAY), data):
        try:
            n = struct.unpack_from("<I", data, m.end())[0]
        except struct.error:
            break
        if 3 <= n < 5000:
            counts.append(n)
    # collapse runs: a sub-mesh is verts,N,N (or v,v,v with one per array)
    i = 0
    while i < len(counts):
        nv = counts[i]
        j = i
        while j + 1 < len(counts) and counts[j + 1] == nv:
            j += 1
        verts += nv
        i = j + 1
    tris = 0
    for m in re.finditer(b"\x06\x00(.{4})\x0a\x00\x00\x00", data, re.S):
        nf = struct.unpack("<I", m.group(1))[0]
        if 3 <= nf < 5000:
            tris += nf
    return verts, tris


def count_faces(data):
    """Face-list headers: `06 00 <nf> 0a 00 00 00` then nf records of
    `03 00 00 00` + 3 index dwords. Validate each record before counting."""
    tot = 0
    pat = re.compile(b"\x06\x00(.{4})\x0a\x00\x00\x00", re.S)
    for m in pat.finditer(data):
        nf = struct.unpack("<I", m.group(1))[0]
        if not (3 <= nf < 5000):
            continue
        p = m.end()
        ok = True
        for _ in range(nf):
            if p + 16 > len(data) or struct.unpack_from("<I", data, p)[0] != 3:
                ok = False
                break
            p += 16
        if ok:
            tot += nf
    return tot


def zraw_inflate(blob):
    for off in range(16, 40):
        try:
            out = zlib.decompressobj(-15).decompress(blob[off:])
        except zlib.error:
            continue
        if len(out) > 200:
            return out
    return b""



def load_x_meshes():
    with open(EVIDENCE, encoding="utf-8-sig") as f:
        d = json.load(f)
    data = open(TARGET, "rb").read()
    out = {}
    for r in d["normalized_result"]["resources"]:
        name = (r["name"].get("name") or "").upper()
        pay = r.get("payload") or {}
        loc = pay.get("location") or {}
        if not (loc.get("offset") and loc.get("bytes")):
            continue
        blob = data[loc["offset"]:loc["offset"] + loc["bytes"]]
        if not blob.startswith(b"xof "):
            continue
        out[name] = blob
    return out


def decode_x(blob):
    if blob[:12].startswith(b"xof 0303txt"):
        return blob.decode("latin1")
    if blob[:12].startswith(b"xof 0303bzip"):
        # "bzip" container from DirectX's XFileCompress: a 26-byte header
        # (xof magic, declared size, GUID tail) and then a raw deflate
        # stream. Scan a few offsets for the stream start.
        for off in range(16, 40):
            try:
                out = zlib.decompressobj(-15).decompress(blob[off:])
            except zlib.error:
                continue
            if out.startswith(b"xof"):
                return out.decode("latin1")
    return None


def _block_at(text, open_idx):
    """Return contents of the {...} block starting at open_idx (brace-balanced)."""
    depth = 0
    for i in range(open_idx, len(text)):
        c = text[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1:i]
    return None


def _scan_meshes(text):
    for m in re.finditer(r"\bMesh1?6?\s*(?:[\w]+\s*)?\{", text):
        body = _block_at(text, m.end() - 1)
        if body is not None:
            yield body


def parse_mesh(text):
    verts = tris = 0
    for body in _scan_meshes(text):
        head = body.strip().split(";", 1)[0].strip()
        try:
            n = int(head)
        except ValueError:
            continue
        verts += n
        # count triangles: innermost {k;i0..ik} blocks with k==3
        for blk in re.findall(r"\{([^{}]*)\}", body):
            nums = [int(x) for x in re.findall(r"\d+", blk)]
            if len(nums) >= 4 and nums[0] == 3 and nums[0] == len(nums) - 1:
                tris += 1
    return verts, tris


def main():
    resources = load_x_meshes()
    rows = []
    for name, blob in resources.items():
        if blob.startswith(b"xof 0303txt"):
            v, t = parse_mesh(blob.decode("latin1"))
            kind = "txt"
        elif blob.startswith(b"xof 0303bzip"):
            stream = zraw_inflate(blob)
            v, _ = parse_binary_x(stream)
            t = count_faces(stream)
            kind = "bzip-bin"
        else:
            continue
        rows.append((name, v, t, kind))
    rows.sort(key=lambda r: -r[1])
    tv = sum(r[1] for r in rows)
    tt = sum(r[2] for r in rows)
    print("%-36s %8s %8s  %s" % ("MESH", "verts", "tris", "form"))
    for name, v, t, kind in rows:
        print("%-36s %8d %8d  %s" % (name, v, t, kind))
    print("\n%d meshes: %d vertices, %d triangles total" % (len(rows), tv, tt))
    return 0


if __name__ == "__main__":
    sys.exit(main())
