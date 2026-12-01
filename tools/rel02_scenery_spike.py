#!/usr/bin/env python3
"""REL-02 store starter package spike – measure & compare 4 strategies."""
import io, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw
    import numpy as np
except ImportError:
    print("Need: pip install Pillow numpy  (use .venv)"); sys.exit(1)

REPO = Path("/home/josh/mellys-aquarium")
IMG_SC = REPO / "images/scenery"
IMG_FI = REPO / "images/fish"
IMG_IC = REPO / "images/icons"
SRC    = REPO / "source"
MAN    = REPO / "manifest"
TMP    = REPO / "tmp/rel02"
SHOTS  = REPO / "tools/webgl/shots/REL02"
SHOTS.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)

CODE_BYTES_SRC   = sum(f.stat().st_size for f in SRC.rglob("*") if f.is_file())
CODE_BYTES_MAN   = MAN.stat().st_size if MAN.exists() else 0
CODE_BYTES_IC    = sum(
    f.stat().st_size for f in [
        REPO / "images/splash_fhd.png", REPO / "images/splash_hd.png",
        REPO / "images/icon_fhd.png",   REPO / "images/icon_hd.png",
    ] if f.exists()
)
CODE_TOTAL = CODE_BYTES_SRC + CODE_BYTES_MAN + CODE_BYTES_IC
# ~265,806 + 447 + 32,668 = ~298,921

SCENERY_ALL = sorted(IMG_SC.rglob("*.png"))
TINY_CAUSTICS = {
    "caustic_a.png", "caustic_a_tw.png", "caustic_a2.png", "caustic_a3.png",
    "caustic_b.png", "caustic_b_tw.png", "caustic_b2.png", "caustic_b3.png",
    "shafts.png", "fish_shadow.png",
}
QUANT_FILES = {
    "bg_reef.png", "mid_reef.png", "limu_a_sheet.png", "sand_floor.png",
    "limu_b_sheet.png", "fg_right.png", "seagrass_sheet.png", "fg_left.png",
    "anemone_sheet.png",
}

SPECIES_7 = [
    "yellow_tang", "moorish_idol", "humuhumu", "queen_angelfish",
    "flame_angel", "green_chromis", "cleaner_wrasse",
]
SPECIES_5 = ["yellow_tang", "moorish_idol", "humuhumu", "flame_angel", "cleaner_wrasse"]

CORE_REEF = {"bg_reef.png", "mid_reef.png", "sand_floor.png"}

