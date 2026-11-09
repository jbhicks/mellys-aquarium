"""API inventory from an IDK app ELF (SquashFS unpack done by unsquash_lite).

Parses ELF32-ARM headers/.dynamic/.dynsym/.gnu.hash-free sysv hash straight up:
what libraries the native app links (DT_NEEDED), what interpreter it wants,
and the exact set of imported (undefined) symbols - the real, honest NDK
surface for graphics: EGL/GLESv2 plus whatever Roku-runtime libs it pulls.

Usage: python tools/revndk/elf_api.py <app.elf.bin>
Writes <stem>_api.json next to the file + prints a summary.
"""
import json
import os
import struct
import sys

DT = {1: "NEEDED", 2: "PLTLIB", 3: "INTERP?no", 4: "HASH", 5: "STRTAB", 6: "SYMTAB",
      7: "RELA", 8: "RELASZ", 9: "RELAENT", 10: "STRSZ", 11: "SYMENT", 12: "INIT",
      13: "FINI", 20: "SONAME", 21: "RPATH", 23: "RUNPATH", 0x6FFFFFFF: "PREINIT",
      0x70000001: "RELACOUNT", 0x6FFFFEF5: "FLAGS2"}


def rstr(buf, off):
    e = buf.find(b"\0", off)
    return buf[off:e if e >= 0 else len(buf)].decode("ascii", "replace")


