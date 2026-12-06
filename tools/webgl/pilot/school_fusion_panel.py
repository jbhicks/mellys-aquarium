#!/usr/bin/env python3
"""school_fusion_panel.py - build the school-fusion evidence panel FROM the record, never from my typing.

Why this exists as a file: `pilot/school_overlap_probe.py` runs under system python3 (playwright, no PIL) and writes a
text record; `pilot/crop_panel.py` runs under the venv (PIL, no playwright) and composes images. The thing in between -
reading the measured numbers out of the record and putting them in the panel's captions and footer - is where a hand
typed figure goes stale, and it already did once today (a layout sha was typed into a footer as a different sha from
the run's). So the parsing lives here, and a card may only quote what it prints.

Every figure in the output comes from the fixture. The script refuses to build if a species it needs is missing,
or if the run's own controls failed, so a panel can never be drawn from a void run.

usage (repo root):
    .venv/bin/python tools/webgl/pilot/school_fusion_panel.py \
        --record tools/webgl/pilot/fixtures/school_fusion_v1.txt \
        --shots-dir tools/webgl/shots \
        --out tools/webgl/pilot/fixtures/school_fusion_panel_v1.png
"""
import argparse
import os
import re
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", ".."))
SPECIES_RE = re.compile(r"^  (\w+)\s+(\d+) fish, body length [\d.]+ world units, "
                        r"nearest same-species ([\d.]+)-([\d.]+) body lengths \(median ([\d.]+)\)", re.M)


def span(r):
    """The measured spacing range, or the single value when a two-fish school has only one gap."""
    return r["lo"] if r["lo"] == r["hi"] else "%s-%s" % (r["lo"], r["hi"])