def zip_size(paths_map):
    """Build a ZIP in a temp dir, return its size. paths_map: {zip_arcname: bytes}."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname, data in paths_map.items():
            zf.writestr(arcname, data)
    return buf.getbuffer().nbytes

def make_fish_bytes(species_list):
    out = {}
    for sp in species_list:
        p = IMG_FI / f"{sp}_r.png"
        t = IMG_FI / f"turn2_{sp}_r.png"
        if p.exists():
            out[f"images/fish/{sp}_r.png"] = p.read_bytes()
        if t.exists():
            out[f"images/fish/turn2_{sp}_r.png"] = t.read_bytes()
    return out

def quantize_png(path: Path) -> bytes:
    im = Image.open(path).convert("RGBA")
    q = im.quantize(colors=256, method=Image.FASTOCTREE, dither=Image.Dither.FLOYDSTEINBERG)
    buf = io.BytesIO()
    q.save(buf, format="PNG", optimize=True, compress_level=9)
    return buf.getvalue()

def psnr_and_stats(orig_path: Path, quant_bytes: bytes):
    orig = Image.open(orig_path).convert("RGBA")
    quan = Image.open(io.BytesIO(quant_bytes)).convert("RGBA")
    a = np.array(orig, dtype=np.float64)
    b = np.array(quan, dtype=np.float64)
    diff = a - b
    absd = np.abs(diff)
    mse = float(np.mean(diff**2))
    psnr = float("inf") if mse == 0 else 10.0 * np.log10(255**2 / mse)
    max_abs = float(np.max(absd))
    mean_abs = float(np.mean(absd))
    return psnr, max_abs, mean_abs

def build_zip_bytes(paths_map):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname, data in paths_map.items():
            zf.writestr(arcname, data)
    return buf.getbuffer().nbytes

# ── Strategy A: full unmodified + 7 spp ──────────────────────────
print("=== Strategy A: full_rgba_7spp ===")
a_scenery = {f"images/scenery/{f.name}": f.read_bytes() for f in SCENERY_ALL}
a_fish = make_fish_bytes(SPECIES_7)
a_code = {
    "source/main.brs": (SRC / "main.brs").read_bytes(),
    "manifest": MAN.read_bytes() if MAN.exists() else b"",
    "images/splash_fhd.png": (REPO / "images/splash_fhd.png").read_bytes(),
    "images/splash_hd.png": (REPO / "images/splash_hd.png").read_bytes(),
    "images/icon_fhd.png": (REPO / "images/icon_fhd.png").read_bytes(),
    "images/icon_hd.png": (REPO / "images/icon_hd.png").read_bytes(),
}
# Include all source files
for src_file in SRC.rglob("*"):
    if src_file.is_file():
        a_code[f"source/{src_file.name}"] = src_file.read_bytes()

a_zip = build_zip_bytes({**a_scenery, **a_fish, **a_code})
a_scenery_bytes = sum(len(v) for v in a_scenery.values())
a_fish_bytes = sum(len(v) for v in a_fish.values())
print(f"  zip={a_zip:,} B  scenery={a_scenery_bytes:,}  fish={a_fish_bytes:,}  code={CODE_TOTAL:,}")

# ── Strategy B: quantize 9 large scenery + 7 spp ─────────────────
print("=== Strategy B: quant256_scenery_7spp ===")
q256_dir = TMP / "scenery_q256"
q256_dir.mkdir(exist_ok=True)
b_scenery = {}
b_deltas = {}
for f in SCENERY_ALL:
    if f.name in TINY_CAUSTICS:
        b_scenery[f"images/scenery/{f.name}"] = f.read_bytes()
    elif f.name in QUANT_FILES:
        qb = quantize_png(f)
        b_scenery[f"images/scenery/{f.name}"] = qb
        psnr, maxd, meand = psnr_and_stats(f, qb)
        b_deltas[f.name] = (f.stat().st_size, len(qb), psnr, maxd, meand)
        out = q256_dir / f.name
        out.write_bytes(qb)
        print(f"    {f.name}: {f.stat().st_size:,} -> {len(qb):,}  PSNR={psnr:.2f}  maxd={maxd:.1f}  meand={meand:.4f}")
    else:
        b_scenery[f"images/scenery/{f.name}"] = f.read_bytes()

b_fish = make_fish_bytes(SPECIES_7)
b_zip = build_zip_bytes({**b_scenery, **b_fish, **a_code})
b_scenery_q_bytes = sum(len(v) for v in b_scenery.values())
print(f"  zip={b_zip:,} B  scenery_q256={b_scenery_q_bytes:,}  fish={sum(len(v) for v in b_fish.values()):,}")

# ── Strategy C: core reef RGBA + CDN plants + 7 spp, then 5 spp ──
print("=== Strategy C: core_rgba_cdn_plants ===")
c_scenery_7 = {}
for f in SCENERY_ALL:
    if f.name in CORE_REEF or f.name in TINY_CAUSTICS:
        c_scenery_7[f"images/scenery/{f.name}"] = f.read_bytes()
    # plant sheets excluded → CDN via LIB-02

c_fish_7 = make_fish_bytes(SPECIES_7)
c7_zip = build_zip_bytes({**c_scenery_7, **c_fish_7, **a_code})
c7_fish_bytes = sum(len(v) for v in c_fish_7.values())
print(f"  7spp: zip={c7_zip:,}  core_scenery={sum(len(v) for v in c_scenery_7.values()):,}")

c_fish_5 = make_fish_bytes(SPECIES_5)
c5_zip = build_zip_bytes({**c_scenery_7, **c_fish_5, **a_code})
c5_fish_bytes = sum(len(v) for v in c_fish_5.values())
print(f"  5spp: zip={c5_zip:,}  fish_5={c5_fish_bytes:,}")

# ── Strategy D: hybrid – quantize 3 big reef only, everything else RGBA ──
print("=== Strategy D: hybrid_q256_bg_rgba_fg ===")
d_scenery = {}
d_deltas = {}
for f in SCENERY_ALL:
    if f.name in CORE_REEF:
        qb = quantize_png(f)
        d_scenery[f"images/scenery/{f.name}"] = qb
        psnr, maxd, meand = psnr_and_stats(f, qb)
        d_deltas[f.name] = (f.stat().st_size, len(qb), psnr, maxd, meand)
        print(f"    {f.name}: {f.stat().st_size:,} -> {len(qb):,}  PSNR={psnr:.2f}  maxd={maxd:.1f}  meand={meand:.4f}")
    else:
        d_scenery[f"images/scenery/{f.name}"] = f.read_bytes()

d_fish = make_fish_bytes(SPECIES_7)
d_zip = build_zip_bytes({**d_scenery, **d_fish, **a_code})
print(f"  zip={d_zip:,}  fish={sum(len(v) for v in d_fish.values()):,}")

# ── Visual A/B comparison ────────────────────────────────────────
print("=== Generating visual comparison ===")
dr = ImageDraw.Draw

# Top row: full bg_reef (unmodified left, q256 right)
orig_bg = Image.open(IMG_SC / "bg_reef.png").convert("RGBA")
q_bg = Image.open(q256_dir / "bg_reef.png").convert("RGBA")
orig_bg_thumb = orig_bg.copy()
orig_bg_thumb.thumbnail((640, 360), Image.LANCZOS)
q_bg_thumb = q_bg.copy()
q_bg_thumb.thumbnail((640, 360), Image.LANCZOS)

comp = Image.new("RGBA", (1280, 720), (0, 0, 0, 255))
comp.paste(orig_bg_thumb, (0, 0))
comp.paste(q_bg_thumb, (640, 0))

dr(comp).text((10, 10), "UNMODIFIED bg_reef", fill=(0, 0, 0, 220))
dr(comp).text((650, 10), "Q256 bg_reef (Strat B)", fill=(0, 0, 0, 220))

# Mid: mid_reef 4x detail crop (orig vs q256)
orig_mid = Image.open(IMG_SC / "mid_reef.png").convert("RGBA")
q_mid = Image.open(q256_dir / "mid_reef.png").convert("RGBA")
detail_x, detail_y, dw, dh = 200, 200, 60, 60
orig_crop = orig_mid.crop((detail_x, detail_y, detail_x + dw, detail_y + dh)).resize((240, 240), Image.LANCZOS)
q_crop = q_mid.crop((detail_x, detail_y, detail_x + dw, detail_y + dh)).resize((240, 240), Image.LANCZOS)
comp.paste(orig_crop, (50, 100))
comp.paste(q_crop, (690, 100))
dr(comp).text((60, 110), "orig", fill=(0, 255, 0))
dr(comp).text((700, 110), "q256", fill=(255, 165, 0))

# Bottom: sand_floor 4x detail crop (orig vs q256)
orig_sand = Image.open(IMG_SC / "sand_floor.png").convert("RGBA")
q_sand = Image.open(q256_dir / "sand_floor.png").convert("RGBA")
detail_x2, detail_y2, dw2, dh2 = 300, 200, 60, 60
sand_orig = orig_sand.crop((detail_x2, detail_y2, detail_x2 + dw2, detail_y2 + dh2)).resize((240, 240), Image.LANCZOS)
sand_q = q_sand.crop((detail_x2, detail_y2, detail_x2 + dw2, detail_y2 + dh2)).resize((240, 240), Image.LANCZOS)
comp.paste(sand_orig, (50, 380))
comp.paste(sand_q, (690, 380))
dr(comp).text((60, 390), "orig", fill=(0, 255, 0))
dr(comp).text((700, 390), "q256", fill=(255, 165, 0))

# Bottom row labels
comp.paste(orig_bg_thumb, (0, 500))
comp.paste(q_bg_thumb, (640, 500))
dr(comp).text((10, 510), "UNMODIFIED", fill=(255, 255, 255))
dr(comp).text((650, 510), "Q256", fill=(255, 255, 255))

# Header bar
header = Image.new("RGBA", (1280, 16), (30, 30, 30, 180))
comp.paste(header, (0, 0))

comp_path = SHOTS / "scenery_store_ab.png"
comp.save(str(comp_path), "PNG")
print(f"  saved {comp_path}")

# ── digest.txt ───────────────────────────────────────────────────
def fmt_bytes(n):
    return f"{n:,}"

lines = [
    "=" * 80,
    "REL-02 Store Starter Package – Strategy Digest",
    "=" * 80,
    "",
    "CODE + ICONS + MANIFEST baseline:",
    f"  source/ = {CODE_BYTES_SRC:,} B",
    f"  manifest = {CODE_BYTES_MAN:,} B",
    f"  splash/icon files = {CODE_BYTES_IC:,} B",
    f"  TOTAL code+icons = {CODE_TOTAL:,} B",
    "",
]

# Strategy A
lines += [
    "-" * 60,
    "Strategy A: full_rgba_7spp",
    "-" * 60,
    f"  Scenery (all {len(SCENERY_ALL)} PNGs, unmodified): {sum(len(v) for v in a_scenery.values()):,} B",
    f"  Fish (7 spp, _r + turn2_r): {sum(len(v) for v in a_fish.values()):,} B",
    f"  Code+icons+manifest: {CODE_TOTAL:,} B",
    f"  TOTAL unzipped: {a_scenery_bytes + sum(len(v) for v in a_fish.values()) + CODE_TOTAL:,} B",
    f"  ZIP (DEFLATED, level 9): {a_zip:,} B",
    f"  Headroom vs 3,800,000 B: {3800000 - a_zip:,} B {'✓ PASS' if a_zip <= 3800000 else '✗ FAIL'}",
    f"  Headroom vs 4,000,000 B: {4000000 - a_zip:,} B",
    "",
]

# Strategy B
lines += [
    "-" * 60,
    "Strategy B: quant256_scenery_7spp",
    "-" * 60,
    f"  Scenery (9 files quantized 256-color + 10 tiny PNGs unmodified): {b_scenery_q_bytes:,} B",
    f"  Fish (7 spp, _r + turn2_r): {sum(len(v) for v in b_fish.values()):,} B",
    f"  Code+icons+manifest: {CODE_TOTAL:,} B",
    f"  TOTAL unzipped: {b_scenery_q_bytes + sum(len(v) for v in b_fish.values()) + CODE_TOTAL:,} B",
    f"  ZIP (DEFLATED, level 9): {b_zip:,} B",
    f"  Headroom vs 3,800,000 B: {3800000 - b_zip:,} B {'✓ PASS' if b_zip <= 3800000 else '✗ FAIL'}",
    f"  Headroom vs 4,000,000 B: {4000000 - b_zip:,} B",
    "",
    "  Per-file quantization deltas:",
    f"  {'File':<24} {'Orig':>8} {'Q256':>8} {'Δ':>8} {'PSNR(dB)':>10} {'max|Δ|':>8} {'mean|Δ|':>8}",
    "-" * 80,
]
for fname, (orig_sz, q256_sz, psnr, maxd, meand) in sorted(b_deltas.items()):
    psnr_str = f"{psnr:.2f}" if psnr != float("inf") else "inf"
    lines.append(f"  {fname:<24} {fmt_bytes(orig_sz):>8} {fmt_bytes(q256_sz):>8} {q256_sz - orig_sz:>8} {psnr_str:>10} {maxd:>8.1f} {meand:>8.4f}")

lines.append("")

# Strategy C
lines += [
    "-" * 60,
    "Strategy C: core_rgba_cdn_plants_7spp",
    "-" * 60,
    f"  Core scenery (bg_reef, mid_reef, sand_floor + 10 tiny PNGs): {sum(len(v) for v in c_scenery_7.values()):,} B",
    f"  CDN plants (limu_a, limu_b, seagrass, fg_left, fg_right, anemone) → LIB-02",
    f"  Fish (7 spp, _r + turn2_r): {c7_fish_bytes:,} B",
    f"  Code+icons+manifest: {CODE_TOTAL:,} B",
    f"  TOTAL unzipped: {sum(len(v) for v in c_scenery_7.values()) + c7_fish_bytes + CODE_TOTAL:,} B",
    f"  ZIP (DEFLATED, level 9): {c7_zip:,} B",
    f"  Headroom vs 3,800,000 B: {3800000 - c7_zip:,} B {'✓ PASS' if c7_zip <= 3800000 else '✗ FAIL'}",
    f"  Headroom vs 4,000,000 B: {4000000 - c7_zip:,} B",
    "",
    "-" * 60,
    "Strategy C: core_rgba_cdn_plants_5spp (yellow_tang, moorish_idol, humuhumu, flame_angel, cleaner_wrasse)",
    "-" * 60,
    f"  Fish (5 spp, _r + turn2_r): {c5_fish_bytes:,} B",
    f"  ZIP (DEFLATED, level 9): {c5_zip:,} B",
    f"  Headroom vs 3,800,000 B: {3800000 - c5_zip:,} B {'✓ PASS' if c5_zip <= 3800000 else '✗ FAIL'}",
    f"  Headroom vs 4,000,000 B: {4000000 - c5_zip:,} B",
    "",
]

# Strategy D
lines += [
    "-" * 60,
    "Strategy D: hybrid_q256_bg_rgba_fg_7spp",
    "-" * 60,
    f"  Scenery (3 big reef quantized + all other files unmodified): {sum(len(v) for v in d_scenery.values()):,} B",
    f"  Fish (7 spp, _r + turn2_r): {sum(len(v) for v in d_fish.values()):,} B",
    f"  Code+icons+manifest: {CODE_TOTAL:,} B",
    f"  TOTAL unzipped: {sum(len(v) for v in d_scenery.values()) + sum(len(v) for v in d_fish.values()) + CODE_TOTAL:,} B",
    f"  ZIP (DEFLATED, level 9): {d_zip:,} B",
    f"  Headroom vs 3,800,000 B: {3800000 - d_zip:,} B {'✓ PASS' if d_zip <= 3800000 else '✗ FAIL'}",
    f"  Headroom vs 4,000,000 B: {4000000 - d_zip:,} B",
    "",
    "  Per-file quantization deltas (big reef only):",
    f"  {'File':<24} {'Orig':>8} {'Q256':>8} {'Δ':>8} {'PSNR(dB)':>10} {'max|Δ|':>8} {'mean|Δ|':>8}",
    "-" * 80,
]
for fname, (orig_sz, q256_sz, psnr, maxd, meand) in sorted(d_deltas.items()):
    psnr_str = f"{psnr:.2f}" if psnr != float("inf") else "inf"
    lines.append(f"  {fname:<24} {fmt_bytes(orig_sz):>8} {fmt_bytes(q256_sz):>8} {q256_sz - orig_sz:>8} {psnr_str:>10} {maxd:>8.1f} {meand:>8.4f}")

lines.append("")
lines.append("=" * 80)
lines.append("Generated by tools/rel02_scenery_spike.py")
lines.append("=" * 80)

digest_path = SHOTS / "digest.txt"
digest_path.write_text("\n".join(lines) + "\n")
print(f"  saved {digest_path}")

print("\nREL02-SPIKE OK")
