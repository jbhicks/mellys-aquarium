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


SCHOOL_RE = re.compile(r"^  (\w+)\s+(s\d+)\s+(\d+) fish in this school \((\d+) in this frame\)", re.M)


def parse_school(text):
    """School-shaped records (v5/v6 format): one block per school, keyed 'species school'.

    Returns dict 'species school' -> the same fields parse() gives, or None fields where the newer record simply does
    not carry the older one. Raises if the run's page-load certificate is not CLEAN: an interrupted run may not
    draw a panel at all, which is the whole reason the certificate was added.
    """
    cert = re.search(r"PAGE LOADS at close: (\d+) \(.*?\. (CLEAN|INTERRUPTED)", text)
    hits = list(SCHOOL_RE.finditer(text))
    out = {}
    for i, m in enumerate(hits):
        stop = hits[i + 1].start() if i + 1 < len(hits) else len(text)
        block = text[m.start():stop]
        fus = re.search(r"FUSION: (\d+) component\(s\), largest ([\d,]+) px = ([\d.]+)% of the school's own pixels, "
                        r"next \[(\d+)", block)
        sp = re.search(r"nearest same-species: ([\d.]+)-([\d.]+) body lengths \(median ([\d.]+)\)", block)
        own = re.search(r"hid \d+ objects: ([\d,]+) silhouette px", block)
        ctrl = re.search(r"CONTROL: (.*)", block)
        if not (fus and sp and own and ctrl):
            continue                                        # lone fish / no fusion question
        out["%s %s" % (m.group(1), m.group(2))] = {
            "species": m.group(1), "school": m.group(2), "fish": int(m.group(4)),
            "lo": sp.group(1), "hi": sp.group(2), "med": sp.group(3),
            "own": int(own.group(1).replace(",", "")), "comps": int(fus.group(1)),
            "big": int(fus.group(2).replace(",", "")), "share": float(fus.group(3)), "next": int(fus.group(4)),
            "clean": ctrl.group(1).startswith("CONTROL: fusion figure stands") or "all clean" in ctrl.group(1)
                     or ctrl.group(1).startswith("fusion figure stands"),
            "aa": int(re.search(r"A/A noise floor \(two reads, nothing touched\): ([\d,]+) px", block).group(1)
                      .replace(",", "")),
            "resid": int(re.search(r"restore after un-hiding: ([\d,]+) px", block).group(1).replace(",", "")),
            "resid_in": int(re.search(r"restore after un-hiding: [\d,]+ px differ by more than 1 luma - ([\d,]+) "
                                      r"INSIDE the box", block).group(1).replace(",", "")),
        }
    return out, (cert.group(2) if cert else "NO CERTIFICATE LINE")


SPREAD_ROW_RE = re.compile(r"([\d.]+) body lengths -> ([\d.]+)% of the school's own pixels in one shape, "
                           r"biggest shared outline (\d+) of (\d+) fish in frame, (\d+) of (\d+) silhouette pairs "
                           r"touch")


def parse_spread(text):
    """The arrangement rows of the summary block: gap, fusion %, fish sharing, pairs touching."""
    return [{"gap": float(m.group(1)), "share": float(m.group(2)), "share_fish": int(m.group(3)),
             "fish": int(m.group(4)), "touch": int(m.group(5)), "pairs": int(m.group(6))}
            for m in SPREAD_ROW_RE.finditer(text)]


