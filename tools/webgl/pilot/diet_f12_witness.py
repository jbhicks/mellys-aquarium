#!/usr/bin/env python3
"""V-30 F12 gait witness — the diet lane's cheapest lever, evidenced.

F12 = keep only the EVEN swim frames (24 -> 12). This is not resampling and not
a re-film: the candidate cell bytes ARE shipped cell bytes, losslessly selected.
So the only thing F12 can cost is GAIT SMOOTHNESS, which is a human act (the
runtime pacing floor measures ~15 of 24 poses reaching the screen at 33.1 fps,
fish_catalog.brs comment 2026-11-09; 12 frames covers fewer distinct poses).

Outputs (all under tmp/diet_f12/, gitignored candidate staging):
  <stem>_r.png            12-cell candidate sheets (even cells of shipped)
  digest.txt              per-species loaded MiB shipped vs F12 (engine law 3.7384x)
  gait_ab_<stem>.gif      side-by-side 24f (shipped) vs 12f (candidate) loop,
                          same 1x playback speed (one cycle per 24 ticks)
  fleet_contact.png       one cruise phase per species, shipped vs candidate row

Usage: .venv/bin/python tools/webgl/pilot/diet_f12_witness.py [stem ...]
Default species: moorish_idol (heaviest, 6.77 MiB loaded) + yellow_tang (reference).
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
FISH = os.path.join(ROOT, "images", "fish")
OUT = os.path.join(ROOT, "tmp", "diet_f12")
LAW = 3.7384
CELLS = 24


def cells(arr):
    cw = arr.shape[1] // CELLS
    return [arr[:, k * cw:(k + 1) * cw] for k in range(CELLS)]


def loaded_mib(img_arr):
    return LAW * img_arr.shape[0] * img_arr.shape[1] * 4 / 2 ** 20


def species_list(argv):
    st = [a for a in argv if not a.startswith("-")]
    if st:
        return st
    return ["moorish_idol", "yellow_tang"]


def main():
    os.makedirs(OUT, exist_ok=True)
    stems = species_list(sys.argv[1:])
    lines = ["F12 diet witness - loaded MiB = 3.7384 x RGBA bytes (engine law)", ""]
    lines.append(f"{'species':22s} {'shipped 24f':>12s} {'F12 12f':>10s} {'saved':>8s}")
    contact_rows = []
    for stem in stems:
        ship_p = os.path.join(FISH, f"{stem}_r.png")
        arr = np.asarray(Image.open(ship_p).convert("RGBA"))
        cs = cells(arr)
        cand = np.hstack([cs[k] for k in range(0, CELLS, 2)])
        cand_bytes = cand.tobytes()  # raw = the loaded bitmap; PNG re-encode is cosmetic
        cand_img = Image.fromarray(cand, "RGBA")
        cand_img.save(os.path.join(OUT, f"{stem}_r.png"))
        # runtime contract: _l is the exact PER-CELL mirror of _r (mirrorSheet law);
        # written here so the candidate dir is drop-in for a gated promote round.
        cw12 = cand.shape[1] // 12
        mirror = np.hstack([cand[:, k * cw12:(k + 1) * cw12][:, ::-1] for k in range(12)])
        Image.fromarray(mirror, "RGBA").save(os.path.join(OUT, f"{stem}_l.png"))
        m_ship = loaded_mib(arr)
        m_cand = loaded_mib(cand)
        lines.append(f"{stem:22s} {m_ship:10.2f}M {m_cand:8.2f}M {m_ship - m_cand:6.2f}M")
        # parity proof: candidate cells must equal shipped even cells exactly
        back = np.asarray(Image.open(os.path.join(OUT, f"{stem}_r.png")).convert("RGBA"))
        assert np.array_equal(back, cand), f"{stem}: round-trip not byte-exact"
        # gait A/B GIF: cell duration same real time per cycle
        per = 40  # ms per source-frame tick (display cadence, identical both rows)
        frames_ab = []
        for k in range(CELLS):
            a = cs[k]
            b = cs[(k // 2) * 2]
            sc = 3
            h, w = a.shape[:2]
            row = Image.new("RGBA", (w * sc * 2 + 30, h * sc + 40), (18, 20, 24, 255))
            ia = Image.fromarray(a, "RGBA").resize((w * sc, h * sc), Image.NEAREST)
            ib = Image.fromarray(b, "RGBA").resize((w * sc, h * sc), Image.NEAREST)
            row.paste(ia, (0, 30))
            row.paste(ib, (w * sc + 30, 30))
            d = ImageDraw.Draw(row)
            d.text((4, 6), "shipped 24f", fill=(220, 220, 220))
            d.text((w * sc + 34, 6), "F12 candidate 12f", fill=(220, 220, 220))
            frames_ab.append(row.convert("P", palette=Image.ADAPTIVE))
        frames_ab[0].save(os.path.join(OUT, f"gait_ab_{stem}.gif"), save_all=True,
                          append_images=frames_ab[1:], duration=per, loop=0)
        contact_rows.append((stem, cs))
    # fleet contact: one cruise phase (cell 4) shipped vs candidate per species
    phase = 4
    sw = max(cs[phase].shape[1] for _, cs in contact_rows)
    sh = max(cs[phase].shape[0] for _, cs in contact_rows)
    lab = 170
    grid = Image.new("RGBA", (lab + sw * 2 + 40, (len(contact_rows)) * (sh + 8) + 30),
                     (18, 20, 24, 255))
    d = ImageDraw.Draw(grid)
    d.text((lab + 4, 4), "shipped 24f", fill=(220, 220, 220))
    d.text((lab + sw + 36, 4), "F12 candidate 12f (same cell bytes)", fill=(220, 220, 220))
    y = 30
    for stem, cs in contact_rows:
        d.text((4, y + sh // 2), stem[:20], fill=(200, 200, 200))
        grid.paste(Image.fromarray(cs[phase], "RGBA"), (lab, y))
        grid.paste(Image.fromarray(cs[(phase // 2) * 2], "RGBA"), (lab + sw + 32, y))
        y += sh + 8
    grid.convert("RGB").save(os.path.join(OUT, "fleet_contact.png"))
    lines += ["", f"gait GIFs + contact sheet in {OUT}/"]
    txt = "\n".join(lines) + "\n"
    open(os.path.join(OUT, "digest.txt"), "w").write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