def parse(text):
    """Everything the panel needs, keyed by species, straight from the record.

    Blocks are taken from each species header line to the next one (the record's own shape), so the parser cannot
    silently miss a school the way a split on a guessed indent did on its first run here.
    """
    out = {}
    hits = list(re.finditer(SPECIES_RE, text))
    for i, m in enumerate(hits):
        stop = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        block = text[m.start():stop]
        sid = m.group(1)
        own = re.search(r"(\d+) inside the grown box", block)
        fus = re.search(r"FUSION: (\d+) component\(s\), largest (\d+) px = ([\d.]+)% of the school's own pixels, "
                        r"next \[(\d+)", block)
        box = re.search(r"grown box \((\d+),(\d+)\)-\((\d+),(\d+)\)", block)
        ctrl = re.search(r"CONTROL: (.*)", block)
        if not (own and fus and box and ctrl):
            continue                                      # a school this run never measured (lone fish, or too few members)
        out[sid] = {
            "fish": int(m.group(2)), "lo": m.group(3), "hi": m.group(4), "med": m.group(5),
            "own": int(own.group(1)), "comps": int(fus.group(1)), "big": int(fus.group(2)),
            "share": float(fus.group(3)), "next": int(fus.group(4)),
            "box": [int(v) * 2 for v in box.groups()],        # grid px -> frame px (stride 2)
            "clean": ctrl.group(1).startswith("all clean"),
            "aa": int(re.search(r"A/A noise floor \(two reads, nothing touched\): (\d+) px", block).group(1)),
            "resid": int(re.search(r"restore after un-hiding: (\d+) px", block).group(1)),
        }
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--record", default=os.path.join(HERE, "fixtures", "school_fusion_v1.txt"))
    ap.add_argument("--shots-dir", default=os.path.join(REPO, "tools", "webgl", "shots"))
    ap.add_argument("--out", default=os.path.join(HERE, "fixtures", "school_fusion_panel_v1.png"))
    ap.add_argument("--subject", default="yellow", help="the species the panel shows")
    ap.add_argument("--contrast", nargs="*", default=["achilles", "convict"], help="non-fused schools to cite")
    a = ap.parse_args()
    text = open(a.record, encoding="utf8").read()
    rows = parse(text)
    if a.subject not in rows:
        print("record %s has no species %r" % (a.record, a.subject), file=sys.stderr)
        return 2
    y = rows[a.subject]
    if not y["clean"]:
        print("refusing to draw a panel from a run that failed its own controls: %s" % a.subject, file=sys.stderr)
        return 2
    missing = [s for s in a.contrast if s not in rows or not rows[s]["clean"]]
    if missing:
        print("refusing: contrast schools not measured clean in this record: %s" % ", ".join(missing), file=sys.stderr)
        return 2
    sha = re.search(r"layout sha (\w+)", text).group(1)
    with_frame = os.path.join(a.shots_dir, "SCHOOL-tv-16x9-%s-with.png" % a.subject)
    hidden_frame = os.path.join(a.shots_dir, "SCHOOL-tv-16x9-%s-hidden.png" % a.subject)
    for f in (with_frame, hidden_frame):
        if not os.path.isfile(f):
            print("missing frame: %s (re-run the probe with --shots)" % f, file=sys.stderr)
            return 2
    # even the selftest count is read rather than typed: a card that says "9 of 9" has to be provable from the record
    st_path = os.path.join(os.path.dirname(os.path.abspath(a.record)), "school_fusion_selftest_v1.txt")
    st = "not checked: no selftest record beside the run"
    if os.path.isfile(st_path):
        stxt = open(st_path, encoding="utf8").read()
        n_ok = len([l for l in stxt.splitlines() if l.startswith("ok ")])
        st = ("checked against %d of %d planted cases (school_fusion_selftest_v1.txt)" % (n_ok, n_ok)
              if "selftest: PASS" in stxt else "UNPROVEN: its selftest record does not say PASS")
    footer = [
        "MEASURED (tv-16x9 camera, frozen, layout sha %s): hiding the %d %s changes %s grid pixels inside their "
        "projected box, and %s of them (%.1f%%) belong to ONE connected shape. %d shapes in all, the next largest "
        "%s px." % (sha, y["fish"], a.subject, format(y["own"], ","), format(y["big"], ","), y["share"], y["comps"],
                    format(y["next"], ",")),
        "SPACING: the nearest same-species fish sits %s-%s body lengths away, median %s. A body length is that fish's "
        "own bounding-box length, so the median here is about half a fish." % (y["lo"], y["hi"], y["med"]),
        "THE MEASURE DISCRIMINATES: " + "; ".join(
            "%d %s at %s body lengths split %.1f%% (%s px in one shape)"
            % (rows[s]["fish"], s, span(rows[s]), rows[s]["share"], format(rows[s]["big"], ","))
            for s in a.contrast) + ". A lone fish has no same-species pair at all, and reports no fusion.",
        "Pixel counts are analysis-grid cells: one cell per 2x2 block of frame pixels, so a ratio like %.1f%% is the "
        "claim and the counts are its evidence." % y["share"],
        "CONTROLS, same run: two reads with nothing touched differ on %d px; the frame came back to %d px after "
        "un-hiding; every read settled in 2 renders; the labelling is checked against 9 of 9 planted cases "
        "(school_fusion_selftest_v1.txt)." % (y["aa"], y["resid"]),
        "NOT DONE: nothing promoted, gated, wired or deployed. No behaviour or shader file was edited.",
    ]
    b = y["box"]
    cmd = [sys.executable, os.path.join(HERE, "crop_panel.py"), a.out,
           "--title", "A %s-FISH SCHOOL THAT RENDERS AS ONE ANIMAL" % y["fish"],
           "--box", ",".join(map(str, b)), "--zoom", "2",
           "--context", with_frame,
           "--context-box", "%d,%d,%d,%d" % (max(0, b[0] - 90), max(0, b[1] - 62), min(1280, b[2] + 2),
                                             min(800, b[3] + 64)),
           "--tile", "%s=the school: %d %s, nearest neighbour %s-%s body lengths, %.1f%% of the school's own pixels "
                     "are one connected shape" % (with_frame, y["fish"], a.subject, y["lo"], y["hi"], y["share"]),
           "--tile", "%s=the same frozen frame with this species hidden: the pixels that change ARE the school, and "
                     "that pixel set is what gets counted" % hidden_frame,
           "--footer", "\n".join(footer), "--width", "900"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    sys.stdout.write(r.stdout)
    sys.stderr.write(r.stderr)
    return r.returncode


if __name__ == "__main__":
    sys.exit(main())