def main(path):
    b = open(path, "rb").read()
    assert b[:4] == b"\x7fELF" and b[4] == 1, "want ELF32"
    etype, machine, _ver, entry = struct.unpack_from("<HHII", b, 16)
    ph_off = struct.unpack_from("<I", b, 28)[0]
    sh_off = struct.unpack_from("<I", b, 32)[0]
    ph_ent, ph_num, sh_ent, sh_num = struct.unpack_from("<HHHH", b, 42)
    print("type=%d (2=EXEC 3=DYN) machine=%d (40=ARM) entry=0x%x" % (etype, machine, entry))

    phs = []
    for i in range(ph_num):
        o = ph_off + i * ph_ent
        p_type, p_off, p_vaddr, _pa, p_filesz, p_memsz, p_flags, p_align = \
            struct.unpack_from("<IIIIIIII", b, o)
        phs.append(dict(type=p_type, off=p_off, vaddr=p_vaddr, filesz=p_filesz,
                        memsz=p_memsz))
        if p_type == 3:  # PT_INTERP
            print("interpreter:", rstr(b, p_off))

    # PT_LOAD address->file mapping for dynamic-table translation
    loads = [p for p in phs if p["type"] == 1]

    def v2o(v):
        for p in loads:
            if p["vaddr"] <= v < p["vaddr"] + max(p["filesz"], 1):
                return p["off"] + (v - p["vaddr"])
        return None

    # find PT_DYNAMIC
    dyn = next((p for p in phs if p["type"] == 2), None)
    if not dyn:
        print("no PT_DYNAMIC - static binary")
        return
    needed_off = strtab = symtab = strsz = syment = None
    dyn = next((p for p in phs if p["type"] == 2), None)
    # strtab file offset: DT_STRTAB holds a VADDR; translate once, DT_* vals
    # for NEEDED/SONAME are then plain strtab-relative offsets
    dtab = []
    o = dyn["off"] if dyn else None
    if o is None:
        print("no PT_DYNAMIC - static binary")
        return
    raw = []
    while True:
        tag, val = struct.unpack_from("<II", b, o)
        if tag == 0:
            break
        raw.append((tag, val))
        o += 8
    st_v = next((v for t, v in raw if t == 5), None)
    sym_v = next((v for t, v in raw if t == 6), None)
    strtab = v2o(st_v) if st_v is not None else None
    symtab = v2o(sym_v) if sym_v is not None else None
    strsz = next((v for t, v in raw if t == 10), 0)
    syment = next((v for t, v in raw if t == 11), 16) or 16
    out = {"needed": [], "soname": None}
    for tag, val in raw:
        if tag == 1 and strtab is not None:
            out["needed"].append(rstr(b, strtab + val))
        if tag == 20 and strtab is not None:
            out["soname"] = rstr(b, strtab + val)
    print("DT_NEEDED:", out["needed"])

    # section headers for a better .dynstr/.dynsym fallback
    secs = {}
    for i in range(sh_num):
        o = sh_off + i * sh_ent
        sh_name, sh_type = struct.unpack_from("<II", b, o)
        sh_off_, sh_size = struct.unpack_from("<II", b, o + 16)
        secs.setdefault(i, (sh_type, sh_off_, sh_size))
    # names via shstrtab (section header string table is the last section usually)
    shstrndx = struct.unpack_from("<H", b, 42 + 8)[0] if sh_num else 0
    if shstrndx < sh_num:
        sst = secs[shstrndx][1]
        for i, (t, off, size) in sorted(secs.items()):
            secs[i] = (t, off, size, rstr(b, sst + struct.unpack_from("<I", b, sh_off + i * sh_ent)[0]))

    if strtab is None:
        st = next((s for s in secs.values() if len(s) == 4 and s[3] == ".dynstr"), None)
        if st:
            strtab = st[1]
    if symtab is None:
        st = next((s for s in secs.values() if len(s) == 4 and s[3] == ".dynsym"), None)
        if st:
            symtab = st[1]

    imports, exports, versions = [], [], 0
    if symtab and strtab:
        # authoritative symbol count: SHT_DYNSYM section size when present
        dynsym_size = 0
        for s in secs.values():
            if len(s) == 4 and s[3] == ".dynsym" and s[1] == symtab:
                dynsym_size = s[2]
                break
        n = (dynsym_size // (syment or 16)) if dynsym_size else 20000
        for i in range(min(n, 20000)):
            o = symtab + i * (syment or 16)
            if o + 16 > len(b):
                break
            st_name, st_value, st_size, st_info, st_other, st_shndx = \
                struct.unpack_from("<IIIBBH", b, o)
            nm = rstr(b, strtab + st_name) if st_name < strsz else ""
            good = nm and all(32 <= ord(c) < 127 for c in nm)
            if st_shndx == 0 and st_name and good:          # SHN_UNDEF = import
                imports.append(nm)
            elif st_shndx != 0 and (st_info & 0xF) == 2 and st_name and good:  # STT_FUNC export
                exports.append(nm)
    out["imports"] = sorted(set(imports))
    out["exports"] = sorted(set(exports))
    print("imported symbols: %d unique, exported funcs: %d" %
          (len(out["imports"]), len(out["exports"])))

    groups = {}
    for s in out["imports"]:
        p = s.split("_", 1)[0] or "?"
        groups.setdefault(p, []).append(s)
    safe = {k: len(v) for k, v in sorted(groups.items())}
    print("import prefix groups:", str(safe).encode("ascii", "replace").decode())
    dest = os.path.splitext(path)[0] + "_api.json"
    json.dump(out, open(dest, "w", encoding="utf-8"), indent=1)
    print("->", dest)

    by_lib = {}
    for s in out["imports"]:
        if s.startswith(("egl", "EGL")):
            lib = "libEGL.so"
        elif s.startswith("gl"):
            lib = "libGLESv2.so"
        elif s.startswith("Roku"):
            lib = "libRokuNDK.so"
        elif s.startswith(("_ZN", "_Z", "std::", "__gxx", "__cxa", "operator")):
            lib = "libstdc++.so.6"
        elif s.startswith("__") or s in ("abort", "raise", "strerror", "fprintf", "fflush",
                                         "fwrite", "malloc", "free", "memcpy", "memmove",
                                         "memset", "mmap", "munmap", "nanosleep", "open",
                                         "close", "lseek", "sigaction", "sigemptyset"):
            lib = "libc.so.6 (+ pthread/rt/dl)"
        else:
            lib = "other / crt"
        by_lib.setdefault(lib, []).append(s)
    md = [os.path.basename(path) + " - native API surface recovered by "
          "tools/revndk/elf_api.py", ""]
    for lib in ("libRokuNDK.so", "libEGL.so", "libGLESv2.so", "libstdc++.so.6",
                "libc.so.6 (+ pthread/rt/dl)", "other / crt"):
        if lib not in by_lib:
            continue
        md.append("## %s (%d)" % (lib, len(by_lib[lib])))
        md += ["    " + s for s in sorted(set(by_lib[lib]))]
        md.append("")
    dest_md = os.path.splitext(path)[0] + "_api.md"
    open(dest_md, "w", encoding="utf-8").write("\n".join(md))
    print("->", dest_md, {k: len(v) for k, v in by_lib.items()})


if __name__ == "__main__":
    main(sys.argv[1])