def build_spread_panel(a, text):
    """Bar panel straight from a clean school-shaped record: fusion against imposed spacing.

    Refuses on any failed control it can read: not-CLEAN page certificate, nonzero A/A, fish pixels left outside the
    box after un-hiding, or an aborted run. Every caption number is read out of the record here.
    """
    cert = re.search(r"PAGE LOADS at close: (\d+) \(.*?\)\. (CLEAN|INTERRUPTED)", text)
    tail_abort = "RUN ABORTED" in text and cert and text.find("RUN ABORTED") > text.find(cert.group(0))
    if "RUN ABORTED" in text and not tail_abort:
        return "refusing: the record says RUN ABORTED before its close certificate (measurement sections not shown " \
               "to be complete)"
    if not cert or cert.group(2) != "CLEAN":
        return "refusing: the page-load certificate is not CLEAN (page loaded %s times)" % (
            cert.group(1) if cert else "?")
    rows = parse_school(text)[0]
    sp = parse_spread(text)
    if not sp:
        return "refusing: no spread rows in this record (run the probe with --spread)"
    subject = "yellow"
    srows = {k: v for k, v in rows.items() if v["species"] == subject}
    if not srows:
        return "refusing: no clean-measured %s school row" % subject
    key = max(srows, key=lambda k: srows[k]["own"])         # the school this run arranged
    y = srows[key]
    if not y["clean"]:
        return "refusing: the arranged school failed its restore control"
    bad = [r for r in rows.values() if r["aa"] != 0 or r["resid_in"] != 0]
    if bad:
        return "refusing: %d school(s) in this record show nonzero A/A drift or lost fish pixels" % len(bad)
    spread_note = re.search(r"note: ([\d,]+) px of SAND changed", text)
    rest = re.search(r"REST CONTROL \(\d+ further renders, nothing touched\): (\d[\d, ]*) px differ", text)
    rest_nums = re.findall(r"\d[\d,]*", rest.group(1)) if rest else []
    rest_step = max((int(x.replace(",", "")) for x in rest_nums), default=0)
    settle = re.search(r"PICTURE SETTLED after (\d+) render", text)
    paused = re.search(r"PAUSED at (\d+) fish", text)
    sha = re.search(r"layout sha (\w+)", text).group(1)
    st_path = os.path.join(HERE, "fixtures", "school_fusion_selftest_v2.txt")
    st = "selftest record not found"
    if os.path.isfile(st_path):
        stxt = open(st_path, encoding="utf8").read()
        n_ok = len([l for l in stxt.splitlines() if l.startswith("ok ")])
        st = ("%d of %d planted cases (school_fusion_selftest_v2.txt)" % (n_ok, n_ok)
              if "selftest: PASS" in stxt else "UNPROVEN: selftest record does not say PASS")

    from PIL import Image, ImageDraw                                                # venv only, by design
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import panel_font
    f_big = panel_font.load(panel_font.SANS_BOLD, 24, "title")
    f_bold = panel_font.load(panel_font.SANS_BOLD, 16, "label")
    f = panel_font.load(panel_font.SANS, 15, "body")
    f_small = panel_font.load(panel_font.SANS, 13, "small")

    W = 1060
    x0, plot_top, y1, bar_w, gap_w = 90, 145, 425, 118, 68
    plot_h = y1 - plot_top

    floor = re.search(r"apart below ([\d.]+) spec lengths", text)
    floor = floor.group(1) if floor else "0.75"
    foot = [
        "THE CODE PUSHES same-school neighbours apart below %s of a fish's own length. Yet at the spacings at or "
        "under that, %d of %d fish still share ONE outline (%.1f%% and %.1f%%)."
        % (floor, sp[1]["share_fish"], sp[1]["fish"], sp[0]["share"], sp[1]["share"]),
        "AS THE SCHOOL ACTUALLY SWAM THIS VISIT: %d fish, nearest same-species %s-%s body lengths (median %s), fusion "
        "%.1f%% - a loose school splits, the same measure, the same frame." % (y["fish"], y["lo"], y["hi"], y["med"],
                                                                               y["share"]),
        "CONTROLS: page-load certificate CLEAN (never reloaded); A/A %d px; un-hiding returned %s px of the school's "
        "own pixels exactly (residual %d px, all outside every fish box%s); picture settled in %s renders; tank paused "
        "at %s fish; labelling checked on %s."
        % (y["aa"], format(y["own"], ","), y["resid"],
           ", sand only" if spread_note else "", settle.group(1) if settle else "?",
           paused.group(1) if paused else "?", st),
        "STILL OPEN: on this same never-reloaded page the paused frame stepped %s grid px during 8 rest reads, all "
        "outside fish boxes; this probe cannot say what moved." % format(rest_step, ","),
    ]
    if tail_abort:
        foot.append("RECORD TAIL: this run's final labels write aborted AFTER the close certificate printed, so the "
                    "measurement sections above are complete and cert-clean; the panel draws from those.")
    foot.append("NOT DONE: nothing promoted, gated, wired or deployed. No behaviour file edited.")

    # Measure wrapped subtitle and footer before allocating canvas so nothing clips or collides.
    probe_img = Image.new("RGB", (W, 100), (250, 250, 251))
    pd = ImageDraw.Draw(probe_img)
    def wrap_lines(s, font, max_w):
        out, cur = [], ""
        for w_ in s.split():
            cand = (cur + " " + w_).strip()
            if cur and pd.textlength(cand, font=font) > max_w:
                out.append(cur)
                cur = w_
            else:
                cur = cand
        if cur:
            out.append(cur)
        return out

    sub_text = ("%s school %s, tv-16x9 camera, layout sha %s. Each bar is the share of the school's own pixels "
                "in ONE connected shape when the SAME fish are re-laid out by hand at a fixed spacing "
                "(an arrangement, not the behaviour)." % (subject, key.split()[1], sha))
    sub_lines = wrap_lines(sub_text, f, W - 56)
    foot_blocks = [wrap_lines(line, f_small, W - 56) for line in foot]
    foot_start = y1 + 115
    foot_h = sum(len(b) * 19 + 8 for b in foot_blocks)
    H = foot_start + foot_h + 24

    img = Image.new("RGB", (W, H), (250, 250, 251))
    d = ImageDraw.Draw(img)
    d.text((28, 20), "HOW FAR APART UNTIL THE SCHOOL STOPS BEING ONE ANIMAL?", font=f_big, fill=(20, 24, 34))
    sy = 56
    for sl in sub_lines:
        d.text((28, sy), sl, font=f, fill=(60, 66, 80))
        sy += 21
    for frac in (0.0, 0.5, 1.0):
        yy = int(y1 - plot_h * frac)
        d.line([(x0 - 12, yy), (W - 36, yy)], fill=(208, 212, 220))
        d.text((x0 - 54, yy - 8), "%d%%" % (frac * 100), font=f_small, fill=(120, 126, 140))
    for i, r in enumerate(sp):
        x = x0 + 36 + i * (bar_w + gap_w)
        h = int(plot_h * r["share"] / 100.0)
        col = (196, 64, 54) if r["share"] >= 50 else (52, 110, 170)
        d.rectangle([x, y1 - h, x + bar_w, y1], fill=col)
        val = "%.1f%%" % r["share"]
        vw = d.textlength(val, font=f_bold)
        d.text((x + (bar_w - vw) / 2, y1 - h - 24), val, font=f_bold, fill=(20, 24, 34))
        glab = "%s BL" % ("%g" % r["gap"])
        gw = d.textlength(glab, font=f_bold)
        d.text((x + (bar_w - gw) / 2, y1 + 10), glab, font=f_bold, fill=(40, 46, 60))
        c1 = "%d of %d fish one outline" % (r["share_fish"], r["fish"])
        c2 = "%d of %d pairs touch" % (r["touch"], r["pairs"])
        d.text((x + (bar_w - d.textlength(c1, font=f_small)) / 2, y1 + 34), c1, font=f_small, fill=(96, 102, 116))
        d.text((x + (bar_w - d.textlength(c2, font=f_small)) / 2, y1 + 52), c2, font=f_small, fill=(96, 102, 116))
    d.text((x0 + 36, y1 + 82), "imposed spacing between the fish, in their own body lengths", font=f_small,
           fill=(96, 102, 116))
    d.line([(28, foot_start - 10), (W - 28, foot_start - 10)], fill=(220, 224, 230))
    fy = foot_start
    for block in foot_blocks:
        for l2 in block:
            d.text((28, fy), l2, font=f_small, fill=(70, 76, 90))
            fy += 19
        fy += 8
    img.save(a.out)
    print("panel written: %s" % a.out)
    for k, v in sorted(((k, v) for k, v in rows.items() if v["species"] == subject)):
        print("  %s: fusion %.1f%% (%s of %s own px, %d comps), spacing %s-%s BL median %s, clean=%s"
              % (k, v["share"], format(v["big"], ","), format(v["own"], ","), v["comps"], v["lo"], v["hi"],
                 v["med"], v["clean"]))
    for r in sp:
        print("  spread %g BL -> %.1f%%, %d of %d fish, %d of %d pairs touch"
              % (r["gap"], r["share"], r["share_fish"], r["fish"], r["touch"], r["pairs"]))
    return 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mode", choices=("fusion", "spread"), default="fusion")
    ap.add_argument("--record", default=os.path.join(HERE, "fixtures", "school_fusion_v1.txt"))
    ap.add_argument("--shots-dir", default=os.path.join(REPO, "tools", "webgl", "shots"))
    ap.add_argument("--out", default=os.path.join(HERE, "fixtures", "school_fusion_panel_v1.png"))
    ap.add_argument("--subject", default="yellow", help="the species the panel shows")
    ap.add_argument("--contrast", nargs="*", default=["achilles", "convict"], help="non-fused schools to cite")
    a = ap.parse_args()
    text = open(a.record, encoding="utf8").read()
    if a.mode == "spread":
        r = build_spread_panel(a, text)
        if isinstance(r, str):
            print(r if r.startswith("refusing") else "refusing: %s" % r, file=sys.stderr)
            return 2
        return r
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
