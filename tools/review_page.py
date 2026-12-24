#!/usr/bin/env python3
"""Generate the human-review hub page (tools/review_page/index.html).

Content source is STRUCTURED ONLY (VERIFY-registry law 2026-11-23, ROKU-06 half-1
2026-11-24): the CARDS registry below + the VERIFY registry. The hub renders every
pending human item from those two tables — nothing is phrase-mined out of prose
anymore. A remnant phrase scanner survives as the PROSE LEFTOVER GUARD (see that
section): it re-reads BOARD.md / CURRENT-STATE.md / docs/stories/*.md only to make
sure no still-open human ask lives exclusively in prose; uncovered hits land in a
loud section on the page and fail --check. Evidence files are resolved against the
known shot/pilot dirs. Re-run any time:  python3 tools/review_page.py
Served by tools/review_page/server.py (stdlib, :8083). No dependencies.
"""
import datetime
import html
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
OUT = REPO / "tools" / "review_page" / "index.html"

# URL prefix -> repo-relative dir (mirrored by server.py; keep in sync)
ROUTES = [
    ("/shots", "tools/webgl/shots"),
    ("/pilot", "tools/webgl/pilot"),
    ("/refs", "tools/creatures-photo/ref"),
    ("/creatures", "images/creatures"),
    ("/scenery", "tools/fish-render/scenery"),
    ("/dist", "dist"),
]
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp")

# --- PROSE LEFTOVER GUARD inputs (see the PROSE_LEDGER section for the law) ---
# These do NOT feed the page's card list. They feed prose_leftovers(), which only
# checks whether prose "pending" phrases still hide asks that lack a VERIFY/CARDS
# registry home. Changing PENDING changes what the guard can catch, nothing else.
SCAN_FILES = [
    REPO / "tools/webgl/coord/BOARD.md",
    REPO / "docs/CURRENT-STATE.md",
] + sorted((REPO / "docs/stories").glob("*.md"))

PENDING = [  # phrases marking a row as waiting on the human (guard-only)
    "human verdict pending", "human verdicts", "re-verdict pending", "verdicts pending",
    "awaiting the human", "awaits the human", "awaiting human", "pending the human",
    "needs the human word", "need the human word", "awaits the human word",
    "needs human eyes", "needs the human eye", "needs the eye", "need the eye",
    "eye review pending", "pending eye review", "human's call", "human choice",
    "outstanding item", "the human's art verdict", "art call", "eye-verdicts",
    "review, not a parameter", "queued with the verdict",
]
NEAR_NEGATED = re.compile(r"(?i)\b(closed|resolved|retracting|landed|moot)\b")
# PATH-AWARE SINCE 2026-11-30. The class used to exclude "/", so a qualified token like
# `shots/F12-LM/digest.txt` was captured as the BARE NAME `digest.txt`, which then went
# through the bare-filename rglob fallback and came back as whatever same-named file sorts
# first under the mounts - the VERIFY-40 card was serving `shots/DIET-F12/digest.txt`, a
# DIFFERENT round's evidence, as its own. A wrong link is worse than a missing one: it
# looks verified. Qualified tokens now resolve exactly (the rglob fallback is guarded to
# single-segment tokens, so it only ever guesses where the citation never named a path).
IMG = re.compile(r"(?:[A-Za-z0-9_.{}-]+/)*[A-Za-z0-9_.{}-]+\.(?:png|jpg|jpeg|gif|webp|py)\b")


def resolve_token(tok):
    """Map an evidence token from a doc line to a server URL, or None."""
    parts = Path(tok).parts
    tried = []
    if len(parts) > 1:
        tried += [REPO / "tools/webgl" / Path(*parts), REPO / "tools/fish-render" / Path(*parts), REPO / Path(*parts)]
    tried += [REPO / "tools/webgl" / tok]
    tried += [REPO / dirrel / tok for _, dirrel in ROUTES]  # bare filenames: search each mounted dir
    for p in tried:
        if p.is_file():
            rp = p.resolve()
            for url, dirrel in ROUTES:
                root = (REPO / dirrel).resolve()
                if rp.is_relative_to(root):
                    return f"{url}/{rp.relative_to(root).as_posix()}"
    # Subdirectory evidence (shots/direct2d/*, pilot/archive/*): the IMG token regex
    # only captures the bare filename, and the loop above searches mount ROOTS only —
    # so every thumbnail living in a subdir silently vanished from the page (audit
    # 2026-11-22: anthias/moorish/tang/maomao/eel cards rendered evidence-less).
    # rglob fallback, ROUTES order first-wins, sorted for determinism.
    if len(Path(tok).parts) == 1:
        for url, dirrel in ROUTES:
            root = REPO / dirrel
            if not root.is_dir():
                continue
            for hit in sorted(root.rglob(tok)):
                if hit.is_file():
                    return f"{url}/{hit.resolve().relative_to(root.resolve()).as_posix()}"
    return None


TEXT_EVIDENCE = re.compile(r"(?:[A-Za-z0-9_.{}-]+/)*[A-Za-z0-9_.{}-]+\.(?:txt|md|json|log)\b")
MOUNT_ROOTS = [(REPO / dirrel).resolve() for _, dirrel in ROUTES]
MOUNT_REPO_PARTS = [tuple(p.relative_to(REPO).parts) for p in MOUNT_ROOTS]


def _served_relatives(tok):
    """A citation may reach a mount as `shots/x/y.png`, `tools/webgl/shots/x/y.png`, or a
    bare name. Yield (root, relative path) for every mount the token claims to sit in."""
    parts = Path(tok).parts
    for root, mount_parts in zip(MOUNT_ROOTS, MOUNT_REPO_PARTS):
        if parts[:len(mount_parts)] == mount_parts:          # full repo-style path
            yield root, Path(*parts[len(mount_parts):])
        elif parts[0] == mount_parts[-1]:                    # mount-relative path
            yield root, Path(*parts[1:])
        elif len(parts) == 1:                                # bare name: the mount itself
            yield root, Path(*parts)


def _looks_served(tok):
    """Could the hub have served this, i.e. does the cited path sit inside a mounted
    tree? Measured by the bytes, not by a prefix list: a citation like
    `docs/APPROVALS.md` is a repo pointer the hub never mounts (a dead link would be
    worse than none), while `shots/F12-LM/gone.txt` is evidence that USED to be on disk
    and must be reported rather than vanish. Parent directory exists under a mount and
    the file does not -> served-capable-but-missing."""
    for root, rel in _served_relatives(tok):
        if len(rel.parts) < 2:
            continue          # bare names are guessed by rglob, never reported missing
        p = root / rel
        if p.is_file() or (p.parent.is_dir() and root in p.parents):
            return True
    return False


def resolve_evidence(text, cap=6, text_cap=8):
    """Evidence tokens -> served URLs, images first (they are the verdict frames).

    text_cap was 3 until 2026-12-06, when a card citing five tracked fixtures was found showing three of them with
    no marker at all - the same silent eviction as below, in the opposite direction. Raised to 6, then to 8 on
    2026-12-06 (the number of text fixtures V-68 legitimately cites once its cost record was filed), and paired
    with a
    `CAPPED` finding in --check, because the check is what makes a cap visible either way.

    FIXED 2026-11-30. This took one regex (images + `.py`) and dropped anything else
    with no marker at all, so every WRITTEN digest a card cited - `shots/**/digest.txt`,
    `*-SUMMARY.md`, `MEASURE.json` - vanished from the served page. The blocking item
    (VERIFY-40) was one of them: the human was handed the pictures without the numbers
    that the three roads are measured on. Two laws drove the shape of the fix: (a) a
    text token that names a MOUNTABLE location must never vanish silently - it is now
    reported `evidence off-disk` like a missing image; a bare repo citation such as
    `docs/APPROVALS.md` stays unlinked because the hub does not mount `docs/` and a
    dead link is worse than none; (b) the new links must not evict a verdict frame from
    `cap`, so text evidence gets its own `text_cap` and is appended after the images.
    """
    out, docs, seen, missing = [], [], set(), []
    pairs = [(tok, False) for tok in IMG.findall(text)] + \
            [(tok, True) for tok in TEXT_EVIDENCE.findall(text)]
    for tok, is_text in pairs:
        if tok in seen:
            continue
        seen.add(tok)
        if "{" in tok:
            missing.append(tok)  # brace-globbed series, bytes on another machine
            continue
        url = resolve_token(tok)
        if url:
            (docs if is_text else out).append(url)
        elif _looks_served(tok):
            missing.append(tok)   # a qualified verdict frame may vanish just as quietly
    return ([(u, True) for u in out[:cap]] + [(u, True) for u in docs[:text_cap]] +
            [(m, False) for m in missing[:2]])


def clean_ask(line, pos):
    start = line.rfind(". ", max(0, pos - 200), pos) + 2
    end = line.find(". ", pos)
    s = line[start:len(line) if end < 0 else end + 1].strip(" -*\t")
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\*\*|\\[pvf]", "", s)
    return (s[:260] + "…") if len(s) > 260 else s


def scan_docs():
    """GUARD-ONLY (see PROSE_LEDGER below): phrase-scan the prose docs for
    lines that read as waiting on the human. Their output is never rendered as
    hub cards; it is only reconciled against the VERIFY registry + CARDS so an
    open ask cannot live in prose alone. The matched raw line is kept on each
    entry so the guard can check it for a VERIFY-NN reference / ledger fragment."""
    entries, seen = [], set()
    for f in SCAN_FILES:
        heading = f.name
        for n, line in enumerate(f.read_text(encoding="utf8", errors="replace").splitlines(), 1):
            m = re.match(r"#{2,3} (.+)", line)
            if m:
                h = m.group(1).strip()
                if h not in ("Tasks",):  # generic headings make useless titles; keep last real one
                    heading = h
                continue
            low = line.lower()
            for marker in PENDING:
                pos = low.find(marker)
                if pos < 0:
                    continue
                if NEAR_NEGATED.search(line[max(0, pos - 140):pos]) and "pending" in marker:
                    break
                if (f, n) in seen:
                    break
                seen.add((f, n))
                bold = re.search(r"\*\*([^*]{8,90})", line)
                title = (bold.group(1) if bold else heading).strip()
                if title.startswith(":") or title in ("Volatile runtime state",):
                    break  # fragment or board boilerplate, not a review row
                entries.append({
                    "id": f"auto-{f.stem}-{n}", "pinned": False,
                    "title": title[:90],
                    "ask": clean_ask(line, pos),
                    "evidence": resolve_evidence(line),
                    "src": f"{f.relative_to(REPO)}:{n}",
                    "line": line,
                })
                break
    return entries


CURATED = [
     ("school-fusion-71",
      "A SCHOOL OF FIVE FISH DRAWS AS ONE ANIMAL",
       "Witness pass A12 showed the yellow tangs as one yellow mass with a few heads stuck on it. That was an eye "
       "report. This round built the ruler, and the ruler says the eye was right.\n\n"
       "WHAT THE WORDS MEAN.\n"
       "School = fish of one kind that swim together.\n"
       "Body length = one fish's own nose-to-tail distance, used here as the ruler.\n"
       "Shape = a set of touching pixels, which is what the eye gets as one thing.\n"
       "Grid = the analysis counts half-resolution pixels, so every pixel figure below is one grid cell.\n"
       "Layout sha = a fingerprint of the exact positions in one tank.\n"
       "Page loads = how many times the browser fetched the studio page during one measurement. One is the clean "
       "case. More means the picture was replaced under the probe.\n"
       "Witness = one round of looking at frozen frames.\n\n"
       "WHAT THE PROBE DOES. It freezes the tank and renders a frame. Then it hides one school and renders again. The "
       "pixels that change are that school's own pixels, and the probe counts how many separate shapes they form. The "
       "same fish can then be re-laid by hand at a chosen spacing, in the same frozen frame. New instrument: "
       "pilot/school_overlap_probe.py.\n\n"
       "THE FAULT. On the television camera, 5 yellow tangs sit 0.45 to 0.74 body lengths from their nearest neighbour, "
       "and the median is 0.53. Half a fish. Their pixels fall into 94 shapes, and the biggest shape holds 6,863 of the "
       "school's 7,170 pixels. That is 95.7 percent of the school in one connected outline. The next shape down is 34 "
       "pixels.\n\n"
       "THE OTHER VISIT, SPREAD OUT. The tank is re-seeded randomly per visit, so one run measures one tank, stamped "
       "with a layout sha. The clean visit this round (sha be8e955642f3) drew 4 tangs a median 1.23 body lengths from "
       "the nearest neighbour. That school split at 51.1 percent, with 2 of 4 fish in one outline, and it lost no fish "
       "pixel on un-hiding. So a school at half a fish apart fuses, and one about a fish apart mostly does not.\n\n"
       "IT IS NOT A RULER THAT CALLS EVERYTHING FUSED. Three achilles tangs, 1.05 to 1.34 body lengths apart, split down "
       "to 41.7 percent, with 920 pixels in the leading shape. Two convict tangs, 0.77 body lengths apart, split at 49.9 "
       "percent. That is two fish and two shapes, which is the answer the measure should give. A lone fish has no "
       "same-species neighbour, so it reports nothing at all.\n\n"
       "WHAT SPACING BUYS YOU. Same fish, same frame, re-laid in a row by hand at a set gap. That is an arrangement, "
       "not the shipped behaviour, and the fish went back after every step. At 0.5 body lengths the school holds 95.1 "
       "percent fused, with 4 of 4 fish in one outline. At 0.75 it is still 94.1 percent, and 4 of 4 fish share. "
       "Spreading to 1.0 body length drops it to 27.3 percent, with 1 of 4 fish sharing. At 1.5 and 2.0 it stays near "
       "25.5 percent. The break sits between three quarters of a fish and a whole fish. Option A therefore has a "
       "measured price of about one body length, and the code's separation floor of 0.75 sits below that break.\n\n"
       "WHERE THE CROWDING COMES FROM. `fish.js` spaces a new school by a length-derived gap plus a fixed offset, and "
       "this probe cannot see that gap: it measures the fish as rendered, from their own bounding boxes. So the one "
       "safe reading is that the live behaviour brings them closer than the spawner left them, and the exact spacing law "
       "is a read of code, not a number this card may quote. No line was named and no code was changed.\n\n"
       "HOW THIS DIFFERS FROM V-20. That signed verdict is about school SHADOWS stacking on the sand. This is the fish "
       "themselves, in the water column, seen from the front.\n\n"
       "CONTROLS, AND A FAULT THIS ROUND FIXED. Every figure on this card is quotable now, and some were not last "
       "night. The studio server live-reloads every open page when a file under tools/webgl changes. A probe that "
       "writes its own record into that tree reloads the page it is measuring. Measured A/B: a run writing there died "
       "with a navigation and 53 page events; the identical run writing outside it completed with 0. Eight runs had "
       "already died that way. One left a 1,256-pixel change in a frame that should not change. The probe now keeps "
       "in-flight evidence in unwatched tmp/, and it prints its page loads. The clean visit above loaded one page, at "
       "pause and at close, and says CLEAN on its own line. Its A/A read twice with nothing touched: 0 px. Its fish "
       "pixels all returned. The counting code passes 23 of 23 planted cases, including a touching pair that must merge "
       "and a corner touch that must not.\n\n"
       "ONE OPEN INSTRUMENT QUESTION, NOT SILENT. Even on that never-reloaded page, the frozen frame moved. Settling "
       "took 8 renders, and 8 further renders of the untouched paused frame stepped once by 5,872 grid pixels, all of "
       "them outside every fish box. So a paused tank is not a dead still picture. Numbers survive it by being "
       "differences between two renders of one settled frame. This probe cannot say what moves.\n\n"
       "HOW TO SEE IT. With the studio on :8091, from tools/webgl:\n"
       "`.venv/bin/python tools/webgl/pilot/school_overlap_probe.py --view tv-16x9 --only-school-of yellow --spread yellow --spread-gaps "
       "0.5,0.75,1.0,1.5,2.0 --record pilot/fixtures/school_spacing_tv_v7.txt`\n"
       "Touch nothing under tools/webgl while it runs, about twenty minutes. Read the page-loads line before "
       "believing any pixel figure. For the fused frame pair instead, drop --only-school-of and --spread, and point "
       "--record at the v1 fixture. Then rebuild both pictures from the records, never from typing:\n"
       "`.venv/bin/python tools/webgl/pilot/school_fusion_panel.py --mode spread --record "
       "tools/webgl/pilot/fixtures/school_spacing_tv_v6.txt --out tools/webgl/pilot/fixtures/school_spread_panel_v1.png`\n"
       "Both panel modes refuse to draw from a run that failed its own controls.\n\n"
       "YOUR CALL. A, widen the school, which is a behaviour edit and needs your word, then re-shoot the frames and "
       "re-run this probe as the check. Measured, A means about one body length of nearest-neighbour spacing. B, keep "
       "the bunching, because real tangs do cluster, and let the probe stand as a reported number. Option C is to "
       "record only, and change nothing.\n\n"
      "VERDICT 2026-12-07: A - widen. EXECUTED twice. Step 1 (c3c8c0e): the 3D floor to 1.0 body "
      "length. It held in 3D - median 1.00/1.19/1.01 spec lengths over three clean visits - yet "
      "fusion stayed 43.7-67.0%. The 2D picture named why: pairs spent their gap along the sight "
      "line. Step 2 (shipped 2026-12-07): a camera-aware floor, spacing pairs also in the view plane. Fusion "
      "then read 25.4% and 28.5% on two cert-clean visits. The projected gaps read 0.2 and 0.48 "
      "fish-widths, and the suite ran all green. A third visit voided itself on its own control - the control "
      "working, not the fish failing. Root eye on the frames: every tang now a distinct animal, "
      "still a school. Records: pilot/fixtures/school_lateral_floor_v14_4.txt and _v14_5.txt.\n\n"
      "THE HONEST RANGE, AND A FLOOR I MISSED (three more clean visits this night, shipped bytes). "
      "Six readings now span 18.5-43.5 %. The percentage has a floor: the largest shape is always "
      "at least one fish's own body. A school that fused nobody still prints one fish's share - "
      "18.5 % of a 6-fish school, about 28 % of a 4-fish one. The line to read is the sharing "
      "count, not the percent. Four of the six visits print '1 of N fish share': zero pairs "
      "fused. Two print '2 of N': exactly one sight-line pair, and the eye confirms both. So the "
      "floor holds; what is left is one pair on some seeds - named, unfixed. Your A-widen verdict "
      "stands, and these readings are what it bought. Records: "
      "pilot/fixtures/school_fusion_v15_1.txt, _v15_2.txt, _v15_3.txt, _v15_4.txt, "
      "school_lateral_floor_v14_4.txt and _v14_5.txt.\n\n"
      "THE CURVE, RE-PRICED ON THE SHIPPED FLOOR (lane SCH-16). The same hand-laid-out row, taken "
      "again after the floor shipped. At 0.5 body lengths the school is one animal: 3 of 3 fish "
      "share an outline. From 0.75 lengths up, nobody fuses: every step prints 1 of 3, the "
      "one-fish floor. Before the floor, the same arrangement at 0.75 lengths fused 4 of 4. The "
      "school this visit actually swam at prints 1 of 3 too, at a median 1.22 lengths. Records: "
      "pilot/fixtures/school_spacing_tv_v7.txt and the v6 record beside it; the panel below is "
      "drawn from the new one.",
      "pilot/fixtures/school_fusion_panel_v1.png, pilot/fixtures/school_spread_panel_v1.png, "
      "pilot/fixtures/school_spread_panel_v2.png, "
      "shots/SCHOOL-tv-16x9-s3-with_d830d51d12a7.png, "
      "shots/SCHOOL-tv-16x9-s3-hidden_d830d51d12a7.png, "
      "shots/SCHOOL-tv-16x9-yellow-with.png, shots/SCHOOL-tv-16x9-yellow-hidden.png, "
      "shots/SCHOOL-tv-16x9-s4-with_f4fe87895699.png, shots/SCHOOL-tv-16x9-s4-hidden_f4fe87895699.png, "
      "pilot/fixtures/school_fusion_v1.txt, pilot/fixtures/school_spacing_tv_v5.txt, "
      "pilot/fixtures/school_spacing_tv_v6.txt, pilot/fixtures/reload_harness_v1.txt, "
      "pilot/fixtures/school_fusion_selftest_v2.txt, pilot/fixtures/line_audit_frames_a12_v1.txt",
      "tools/webgl/pilot/school_overlap_probe.py, tools/webgl/pilot/school_fusion_panel.py, tools/webgl/fish.js, "
      "docs/DECISION-LOG.md"),
    ("ceiling-hue-tonemap-70",
     "THE CEILING IS NOT THE COLOUR THE LIGHT RIG AUTHORS",
      "A witness pass called the top of the water a violet wash. This round measured it. The frame is not violet, "
      "and we now know which part of the pipeline moves it.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "Hue = the colour name, in degrees on a wheel: violet is 273 and magenta is 300, both by definition.\n"
      "Saturation = how strong a colour is, from 0 (grey) to 1 (full colour).\n"
      "Tone map = the step that squeezes bright light down into an 8-bit picture, and it is not innocent about "
      "colour.\n"
      "Band = a slice of rows, measured on its own.\n"
      "Witness = one round of looking at frozen frames.\n\n"
      "WHAT THE RIG AUTHORS. The backdrop's top colour is 0x9b30f0, which is hue 273.4 at saturation 0.800.\n\n"
      "WHAT THE FRAME RENDERS. Measured 2026-12-06 on the poster camera, the top band (rows 0-49) reads hue 282.8 "
      "and saturation 0.599. The colour name sits 9.4 degrees past violet. The strength has lost a quarter of "
      "itself. It gets worse down the frame, because the shader mixes in the teal mid colour. The lowest band reads "
      "hue 243.4 and saturation 0.273.\n\n"
      "WHAT MOVES IT. The probe reads one frozen frame twice: once with the tone map, once without. With it on: "
      "hue 282.8, saturation 0.599. With it off: hue 269.9, saturation 0.663. The tone map alone pushes that colour "
      "a full 12.9 degrees toward magenta on the top band. But the paleness is not mostly its doing. Of the 0.201 "
      "of saturation "
      "the band loses, 0.137 goes before the tone map, in the gradient and the painted light. The probe adds the "
      "two hops back together, and they match.\n\n"
      "WHAT IS NOT WRONG. My eye first called the top left corner a diagonal line. Measured, it is not one. The "
      "tool that found the far sheet edge is calibrated on 7 of 7 planted controls. It reports 0 candidate "
      "straight lines in rows 0..200 of all six witness frames. In four of the six frames, 99.9% of the "
      "adjacent-pixel steps in that band sit under one single luma. Two frames break that: 5.5 luma in the "
      "off-corner view, 40.2 in the reef-wall view. Plankton and fins cross the top of those pictures. That "
      "is speckle, not a seam.\n\n"
      "WHAT A FIX COSTS. The probe set candidate ceilings live in the page, then put the shipped one back. "
      "Candidate one, 0x8630f0, lands at hue 274.8, which is within 1.4 degrees of the violet that was authored. "
      "Candidate two, 0x6d21ff, is bluer and stronger: hue 266.9, saturation 0.66. No file was touched. The restore "
      "control returned the frame to 0.0 luma.\n\n"
      "WHAT I DID NOT DO. No art, no shader or uniform change, no gate, no manifest, no deploy. The television "
      "keeps v0.25.47.\n\n"
      "HOW TO SEE IT. From the repo root:\n"
      "`.venv/bin/python tools/webgl/pilot/ceiling_hue_probe.py --sweep --shots tools/webgl/shots`\n"
      "It reads the shipped frame, then the same frame with the tone map off. It saves a picture of each look, "
      "and restores the page afterwards. It refuses to quote any number if its own restore control fails.\n\n"
      "YOUR CALL. A, pre-compensate the authored ceiling so the frame lands on violet, using the measured "
      "candidate. B, keep the mauve instead, because the signed PSYCHE pass wanted an alien tint. Option C is to "
      "record only, and change nothing.",
      "pilot/fixtures/ceiling_sweep_panel_v1.png, shots/CEILSWEEP-shipped.png, shots/CEILSWEEP-8630f0.png, "
      "shots/CEILSWEEP-6d21ff.png, pilot/fixtures/ceiling_hue_v1.txt, "
      "pilot/fixtures/line_audit_frames_a12_v1.txt, pilot/fixtures/line_audit_selftest_v1.txt",
      "tools/webgl/pilot/ceiling_hue_probe.py, tools/webgl/water.js, tools/webgl/README.md, docs/DECISION-LOG.md"),
    ("fish-shadow-depth-69",
      "SHADOWS ARE TWICE AS DARK AS THE NOTES SAY",
       "One line of the witness list quotes a shadow number. It was measured once, by hand, on 2026-11-08, and "
       "nothing in the repo could re-measure it. Now something can, and the number has moved.\n\n"
       "WHAT THE WORDS MEAN.\n"
       "Shadow map = the dark shape a light throws.\n"
       "Depth = how much darker that patch is than the sand beside it, in percent.\n"
       "Intensity = how black a shadow is allowed to go.\n"
       "Witness = one round of looking at frozen frames.\n\n"
       "HOW I MEASURED. Freeze the tank, render one frame with the shadow map on, then render that same frame with "
       "it off, and divide the difference. That is the original method, so both numbers describe the same thing. The "
       "probe is `pilot/shadow_depth_audit.py`, and it checks its own toggle: two reads that should agree differ by "
       "0.000 luma, and putting the casters back returns the frame to 0.000.\n\n"
       "WHAT TODAY MEASURES. Shadows darken 2.62% of the poster frame, against the 2.3% the notes claim, so their "
       "reach is right. Their depth is not: 23.3% today, against the 9.5% on the list. Two thirds of those dark "
       "pixels belong to coral and rock rather than fish, and the fish alone give 7,320 px at a mean depth of 27.5%.\n\n"
       "THE GEOMETRY PASSES, AND PASSES WELL. The light sits 69 degrees up. For each fish I walked a straight line "
       "down that ray to the sand and projected the landing point with the page's own camera. The expected patch fell "
       "inside a measured one for 18 of 18 fish, a median of 0.4 px from the nearest shadow pixel and 0.6 px at "
       "worst. Nothing is detached from its fish. The probe prints its own worst case too, so if a shadow "
       "ever drifts off, the next log shows it and this card goes stale in public instead of quietly.\n\n"
       "THE KNOB, SWEPT. Today's intensity is 0.85, the value that 2026 note itself raised. Here is the measured "
       "ladder, each rung measured against the same shadow-free frame. At 0.85 the mean depth is 23.3%; at 0.70, 18.9%; "
       "at 0.55, 14.7%; at 0.40, 10.8%, over 2.42% of the picture. That last rung is the 2026 depth again, so "
       "the old note was honest and the tank drifted underneath it while nobody watched the dial.\n\n"
       "WHAT I DID NOT DO. No files were edited, and no value stayed changed. The ladder ran in the live page and "
       "the shipped value went straight back, which the restore control confirms at 0.000 luma. Nothing here is "
       "promoted, wired or deployed, and the television keeps v0.25.47.\n\n"
       "HOW TO SEE IT. From the repo root:\n"
       "`.venv/bin/python tools/webgl/pilot/shadow_depth_audit.py --views wide,low-sand`\n"
       "It prints depth, spread, coverage, the fish-versus-reef split and its own control reads, and it writes no "
       "files. Add `--intensity-curve 0.85,0.7,0.55,0.4` to see the ladder.\n\n"
       "YOUR CALL: A, keep today's shadows and let me rewrite the claim to the measured numbers, dated and with the "
       "probe named. B, soften the light toward 0.40, where the depth comes back near 10.8%, and let me re-shoot the "
       "witness frames. C, record it and move on.",
       "shots/V69/shadow-depth.png, shots/V69/shadow_audit.log, pilot/fixtures/shadow_depth_audit_v1.txt, "
       "pilot/fixtures/shadow_geom_v1.txt, pilot/fixtures/shadow_patch_wide_on_v1.png, "
       "pilot/fixtures/shadow_patch_wide_shadowoff_v1.png, pilot/fixtures/shadow_patch_wide_nofishcast_v1.png",
       "tools/webgl/pilot/shadow_depth_audit.py, tools/webgl/README.md, AGENTS.md, docs/DECISION-LOG.md"),
    ("far-reef-sheet-edge-68",
     "A FAINT FAR SHEET STILL ENDS INSIDE ONE FRAME",
      "Two rules here are structural, and both rested on somebody having looked. This round built the "
      "measuring. One of the two tools asks the render itself what it contains, and that one found a "
      "break.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "sheet = a flat picture, stood up in the water.\n"
      "trace = naming every sheet, then where its edges land.\n"
      "witness = one round of looking at frozen frames.\n\n"
      "WHAT THE TANK HOLDS. I read the live scene instead of guessing. It holds three flat sheets: the "
      "painted backdrop, the sand, and one distant reef picture 36 units back. That third one is 120 units "
      "wide and is drawn at 12 percent strength. The first two are wider than any camera can see.\n\n"
      "WHERE IT FAILS. In the off-corner view, the right edge of that reef sheet lands inside the picture. It "
      "runs 266 px, from y 351 down to y 616, and stops in open sand. I traced eight cameras: the six witness "
      "views plus the studio's own two preset cameras, which sit far closer in. Only that off-corner view "
      "breaks, and no other sheet ends inside any of them. The other slot's saved views carry no recorded "
      "camera, so those could not be traced at all. That is a gap, not a pass.\n\n"
      "THE RULE IS ALREADY WRITTEN DOWN, AND NOT ENFORCED. One line below that call sits a comment about "
      "the other background layer: 140 wide, so its side edges leave the frame, no plane edge inside it. "
      "That is the law, in the file, in someone's words. It was written for the layer that got switched "
      "off, and nothing ever asked the layer that stayed whether it held.\n\n"
      "WHY YOU DO NOT SEE IT. So I priced the line. I drew the frame with that sheet and without it, and "
      "subtracted. The sheet darkens the water behind it rather than lighting it, and the step across its "
      "edge is 0.273 luma. An ordinary column of this picture steps 0.33 all by itself, with no sheet in it, "
      "and 4.1 at the 99th percentile. So the edge is softer than sand the eye already accepts, and every "
      "still looked clean for a month. It stays invisible only while the sheet stays faint, because its art is "
      "solid all the way to its border (edge column alpha 201 of 255). A stronger sheet, or a closer camera, "
      "would show the seam with no other warning. Read the last picture below for these figures. The two above "
      "it came from runs that failed their own controls, for a reason this round could not name, so nothing here "
      "rests on them. The first of those also calls this dip a lift.\n\n"
      "WHAT A FIX COSTS. Borrowing the number from that comment, I widened this layer to 140 in the live "
      "page and touched no file at all. With it widened, 0 sheet edges end in frame in any of the eight "
      "cameras I traced. The whole frame then moves by 0.485 luma on average, and 7.85 at the 99th "
      "percentile, across 149,662 of its 1,024,000 pixels. The far reef simply sits a sixth wider.\n\n"
      "HOW MUCH IS ENOUGH. So I swept widths and read where the side edge lands, in picture pixels, one fixed "
      "camera. At 120 it sits 50 px inside. At 125, 24 px inside. At 128, 9 px inside. At 130 it lands on the "
      "border, which is not a fix. At 135 it is 24 px outside, and at 140, 49 px outside. The number already "
      "written in the file is therefore the one worth taking: 140 leaves room, and the smallest passing width "
      "leaves none.\n\n"
      "WHAT I DID NOT DO. Nothing here was edited, promoted, wired or deployed, and the television keeps "
      "v0.25.47.\n\n"
      "HOW TO SEE IT. Run this from the repo root:\n"
      "`.venv/bin/python tools/webgl/pilot/plane_edge_trace.py`\n"
      "It prints every sheet the scene holds, and calls each edge ENDS IN FRAME, LEAVES, or OFF-FRAME, for "
      "every recorded camera view. Add --with-presets to trace the studio cameras too, and --widths 120,130,140 "
      "to sweep the fix without editing anything. The plain trace writes no files, and the record flag writes "
      "only the path you name. For the luma figures, add `--cost-ab corner-left --cost-ab-width 140 "
      "--cost-ab-record tmp/cost.txt --cost-ab-frames TAG`: the same frame drawn with the sheet and without it, "
      "which is where 0.273 and 0.485 come from.\n\n"
      "YOUR CALL: A, widen that layer from 120 to 140, as the file already asks, and re-shoot the witness "
      "frames. B, keep the width and keep the trace as a report-only check. C, record it and move on.",
      "shots/V68/bg-reef-edge.png, shots/V68/widened-140.png, shots/V68/plane_trace-sweep.log, "
      "pilot/fixtures/line_audit_scene_trace_v1.txt, pilot/fixtures/line_audit_width_tolerance_v1.txt, "
      "pilot/fixtures/line_audit_camera_sweep_v1.txt, pilot/fixtures/far_sheet_facts_v1.txt, "
      "pilot/fixtures/far_reef_sheet_cost_v1.txt, pilot/fixtures/sheet_edge_cost_panel_v1.png, "
      "shots/V68/plane_trace-tolerance.log",
      "tools/webgl/pilot/plane_edge_trace.py, tools/webgl/pilot/frame_line_audit.py, tools/webgl/water.js, "
      "docs/DECISION-LOG.md"),
    ("sea-fan-speckle-66",
     "THE REEF'S SEA FAN BREAKS UP INTO SPECKLES AT POSTER DISTANCE",
      "A witness pass is the round freezing live frames and looking at them on purpose. Six views, eighteen "
      "fish, and no idling while verdicts sat. Two of my own guesses died in the measuring, and the one "
      "that survived is this card.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "witness = one round of looking at frozen frames.\n"
      "fan = the sea-fan coral, with thin branches.\n"
      "face = one flat piece of a 3D model.\n\n"
      "WHAT THE PANEL SHOWS. On the left is the reef exactly as it runs now. In the middle I switched the "
      "scan fans off, and the speckle went with them, which is how I know the fans own it. The small "
      "picture on top marks where in the frame you are looking.\n\n"
      "WHY IT SPECKLES. This fan sits 65 units back, so it only covers 57 by 56 pixels, yet it carries "
      "71,998 faces. Roughly 22 of them land inside every single pixel. Branches thinner than a pixel cannot "
      "be drawn, so what you see is their leftovers.\n\n"
      "WHY PAINT IS NOT THE ANSWER. The fan's colour was signed off twice, and this is not a colour fault "
      "at all. You cannot paint a shape the screen has no room for.\n\n"
      "WHAT I GOT WRONG FIRST. I blamed the drifting snow, and the check said no: hiding all 420 snow motes "
      "moved one pixel of that box. The snow was innocent, so my wrong guess is on the record too.\n\n"
      "WHAT I HAVE NOT DONE. Nothing was repainted, moved, gated or shipped, and the reef runs exactly as "
      "it did this morning.\n\n"
      "HOW TO SEE IT YOURSELF. From the repo root:\n"
      "`.venv/bin/python tools/webgl/pilot/pixel_attribution.py --box 478,468,548,522 --tag ATTRP`\n"
      "That switches one object group off at a time and counts the pixels the box loses, so a claim about "
      "the picture comes with the object's name attached. No files are written.\n\n"
      "YOUR CALL: A, give the far fans a lighter model, so the shape survives small. B, move the fans "
      "nearer, where the shape already survives. C, keep it as it is.",
      "shots/V66/fan_stipple.png, shots/V66/fan_instances.txt, shots/V66/live_density.txt, "
      "pilot/fixtures/fan_speckle_attribution_v1.txt",
      "tools/webgl/pilot/pixel_attribution.py, tools/webgl/pilot/reef_screen_density.py, "
      "tools/webgl/pilot/reef_detail_density.py, docs/APPROVALS.md, docs/DECISION-LOG.md"),
("far-fan-card-72",
 "THE FAR SEA FANS NOW DRAW AS FLAT CUTOUTS - DOES THE PICTURE LOOK RIGHT?",
  "You already chose A for the sea fans: give the far ones a lighter model. This shows the "
  "result of that choice and asks one thing - does it look right in the tank.\n\n"
  "WHAT THE WORDS MEAN.\n"
  "Sea fan = an upright coral with thin branches, like a feathery fan.\n"
  "Scan = a real 3D model built from a photo set, so it carries many faces.\n"
  "Face = one flat piece of a 3D model.\n"
  "Bake = the tank builds art the first time it needs it, then keeps it in memory.\n"
  "Witness = one round of looking at frozen frames.\n"
  "Cutout = a flat picture on a thin sheet, used instead of a 3D model far away.\n"
  "Crossed sheet = two sheets standing like an open book, so the fan reads from the side too.\n\n"
  "WHAT CHANGED. A far fan sits about 65 units back, so it covers only 57x56 px. "
  "The old scan carried about 72,000 faces there - about 22 in one pixel. Branches that thin "
  "cannot be drawn. So the fan broke into speckles. The far fans are now one crossed "
  "cutout: 8 faces, baked from our own scan. Coverage against the true shape is 1.078, 1.129 "
  "and 1.103 at three view angles, so it never under-covers. Two sheets stand where one "
  "stood - that tiny over-coverage is the whole cost.\n\n"
  "WHY IT SHOULD READ AS A FAN, NOT A CARD. The bake keeps the fan's real shape and colour. "
  "Because that same shape cuts its shadow, the sheet should not paint a solid rectangle of "
  "shade on the sand. Two checks had to land first. The shadow witness measured each fan "
  "shown, hidden, and fully solid. No fan added a dark patch on the sand: zero pixels, in "
  "six groups, two probes. All darkening found sat inside the fan art itself. One far "
  "group stands past the sun's shadow range. The others sit inside it, and shade nothing. "
  "The wiring readback counted 24 sheets live, four "
  "planes on each far fan. There the shadow cut reads 0.5, and the only console miss was "
  "the browser's own favicon. In the built page, some far fans share one sheet material. "
  "The probe measured each fan on its own copy, so no number leaks between fans.\n\n"
  "HOW TO LOOK. Open the studio at http://<CANONICAL_HOST>:8091/tools/webgl/ (slot A port map). "
  "The cutouts stand in the back ring, where the full scans used to sit. Compare them with the near fan at mid-left, "
  "still a full scan. The three frames below are the poster view and the two witness cameras.\n\n"
  "WHAT I HAVE NOT DONE. Nothing is deployed or shipped. The running page still uses the old "
  "full scans until you accept this. The cutout file waits at tmp/v66/fan_far_card.glb.\n\n"
  "YOUR CALL: A, accept the cutout far fans and move them into the shipped art. B, keep the "
  "full scans for now. C, accept nothing until I thin the cutout, where it reads too thick "
  "from the side.",
  "shots/V66/rewitness_poster.png, shots/V66/rewitness_corner-left.png, shots/V66/rewitness_low-sand.png, "
  "pilot/fixtures/fan_card_coverage_v2.json, pilot/fixtures/fan_card_shadow_v1.txt, "
  "pilot/fixtures/fan_card_projection_v1.txt, "
  "pilot/fixtures/fan_card_shadow_coverage_v1.txt, "
  "pilot/fixtures/v72_fan_attribution_v1.txt, "
  "pilot/fixtures/fan_card_shadow_coverage_verdict_v1.txt",
  "tmp/v66-card-shadow-brief.md, docs/APPROVALS.md, docs/DECISION-LOG.md"),
("gtao-seam-card-73",
  "AO no longer steps at the reef edge - is the fixed frame what you want shipped?",
  "The reef sheet met the ambient occlusion pass at the sand line, and the join stepped. "
  "A new state removes the sheets from that pass and fades the effect with distance. "
  "It measured clean on every band. Shipping it is your word, not mine.\n\n"
  "WHAT CHANGED. Ambient occlusion (AO) darkens crevices. It forms its idea of a crevice by "
  "reading the depth of every object. That includes the flat backdrop sheets ending at the "
  "sand line. Their edge used to draw a hard dark row. Now those sheets skip the depth pass, "
  "and the darkening fades with distance, as water fog does. We call this the fogged-exclusion "
  "state. The probe priced six seam bands against the same frame with AO off. None stepped "
  "more than 0.371 luma; five barely moved at all. A half-measure, exclusion without the fade, "
  "still painted a twelve-luma shelf where the sea floor ends. Fogged, that shelf reads under "
  "one luma, matching the AO-off frame. Foreground corals keep their contact shadow: it reads "
  "3.42 luma deep there, against a 1.5 floor. We also ran the page with this wired in as "
  "production. Every seam band read within 0.031 luma of the AO-off frame, and coral shadows "
  "held at 3.4.\n\n"
  "HOW TO LOOK. The first three frames come from the test page running the fix. The wide view "
  "sits beside the plain AO-off frame, then the surface view follows. The last frame is the "
  "page as it ships today. Its edge step is real: twenty-seven luma at the sand line against "
  "six fixed.\n\n"
  "YOUR CALL: A, accept the fogged-exclusion state into the shipped page. B, keep today's "
  "pass as is. C, accept nothing until you see the live page side by side first.",
  "shots/GTAO-SEAM-wide-0_shipped.png, shots/GTAO-SEAM-wide-2_nogtao.png, "
  "shots/GTAO-SEAM-surface-0_shipped.png, shots/GTAO-SEAM-v2b/GTAO-SEAM-wide-0_shipped.png, "
  "pilot/fixtures/gtao_horizon_seam_v2.txt, pilot/fixtures/gtao_horizon_seam_v2b.txt, "
  "pilot/fixtures/gtao_seam_wired_v1.txt",
  "tmp/gtao-seam-v2-brief.md, tmp/gtao-seam-v3-wire-brief.md, docs/APPROVALS.md, docs/DECISION-LOG.md"),
("gate-cov-card-74",
  "The green chromis is painted about twice as bright as its photo - fix it, waive it, or leave it?",
  "A new audit measured every fish sheet against the photo that art was made from. "
  "One fish stands apart, and it is not a new arrival. The green chromis reads twice the fleet "
  "median against its own photograph. This is not the gate guessing. Two different methods agree.\n\n"
  "WHAT WE MEASURED. The fleet tone gate scores each sheet's brightness against its own photo. "
  "Most fish sit near 1.13. The chromis reads 2.24, and 2.31 after we drop green pixels from the "
  "photo side. That matters: its photo mask holds 22 percent saturated green, so the honest number "
  "is the green-rejected one. The eye agrees with the math. The panel shows the painted sheet beside "
  "the source cutout: pale yellow-green art, deep teal photo.\n\n"
  "THE BACKSTORY. This wash was logged in November, from the skin side. The skins were authored "
  "too bright against the references. The new audit confirms it end to end, at the shipped sheet, "
  "with the fleet's own yardstick.\n\n"
  "THE WIDER FINDING. The tone gate checks 16 of 24 shipped species. Seven of the eight unseen fish "
  "measure in band now. The chromis is the one wall between us and a gate that sees the whole fleet.\n\n"
  "YOUR CALL. A - re-tone the chromis skin toward the photo, re-film, and re-measure with the same "
  "probe. B - keep the current look; log a named waiver, and extend the gate to all 24 species. "
  "C - change nothing; the audit stays report-only and the gate stays blind to eight species.",
  "shots/GATE-COV/chromis_vs_photo_v1.png, pilot/fixtures/gate_cov_v1.txt",
  "tmp/v74-card-draft.md, docs/APPROVALS.md, docs/DECISION-LOG.md"),
 ("paint-ceiling-card-75",
  "The painted eye cannot pass the eye law at sprite size - repaint, re-domain, or accept?",
  "You signed the paint route for the pale garibaldi eye: grow a bright band around the "
  "pupil on the skin, then re-film. We did that, through the real film chain, and the "
  "check still fails. Tonight we measured why, and the answer is arithmetic, not art.\n\n"
  "WHAT THE WORDS MEAN.\n"
  "band = the pixels ringing the pupil. The eye check weighs that band against the head, "
  "and demands 1.35 times the head brightness there.\n"
  "cell = one sprite frame, about 110 pixels wide.\n"
  "GLB = the 3D fish model the film renders. The paint instead lives on a flat skin image.\n"
  "cleared = a human signed that fish off in a past look.\n"
  "halo = the pale glow a paint leaves around the pupil.\n\n"
  "WHAT WE MEASURED. On the garibaldi cell the head reads 89-95 luma, the band 85: ratio "
  "0.95. Passing costs about +31 luma. The projection keeps only a tenth of a texture's "
  "brightness lift. The signed paint carried +43 on the skin and arrived as +2. So we "
  "painted a white-hot ladder: four squares up to pure white, filmed through the same "
  "chain. Inside the measured window it survived as +13, ratio 1.02. White cannot go "
  "brighter than white, and that window sits six pixels wide beside a dark pupil - the gap "
  "is structural at this eye size.\n\n"
  "WHY OTHER FISH PASS. Every fish cleared here has a darker head: 33.7-98.5 luma, most under "
  "84. On a head of 33.7, the bar costs only +14. The three that fail now are all bright "
  "heads with small projected eyes: garibaldi 0.95, mandarin 0.85, puffer 0.93, on the "
  "shipped sheets.\n\n"
  "HOW TO LOOK. The panel's top row shows three garibaldi eyes at eight times zoom: no "
  "paint, the signed paint, the white ladder. The halo is visible on the third. The bars "
  "give the gate's own readings: 0.93, 0.95, 1.02, under the red line at 1.35. Reproduce "
  "any number with: .venv/bin/python tools/webgl/pilot/eye_readability_probe.py --file "
  "images/fish/garibaldi_damselfish_r.png\n\n"
  "CORRECTION 2026-12-08: fact-4 eye-r / swim-sheet eye_readability_probe --file readings "
  "on this card are MISCUT artifacts; regime-honest path is eye_regime_pair / TURN2 ledger "
  "(fixture v64_paint_transfer_ceiling_v1 SUPERSEDED).\n\n"
  "YOUR CALL. A - anatomical repaint. Give the face a pale marking that covers area, not "
  "just amplitude, then re-film and re-measure. The pigment gate and fleet legend keep "
  "their veto. One fact first: the source photo shows an evenly orange head, a thin "
  "dark-rimmed eye. No broad pale band exists in life. This option invents a marking. "
  "B - widen the rule's domain. Stop judging bright-headed filmed fish by contrast ratio - the "
  "E1 posture, now with tonight's eye-size finding. Clear these eyes by your tank-scale "
  "look plus pupil contrast. C - hold. Ship stays, the check stays red on these three, "
  "and the call waits for a bigger-cell route.",
  "shots/V64/paint_ceiling_panel_v1.png, pilot/fixtures/v64_paint_transfer_ceiling_v1.txt, "
  "pilot/fixtures/v64_route_audit_v1.txt",
  "tmp/v6465/transfer_calib_v1.txt, docs/DECISION-LOG.md, tools/webgl/coord/BOARD.md"),
    ("fish-face-density-67",
     "THE TANK DRAWS A NEAR-MILLION-FACE FISH AT 89 PIXELS WIDE",
      "The same witness pass that found the fan also counted the whole scene, and the count is not about a "
      "defect you can see. It is a number nobody watches.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "witness = one round of looking at frozen frames.\n"
      "face = one flat piece of a 3D model.\n"
      "gate = a suite check that can turn red.\n\n"
      "WHAT I COUNTED. The densest thing on screen is a fish, at 402 faces inside every square pixel, with "
      "the far rocks behind it at 394. Compare the sea fan from the other card, which only manages 22. Out "
      "in the files, three fish models carry 993,280 faces each, and the scene as a whole is 29,165,580 of "
      "them.\n\n"
      "WHY THAT IS NOT A LOOK FAULT. Excess detail does not look bad, it just sits there and costs, and the "
      "densest fish on the page covers 89 by 41 pixels on screen. Almost a million faces, with almost nothing to "
      "describe.\n\n"
      "WHY IT STILL MATTERS. This page is the studio, and the studio is the spec the baked frames come out "
      "of, so a heavy page is a slow studio.\n\n"
      "WHAT IS NOT AT RISK. The channel ships sprite frames, and none of these faces ever reach a "
      "television.\n\n"
      "WHAT I HAVE NOT DONE. I wired nothing into the suite, because a check that can turn red is your "
      "call rather than mine.\n\n"
      "HOW TO SEE IT. From the repo root:\n"
      "`.venv/bin/python tools/webgl/pilot/reef_screen_density.py`\n"
      "It lists every visible object with its distance, its size on screen, and its faces per pixel, and it "
      "writes nothing at all.\n\n"
      "YOUR CALL: A, add the census as a report-only stage that cannot fail a build. B, add it with a hard "
      "limit that does fail one. C, leave it out of the suite.",
      "shots/V66/density_bars.png, shots/V66/live_density.txt, shots/V66/fish_glb_faces.txt, "
      "shots/V66/density_channel_canvas.txt",
      "tools/webgl/pilot/reef_screen_density.py, tools/webgl/pilot/reef_detail_density.py, "
      "docs/DECISION-LOG.md"),
    ("pale-four-not-cutout-bakes-65",
     "THE FOUR PALE FISH DO NOT SHIP FROM THE FILE YOUR VERDICT NAMED",
      "V-60 told me to paint an eye into one pale fish's cutout and bake it again. Before painting "
      "anything, I checked whether that file makes the art that ships. For all four pale fish it does "
      "not.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "bake = a picture turned into swim frames.\n"
      "skin = the picture wrapped on a model. film = shots rendered from it.\n"
      "witness = one round of looking at frozen frames.\n\n"
      "WHAT I MEASURED. I baked each cutout again with no paint at all, then compared it with the "
      "shipped sheet. Not one cell of the twelve matched, for any of the four. The shapes are far off "
      "as well. The yellow tang bake is 4,049 body pixels, where the shipped fish is 4,856. The "
      "humuhumu bake reads 67.7 mean colour, where the shipped fish reads 132.6.\n\n"
      "WHY THEY CANNOT MATCH. Three of the four are film fish. Their sheets come from the model, so a "
      "cutout bake cannot change what ships. The sergeant is the flat-render kind, which is the same "
      "fault V-64 found on the garibaldi.\n\n"
      "THE TEST CAN SAY YES, SO ZERO IS REAL. I ran the same bake on a fish that does ship from a "
      "cutout. There, four of twelve cells came out byte-identical, with matching shape and colour. So "
      "a zero means a real difference, not a broken test.\n\n"
      "WHAT THIS IS NOT. It is not bad news about the art itself. I checked every sheet file against "
      "the hash our own manifest records: 140 files, none wrong. What is missing is the way back. The "
      "cutout folder is gitignored, and only two of the twenty-four species have a logged cutout that "
      "still matches.\n\n"
      "THE PATH I CAN SEE. For the three film fish, the eye goes on the skin, then a new film round. "
      "That is the route they already ship by, so nothing changes route. For the sergeant, the paint "
      "would go on the flat render, which is V-64's question.\n\n"
      "WHAT I HAVE NOT DONE. Nothing is painted, promoted or deployed, and no gate moved.\n\n"
      "ONE FIX TO MY OWN REPORT. The soak digest called 48,148 KiB a budget breach. That number is all "
      "decoded art. The channel's trigger only watches fish art, and that is 40,337 KiB. It sits 623 KiB "
      "under the line.\n\n"
      "HOW TO SEE IT. Run this from the repo root to rebuild the whole table.\n"
      "`.venv/bin/python tools/webgl/pilot/eye_pale_route_check.py --baked humuhumu=tmp/v60/humuhumu`\n"
      "It prints the route, the bake comparison, and the eye counts at each stage. It writes no art.\n\n"
      "WHAT THE RUNNING TANK SHOWS (2026-12-05, witness pass). The pale barred fish in the production "
      "frame is named by its own skin texture: convict_tang_v2_skin. It is one of the four. So the pale "
      "look is visible in the tank that runs today, not only inside a bake probe.\n\n"
      "MEASURED UPDATE, same evening (2026-12-07). I re-baked the convict cutout with the colour "
      "settings its shipped sheet used. Tone: candidate 1.089 against its photo, shipped 1.073 - "
      "a 1.5% gap. That fish carries no darkener settings, so it is the control case, and it "
      "behaves. The painted eye ring reads in the frames: see shots/V6465/convict_rebake_contact.png. "
      "The probe still calls a fault on the candidate - a too-bright head - but the shipped convict "
      "carries the same fault class at 159.4 head luma, so this is parity, not a new defect.\n\n"
      "WHAT THIS DOES NOT CHANGE. Your word named the GLB skin as the real film source, and this "
      "test bake came from the cutout. The skin route stays the next art lane.\n\n"
      "YOUR CALL: A, paint the skin and film one pale fish. B, wait for the V-64 route answer first. "
      "C, record it and stop.",
     "shots/V60/route_check.txt, shots/V60/eye_marks.png, "
     "pilot/fixtures/roku03_soak_digest_v02547_v1.txt",
     "tools/webgl/pilot/eye_pale_route_check.py, tools/webgl/pilot/eye_pale_bake_loss.py, tools/fish-3d/render_fish.py, docs/APPROVALS.md, docs/DECISION-LOG.md"),
    ("ring-or-route-64",
     "AN UNPAINTED RE-BAKE ALREADY HAS THE RING YOUR VERDICT ASKED FOR",
      "V-61 told me to thicken the eye ring in the source picture, then re-bake the garibaldi. I built "
      "that paint, measured it, and set up a control with nothing painted. The control is what this "
      "card is about, because it broke the premise.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "bake = one source picture turned into the frames the channel animates.\n"
      "provenance = the log of where an art file came from.\n\n"
      "WHAT THE CONTROL IS. I baked the same picture with no paint at all, then measured it the way "
      "shipped sheets get measured. It scores 22 ring pixels near the pupil, and its ring step is "
      "+5.3. The shipped fish scores 2 pixels, and its step is -49.6. So the ring you asked for is "
      "there already, before any paint.\n\n"
      "THEN WHY HAS THE SHIPPED FISH NO RING. Those bytes are not a bake of this picture. The manifest "
      "calls this fish a flat-render-2d one, and logs it as a pre-emitter bake. Its cutout is "
      "gitignored too, so no other machine has the file I painted. So I compared all twelve frames of my "
      "bake with the shipped ones, pixel by pixel. Not one frame agrees. Each fish outline differs by 622 "
      "to 905 pixels, out of about 4,595. The bake also reads 25 to 31 luma darker. Same species, "
      "different fish.\n\n"
      "WHAT THAT DOES TO THE CHOICE YOU SIGNED. Choice A cannot be done as written. Painting that "
      "cutout does not thicken a ring in the shipped art, because that art did not come from this "
      "cutout. It swaps the shipped fish for a duller one, and that is an art decision rather than a "
      "detail I may settle.\n\n"
      "WHAT THE PAINT DID DO. The flat band you were quoted reaches 44 ring pixels, and the grown ring "
      "reaches 50 while keeping the fish's own colour. Look at the panel below. The flat band reads as "
      "a painted square donut, and the grown ring reads closer, but it is still pale.\n\n"
      "WHAT I HAVE NOT DONE. Nothing is promoted. The shipped sheet, the provenance log and the build "
      "manifest keep their bytes, and both candidates sit in the gitignored tmp/v61/ folder. I stopped "
      "after two bake attempts, per the correction-loop cap, rather than hunt for an argument that "
      "rebuilds the shipped fish.\n\n"
      "WHAT YOU CAN LOOK AT. The panel shots/V61/baked_cells.png has four rows: shipped, control, flat "
      "band, grown ring. Each row shows the fish at tank size, then the eye at six times that. Run "
      "this from the repo root to rebuild the numbers.\n"
      "`.venv/bin/python tools/webgl/pilot/eye_ring_thicken.py --baked "
      "tmp/v61/g0/control/garibaldi_damselfish_r.png`\n"
      "That prints all four rows. The same tool with --selftest proves the paint still lands on the "
      "figure the verdict quoted. The shape figures come from the other text record below. That tool "
      "starts by comparing the shipped sheet with itself, and it must print zero.\n\n"
      "MEASURED UPDATE, same evening (2026-12-07). I re-baked the same picture with the colour "
      "settings the shipped sheet used: boost 1.65, dorsal shade 0.9, dark ink 0.5. That bake "
      "scores 1.447 against its own photo, where the shipped fish scores 1.415 - a 2.3% gap, "
      "down from 29%. The no-darkener control (the convict) moved 1.5%. So the too-bright first "
      "bake was my missing colour settings, not bad paint. The painted ring reads in every frame: "
      "see shots/V6465/garibaldi_rebake_contact.png. The eye probe still calls a fault on the "
      "candidate - but it is the same fault class the shipped fish already carries, so nothing "
      "got worse.\n\n"
      "THE ROUTE AUDIT, ANSWERED (2026-12-07 22:54). I traced the shipped bytes back through "
      "git. The fish that ships came from the skin project's commit c9a4a85. Every one of its "
      "twelve kept cells matches that older sheet exactly, and the Dec 1 release then halved the "
      "frames. No bake running today can copy those bytes: today's film negatives render at half "
      "the height. So the manifest's flat-render label names this fish's ancestor, not its "
      "shipped bytes. That label is stale. What your answer A now means is measured: the file "
      "to paint is the GLB skin, the same file V-65 named. One lane, one paint. Record: "
      "pilot/fixtures/v64_route_audit_v1.txt.\n\n"
      "YOUR CALL: A, paint the flat render that ships / B, ship a cutout bake instead / C, record it "
      "and stop.\n",
     "shots/V61/baked_cells.png, shots/V61/thicken_coverage.png, shots/V61/thicken_dilate.png, "
     "pilot/fixtures/v64_baked_ring_rows_v1.txt, pilot/fixtures/v64_bake_vs_shipped_v1.txt, "
     "pilot/fixtures/v64_route_audit_v1.txt, shots/V6465/garibaldi_rebake_contact.png, "
     "tools/webgl/pilot/eye_ring_thicken.py, tools/webgl/pilot/bake_vs_shipped_cells.py",
     "tools/webgl/pilot/eye_ring_thicken.py, tools/webgl/pilot/eye_ring_source_trace.py, "
     "tools/fish-photo/swim.py, tools/fish-3d/fish_manifest.json, docs/APPROVALS.md, docs/DECISION-LOG.md"),
    ("build-47-two-bytes-63",
     "THE NUMBER 47 NOW FITS TWO DIFFERENT SETS OF BYTES",
     "The suite packs the channel on every full run, and today that pack stopped matching the bytes on the "
     "television. Both still call themselves 0.25.47, and the picture below is the measurement that says so.\n\n"
     "WHAT THE TELEVISION RUNS.\nIt holds 13,534,813 bytes, md5 `b30e9f01…`. I rebuilt those exact bytes from "
     "`2e8d599`, the commit we shipped, and my copy came out the same, so this is a measurement rather than a "
     "memory.\n\nWHAT THE SUITE PACKS TODAY.\nA pack from the current tree is 13,535,208 bytes, md5 `545d6742…`. I "
     "opened both archives and compared all 188 files inside them, which is how I found the single difference. It "
     "is `source/diagnostics.brs`: 7,339 bytes on the television and 8,195 bytes here.\n\nThat growth is the "
     "`sswait=` status line, which arrived in `7af9433` after we installed. Both `manifest` files still say 47, yet "
     "the running build tells you which pack it is. A new status line appears on every report from the tree build, "
     "and the console had recorded 93 reports from the television without one when I measured at 01:03.\n\nWHAT THE "
     "CHECKER ALREADY SAYS.\nType `.venv/bin/python tools/verify_deploy.py` in the repo root and it prints both "
     "identities side by side. It ends with `FAIL: PACKAGE IDENTITY MISMATCH - device holds a different build`, "
     "which is the tool being correct rather than broken.\n\nWHY THIS IS YOUR WORD AND NOT MINE.\nA build number is "
     "a promise about bytes, and this promise is broken today. Changing a version number is yours, and moving bytes "
     "onto the television is yours, so I have bumped nothing and deployed nothing.\n\nWHAT EACH ANSWER COSTS.\n"
     "Choice A: bump the label to 48 and deploy nothing. One line changes in `manifest`, and the pack the suite "
     "builds finally gets its own name. The television keeps the 47 you accepted with V-51, and the soak keeps the "
     "hours it has already recorded. This is the one I recommend.\n\nChoice B: bump to 48 and deploy. The new "
     "status line reaches the television, but the running session restarts and the soak clock behind it falls back "
     "to zero, which is why I would wait until that lane closes.\n\nChoice C: record only and change nothing. Then "
     "47 keeps two meanings, so every later note about it needs a hash beside it to be understood. The archive the "
     "suite builds also stays mislabelled for anyone who reads it without running the checker.\n\nWHAT YOU CAN READ "
     "NOW.\nThe panel `shots/V63/build47_split.png` is the short version, and the transcript "
     "`shots/V63/build47_split.txt` carries both hashes, the one file that differs, the console count and the "
     "mismatch line. One script, `tools/build_identity_panel.py`, wrote both straight from the archives and the "
     "log, so I retyped nothing to put them on this card.\n\nYOUR CALL: Choice A, a bump to 48 with no deploy / "
     "Choice B, a bump and a deploy / Choice C, record only.",
     "tools/verify_deploy.py, shots/V63/build47_split.png, shots/V63/build47_split.txt, tools/build_identity_panel.py",
     "manifest, source/diagnostics.brs, tools/package.py, tools/verify_deploy.py, tools/build_identity_panel.py, docs/APPROVALS.md, docs/DECISION-LOG.md"),
    ("anchor-guard-yes-or-no-62",
     "YOUR EYE ANCHOR IS RECORDED, BUT NOTHING RUNS THE CHECKER THAT GUARDS IT",
     "The card before this one asked you to point at one real eye on our own art. You named the yellow "
     "tang. That answer is now a file a machine can read, and there is a checker for it. This card asks "
     "one question about that checker: does the test suite run it?\n\n"
     "WHY IT IS YOUR WORD AND NOT MINE.\n"
     "Adding a stage changes what the fleet gets approved on, and suite and gate changes are yours. "
     "I have not written it into the suite, and I will not do it without you.\n\n"
     "THE HONEST STATE TODAY.\n"
     "Your anchor lives in `pilot/eye_anchors_human_verified.json`: the sheet, the cell, the exact pixel, "
     "and the words you used to approve it. A checker, `pilot/eye_anchor_record_check.py`, opens the shipped "
     "strip and asks whether that pixel is still the dark of the eye. It ran: the clean record passes, and "
     "three planted wrong records were all caught. But nothing runs it on its own. **The fleet is not gated "
     "on your anchor today.** That is the state this card asks you to change or keep.\n\n"
     "WHAT THE GUARD WOULD CATCH.\n"
     "Art moves underneath a record while the project works. So if a strip is re-cut or re-baked for "
     "some other reason, and your marked pixel slides off the pupil, the suite would go red instead "
     "of a note quietly going stale. It still cannot put an eye back, and it judges no art: it holds "
     "one fact you verified, and nothing beyond it.\n\n"
     "WHAT YES MEANS, LITERALLY.\n"
     "One line in `tools/check_all.py`, beside the other eye stages:\n"
     "`(\"eye-anchor-record\", [PY, \"tools/webgl/pilot/eye_anchor_record_check.py\", \"--selftest\"], 60),`\n"
     "Measured cost: 0.1 seconds, the slowest of five runs. No art, no threshold, no pixel moves, and no other "
     "stage changes.\n\n"
     "WHY THE SELFTEST FLAG IN A SUITE STAGE.\n"
     "That run is not only self-tests. It closes by checking the clean record against the real bytes, so "
     "one stage guards both the record and the checker. A plain run would need a second line for no gain.\n\n"
     "HOW TO SEE IT.\n"
     "The sheet on this card draws both marks on the fish: the recorded one in green, and the wrong "
     "one in red, with the numbers under each. A script made it from the shipped bytes, "
     "`pilot/eye_anchor_guard_evidence.py`. "
     "To read those numbers yourself, use this repo's own Python. It lives in a folder called `.venv`, "
     "and every gate in the suite runs on it too. Run it from the repo root.\n"
     "`.venv/bin/python tools/webgl/pilot/eye_anchor_record_check.py`\n\n"
     "It prints the recorded pixel, its brightness, and the darkest value in the cell it sits in, all "
     "read back from the shipped strip. Plain `python3` cannot run it here: this machine has no imaging "
     "library installed for it.\n\n"
     "WHAT NO MEANS.\n"
     "The check stays a command I run by hand, and this card records that you chose that.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Anchor = one pixel a person confirmed is a real eye, written down so a machine can watch it.\n"
     "Strip = the row of poses one fish swims from, side by side inside one image file.\n"
     "Cell = one pose inside that strip, counted from the left, starting at zero.\n"
     "Suite = the list of checks this repo runs before it calls anything green, and a stage is "
     "one single line of that list.\n"
     "Resample = the picture blown up 6 times, which is where the probe does its measuring.\n\n"
     "YOUR CALL: yes, wire it / no, keep it manual.",
     "shots/V62/anchor_guard.png shots/V62/anchor_guard.txt",
     "tools/webgl/pilot/eye_anchors_human_verified.json, tools/webgl/pilot/eye_anchor_record_check.py, "
     "tools/check_all.py, docs/APPROVALS.md, docs/DECISION-LOG.md"),
    ("where-the-ring-goes-61",
     "THE RING IS IN THE ART. IT ALMOST ALL DIES IN THE SHAKE-DOWN.",
           "Your answer on V-56 was paint the ring into the source skin and re-bake. I built the "
      "tool to do that, and it said my reason for asking was wrong. Twice. So the work is parked "
      "and you are the one who decides the next move.\n\n"
      "WHAT I GOT WRONG.\n"
      "The card you answered said the 3D skin holds only 593 pixels of the eye colour, and that its "
      "densest patch is a fin edge. That number was the skin searched for a colour I had taken off "
      "the shipped frame, which is paint mixed with lamp light rather than the flat colour in the "
      "drawing. Search for the wrong colour, and an empty result proves nothing.\n"
      "The second wrong thing is worse, because it would have wasted the work. The bake does not "
      "read the 3D skin at all: it reads the keyed cutout, the flat fish at "
      "`tools/fish-photo/cut/`. Painting a skin could never have reached the frame you swim.\n\n"
      "WHAT I MEASURED INSTEAD, WITH THE RIGHT COLOUR.\n"
      "I read the ring colour off the file the bake really uses, then asked each file the same "
      "thing: how much of that gold still survives at the eye. For the garibaldi the colour is "
      "[170, 115, 50], and its band is genuinely one colour, so it can be counted.\n"
      "The source render holds 353 pixels of it at the pupil, and 20,015 across the fish.\n"
      "The keyed cutout is the same at the eye, because keying only lifts out the background.\n"
      "The 3D skin, which I blamed for all of this, keeps 265 there and 1,040 across the sheet, so "
      "it is not bare.\n"
      "Then the shipped frame. Two pixels.\n"
      "That is the whole story in one line. The paint arrives, and the shake-down from a fish 992 "
      "pixels long into a frame 96 pixels wide carries 351 of those 353 away with it.\n\n"
      "HOW MUCH PAINT WOULD LIVE.\n"
      "I painted that gold back over the real cutout, thick to thin, and shook each one down to "
      "frame size. A full band leaves 22 pixels at the eye. Thin it to half, and you are down to 3, "
      "while thirty percent still clears the floor by a hair. Five percent leaves one pixel, and one "
      "pixel is dust, not a marking. What swims on your television now sits at 2, so a solid band is "
      "measured to read about eleven times stronger, and the file to paint is the cutout.\n\n"
      "THE MANDARIN CANNOT BE COUNTED THIS WAY.\n"
      "Its eye marking is two colours: a red crescent crossed by a blue band, over an orange head. "
      "One colour cannot name it, so I refuse its counts rather than print a blend. Its brightness "
      "steps still measure, and they say the same story: 36.1 luma over the head in the cutout, "
      "against 15.8 in the shipped frame. But no paint spec can be read off that fish by a colour "
      "probe, and hand work is the only road it has.\n\n"
      "ONE MORE THING THE PROBE CAUGHT.\n"
      "The skin's own notes claim it was cut from a box in the source render. The box is the right "
      "size and the wrong place, off by some 246 pixels in x. So that skin came from an earlier "
      "drawing of the same fish, and its notes do not register to the render we ship from. Worth "
      "knowing before anyone trusts a crop box again.\n\n"
      "WHAT THE CHOICES ARE.\n"
      "A. Thicken the ring in the cutout, at the spec above, and re-bake. Garibaldi first, one "
      "fish, since it is the one I can measure. The mandarin needs a hand, not a spec.\n"
      "B. Film the head-on frames from the model. I ran it: four fish, camera straight in front, no "
      "pupil in any of them. So it answers neither card now.\n"
      "C. Record the honest limit: 10 luma over the head ships today, and close the lane.\n"
      "I would take A on the garibaldi, then look. My earlier pick was aimed at the wrong file.\n\n"
      "WHAT THE WORDS MEAN.\n"
      "Cutout = the fish cut out of its background, flat, and the file the bake starts from.\n"
      "Bake = the step that turns that flat fish into the small frames a fish swims from.\n"
      "Shake-down = shrinking a drawing until fine marks vanish.\n"
      "Luma = brightness, from 0 to 255.\n"
      "Frame = one picture in the row a fish swims from.\n"
      "Pixel = one dot of a picture.\n"
      "Notes = the side file that records where an asset came from.\n"
      "Probe = a script that only measures, and changes nothing.\n\n"
      "HOW TO CHECK MY WORK.\n"
      "`pilot/eye_ring_source_trace.py` is report-only. `--selftest` plants 17 cases: a ring that "
      "must read back as itself, a thin one the shake-down must lose, a blend that must be refused, "
      "and the old wrong method, which must report no pigment. `--panel` writes the sheet beside "
      "this card, with the pixels it counted painted on so you can see each pick.",
     "shots/EYE-TRACE/ring_trace.png shots/EYE-TRACE/ring_trace.txt "
     "shots/EYE-ARTLANE/garibaldi_damselfish_r_photo_vs_sheet.png",
     "tools/webgl/pilot/eye_ring_source_trace.py, tools/fish-photo/swim.py, tools/fish-photo/cut/, "
     "docs/DECISION-LOG.md, tools/webgl/coord/BOARD.md"),
    ("picker-answer-59",
     "THE SCREEN SAVER IS RUNNING ON YOUR TELEVISION, AND I STILL CANNOT SEE THE MENU",
          "The install check has asked the same question twice: is Aquarium the screen saver you "
     "picked? Tonight I asked the set itself. It gave me most of what I wanted, freely and in "
     "one line.\n\n"
     "WHAT THE DEVICE TELLS ME.\n"
     "Our tank is the screen saver on your television right now. I asked, and the set named "
     "our build and its number. It also let me read the seconds the channel counts for "
     "itself, a tally that has now run past twenty-seven hours with no restart.\n\n"
     "WHAT IT WILL NOT TELL ME.\n"
     "No list of savers exists for me to read. Three doors answer, and the only one that ever "
     "says the words \"screen saver\" is about phones. A fourth door is not on this build at "
     "all. So: the set names what is running, never what you chose.\n\n"
     "WHY THOSE ARE NOT THE SAME.\n"
     "Pick a saver in the menu and the television shows it to you at once. A showing. Nothing "
     "more. Being chosen is a different fact, one about tomorrow, and from this side the two "
     "look exactly alike. Your menu I cannot see.\n\n"
     "THE TEST THAT SETTLES IT WITHOUT YOU.\n"
     "If the tank shows up by itself after the set has sat unused, then the set chose it. No "
     "hand was on the remote, and a showing cannot do that. I built the listener tonight. It "
     "waits for that start, and it is written so a reconnect cannot fake one. One number is "
     "still missing, and it is the minutes you set. The next build will print it.\n\n"
     "HOW TO SEE MY WORK.\n"
     "The plain file below is the census: each door, and what it answered. Its tool is linked "
     "beside it, and the picture shows the very same rows. Run that tool with `--selftest` "
     "and it runs eight checks, three of them planted fakes, including a fake door that does "
     "name a chosen saver. On that one it must disagree with me.\n\n"
     "WHAT I DID NOT TOUCH.\n"
     "The install check still prints its line asking for a human look, because that line is "
     "true. I changed no rule about what it accepts.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Menu = the screen where you pick a saver.\n"
     "Showing = the short look the menu gives the moment you choose, before anything is set "
     "at all.\n"
     "Idle wait = the quiet minutes before the television puts something on screen by itself.\n"
     "Listener = a small program here that watches the cable to the television and writes "
     "down what it hears.\n"
     "Door = one of the web pages a Roku answers, each of which replies to a different "
     "question.\n\n"
     "YOUR CALL: A means yes, you chose Aquarium in that menu, and the two installs are in "
     "use rather than sitting on the set. B: you only saw it from the installing page, or "
     "never looked. Then the row stays open, and the listener answers it alone after the next "
     "install. C: you will look now and tell me what you see. If you remember choosing it, A "
     "is a single word and the row closes tonight. If you do not remember, one glance at the "
     "set is all C asks. Reply A, B or C.\n\n"
     "VERDICT 2026-12-04 (human, queue walk): A - yes, you picked it. Builds 46 and 47 are "
     "recorded as in use on the television, not merely sitting on the set. The row closes on "
     "your word. The listener stays in the toolchain anyway, as a free cross-check: its first "
     "real unassisted start can only arrive after the next install, and by then the boot line "
     "will carry your wait time too.",
     "shots/SET-01/picker_census.png shots/SET-01/picker_census.txt pilot/set01_picker_census.py pilot/beh01_hardware_probe.py tools/verify_deploy.py",
     "tools/webgl/pilot/set01_picker_census.py, tools/webgl/pilot/beh01_hardware_probe.py, "
     "source/diagnostics.brs, tools/verify_deploy.py, tools/webgl/coord/BOARD.md row SET-01"),
    ("eye-fault-58",
     "THE LAST EYE FAILURE IS NOT BAD PAINT: THE TEST CANNOT SEE THIS FISH'S EYE",
               "One fish still fails our eye check, and the note on it blames the paint. I measured the "
     "paint. It is not the problem, and the word in the note is not a finding.\n\n"
     "WHAT THE CHECK ACTUALLY COUNTS.\n"
     "It cuts a flat strip across the head and looks for dark shapes. A shape counts only if "
     "it is wide enough, and wide enough means eight per cent of the head. So the bar is set "
     "by the head, not by the eye. When fewer than two shapes pass, the check prints one "
     "fixed message. That message names the paint, but it really means: I found too few wide "
     "shapes.\n\n"
     "WHAT I FOUND ON THE PUFFER.\n"
     "Its painted eye is one pixel wide and two tall, on a head forty-six pixels across. To "
     "be counted it must reach nearly four pixels, so it falls short by about four times. I "
     "read every row in the strip, and the gap never closed. The one shape the check did "
     "accept sits well in front of the eye, on one of the fish's own dark stripes. The "
     "accepted mark is not an eye, and the real eye never gets a vote.\n\n"
     "WHY IT IS NOT ONLY ABOUT ONE FISH.\n"
     "Sixteen fish carry a published result. Ten pass this part. In only five of them does an "
     "accepted shape sit on the eye that our other check found. The other five pass on "
     "stripes. A striped fish hands the check plenty of wide dark marks, so it can pass "
     "without seeing an eye at all.\n\n"
     "WHAT THE PICTURE SHOWS.\n"
     "Top: the shipped art, blown up. Middle: the wide mark the check accepted, in red, "
     "beside the real eye, ringed in blue. Bottom: the eye held between two yellow marks, and "
     "those marks are the width it would need to be counted.\n\n"
     "WHAT I DID NOT TOUCH.\n"
     "No art, no threshold, no verdict. The puffer still fails, and that is the honest "
     "result: this check cannot tell us whether its eye reads well, and it was never able to.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Fused = dark marks that ran together into one solid blob, with no light left between "
     "them at all.\n"
     "Band = the flat strip the check reads across the head.\n"
     "Segment = one dark shape left after the bright gaps cut that strip apart.\n"
     "Threshold = the smallest width that counts.\n"
     "Pupil = the dark centre of the eye itself, which our other check finds before this one "
     "runs.\n\n"
     "HOW TO CHECK MY WORK.\n"
     "Run `pilot/fused_band_anatomy.py` with `--selftest` and it runs thirteen checks, ten of "
     "them planted fakes, including a truly fused fish whose dark mass is twelve times wider "
     "than its own eye. Run it with no flag and it replays the published numbers for this "
     "fish, or stays silent if they no longer match. Add `--fleet` and it writes the "
     "sixteen-record table row by row, which is the plain file under this card.\n\n"
     "YOUR CALL: A says write this up as a blind spot in the check, and leave the puffer "
     "failing but explained, until the eye anchors you already owe us arrive. B says treat it "
     "as art and pay for a bigger painted eye. C says leave the row as it is. My pick is A, "
     "because both other roads change a gate or a pixel before we hold the anchors that would "
     "tell us if the change is right. Reply A, B or C.\n\n"
     "VERDICT 2026-12-04 (human, queue walk): A - a limit of the check, then. The puffer "
     "keeps its failing grade, and the note now says what the measurement says: the eye is "
     "too narrow for the bar, not smeared. No threshold moves and no pixel changes until the "
     "anchors you owe this lane arrive. If a width test still lets striped fish pass on their "
     "stripes after that, it is a different decision, taken on purpose.",
     "shots/FUSED-BAND/band_anatomy.png shots/FUSED-BAND/readings.txt shots/FUSED-BAND/fleet_eye_row.txt "
     "pilot/fused_band_anatomy.py",
     "tools/webgl/pilot/fused_band_anatomy.py, tools/webgl/pilot/eye_readability_probe.py, "
     "tools/webgl/coord/BOARD.md row FUSED-BAND"),
    ("reef-seam-57",
     "THE DARK LINE AT THE REEF EDGE: I CAN SHOW YOU THE PIXELS, NOT THE SCREEN",
          "REEF-07 asked for a before and after picture of a fixed seam. I cannot take one, so I "
     "made one a different way, and you are being asked whether that is good enough to close "
     "on.\n\n"
     "THE FAULT.\n"
     "A dark thread used to run across the middle of the tank. It sat where the reef art "
     "thins into the sand. The channel multiplied that thin strip by itself twice, so it came "
     "out too dark. One line, three pixels tall, full width.\n\n"
     "WHY THERE IS NO PHOTO.\n"
     "The screen page on the television needs a password, and this machine does not hold it. "
     "I tried ours and it was refused. So the pair below is built, not shot.\n\n"
     "WHAT THE PANEL SHOWS.\n"
     "Three rows, all the same band of the same screen. Row one: the old art, drawn the way "
     "the old code drew it. That is the line. Row two: the new art, drawn the same wrong way, "
     "and the line is far weaker. Row three: the new art, drawn the right way, and there is "
     "no line at all. Under each row is the same band showing only what the double multiply "
     "adds, pushed six times brighter, because at true strength the fault hides inside "
     "shading that belongs there.\n\n"
     "WHY THE BUILT ROWS CAN BE TRUSTED.\n"
     "I tested them against the one true reading we own. A real photo of the old build showed "
     "a dip of 25.7 per cent. My build of the same pixels shows 25.0 per cent. Two numbers "
     "from different worlds, agreeing to half a point. The new art alone still leaves 10.1 "
     "per cent, which is why the code fix was needed as well as the art fix.\n\n"
     "WHAT IS ALREADY SETTLED.\n"
     "The fix is on the television right now. The shipped file carries the change in all "
     "three copy places, and the device reports build 47 running. There is also a standing "
     "rule that keeps that thin strip gentle, so the line cannot creep back in a later art "
     "change.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Seam = a line where two parts of the scene meet.\n"
     "Band = one horizontal strip of the picture, cut out and looked at alone.\n"
     "Thin strip = the last few rows of the reef art, the ones that fade gently into nothing "
     "so the eye has nowhere to stop.\n"
     "Built pair = images made from our own shipped files, not photographed off a screen.\n\n"
     "HOW TO CHECK MY WORK.\n"
     "Run `pilot/reef07_seam_pair.py` with `--selftest` and it shows five planted tests, "
     "including a plain layer that must NOT grow a line. Run it with no flag and it prints "
     "the three numbers above. Run `tools/sim/environment_laws.py` to see the standing rule "
     "check the same bytes on its own.\n\n"
     "YOUR CALL: A accepts the built pair as the record and closes REEF-07. B hands me the "
     "screen-page password so I can send you a real photograph of the same band. C leaves it "
     "open and takes the photo at the next deploy anyway. My pick is A, because the built "
     "rows and the one real photo already agree, and B is worth it only if you would rather "
     "see the glass yourself. Reply A, B or C.\n\n"
     "VERDICT 2026-12-04 (human, queue walk): A - the built pair is enough. The line is gone "
     "from the shipped bytes, three measurements agree, and the photographed half is not "
     "owed: no developer password goes into the toolchain for a picture the numbers already "
     "carry. REEF-07 closes as measured, and the reef base has no open pixel question left.",
     "shots/REEF07/seam_pair.png shots/REEF07/readings.txt pilot/reef07_seam_pair.py",
     "tools/webgl/pilot/reef07_seam_pair.py, tools/sim/environment_laws.py, "
     "tools/webgl/coord/BOARD.md row REEF-07"),
    ("eye-ring-paint-56",
     "SUPERSEDED BY V-61: THE RING IS NOT MISSING FROM THE SOURCE ART",
          "One lane of the eye round was mine to run: three fish fail the eye rule. I checked all "
     "three. The answer differs per fish, and for one of them the question was the wrong one.\n\n"
     "WHAT THE RULE ASKS.\n"
     "The checker draws a ring of pixels around the pupil and counts how many of them are "
     "bright. It wants 35%. It never asks whether the bright part goes around the eye.\n\n"
     "GARIBALDI, OUR FISH.\n"
     "Its whole bright marking is one painted pixel. In the frame the rule reads, 30 of 320 "
     "pixels count, and all 30 come from that one pixel. The other 290 read 110.0, which is "
     "what the skin just outside reads (110.0). So this fish is drawn with a pupil and no "
     "ring.\n\n"
     "GARIBALDI, THE REAL FISH.\n"
     "I measured the reference picture of the live animal, at an eye point I picked by "
     "looking. Its pale ring covers 357 of 360 degrees, and the pigment is 3.0 times richer "
     "around the eye than on the flank. The real garibaldi has that ring, and our baked sheet "
     "does not.\n\n"
     "WHERE IT IS MISSING.\n"
     "I tested the kind excuse first: maybe the model has the ring and baking lost it. It "
     "does not. On that model's skin, pixels of the eye colour number 593 out of 2.7 million, "
     "spread over the whole texture, and the densest patch is a fin edge. A new film run "
     "would reproduce the same bare eye. The ring has to go into the skin.\n\n"
     "MANDARIN.\n"
     "Its bright pixels form a stripe, not a ring: 84 of 456, from 3 painted pixels, over 71 "
     "degrees. With dimmer paint counted, 179 degrees. The rest of the circle is darker than "
     "the skin outside it, 88.4 against 101.2, so that is body pattern and not a faint ring. "
     "The live fish has a bold ring round its eye, but its whole body is orange and blue "
     "bands, so a colour test calls 78% of its flank off colour too. No colour rule can judge "
     "this eye, at any threshold.\n\n"
     "PUFFER.\n"
     "Not a ring problem. Its ring passes, on 76 bright pixels where the rule needs 73. It "
     "fails a different test, about the row of pixels the eye sits in. It is not in the "
     "choices below, and the reason is written up.\n\n"
     "WHAT THE FLEET SAYS.\n"
     "I measured all 16 fish the rule scores. Every fish that passes has a partial ring, from "
     "124 to 300 degrees. So a one-sided ring is normal, and is not proof of bad art. What "
     "sets the garibaldi apart is how little paint exists at all.\n\n"
     "A CLAIM OF MINE THAT WAS WRONG.\n"
     "Today I wrote that the rule misses pupil contrast, meaning how much brighter the ring "
     "is than the pupil. Across the fleet that is false. The passing saddle wrasse has a "
     "weaker ratio, 1.69, than the failing garibaldi, 1.78. Coverage is what separates them, "
     "and the record carries that correction.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Bake = turning a 3D model into the flat frames the channel draws.\n"
     "Periocular = the band of skin right around the eye.\n"
     "Skin = the colour picture wrapped onto a 3D model.\n"
     "Cell = one of the five frames on a turn sheet, side by side in a row.\n\n"
     "HOW TO CHECK MY WORK.\n"
     "`pilot/eye_ring_anatomy.py` reports only and gates nothing. Run it with `--selftest` "
     "for nine planted pictures: a fake eye that must not read as a ring, and a shadow that "
     "must not be taken for a pupil. Run it with `--species garibaldi_damselfish` for the "
     "numbers above. Run it with `--photo garibaldi_damselfish --eye 1388,624` to measure the "
     "live animal, and it saves the crop it measured from.\n\n"
     "MEASURED AFTER YOU ANSWERED, AND IT CHANGES THE REASONING.\n"
     "Two things above are wrong, and I found them building the tool to obey you. First, the "
     "593 pixels came from searching the skin for a colour I had sampled off the shipped frame, "
     "which is paint mixed with lamp light, not the colour in the drawing. Search for the wrong "
     "colour and an empty result proves nothing. Read the ring colour off the drawing itself, and "
     "that same skin holds 265 pixels of it at its own pupil and 1,040 across the sheet, with the "
     "band 43.5 luma over the head. So the skin is not bare. Second, and worse for the plan, the "
     "bake does not read that skin. It reads the keyed cutout, so painting the skin could not have "
     "reached the frame you swim. The ring is in the art, and it does get through, only faint: the "
     "cutout carries 353 pixels of its colour at the pupil and the shipped frame carries 2. That "
     "is a shake-down loss of about 180 to 1, not missing paint. The new card is "
     "`where-the-ring-goes-61`, and the probe is `pilot/eye_ring_source_trace.py`.\n\n"
     "YOUR CALL: A paints the ring into the source skin of both fish and re-bakes, so the "
     "ring survives on every frame. That is my pick. B re-bakes the head-on frames from the "
     "models we own, which the skin test above says will change nothing. C leaves both open "
     "until the pale-eye answers in V-53 arrive. Reply A, B or C, or a pair.\n\n"
     "VERDICT 2026-12-04 (human, queue walk): A - paint it into the skin. Both of our fish, "
     "then, and the bake follows the pigment rather than the other way round. Nothing is "
     "promoted on my word alone: the re-bake lands as a candidate, passes the fish gate and "
     "the legend check, and waits for your eyes before it ships. The puffer is not in this "
     "order, for the reason in the other card.",
     "shots/EYE-ARTLANE/artlane_fails.png shots/EYE-ARTLANE/garibaldi_damselfish_r_photo_vs_sheet.png "
     "shots/EYE-ARTLANE/garibaldi_damselfish_photo_eye.png "
     "shots/EYE-ARTLANE/garibaldi_damselfish_skin_eye_region.png "
     "shots/EYE-ARTLANE/mandarin_fish_r_photo_vs_sheet.png "
     "shots/EYE-ARTLANE/mandarin_fish_photo_eye.png "
     "shots/EYE-ARTLANE/stripebelly_puffer_r_photo_vs_sheet.png shots/EYE-ARTLANE/readings.txt "
     "pilot/EYE-ARTLANE-findings.md",
     "tools/webgl/pilot/eye_ring_anatomy.py, tools/webgl/pilot/EYE-ARTLANE-findings.md, "
     "tools/webgl/pilot/eye_readability_probe.py, tools/fish-3d/build/skins"),
    ("tv-looks-55",
     "THREE TELEVISION LOOKS I WAS NOT IN THE ROOM FOR",
          "Another session says you told it three things today, while I was mid-edit on the eye "
     "rules. I have not written any of them into the record as your verdicts, because I did "
     "not hear them from you. Please confirm or correct.\n\n"
     "ONE, THE LINE IN THE TANK.\n"
     "You said the dark horizontal line across the middle is gone, and the middle reads "
     "clean. That line was the reef seam.\n\n"
     "TWO, THE MOTION.\n"
     "You said fish tipping up and down, the turns, the plant sway and the reef base all look "
     "right on the panel. That is the on-screen look VERIFY-46 still owed.\n\n"
     "THREE, THE SCREENSAVER.\n"
     "You said Aquarium is listed and picked under Settings, then Themes, then Screen savers. "
     "That was the last loose end on the install.\n\n"
     "WHAT HAPPENS EITHER WAY.\n"
     "Say yes and all three close today, dated as your own words. Name the one that is wrong "
     "and it stays open, with the number it carries now.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Witness = you saw it yourself on the screen, not in a simulation.\n"
     "Seam = a visible line where two reef layers meet.\n\n"
     "YOUR CALL: yes, or the number that is not right.\n\n"
     "VERDICT 2026-12-04 (human, queue walk): YES, on the look itself. The middle of the tank "
     "reads clean, and the tipping, the turns, the plant sway and the reef base all looked "
     "right on the panel. That is the on-screen witness the motion lane has owed since "
     "2026-12-02, and it is now your word about the deployed device rather than my "
     "simulation. Of the three items, two had already been settled independently the same "
     "evening: the line under V-57, the saver entry under V-59.",
     "shots/RELFIX/deploy47_panel.png",
     "tools/webgl/coord/B-antigravity.md, docs/APPROVALS.md row 60, docs/DECISION-LOG.md"),
    ("no-face-three-54",
     "THREE FISH HAVE NO FRONT VIEW, AND TWO OF THEM CANNOT BE GIVEN ONE",
          "You picked option C in the eye round: fix the turn path, so the three fish with no face "
     "get a head-on frame at all. I went to look at that turn path. It is not broken, and for "
     "two of the three there is nothing to fix.\n\n"
     "WHAT THE SHEETS ACTUALLY HOLD.\n"
     "The checker reads the head-on frame, which is cell 4. On these three sheets cell 4 is a "
     "narrow band: 28 px on the clown wrasse, 22 on the pyramid butterfly, 21 on the spotfin. "
     "Their first cells are 131, 101 and 96. I measured those columns from the shipped bytes "
     "myself.\n\n"
     "WHY THE BAND IS THERE.\n"
     "These five cells are not filmed turns. Each sheet is one flat side profile, squeezed by "
     "the cosine of the angle, so at 90 degrees you get a 28 px slice of a profile. The code "
     "says so at `swim.py:313`. There is no face in that slice to find, so the tag is not a "
     "detector that failed.\n\n"
     "WHAT EXISTS UPSTREAM.\n"
     "No 3D model exists for the clown wrasse or the pyramid butterfly, anywhere in this "
     "tree. The spotfin is the odd one: a model sits in the build folder, and it passes the "
     "shape check. (Correction 2026-12-04, measured: this card said two models. `spotfin.glb` "
     "and `spotfin_v24.glb` are the same bytes, md5 `1e18e433`, so that was one model counted "
     "twice.) It was left on the flat route in the November re-film decision.\n\n"
     "THE SCREEN NEVER SHOWS ANY OF THIS.\n"
     "All three fish are turned short in the runtime, so the narrow cell is never drawn on "
     "your television. The eye rule is the only thing that wants these frames.\n\n"
     "YOUR CHOICES.\n"
     "A. Film the spotfin for real, from the model we already own. You would see it before "
     "anything is promoted.\n"
     "B. Buy a front-view photo of the other two. This means new art, and its licensing gets "
     "logged.\n"
     "C. Record these three as not judgeable, with the reason printed every run, so the tag "
     "stops reading like a suspected defect.\n\n"
     "MY READ.\n"
     "A and C together. Only the spotfin can get a true front view from bytes we own, and "
     "inventing a face for the other two is the exact wrong-fish mistake the gates exist to "
     "catch. B stays on the shelf until a real photo turns up.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Bake = turning a 3D model into the flat frames the channel draws.\n"
     "Silhouette = the solid outline of a fish.\n"
     "Provenance = the logged source and license of an image.\n"
     "Cell = one of the five frames on a turn sheet, side by side in a row.\n\n"
     "HOW TO CHECK MY WORK.\n"
     "`.venv/bin/python tools/webgl/pilot/eye_other_frames.py` replays the rule over every "
     "frame of the nine unjudged sheets. The full diagnosis, with the commands and their "
     "measured output, is `pilot/V52C-turn-path-PLAN.md`.\n\n"
     "YOUR CALL: reply A, B, or C, or any pair like A and C.\n\n"
     "VERDICT 2026-12-04 (human, queue walk): A and C together. The spotfin gets filmed from "
     "the model we own, and you see the frames before any of them ship. The other two are "
     "recorded as not judgeable, with the reason printed every run, so the tag stops reading "
     "like a defect. Option B waits for a real photo.\n\n"
     "WHAT HAPPENED WHEN I RAN IT.\n"
     "I filmed the spotfin from the model and baked a candidate. Nothing shipped, and I am not "
     "asking to ship it, because the run taught me three things.\n"
     "The route is real. The picture that ships today is not filmed at all. A record file says our "
     "baker made it by squashing one side view. So a filmed front is new art, not a re-run.\n"
     "My pass rule was impossible. I wrote that the front frame should be about as wide as the frame "
     "beside it, and not 21 pixels. Measured, a fish like this seen from the front is a tall narrow "
     "sliver: 17 pixels wide on the old film, 44 on the new one, against 96 for its own side view. "
     "So width is the wrong test. The eye is the right one, and I will grade on that.\n"
     "WHY THE TWO RUNS DIFFERED. I first wrote that the cause was unfound. It is found, and I was "
     "wrong twice over. A bend for swimming in a turn was added to this camera eight days after the "
     "old frames were shot, and it ran at every angle whether or not you asked for it: the switch "
     "that was supposed to control it still took the setting and did nothing. I have made that "
     "switch work again, and with it off the old frames come back with the same shape in all five "
     "poses, down to the last see-through pixel: 1060, 998, 793, 490 and 184 px wide. The colour "
     "still drifts a little (up to 27 of 255 on under 8% of pixels, a separate tone difference I "
     "have not chased). Left on, the bend curls the fish, so the front frame photographs its side and "
     "reads 484 wide. The angle was never the problem. The pose we asked for was bent.\n\n"
     "AND THE ANSWER TO THE QUESTION IS NO. With the bend off, the front view still has no eye. Two "
     "eyes must sit at the left and right edges of a face, and nothing is there. This model draws its "
     "eye as paint on the SIDE of the head, so a camera straight in front of it never receives one. "
     "Filming cannot give this fish a face, at any cost. The dark line down the middle is not new "
     "damage either: both runs show it, because the camera draws both walls of a thin body on "
     "purpose, so we are looking inside it.\n"
     "One more limit, said out loud. The dark-pixel counts in my evidence sheet are not tuned to this "
     "fish's pupil. They come back as zero even on a side view that plainly has an eye. So they count "
     "dark paint, not eyes, and no claim here rests on them.",
     "shots/EYE-OTHER/other_frames.png shots/V54/headon_panel.png shots/V54/headon_readings.txt "
     "pilot/V52C-turn-path-PLAN.md",
     "tools/webgl/pilot/V52C-turn-path-PLAN.md, tools/webgl/pilot/eye_other_frames.py, "
     "source/main.brs, tools/fish-photo/swim.py"),
    ("pale-no-eye-60",
     "FOUR HEAD-ON FILMS, AND NOT ONE EYE: SO PAINT IT OR RECORD IT",
     "Your answer on the last card moved this out of the checker and into the art. Three fish have no "
     "eye to point at, and I cannot fix that with anchors.\n\n"
     "WHAT I MEASURED AFTER YOU ANSWERED.\nOur own source render has the eye on all four. Each one is a "
     "dark pupil with a band 10 to 49 times brighter around it. The judged frame does not have it. The "
     "mark there is 3 to 5 by 6.5 to 10 native pixels, and that is a stripe. Only the yellow tang keeps "
     "a round mark, and it is one pixel wide.\n\n"
     "WHERE IT GOES MISSING.\nThe head-on frame is a warp of one side view, and that eye is not facing "
     "us. So the warp carries the dark stripe and drops the pupil. Baking it again cannot help, because "
     "the same side view goes in both times.\n\n"
     "WHAT EACH ROAD COSTS.\n"
     "A. Film the head-on frames from the model. THIS IS THE RUN I HAVE NOW DONE, and it is a dead end: "
     "the film section below has the counts. Left on the list only so the choice history stays readable. "
     "B. Paint an eye into the frame. This is the road you picked for the garibaldi and the mandarin. "
     "Hand work per fish, and the paint has to survive the bake.\n"
     "C. Leave the frames as they are, and record in words that these species ship without an eye. The "
     "checker then stops calling it a score.\n\n"
     "WHAT I WOULD DO.\nAt the time I wrote this, try A on one fish first. I did, and then I did it to "
     "all four. The counts are at the foot of this card, and they are the answer. Road A is "
     "out, so the live choice is B or C.\n\n"
     "THE SPOTFIN WAS THE FIRST TEST, AND IT FAILED THE SAME WAY AS THE OTHER THREE.\n"
     "That film is the cleanest front view the model can make, with the camera fault switched off, and "
     "it has no eye at either side of the face. That model paints its eye on the side of the head, so a "
     "camera in front never receives it. I said I would say so plainly if the eye did not land, so: it "
     "did not land. That is why your three were filmed next rather than trusted. Their counts sit with "
     "the spotfin's at the foot of this card.\n\n"
     "WHAT HAPPENS EITHER WAY.\nNothing ships on my word. A candidate comes first, the fish gate and the "
     "legend check run over it, and you look at it before anything is promoted.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Frame = one picture in the row a fish swims from.\n"
     "Render = what a computer makes from a 3D model, and never a photograph of the real "
     "animal.\n"
     "Side view = the flat drawing that row is built from.\n"
     "Bake = the step that turns a flat drawing into the frames a fish swims from.\n"
     "Candidate = art built for review, not shipped.\n\n"
     "THE FILM RUNS ARE DONE, AND ROAD A IS DEAD.\n"
     "I filmed the spotfin first, then your three, with the camera straight in front. The fault that tilted "
     "the head was found and switched off, so these are clean front views. None of the four has an eye in "
     "it. The counts are on the sheet, and each fish fails for its own reason:\n"
     "  The convict tang gives one mark of 47 pixels and one of 346. A pair is two like marks, so that is "
     "paint that ran round the head. Not eyes.\n"
     "  The humuhumu gives two tall marks, 14 by 69 and 56 by 133. A pupil is round, so those are the stripes "
     "on its face.\n"
     "  The sergeant gives two marks that match perfectly, and they sit on the tips of its fins, where the "
     "fish is only 0.03 of its own width. Fins, not a face.\n"
     "Three different reasons is what a real answer looks like. One shared reason would have meant my "
     "camera or my counter was wrong, and I would have said so.\n"
     "I tried a fourth check and dropped it: it asked how wide a face must be to hold two eyes, and it "
     "convicted all three at once. A side view cannot see across a head, so that test measured itself, not "
     "the fish.\n"
     "ONE LIMIT, IN PLAIN WORDS. My test looks for dark paint, not for eyes. I put every box it counted on "
     "the fish itself, so you can see what it held and what it missed. It cannot show me an eye that is not "
     "there, and it did not find one.\n"
     "So the eye was never a filming job. It is paint on the side of the head, and a camera in front of the "
     "head cannot see the side. Road A cannot give any of these four an eye. Road B paints one in. Road C "
     "ships them without one and says so, which stops the checker scoring a thing that is not there.\n"
     "\n"
     "YOUR CALL: B or C, and whether the four go the same way or one at a time.",
     "shots/V54/eye_zone.png shots/EYE-BAKE/source_against_shipped.png "
     "shots/EYE-BAKE/readings.txt "
     "shots/EYE-BAKE/eye_scale.png shots/EYE-BAKE/sergeant_source_eye.png "
     "shots/EYE-BAKE/picker_vs_eye.png shots/V60/eye_marks.png shots/V60/eye_marks_sheet.txt",
     "tools/webgl/pilot/eye_pale_spot_check.py, tools/webgl/pilot/eye_pale_bake_loss.py, "
     "tools/webgl/pilot/eye_headon_film_test.py, tools/webgl/pilot/fleet_turn2_film_run.py, "
     "tools/fish-3d/CREDITS.md, tools/fish-photo/swim.py"),
    ("where-is-the-eye-53",
     "FOUR PALE FISH, AND I NEED YOU TO SAY WHERE THE EYE IS",
     "You signed off fixing the eye checker for pale heads first. One thing is missing: a person who "
     "says where each eye is.\n\n"
     "WHY I CANNOT READ IT MYSELF.\nThe checker was tuned on one dark fish. On a pale fish it goes "
     "blind both ways. It misses real eyes, and it invents ones that are not there, so the starting "
     "points have to come from a person rather than from me. That is a rule you set after a bad "
     "count, not a shortcut I am avoiding.\n\n"
     "HOW TO ANSWER.\nOpen the picture beside this card. Each panel is one fish, head on, blown up "
     "until the pupil is a dark disc you can point at, and a grid lies over it. Every square has a "
     "name, like C2. The red circle marks the spot the checker uses today. Answer with one word per "
     "fish: either \"as marked\" if that circle already sits on the pupil, or the name of the square "
     "holding the pupil. Letters run left to right, numbers top down.\n\n"
     "WHAT I DO WITH YOUR ANSWER.\nThe square only tells me where to look. An eye is a few pixels "
     "wide, so I take the darkest shape inside your square and print that exact point back to you "
     "before any rule is scored against it. You will see my point before I use your answer.\n\n"
     "ONE IS ALREADY DONE.\nOn the green chromis you already named the eye, at [210,132]. It is a "
     "dark pupil, and the band around it sits 23.7 below the brightness of the whole head. The rule "
     "wants that band bright, so it cannot see this eye at all. The panel beside this card shows the "
     "measured spot, the dark pupil, and the old wrong anchor up on the pale fin.\n\n"
     "WHAT I CHECKED SINCE.\nI ran the same look over all five frames of that fish, not only the "
     "head-on one. In none of them can the rule judge that eye. The head-on frame asks for a band of "
     "163.0. Nothing within 14 pixels of the pupil reaches it. The brightest paint near it is 146.8, a "
     "flat pale patch of 36 pixels beside the eye, not a ring around it. So the rule falls 16.2 short "
     "of the best that neighbourhood can offer, and no point I pick there could satisfy it. What the "
     "frame does hold is a dark pupil "
     "reading 63.7 inside a band of 97.1. A real eye is a dark dot on a paler face, and this rule asks "
     "for the opposite, so it cannot see the one eye you have named for me.\n\n"
     "WHAT THE PANELS SHOW.\nThe checker is lost on these four, and the picture proves it. On the "
     "yellow tang it circled the blank space between the two dark marks on its face. Its head reads "
     "150.7, so the rule asked for a band of 203.4 of 255, and it found no spot it may measure at "
     "all. On the convict tang the judged frame asks 192.4 from a band that measures 144.8. On the "
     "humuhumu the same rule reports 96 eye spots in one frame, and no fish has 96 eyes.\n\n"
     "THE FOUR.\nThe humuhumu, the Hawaiian sergeant, the convict tang, and the yellow tang. They are "
     "the palest heads in the fleet, so one sitting calibrates the whole pale end of it.\n\n"
     "WHAT THE WORDS MEAN.\nAnchor = the one exact spot the checker measures. Pupil = the dark dot "
     "in the middle of the eye.\n\n"
     "HOW TO CHECK MY WORK.\n`.venv/bin/python tools/webgl/pilot/eye_pale_anchor_picker.py` rebuilds "
     "the sheet from the tracked sprite bytes, and `.venv/bin/python tools/webgl/pilot/eye_anchor_neighbourhood.py --species green_chromis --point 210,132 --sweep` rebuilds the five-frame panel above. Add `--selftest` for its four controls. A planted "
     "pupil has to land under the drawn circle, and a named square has to map back to the box the "
     "grid actually drew. A wrong scale is refused outright. And a missing frame stops the sheet "
     "rather than shipping half a sheet.\n\n"
     "YOUR CALL: four short answers, in the order above.\n\n"
     "VERDICT 2026-12-04 (human, queue walk). The four are not one case. The convict tang and the "
     "humuhumu show no eye because a dark stripe runs across the eye area, and the eye does not come "
     "through the bake. The Hawaiian sergeant model itself may be bad: no eyes, not much of a face. "
     "The yellow tang is being correctly targeted, with a real eye behind it.\n\n"
     "WHAT THAT CHANGED. You answered a different question than the one I asked, and yours is the "
     "one that matters. So this card stops asking for four anchors. The yellow tang anchor is "
     "settled. The other three are not anchor questions at all, and they are now an art question, "
     "on a card of its own.\n\n"
     "WHAT I MEASURED AFTER YOU ANSWERED. I read both ends of the pipeline with one probe, and it "
     "did not agree with this card. All four source renders do have an eye. Each is a dark pupil "
     "with a band 10 to 49 times brighter around it. The eye is lost between the render and the "
     "head-on cell. On the yellow tang the rule's disc sits on the pupil, and the band there reads "
     "117.2 against a core of 45.6, which is a pupil and an iris. On the other three the rule "
     "averages a mark 3 to 5 by 6.5 to 10 native pixels, and that is the stripe, not an eye.\n\n"
     "ONE THING THIS CARD GOT WRONG, CORRECTED. It said the circle on the yellow tang sat in blank "
     "skin between two dark marks. The bytes say otherwise. The darkest opaque pixel at that disc "
     "reads 2.7 against a head mean of 150.7, so the circle is on a pupil. Your read was right and "
     "the card text was not.\n\n"
     "WHY THE CHECKER STILL FAILS THE YELLOW TANG. Its disc is 0.67 native pixels in radius, and "
     "the bright band it wants reaches only 1.33 out. An eye this species draws is 3.84 native "
     "pixels across. So the band sits inside the eye, and the rule asks an iris to be as bright as "
     "pale skin. That is the same blind spot the puffer row carries, measured now on a real eye a "
     "person confirmed instead of argued from a striped fish.",
     "shots/EYE-PALE/pale_anchors.png shots/EYE-PALE/pale_anchors.txt "
     "shots/EYE-ANCHOR/anchor_neighbourhood.png shots/EYE-ANCHOR/green_chromis_sweep.png "
     "shots/EYE-ANCHOR/green_chromis_sweep.txt "
     "shots/EYE-BAKE/source_against_shipped.png shots/EYE-BAKE/readings.txt "
     "shots/EYE-BAKE/eye_scale.png shots/EYE-BAKE/scale.txt "
     "shots/EYE-BAKE/picker_vs_eye.png shots/EYE-BAKE/picker_vs_eye.txt "
     "shots/EYE-BAKE/law_reach.png shots/EYE-BAKE/law_reach.txt "
     "shots/EYE-BAKE/sergeant_source_eye.png",
     "tools/webgl/pilot/eye_pale_anchor_picker.py, tools/webgl/pilot/eye_other_frames.py, "
     "tools/webgl/shots/EYE-OTHER/other_frames.json, tools/webgl/pilot/eye_pale_bake_loss.py, "
     "tools/webgl/pilot/eye_pale_spot_check.py, tools/webgl/pilot/eye_pale_law_reach.py"),
    ("deploy-47-51",
     "THE SCREENSAVER IS RUNNING BUILD 47, AND NO WORD COVERS IT",
     "THE SCREENSAVER IS RUNNING BUILD 47, AND NO WORD COVERS IT. Two agents wrote to one device "
     "inside ten minutes, so the question is which bytes you are being asked to judge.\n\n"
     "Slot B installed build 47 at 22:50 and wrote it in its own journal. At 22:5x I installed build "
     "46, because VERIFY-45 gave its word for build 46 on this device. Nothing on file authorises build "
     "47 on any device. Both installs were real, and the stick holds one build, so what you see is "
     "whatever ran last. Measured on the device now: it answers "
     "`<screensaver id=\"dev\" type=\"ssvr\" version=\"0.25.47\">`, and it had been running 45 minutes.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Word = a decision you gave in your own reply, recorded in `docs/APPROVALS.md`.\n"
     "Witness = a verdict taken by eye on the real TV, not from a log line.\n"
     "Install = the sideloaded developer channel on the stick, which holds one build at a time.\n\n"
     "WHY IT MATTERS TONIGHT.\n"
     "VERIFY-46 asked you to judge three things on screen: a turning fish that leans into the turn, "
     "plants that sway rather than strobe, and the dark pockets in the reef base. Build 47 changes the "
     "reef base, because it carries the mid_reef seam fix. So if you look now, your answer is about "
     "build 47, and it would be the first recorded word for it.\n\n"
     "ONE NUMBER WORTH YOUR EYE.\n"
     "The console reported 52.2 fps with 20 fish on screen and about 40 fps at 34 to 36 fish. The boot "
     "line for build 46 read 58.9 fps at 24 fish, so the gap tracks how many fish are out, not a leak. "
     "Memory rose to 45,084 KiB and then held flat for five samples. Counters show 414 flips and 4 to 7 "
     "pitch events, but zero dashes, zero scares, zero weaves and no cleaner visit in 45 minutes. That "
     "last line is its own ticket, not a verdict.\n\n"
     "YOUR CHOICES.\n"
     "A. Accept build 47 on `.158` as covered: I record the word, and your VERIFY-46 look is then about "
     "47.\n"
     "B. Roll back to the build 46 bytes I packaged, md5 `b30e9f0176e981f0ea7e645adc9ac04c`, so the "
     "verdict is about the build the queue actually signed off.\n"
     "C. Hold the device: nobody touches it, and the on-screen look waits for a later round.\n\n"
     "WHAT THE LABELS TURNED OUT NOT TO MEAN.\nMeasured 2026-12-03, after your word: the bytes in "
     "option B are build 47's, not build 46's. Every runtime file inside `b30e9f01…` matches "
     "`2e8d599`, and a fresh build from today's HEAD is byte-identical to it (sha256 `8f306fa9…`). "
     "Slot B's 47 and mine are the same channel bytes as well: 52 files between the two tips, every "
     "one of them tooling. So option B was never a rollback, and the TV has been showing this repo's "
     "own gated build since the 22:5x install. Your A still reads true on the corrected facts, and so "
     "does the part of it that matters: 0.25.47 is our build 47.\n\n"
     "HOW TO CHECK YOURSELF. `curl -s http://<ROKU_DEV_IP>:8060/query/active-app` prints the running "
     "version. The console capture behind every number above is "
     "`tools/webgl/shots/RELFIX/witness-47-live.txt`, beside this card.\n\n"
     "YOUR CALL: reply A, B, or C.",
     "shots/RELFIX/deploy47_panel.png shots/RELFIX/witness-47-live.txt "
     "shots/RELFIX/deploy47_rows.txt",
     "tmp/logs/witness-47-live.txt, tmp/logs/deploy-46b.log, tools/webgl/coord/B-antigravity.md, "
     "docs/APPROVALS.md"),
    ("halo-rule-50",
     "THE EYE RULE: HALF THE RING ON THE FISH, OR ALL OF IT",
     "Which rule ships? You set this one, and what went in today is weaker than what you said. Both "
     "versions are measured here on the same 21 head-on fish, and one verdict moves the wrong way.\n\n"
     "The eye checker hunts for a dark pupil with a lighter band around it. On the walk you said that "
     "band has to sit fully inside the fish. The rule that shipped only needs half of it inside. That "
     "was my call to make, so it is yours now.\n\n"
     "WHAT THE WORDS MEAN.\n"
     "Spot = the pixel the checker picked as the pupil.\n"
     "Halo = the band of pixels just outside that spot.\n"
     "Arc = how much of the halo is lighter than the spot, out of 1. The pass floor is 0.35.\n"
     "Cleared = you already said that fish is fine.\n\n"
     "WHAT CHANGES, AND WHAT DOES NOT.\n"
     "Three fish fail under both rules: the garibaldi damselfish, the mandarin fish and the "
     "stripebelly puffer. None of the three is a new arrival.\n"
     "Each of those three already sits with its halo fully on the body, so tightening the rule "
     "cannot find anything new against them. They are the real art defects, and they are why the eye "
     "lane needs a decision at all.\n"
     "No art file changes under either rule; only the checker moves. One verdict flips, though, and "
     "green chromis is a fish you cleared.\n\n"
     "WHY GREEN CHROMIS FLIPS.\n"
     "Its best spot scores an arc of 0.355, just over the floor, and it hangs 0.364 of its halo onto "
     "open water. Now force the halo fully inside. The only spot left is plain body, with no eye on "
     "it, so the arc falls to 0.0. The strict rule reports a defect on a fish you already judged good, "
     "and that is a false alarm rather than a new finding.\n\n"
     "This is a calibration call, so it stays yours.\n\n"
     "YOUR THREE CHOICES.\n"
     "A. Keep the shipped rule: at least half the halo on the fish. 3 fails, and no cleared verdict "
     "moves.\n"
     "B. Ship your rule as given: all of the halo on the fish. 4 fails, and green chromis goes back "
     "on the open list.\n"
     "C. Ship your rule, but treat green chromis as an open art question rather than a clean fish. "
     "Its eye does sit near the edge of the body. I would look at its other frames first, per your "
     "ruling on leftover fish, before anyone touches art.\n\n"
     "HOW TO CHECK YOURSELF. `.venv/bin/python tools/webgl/pilot/eye_halo_floor_check.py` re-runs "
     "both rules over the whole fleet and prints the table you see on the panel beside this card, "
     "and its saved output sits there too as `halo_floor_check.txt`. `.venv/bin/python tools/webgl/"
     "pilot/eye_readability_selftest.py` proves the checker still convicts its planted fakes.\n\n"
     "YOUR CALL: reply A, B, or C.",
     "shots/EYE4/halo_floor_panel.png shots/EYE4/halo_floor_check.txt shots/EYE4/halo_floor_rows.txt",
     "tools/webgl/pilot/eye_halo_floor_check.py, tools/webgl/pilot/eye_readability_probe.py, "
     "tools/webgl/pilot/eye_halo_floor_panel.py"),
    ("unseeable-eyes-52",
     "NINE FISH THE EYE CHECK CANNOT SEE, AND SIX OF THEM ARE FINE",
     "You asked me to count the eye art work, and to look at the other frames first. Here is that "
     "count: it is smaller than the labels suggest, and far less of it is art than the tags imply.\n\n"
     "Nine shipped fish have no eye verdict at all: three are tagged NO FACE, six are tagged OUT OF "
     "RANGE. I replayed the checker's own rules on every frame of all nine sheets. The frames are on "
     "the sheet beside this card, five per fish, with the numbers printed under each.\n\n"
     "WHAT THE TWO TAGS MEAN.\nThe eye check only judges one frame per fish, the head-on one. And it "
     "only trusts a fish whose head is no brighter than the brightest head a human has signed off on. "
     "That limit is a number: head brightness 120.8 of 255. Above it, the check prints OUT OF RANGE and "
     "refuses to decide.\n\n"
     "SIX OF THEM ARE NOT ART PROBLEMS.\nThe yellow tang reads: no eye anywhere, score 0.000, not one "
     "spot that passes the rules, in all five frames. Look at its frames anyway. The eye is plain, "
     "even in the head-on frame. The parrotfish and the ornate butterflyfish read the same way, and "
     "you can see their eyes too.\n"
     "Here is why the check cannot see them. Its test is relative: the lighter band around the pupil "
     "must sit at 1.35 times the brightness of the whole head. On its judged head-on frame the yellow "
     "tang's head reads 150.7, so its band would have to reach 203.4 of 255, which is nearly white. "
     "It never gets asked: "
     "the check finds no spot it may measure, in any of the five frames.\n\n"
     "Where the check does measure, the gap is just as plain. The darkest spot on the Hawaiian "
     "sergeant has a band of 123.0, while its head of 125.5 is asked for 169.4. The convict tang "
     "on its judged frame wants 192.4 from a band of 144.8. No pale fish reaches that, so a FAIL says "
     "nothing about the painting of the eye.\n\n"
     "AND THE SAME BLINDNESS GOES THE OTHER WAY.\nOn the humuhumu, head 121.7, the same spot hunter "
     "reports 96 acceptable eye spots in one frame, and 378 in another. No fish has 96 eyes. Out of "
     "range, its numbers mean nothing in either direction, so I have not quoted a single one as a "
     "verdict on this card.\n\n"
     "THE THREE TAGGED NO FACE ARE A DIFFERENT PROBLEM.\nTheir sheets turn the fish from side to "
     "front, and the last frame is a sliver 21 to 28 pixels wide. There is no head-on face to judge. "
     "On the pyramid butterflyfish you can see the eye in the side frames. So this is the turn path, "
     "not the painting of the eye.\n\n"
     "ONE NUMBER HERE WOULD HAVE FOOLED US BOTH.\nThe clown wrasse passes the eye check on its side "
     "frame: score 0.358 with the two segments the law wants. That is a pass on the face of it. I "
     "zoomed into the spot the checker chose, a circle 28 pixels wide, and it is the yellow tail "
     "meeting the blue speckled body. There is no eye there. Same fault you had me fix on the anthias, "
     "on a fish nobody had ever looked at. So the new report refuses to grade any frame it is not "
     "entitled to judge, and it carries this false pass as a planted test.\n\n"
     "WHAT THIS DOES NOT CHANGE.\nThe three real defects stand: garibaldi damselfish 0.094, mandarin "
     "fish 0.184, stripebelly puffer 0.365. The art lane is still those three fish, and nothing here "
     "clears them.\n\n"
     "YOUR CHOICES, AND THEY ARE THREE DIFFERENT BILLS.\nA. Fix the checker for pale fish. Start with "
     "the two nearest the limit, the humuhumu at 121.7 and the Hawaiian sergeant at 125.5: you verify "
     "where each eye is, and the rule is re-tested at those spots. This is the six fish, and on the "
     "evidence they need no art.\n"
     "B. Leave all nine unjudged, and I record that as your call, so the tags stop reading like "
     "suspected defects.\n"
     "C. Fix the turn path so the three NO FACE fish get a head-on frame at all. That is sheet work, "
     "and until it exists no eye rule can ever grade those three.\n\n"
     "HOW TO CHECK YOURSELF. `.venv/bin/python tools/webgl/pilot/eye_other_frames.py` replays the "
     "checker over every frame of those nine sheets from the tracked bytes, and writes the sheet "
     "beside this card. Add `--selftest` and it proves the report still refuses the clown wrasse "
     "false pass.\n\n"
     "YOUR CALL: reply A, B, or C, or any pair like A and C.",
     "shots/EYE-OTHER/other_frames.png shots/EYE-OTHER/other_frames.txt",
     "tools/webgl/pilot/eye_other_frames.py, tools/webgl/pilot/eye_readability_probe.py, "
     "tools/webgl/shots/EYE-OTHER/other_frames.json"),
    ("deploy-identity-45",
     "THE BUILD LABELLED 45 IS NOT THE BUILD YOU APPROVED",
     "THE BUILD LABELLED 45 IS NOT THE BUILD YOU APPROVED. Deploy it anyway, or call it 46?\n\n"
     "The staged zip is `build_version=45`, 0.25.45, md5 b3422c4e51181307c8848ac4f0b2eb54, "
     "13,530,940 bytes. The build you last gated under that number was md5 "
     "5ed73bc52bd15932d4b8694b136fb5e. Same label, different bytes. That is the whole reason "
     "this card exists.\n\n"
     "The build now carries slot B's batch: 8 BrightScript runtime files, +820 lines and -135. "
     "`fish_behavior.brs`, `lib_boot.brs`, `settings.brs`, `environment.brs`, "
     "`lib_sha256.brs`, `lib_fetch.brs`, `main.brs` and `lib_dev_transport.brs`.\n\n"
     "Nothing new is switched on for a viewer. `aquariumSettingsDefaults()` is byte-identical "
     "to the file before the merge. Zero files changed under `images/`, and zero studio `.js`, "
     "so the fleet legend attestation still covers the shipped art.\n\n"
     "Both gates ran on this exact tree. `check_all --full`: PASS 47, FAIL 0. `check_all "
     "--deploy`: PASS 38, FAIL 0. That second one is the blocking ROKU-01 gate: a "
     "deterministic double package, a brs-node boot witness, and a zip-versus-tree recheck. "
     "`tools/deploy_roku.py` runs it again before a byte leaves this machine.\n\n"
     "The device is ready. Measured on `:8060/query/device-info`. The living-room 3830R, 158 "
     "developer-enabled=true, answers `:80` `401 Digest realm=\"rokudev\"` and "
     "developer-enabled=true. The bedroom 3820R2 at .244 reports false. .221 and .211 did not "
     "answer. A `ROKU_DEV_PASSWORD` is present in `~/.config/roku_env.sh`. The TV still runs "
     "v0.25.43.\n\n"
     "Two of my earlier probes were wrong, and the corrected measurement is what ships here. "
     "One used port :8062, which these units never answer on. One grep dropped the password "
     "line because the variable name contains \"PASS\". `device-facts.txt` beside this card is "
     "the corrected measurement.\n\n"
     "HOW TO CHECK YOURSELF: `.venv/bin/python tools/check_all.py --deploy` rebuilds the zip "
     "and refuses on any red, and `.venv/bin/python tools/package.py --selftest-deterministic` "
     "re-packs it twice.\n\n"
     "YOUR CALL: reply 'deploy 45 now' / 'bump to 46, then deploy' / 'hold'.\n\n"
     "VERDICT 2026-12-02 (human, queue walk): BUMP TO 46, THEN DEPLOY. Set `build_version` 45 "
     "to 46 so the label matches the bytes being signed, rebuild, re-run the deploy gate, then "
     "load <ROKU_DEV_IP> and witness it. That is the deploy word for that device only. "
     "VERIFY-45 CLOSED.",
     "shots/MERGE-46/panel-deploy-identity.png shots/MERGE-46/identities.txt shots/MERGE-46/device-facts.txt "
     "shots/MERGE-46/deploy-gate-merged.txt",
     "tools/deploy_roku.py, tools/check_all.py, dist/aquarium.zip, manifest"),
    ("merge-motion-witness-46",
     "SLOT B CHANGED HOW FISH MOVE, AND LEFT NO PIXELS",
     "SLOT B CHANGED HOW FISH MOVE, AND LEFT NO PIXELS. What proof before this reaches the TV?\n\n"
     "The merge changes turns, pitch, grazing, weaving, per-item plant sway, and the dark "
     "pockets at the reef base. It contains zero image files anywhere: `0` "
     "`.png/.gif/.jpg/.webp` across all 5,750 lines, which is the complaint in one sentence.\n\n"
     "The simulations run the real behaviour code and measure the trajectories it produces, "
     "and every one carries named negative controls, so it convicts a planted fault instead of "
     "rubber-stamping the lane. The literal lines, all re-runnable in one command each: "
     "`FISH_MOTION_LAWS PASS (10 pass, 0 fail, natural=True)`, `environment_laws: PASS (5/5)`, "
     "`plant_motion_probe --selftest: PASS`, `reefbase_void_recheck selftest: ALL PASS`, "
     "`fish_fin_coverage selftest: ALL PASS`.\n\n"
     "What they cannot answer is whether a banked turn reads as banking rather than sliding. "
     "Whether per-item sway strobes at the runtime frame rate. Whether the reef-base pockets "
     "read on a real panel. Motion is the one thing a still image cannot show, and this lane "
     "has no still either.\n\n"
     "The legend law says a single still is necessary, not sufficient. This morning the fleet "
     "gait loop caught faults that only motion shows: the whole fleet holds 0.918 of its own "
     "median opacity per cell. In a still, that is invisible.\n\n"
     "I priced the cheapest alternative. The local sim serves fine over https (200, zip "
     "13,531,237 B, identity main@f4b1f2f). But a plain headless Chromium capture of it comes "
     "back solid black, 4,250 bytes of nothing. The engine needs a driven harness before it "
     "paints at all, so 'frames first' is days of new instrumentation rather than one command.\n\n"
     "HOW TO CHECK YOURSELF: `.venv/bin/python tools/sim/fish_motion_laws.py`, "
     "`tools/sim/environment_laws.py`, and `tools/fish-render/scenery/plant_motion_probe.py "
     "--selftest`. The full literal capture of all twelve stages is "
     "`merge-witness-digest.txt`.\n\n"
     "YOUR CALL: reply 'accept the sim, witness on the device' / 'build motion filmstrips "
     "first' / 'device capture only'.\n\n"
     "VERDICT 2026-12-02 (human, queue walk): SIM EVIDENCE ACCEPTED, WITNESS ON THE DEVICE. "
     "The law suites and their negative controls stand as proof of behaviour. The visual "
     "verdict is taken on the deployed Roku: a banked turn must read as banking, plant sway "
     "must not strobe at the runtime frame rate, and the reef-base pockets must read on a real "
     "panel. The frames come back here. VERIFY-46 CLOSED.",
     "shots/MERGE-46/merge-witness-digest.txt shots/GAIT/fleet_gait_master.gif "
     "shots/GAIT/gait_digest.txt",
     "tools/sim/fish_motion_laws.py, tools/sim/environment_laws.py, "
     "tools/fish-render/scenery/plant_motion_probe.py, source/fish_behavior.brs"),
    ("store-headroom-47",
     "THE STORE ARCHIVE GREW 190 KB IN A DAY, with 308 KiB of room left",
     "THE STORE ARCHIVE GREW 190 KB IN ONE DAY. It has 308 KiB of room left.\n\n"
     "The tool prints one line: `Store archive 3,584,335 B (3.58 MB) <= 3.90 MB`. The ceiling "
     "is not ours; it is Roku's certification limit, the constant `STORE_MAX_BYTES = "
     "3_900_000` at `tools/package.py:46`.\n\n"
     "Slot B recorded 3,393,969 bytes (3.39 MB) at 2026-12-01 06:03, so the archive has grown "
     "+190,366 bytes since. None of that came from one heavy asset. It is ordinary work: the "
     "signed F12 swim fleet, plus promoted art. Headroom went from 494 KiB to 308 KiB in about "
     "a day.\n\n"
     "The archive holds 7 starter species and all 5 reef and sand layers, lossless with clean "
     "alpha. Only the 4 plant sheets are quantized, at 34 to 37 dB PSNR. The `_l` left-facing "
     "copies are mirrored at load time instead of being shipped. Three builds come out "
     "byte-identical, md5 `738b05ec\u2026` (738b05ec98a19a23d460213cf8963f37). It boots offline "
     "under brs-node: `S3B-SPIKE PASS (2 modes + flag-off boot)`.\n\n"
     "This is a trajectory question, not a failure: nothing is red today, and the sideload "
     "channel is unaffected. But one more lossless reef layer, or an eighth starter species, "
     "plausibly ends the margin. Something has to give: the budget, the starter set, or the "
     "route.\n\n"
     "HOW TO CHECK YOURSELF: `.venv/bin/python tools/package.py --store --selftest` prints the "
     "byte count, the ceiling and the determinism result on one line. `git log --oneline -3 -- "
     "images/fish` shows what grew.\n\n"
     "YOUR CALL: reply 'keep budgeting the Store route' / 'spend the margin now on a smaller "
     "starter set' / 'park the Store arc'.\n\n"
     "VERDICT 2026-12-02 (human, queue walk): KEEP BUDGETING THE STORE ROUTE. The 3.9 MB route "
     "stays. Headroom becomes a standing number printed and checked every build, and the next "
     "lossless asset is priced before it is made instead of after. Nothing is cut today. "
     "VERIFY-47 CLOSED.",
     "shots/MERGE-46/panel-store-headroom.png shots/MERGE-46/identities.txt shots/MERGE-46/merge-witness-digest.txt",
     "tools/package.py, tools/webgl/pilot/manifest_check.py, "
     "docs/stories/release-readiness.md"),
    ("merge-authority-48",
     "I PUBLISHED SLOT B'S BATCH BEFORE YOU REVIEWED IT",
     "I PUBLISHED SLOT B'S 5,750-LINE BATCH BEFORE YOU REVIEWED IT. Keep it, or unwind it?\n\n"
     "B's work sat unpublished on a local branch, `swarm/backlog-blitz`: 6 commits, 07:23 to "
     "07:52, 37 files, +5,750 and -446 lines, and 12 new suite stages. `git merge-tree` "
     "reported zero conflicts. As duty holder I merged it (`9490ec4`) and pushed `main` to "
     "`97ef397`.\n\n"
     "I published it on gate evidence alone: full suite PASS 47 with FAIL 0, deploy gate PASS "
     "38 with FAIL 0, zero art files changed, zero studio `.js` changed, and viewer defaults "
     "byte-identical. B's own journal recorded `blocked_by: none`, so nothing in the repo "
     "gated the merge.\n\n"
     "I have not read the merge. 8 runtime `.brs` files, 5 new law suites and 3 new tools are "
     "green, not reviewed. A gate proves the arithmetic holds. It does not prove the design is "
     "what we want.\n\n"
     "Reverting is mechanically easy and still expensive. `git revert -m 1 97ef397` is clean, "
     "because nothing has touched the tree since the merge, but it removes the tooling along "
     "with the code. It would also delete 12 green stages, the Store, CDN and RC tooling, and "
     "the `swim.py` and `test_turn.py` work. The remaining lanes lean on those tools. Keeping "
     "the merge costs only the order of review, which the next two cards schedule.\n\n"
     "This decision sets a rule for every future batch, not just this one. If `main` means "
     "\"witnessed\", batches land like this one. If it means \"reviewed\", a batch of this size "
     "waits for a line read. Tell me which, and I will write it into the protocol.\n\n"
     "HOW TO CHECK YOURSELF: `git log --stat -1 97ef397` and `git log --oneline "
     "46df0f2..97ef397`. To see the blast radius without committing, run `git revert -m 1 "
     "--no-commit 97ef397` and look at `git status`. `git log --oneline 46df0f2..97ef397`. To "
     "see the blast radius without committing: `git revert -m 1 --no-commit 97ef397`.\n\n"
     "YOUR CALL: reply 'keep the merge' / 'revert until reviewed'.\n\n"
     "VERDICT 2026-12-02 (human, queue walk): KEEP THE MERGE. No revert. The batch is reviewed "
     "forward, lane by lane, starting with the 8 runtime `.brs` files, and anything found "
     "wrong is fixed forward as its own ticket. Publishing on gate evidence stands for a batch "
     "that touches no art and no studio code, which is what the gates can actually attest. "
     "VERIFY-48 CLOSED.",
     "shots/MERGE-46/panel-merge-authority.png shots/MERGE-46/merge-witness-digest.txt shots/MERGE-46/deploy-gate-merged.txt",
     "tools/webgl/coord/BOARD.md, tools/webgl/coord/B-antigravity.md, tools/check_all.py, "
     "docs/V48-LANE-REPORTS.md"),
    ("coord-hygiene-49",
     "THE REPO CANNOT ANSWER YOUR QUESTION ABOUT WHO IS GATED",
     "THE REPO CANNOT ANSWER YOUR QUESTION. This morning you asked: \u201cis all further work gated "
     "by human review?\u201d Only a chat transcript could answer that.\n\n"
     "B's own journal, `B-antigravity.md`, added by B itself in `6191f6f`, records a handoff "
     "state of \"in progress\" and `blocked_by: none`. Nothing was waiting on a human.\n\n"
     "Four gaps, measured. The journal's last entry is 06:08, yet the 07:23 to 07:52 batch "
     "landed 5,750 lines with no section 6 handoff line, so nobody wrote down what B believed "
     "was next. `live/B` also still points at `08b7840` from 2026-12-01, which is stale, "
     "because the merged branch superseded it. Third, `swarm/backlog-blitz` is merged and "
     "local-only, and deleting it is destructive, so that is your word. Last, slot C drift is "
     "unresolved. The board maps C to the retired Windows tree, yet C-gemini commits keep "
     "landing from an unrecorded host. README section 4 says only the duty holder and C may "
     "re-agree that mapping, so I will not invent one.\n\n"
     "One thing corrected in your favour: row 18, the remote-branch prune, is CLOSED as MOOT, "
     "so no prune word is owed and I was wrong to imply it was.\n\n"
     "This is not housekeeping. The protocol exists because prose claims have already cost us "
     "work twice, and `coord/INCIDENTS.md` numbers both. An agent that has to guess who owns a "
     "lane either duplicates it or deletes it.\n\n"
     "HOW TO CHECK YOURSELF: the measured table is `coord-facts.txt`, and `git log -1 "
     "--format='%h %ad' live/B` plus `git branch -r` show the same thing straight from git.\n\n"
     "YOUR CALL: reply 'journal rule: no batch lands without a handoff line' / 'delete the "
     "merged branch and update the board' / 'resolve slot C'\n\n"
     "VERDICT 2026-12-02 (human, queue walk): ALL THREE. Add a journal rule so a batch with no "
     "section 6 handoff line cannot land. Refresh the stale `live/B` pointer and delete the "
     "merged `swarm/backlog-blitz` branch. Resolve slot C from measured facts. Corrected "
     "during execution: no `C-gemini` commit has landed since `5859eca` on 2026-11-28, so this "
     "card's 'commits keep landing' overstated the drift, and the honest state is that C has "
     "been quiet for four days. VERIFY-49 CLOSED.",
     "shots/MERGE-46/panel-coord-facts.png shots/MERGE-46/coord-facts.txt",
     "tools/webgl/coord/README.md, tools/webgl/coord/BOARD.md, "
     "tools/webgl/coord/INCIDENTS.md"),
    ("legend-f12-gate",
     "FLEET LEGEND GATE CLOSED FOR THE PROMOTED BYTES \u2014 no decision needed, this card exists "
     "because the standing fidelity gate had been left unsatisfied for ~19 hours. The fleet legend "
     "must follow *any* sheet change. The F12 promotion (`bdfdf69`) rewrote **49 files under "
     "`images/fish/` at 2026-12-01 04:32**, and the last legend had been built **2026-11-30 09:42** "
     "\u2014 before those bytes existed. So nothing in the fleet had been looked at as a fleet since "
     "the swim cell count halved, including the bytes sitting in the package staged for the device. "
     "That is now measured, on the shipped bytes.\n\n"
     "WHAT WAS MEASURED. (1) **Still gate, rebuilt from production bytes**: 24 roster rows at the "
     "derived cell law (`frames_law` \u2190 `fishFrames()` = 12, phase 0.25 \u2192 cell 3). Every `_r` "
     "faces right; identity marks and pigment read; no clipping, holes or transparency failures. "
     "(2) **The promotion's own claim tested instead of trusted**: for all 24 species and both "
     "facings, `promoted cell k == pre-promotion cell 2k`, byte for byte, against git \u2014 **48/48 "
     "sheets, 0 lineage failures**. F12 really was lossless selection, so the legend's facing proof "
     "is inherited from a fact rather than an assertion. (3) **The motion half, which a still cannot "
     "cover**: `fleet_gait_strips.py` replays every cell of every shipped sheet and adds mechanical "
     "teeth \u2014 per-cell **opaque fraction** (a near-empty cell is on-device flicker, and at 12 "
     "cells one blank cell is 1/12 of the loop) and per-cell **silhouette width** vs the species "
     "median. Result: **24/24 species, 24 loops, 0 flagged, 0 missing**; the fleet's least-opaque "
     "cell holds 0.332\u20130.589 of its cell area (the spread is body size, not defect), so "
     "the flicker failure mode is ruled out by measurement, not by eye. "
     "**Correction, same round:** an earlier draft of this card said \u201c0.46\u20130.57\u201d. "
     "That was read off three spot-checked rows instead of the whole digest, and the real "
     "fleet range is 0.332 (anthias) to 0.589 \u2014 the exact failure the measured-numbers law "
     "is about, committed by the orchestrator and caught by finishing the measurement. Fixed "
     "here and in `DECISION-LOG`; the verdict it supports does not change, because the flag "
     "is a per-cell ratio against the species\u2019 own median, not an absolute area "
     "fraction.\n\n"
     "ONE HONEST OBSERVATION, NOT AN F12 DEFECT. In cruise, stripebelly_puffer and mandarin_fish "
     "read with **both eyes visible**, i.e. their faces are angled toward camera in a side-on cruise "
     "frame. Because lineage is byte-exact this **cannot** have been introduced by the promotion "
     "\u2014 it is pre-existing art character, and it belongs to the yaw/facing lane (and is "
     "circumstantial background for the stripebelly half of VERIFY-44). Recording it rather than "
     "acting on it: no art is being edited while V-44 is open.\n\n"
     "TEETH ADDED 2026-12-02, `legend` IS NOW A SUITE STAGE. The gap above was found by inspection, not by a failing check, and that is the actual defect: the legend was a law with no mechanism, so `check_all --full` reported **34 PASS / 0 FAIL** for 19 hours over a fleet nobody had reviewed as a fleet. `pilot/legend_gate.py` now closes it by content hash, not mtime (mtimes die in clones and worktree bootstraps, which is how this fleet is built): building the legend records the SHA-256 of all 48 roster sheets it drew, and the suite fails if any shipped sheet is no longer one the fleet was reviewed as, or if the legend was drawn under a different runtime cell law. Replay-proven against the real incident, not just synthetic controls: attesting the pre-F12 bytes and checking them against the post-F12 tree yields **49 failures** \u2014 48 sheets convicted by byte change plus the 24\u219212 cell-law change \u2014 where the suite of the day said 0. Negative controls: 6/6 (clean passes; re-baked, added, removed, wrong-cell-law and old-schema attestations are each named).\n\n""CALIBRATED AND GIVEN TEETH 2026-12-02, `fleet_gait_strips.py`. Its first floors were "
     "guessed (flag a cell below 0.35 of the species median, name a width deviation over 22%), "
     "and measuring the shipped fleet showed how wrong guessing is: the worst CLEAN cell "
     "anywhere in 24 species keeps **0.918** of its own median opacity and deviates **8.1%** "
     "from its median silhouette width. So the old detector would have sat silent through a "
     "cell that lost 60% of its body, or a frame squashed to 85% width \u2014 it claimed a "
     "failure mode it could not see. Floors are now 0.75 / 12% (measured margin, not taste), "
     "and `--selftest` proves it: the real fleet stays silent while a blank cell, a 40%-missing-"
     "body cell and an 85%-width frame are each named, 5/5. Re-run after tightening: still 24/24 "
     "clean, which now means something. Output also moved from a date-stamped folder to the "
     "stable `shots/GAIT/` (a permanent instrument with a frozen date in its path becomes a pile "
     "of stale evidence); the links below are the current run.\n\n"
     "ALSO MEASURED, FOR THE RECORD: the clerk fleet lane could not take this run. The Lemonade "
     "server is up on this host (loopback :13305 answers) but `lemonade list` reports **no local "
     "models downloaded** and `/api/v1/models` returns an empty list, while the provider's "
     "configured target `<FLEET_Z13_HOST>:13305` (z13-lappy, ARP-reachable at its recorded MAC) "
     "**refuses the connection**. So the dispatched sub-agent died on `ETIMEDOUT` and the work ran "
     "locally instead. Two independent things must land before the tier is usable again: a model on "
     "an endpoint, and the provider pointed at it.\n\n",
     "No action requested. The gate is satisfied for the bytes currently shipped and packaged; the "
     "loop is the thing to watch if you want to see what the still cannot show.",
     "shots/LEGEND-sheets-20261202.png shots/GAIT/fleet_gait_master.gif "
     "shots/GAIT/gait_digest.txt shots/GAIT/strips/queen_angelfish_r_strip.png "
     "shots/GAIT/strips/stripebelly_puffer_r_strip.png",
     "tools/webgl/pilot/fleet_gait_strips.py, tools/webgl/pilot/fleet_legend_sheets.py, "
     "tools/webgl/pilot/frames_law.py"),
    ("eye-anchor-44",
     "THE EYE CHECKER IS MEASURING THE WRONG SPOTS, and one of the four defects is its own fault",
     "THE EYE CHECKER IS MEASURING THE WRONG SPOTS. One of the four defects is its own fault.\n\n"
     "Every shipped fish has a head-on view, and a viewer should be able to see its eye. A "
     "checker decides this for us. It hunts for a dark dot with a lighter ring around it. It "
     "picks the dot, then demands that the halo around it is bright enough. This card is about "
     "the dot it picked.\n\n"
     "HOW WE MEASURED. We replayed the checker's own rules at every spot it is allowed to "
     "choose. The replay rebuilds its two tests out of the probe's own parts, `disc_score`, "
     "`arc_fraction` and `clusters_in_band`, and never calls `measure_cell()`, so it is the "
     "same checker rather than a new one. It is also gated before you have to trust it. It "
     "must reproduce every published verdict to an arc delta of 0.000, and every segment count "
     "exactly, across all 17 species. If it cannot, it refuses to report.\n\n"
     "The scale is the hard part. The head-on cells measure 75 to 150 pixels across. The fish "
     "inside each cell fills 27 to 68 pixels of that width, measured 2026-12-03 over the 18 head-on "
     "cells on the current sheets. The probe measures them at UP=6 duplication, so no interpolation "
     "adds detail. The closest cleared PASS sits at `arc 0.355` against a floor of `0.35`, so these "
     "are sub-pixel margins rather than obvious calls. The record already has the conclusion in "
     "words: \u201cthe most "
     "contrasting blob is not a good eye\u201d. Corrected 2026-12-03: this paragraph cited cells of "
     "`27\u201374 px` and one cleared PASS at `arc 0.335`. Neither number reproduces from the tracked "
     "snapshot. 27 to 68 is the fish inside the cell, not the cell, and no cleared PASS sits at "
     "0.335 today.\n\n"
     "THE FOUR DEFECTS DO NOT MEAN THE SAME THING.\n\n"
     "ANTHIAS: the checker's fault, not the art. It circled a thin fin ray, and 53% of the "
     "halo it demanded sits on open water (`bg_in_ring` 0.528 in `anchor_integrity.txt`). The "
     "fish has 32 legal spots, and 20 of them pass for real, the best at arc 0.71 with 2 eye "
     "segments.\n\n"
     "STRIPEBELLY PUFFER: a real defect, arc 0.34 where 0.35 is the floor. Its best legal spot "
     "finds 1 eye segment, and the law wants 2. None of its 5 legal spots passes. A better aim "
     "would not clear this fish.\n\n"
     "GARIBALDI: 0 legal spots. The checker had nowhere it was allowed to look. It measured "
     "the nose fin at the left, at arc 0.09 against a floor of 0.35. The dark eye you can see "
     "on the body does not qualify.\n\n"
     "MANDARIN: the same shape. 0 legal spots, arc 0.04, and it measured the muzzle between "
     "the two eyes a human can see. Its own published note is blunt: \u201cthis species was never "
     "given a painted ring\u201d.\n\n"
     "ONE MORE MEASUREMENT POINTS THE SAME WAY. The E2e cell scan says the published anchor "
     "really is the most eye-like interior cluster inside its own cell, for all four. But the "
     "most contrasting blob anywhere in the cell is a fin or body edge for every one of them. "
     "So the checker's own rule systematically points at fins, not at eyes.\n\n"
     "HOW SURE ARE WE? Not fully. Each cell carries roughly a 10\u201315% chance that its defect is "
     "a measurement target instead of missing pigment. About 35% of the fleet is in that "
     "position. So the fleet eye number cannot be cited as measured truth yet. That is a "
     "reason not to assume four missing eyes before you choose.\n\n"
     "THE LAW'S FLOORS, FOR REFERENCE. A core darker than `CORE_HEAD_MAX` with `DISC_FILL_MIN` "
     "coverage, `arc >= 0.35`, ring/head 1.35, ring/disc 2.5, and `bg_in_ring <= 0.455`, which "
     "is the worst among human-cleared PASS anchors. The group medians are the discriminator: "
     "FAILs sit at 0.311 background in the ring, PASSes at 0.000, and the two exceptions are "
     "green_chromis at 0.370 and 0.455.\n\n"
     "All four failing dots sit 0.67 to 0.76 radii from the edge of the fish. The seven "
     "human-cleared PASS dots sit a median 4.3 radii deep. So the failing checks were all "
     "taken half off the silhouette. Note the honest exception, because it limits any fix: two "
     "of those seven also have a third of their halo off the fish, and they still pass. "
     "Distance from the edge cannot be the whole rule.\n\n"
     "At what scale is this being judged? Every head-on eye in this fleet is 1.00 to 2.33 native "
     "pixels across, over 17 species, with a median of 1.33. The close-ups look like blocks because "
     "they are single pixels, magnified. CORRECTED 2026-12-03: when this card was signed the "
     "sentence read 0.5 to 2.8 pixels. That was the RADIUS column of `native_scale.txt` read as a "
     "diameter, and radius is half the distance across. That report now prints both columns and "
     "states its own measured range, so the misread cannot come back.\n\n"
     "The ledger says four art tickets. The measurements say one gate fault, one real defect, "
     "and two fish with no legal measurement spot at all.\n\n"
     "WHAT THE RECORD ALREADY REJECTED. Painting an eye without the law's ring was tried on "
     "2026-11-29 and failed, which is why FISH-ART-10 got an annulus term at all. Weakening "
     "L1/L2 or the ratio floors would gut the law. And the E1 ruling says `bg_in_ring` is "
     "corroborating context only, never a verdict: the gate still requires `l1 AND l2`. "
     "Hand-picked anchors stay retired under the E2c/E2d ruling, and the retired list, "
     "`eye_anchors_draft.json`, stays retired. The sanctioned mechanisms are "
     "`ADJ_HEAD_ON`-style cell selection, a provenance-logged re-anchoring (the precedent is "
     "`queen_frontal_reanchor.py`), or the `paint_eye` route for a species that truly has no "
     "mark.\n\n"
     "HOW TO CHECK YOURSELF: `.venv/bin/python tools/webgl/pilot/eye_verdict_at_anchor.py` "
     "replays the full law at every legal anchor, and "
     "`tools/webgl/pilot/eye_anchor_integrity.py` re-derives the legal-anchor set. Both are "
     "report-only and byte-reproducible: run each twice and the reports come out identical (diff "
     "clean, checked 2026-12-03). Both now read the TRACKED published snapshot with no argument, "
     "`tools/webgl/pilot/eye_readability_probe.json` (md5 6311bc74...). So what you re-run is what "
     "this card cites. Corrected 2026-12-03: this line quoted `md5 22192b3b...`, which is not a "
     "file on this host. It was the hash of an untracked scratch replay. That stale default is why "
     "this card's exhibit once printed a verdict the gate had already reversed. "
     "`full_law_at_anchor.txt` and "
     "`eye4_digest.txt` carry the working, including the `cy-r..cy+r` annulus the law samples. "
     "Look at `anchor_plain_exhibit.png` first: it draws the measured spot, and the close-up, for "
     "the four candidates V-44 named. The anthias panel is labelled as fixed, so you can compare "
     "the checker's own fault against the three that are art. `anchor_vs_law.png` is the older "
     "sheet with the same rings at true "
     "scale.\n\n"
     "WHERE THIS STANDS NOW (2026-12-03, measured after your word). The aim fix is in. Commit "
     "`e587b1e` made a halo sitting mostly on open water an illegal place to measure. Here is the "
     "count you asked for, read from the tracked bytes.\n\n"
     "THREE FISH STILL FAIL: garibaldi damselfish, mandarin fish, stripebelly puffer. The anthias "
     "now passes, so it leaves the art list. That was the one defect the checker caused. Its own "
     "dot now reads 0.000 background in the ring, not the 0.528 quoted above, because the fix moved "
     "it off the fin ray.\n\n"
     "FOUR NUMBERS ON THIS CARD MOVED, because they were read before the fix. The puffer's dot is "
     "arc 0.365, so it clears the 0.35 floor and now fails only the eye-row test. The mandarin's "
     "dot reads arc 0.184, not 0.04. The failing dots are no longer half off the fish. Their "
     "background-in-ring now reads 0.000, the same as a passing fish. And the worst passing dot is "
     "0.364 on green_chromis, not 0.455.\n\n"
     "ONE MORE, AND IT CHANGES A COUNT YOU CAN RE-RUN. The anthias paragraph above says 32 legal "
     "spots with 20 real passes. The instrument that computes that used to carry its spot-legality "
     "limit as the typed number 0.455, while its own report called that number the worst halo among "
     "passing fish. It now measures that limit instead of remembering it, which tightens it to 0.364, "
     "and the same search then finds 22 legal spots with 16 real passes. The conclusion is unchanged: "
     "the anthias was the checker's fault, and it is the only one a better aim could clear.\n\n"
     "WHY THAT STILL MEANS ART. The checker now measures real body pixels on all three, and each "
     "still fails. Only the puffer has legal spots to move to, and none of its 5 passes. Garibaldi "
     "and mandarin have no legal spot anywhere on the fish. So the true size of the art lane is "
     "three fish, not four. The halo number stays context, never a verdict (the E1 ruling).\n\n"
     "TWO PARAGRAPHS ABOVE ARE PRE-FIX MEASUREMENTS, kept as the evidence you acted on, and here is "
     "what they read now. The law's halo ceiling is `RING_BG_MAX`, and it is 0.50 today, not 0.455. "
     "The old claim was that failing dots sit at 0.311 background in the ring against 0.000 for "
     "passing dots. That no longer separates anything: all three failing dots now read 0.000. The "
     "claim that failing dots sit 0.67 to 0.76 radii from the fish "
     "edge, half off the silhouette, is also gone. They now sit 3.18, 6.50 and 10.28 radii deep, "
     "against a median of 7.77 for the eight passing dots. Every published dot is interior, which is "
     "exactly what the aim fix was for. The worst passing dot on background is green_chromis at 0.364, "
     "not 0.455, and it is one exception, not two.\n\n"
     "YOUR CALL: reply 'fix the checker's aim' / 'paint the eyes' / 're-examine the law at "
     "this scale' / 'narrow to the two with no legal spot'.\n\n"
     "VERDICT 2026-12-02 (human, queue walk): FIX THE CHECKER'S AIM, THEN COUNT THE WORK. "
     "Change how the head-on checker is allowed to choose its dot, so a halo sitting mostly on "
     "open water is not legal, the way the passing anchors already are. Then re-measure the "
     "whole fleet and report the true size of the art lane. No art is edited before that "
     "re-measure, and the four current art tickets are not treated as measured truth. "
     "Hand-picked anchors stay retired, so the fix goes through the `ADJ_HEAD_ON` mechanism. "
     "VERIFY-44 CLOSED.",
     "shots/EYE4/anchor_plain_exhibit.png shots/EYE4/anchor_vs_law.png "
     "shots/EYE4/anchor_candidates.png shots/EYE4/anchor_exhibit.png "
     "shots/EYE4/four_defects.png shots/EYE4/eye4_digest.txt shots/EYE4/full_law_at_anchor.txt "
     "shots/EYE4/native_scale.txt",
     "tools/webgl/pilot/eye_verdict_at_anchor.py, tools/webgl/pilot/eye_anchor_selection_check.py, "
     "tools/webgl/pilot/eye_anchor_integrity.py, tools/webgl/pilot/eye_native_scale.py, "
     "tools/webgl/pilot/eye_anchor_exhibit.py, tools/webgl/pilot/eye_four_defects.py, "
     "tools/webgl/pilot/eye_anchor_candidates.py, tools/webgl/pilot/eye_search_audit.py, "
     "tools/webgl/pilot/eye4_digest.py, tools/webgl/pilot/eye_readability_probe.py, "
     "tools/fish-3d/queen_frontal_reanchor.py"),
    ("fa42-tank-43",
     "THE FLAME ANGEL IN THE TANK \u2014 the reason you asked to see it before deciding, measured "
     "on the channel runtime, and it says the fan win does not reach the screen. FA-V32 exists because "
     "FA09 called the shipped caudal fin a dull mass. Last round I measured a better fan on the Maerz "
     "2012 sheet (fan saturation +11.2 points, hue +6.5 deg, fish height +20.8%) and you adopted the "
     "photo. This round the candidate was baked, gated, and then RENDERED: brs-node running the actual "
     "channel, 105x85 cell, day light and depth tint included, roster pinned to this one species so it "
     "is not luck (`tools/package.py --sim --sim-species=flame_angel`, refused for any non-sim build). "
     "28 frames, 137 + 125 measured fish blobs.\n",
     "WHAT THE TANK MEASURES (`tools/webgl/pilot/fa42_tank_ab.py`, shipped bytes read from "
     "`git show HEAD:` so a staged sheet cannot contaminate the control). (1) THE HEIGHT DOES SHIP: "
     "measured on the runtime's own ruler (both builds paste the same 105x85 cell, so cell-px is "
     "depth-free) the fish is 54.8 px tall shipped vs 62.3 px candidate = **+13.7%**. The instrument "
     "reproduces each build's own sheet extent to +3.4% and -2.7%, so that is the error bar. (2) THE "
     "FAN DOES NOT: in the tank the caudal lobe measures sat 63.3% shipped vs 63.7% candidate \u2014 "
     "**+0.4 points, i.e. nothing** \u2014 where the sheet promised +11.2. Relative to its own body the "
     "lobe is -13.0 sat points in BOTH builds, and the candidate's is DARKER (-22.2 val points vs "
     "-17.0). The +6.5 deg hue shift does survive. So the fix you paid the height cost for is visible in "
     "shape (a fan on a narrow peduncle instead of a lobe fused to the body, see the cyan boxes) but not "
     "in colour.\n"
     "WHAT I DO NOT KNOW (named, not hidden): WHY the saturation advantage evaporates. My first "
     "explanation \u2014 the candidate's fan is translucent, so blue water desaturates it \u2014 is "
     "**measured FALSE**: the fan band's alpha is identical in the two sheets (mean 228.0 both, 74.1% vs "
     "75.5% fully opaque pixels). The remaining candidates (edge mixing at tank scale, the day-light "
     "tint acting differently on two different palettes) are untested. Per the correction-loop cap I am "
     "not tuning further; the measurement stands whichever mechanism it is.\n"
     "THE OTHER THING THE TANK SHOWED. The turn sheets were never re-cut \u2014 `turn_flame_angel_*` "
     "and `turn2_flame_angel_*` are still shipped bytes, so a promoted candidate would cruise tall and "
     "turn flat. Measured: 3% of detected blobs already sit on the shared turn profile. Also unchanged "
     "from the sheet round: `pigment_landmarks` and `identity_mark_check` both report SKIP (no "
     "true-black ink) on this source, so the ink-mass guard that caught the spotfin eye-band erasure goes "
     "blind on this species.\n"
     "WHAT YOU ARE BEING ASKED (open the fan exhibit: one specimen per build, the measured caudal lobe "
     "boxed in cyan, then the full tank frames): (1) PROMOTE \u2014 accept it for the shape win and the "
     "cleaner silhouette, at +13.7% height, softer bars, blind ink laws, and a turn/cruise profile "
     "mismatch until the turn sheets are re-cut; (2) KEEP SHIPPED \u2014 close FA-V32: the measured reason "
     "to adopt this photo does not reach the screen; (3) RE-CUT TARGETED \u2014 go back to the 2012 frame "
     "for the fan SHAPE only (flatten the profile back toward the 2010 outline, and re-cut the lobe so "
     "it survives compositing), plus its turn sheets, then re-measure. Nothing ships either way until "
     "you say so.\n"
     "WHY THIS IS YOURS: it is an art-promotion call against a defect that is now measured as "
     "partially incurable by this source, and option 3 spends another sourcing round. The fleet legend "
     "law also still applies: any promotion re-runs the 24-row legend from the production bytes before "
     "the word on deployment.\n"
     "YOUR CALL: reply 'promote' / 'keep shipped, close FA-V32' / 're-cut the fan only'.\n"
     "VERDICT 2026-12-01 (human, queue walk): KEEP SHIPPED, CLOSE FA-V32 — the measured reason to adopt (caudal-lobe saturation +11.2 pts on the sheet) does not reach the screen (+0.4 pts in the tank, and the lobe is darker against its own body), while the height cost does (+13.7% on the runtime's own ruler). No art byte promoted: the shipped sheet stays cut from the Maerz 2010 frame, and the 2012 photo remains a licensed reference in tools/fish-photo/src/ that derives no shipped byte. FA-V32 is closed WITH the in-tank measurement as its recorded reason, so the lane is not re-litigated on sheet-scale numbers. VERIFY-43 CLOSED.",
     "shots/FA42/tank_ab_fan.png shots/FA42/tank_ab_crops.png shots/FA42/tank_frame_shipped.png "
     "shots/FA42/tank_frame_candidate.png shots/FA42/tank_overlay_shipped.png "
     "shots/FA42/tank_overlay_candidate.png shots/FA42/tank_ab_digest.txt shots/FA42/ab_fan.png "
     "shots/FA42/legend_candidate.png",
     "tools/webgl/pilot/fa42_tank_ab.py, tools/package.py _sim_species_patch, "
     "tools/webgl/pilot/fa42_ab.py, tools/fish-photo/out/flame_angel_r.png, docs/APPROVALS.md rows 48-50"),
    ("eye-sunlit-41",
     "THE EYE LAW IS NOW A CALIBRATION DOMAIN, NOT A THRESHOLD \u2014 the 1.35x ring law is a head-mean SELF-REFERENCE (the annulus is part of the head, so brightening the ring raises the mean too: strike 2 measured ring 202.6 with head 150.7\u2192161.1 = 1.26x, still short of 1.35x). Sorting the 21-species film by head luminance shows the law has never been DEMONSTRATED above 120.8 (the brightest human-cleared PASS, green_chromis): every cleared PASS sits at 33.7\u2013120.8, and every head above that FAILED. So heads brighter than 120.8 are now OUT-OF-RANGE \u2014 measured, numbers recorded, NO verdict \u2014 while the four in-domain defects (anthias, garibaldi, mandarin, stripebelly) keep failing exactly as recorded. Shipped art is untouched.\n",
     "WHAT YOU ARE BEING ASKED (look at the 18-card sheet: red anchor = the detector's own disc): (1) ACCEPT THE DOMAIN \u2014 confirm that 'no verdict above the demonstrated range' is the honest shape for the eye law; the six bright-head species stop failing, the four real defects stay held, and every number keeps printing; (2) PER-SPECIES CONTROLS \u2014 keep a verdict for every species by adding a human-verified anchor row per bright-head fish (the E1 route), which costs you six looks on the TV; (3) REJECT \u2014 restore the unsatisfiable 1.35x-on-raw-head law and book the six as permanent catalogue debt.\n"
     "WHY THE DOMAIN AND NOT A TUNED THRESHOLD: I measured the alternative first and it does not survive. Capping the head term (sunlit reference) still leaves yellow_tang failing at arc 0.00 because its ring is 0.88x head; lowering the eye-row segment floor heals EVERYTHING including anthias, a genuine fused-band defect \u2014 so size alone cannot separate an eye from a pigment speck at 110x62 cells. Domain-bounded is the only shape that neither invents passes nor blesses defects.\n"
     "WHAT THE PROBE ADDS (report-only, never gating): on an out-of-range head the eye can still be described by pupil contrast, bounded by the cleared PASS anchors (disc/head 0.17\u20130.63). Five of the six read a bright annulus or a dark pupil (yellow_tang 0.38x, convict 0.36x, ornate 0.53x, humuhumu arc 0.41, sergeant arc 0.50). PARROTFISH is the exception: pupil 0.75x head, paler than every eye you have ever cleared \u2014 the probe now says 'art review' out loud. That is a finding, not a gate.\n"
     "TEETH (measured this round, so the domain cannot become a hole): the gate PASSES on shipped bytes and FAILS LOUD in both directions \u2014 shrinking the domain to 50 produced 14 NEW OUT-OF-RANGE problems, raising it to 200 produced 12 DOMAIN MOVE problems (recorded rows returning in-range must be re-judged). Brightening art therefore cannot silence the gate.\n"
     "WHY THIS IS YOURS: gate calibration is a human decision, and this reclassifies six species that YOU verified as defects on 2026-11-29. Nothing is being called healthy \u2014 they are being called unmeasurable by this instrument \u2014 but that is still a judgment about what the gate may claim.\n"
     "YOUR CALL: reply 'accept the domain' / 'per-species controls' / 'reject, book debt'.\n"
     "VERDICT 2026-12-01 (human, queue walk): ACCEPT THE DOMAIN — heads above 120.8 are measured and reported with no verdict, the four in-domain defects (anthias, garibaldi, mandarin, stripebelly) stay held, shipped art untouched. The report-only pupil advisory stays advisory (parrotfish 0.75x head is an art-review note, not a gate). Domain teeth remain in force both directions (NEW OUT-OF-RANGE / DOMAIN MOVE, measured 14 and 12 problems when perturbed), so brightening art cannot silence the gate. VERIFY-41 CLOSED.",
     "shots/EYE-SUNLIT/eye_sunlit_domain.png shots/EYE-SUNLIT/digest.txt",
     "tools/webgl/pilot/eye_readability_probe.py SUNLIT_HEAD_MAX + EYE_OUT_OF_RANGE + measure_cell law_domain block, tools/webgl/pilot/eye_sunlit_evidence.py, docs/stories/fish-anatomy-and-art.md FISH-ART-10, docs/APPROVALS.md row 47"),
    ("fa32-source-42",
     "FA-V32 SOURCED: FOUR STORE-SAFE FLAME-ANGELFISH PHOTOS MEASURED ON ONE FAN LAW \u2014 and the premise behind the ask needs correcting. Every licensed photo of this species has a PALE AMBER-TO-YELLOW caudal fan, not an orange one: I measured all four candidates with a single law (fish located by chroma, largest blob only; fan = leftmost 16% of the body box, rows from the mask; hue/sat on saturated pixels), and the whole legal pool (Commons category + iNaturalist CC0/CC BY, 31 photos) contains no bright-orange fan. So \u2018a photo with a clean bright orange caudal fan\u2019 does not exist \u2014 what does exist is a clearly BETTER fan.\n",
     "WHAT YOU ARE BEING ASKED (open the sheet: full fish on top, the measured fan band boxed in red, its actual pixels below): (1) ADOPT A \u2014 Andreas Maerz 2012, CC BY 2.0, 3699x2466: fan hue 32, sat 51%, ray 5.89 (the crispest rays of the four) and the fan is fully clear of the background with both lobes in frame. SAME photographer and SAME license as the shipped photo, so adoption is a CREDITS row swap, not a new license review. (2) ADOPT B \u2014 Gratwicke, CC BY 2.0: clean fish, but the palest fan of the four (hue 60, sat 24%, yellow-green) and it overlaps coral branches \u2014 the silhouette problem the shipped sheet already has. (3) ADOPT C \u2014 Baker/iNat Tuvalu, CC BY 4.0: warm fan (hue 24) but two fish in frame, one small, strong blue cast: worst cutout material. (4) KEEP THE SHIPPED PHOTO \u2014 fan hue 21, sat 46%, ray 2.39, the least ray energy of the four.\n"
     "WHY A IS MY RECOMMENDATION, MEASURED: highest resolution of the four, highest ray energy (2.39 shipped -> 5.89, i.e. 2.5x the striation the FA09b lane said the sprite lost), fan saturation 51% vs 46% shipped and 24% for B, and an unobstructed fan silhouette. FA09b still stands (the bake preserves ~95% of the fan it is given) \u2014 a better source fan is exactly the lever that finding left open.\n"
     "PROVENANCE LAW: nothing is adopted until you say so. Candidates are staged in gitignored tmp/fa_v32/, the generator is tools/webgl/pilot/fa32_candidates.py, and adoption = copy the chosen photo into tools/fish-photo/src/, log source/license/prompt/model/date in tools/fish-3d/CREDITS.md, then re-cut + re-film + fleet legend. If you pick A, no art byte moves until it passes the legend against this sheet.\n"
     "YOUR CALL: reply 'adopt A' / 'adopt B' / 'adopt C' / 'keep shipped'.\n"
     "VERDICT 2026-12-01 (human, queue walk): ADOPT A — Andreas Maerz 2012 (CC BY 2.0, 3699x2466, fan ray energy 5.89 vs 2.39 shipped). Execution order fixed: staged bytes -> tools/fish-photo/src/ + CREDITS row -> polygon re-trace + cutout -> re-film/bake -> fish_gate + fleet legend. No art byte is promoted until the legend and the sheet-scale A/B pass; promotion is a separate human word. VERIFY-42 CLOSED.",
     "shots/FA32/fa32_candidates.png shots/FA32/digest.txt",
     "tools/webgl/pilot/fa32_candidates.py, docs/APPROVALS.md row 48, docs/stories/fish-anatomy-and-art.md FISH-ART-09"),
    ("diet-f12-38",
     "THE F12 FRAME DIET IS THE BIGGEST MEASURED BYTE LEVER AND IT IS LOSSLESS SELECTION \u2014 candidate cells ARE shipped cell bytes (even-index frames, byte-exact round-trip asserted on all 24 species). Measured (loaded RAM, engine law): fleet 71.30 MiB today; F12 fleet-wide 41.38 MiB \u2014 still over the 40 trigger, so F12 alone does NOT reach zero-eviction; F12 + swim-only W0.87 fleet-wide = 34.10 MiB FITS the 37 sweep target with margin; F12 + W0.87 top-6 = 37.65, misses by 0.65. The open cost is ONLY gait smoothness: the runtime pacing floor measured 33.1 fps so ~15 of 24 poses reach the screen today; 12 frames may read choppier up close.\n",
     "WHAT YOU ARE BEING ASKED (watch the moorish GIF below: top row shipped 24f, bottom row F12 12f, SAME wall-clock cadence): (1) FUND COMBO \u2014 F12 fleet-wide + swim-only W0.87 (needs a re-bake evidence round: resampled cells, fish_gate + legend before promotion): the measured zero-eviction path; (2) F12 FIRST \u2014 approve the gait now, promote the lossless half-diet (still sweeps at 41.38, fewer/deeper), then bring the W-shrink evidence as its own verdict; (3) REJECT F12 \u2014 gait is sacred, the diet must come from re-filmed/shrunken art only.\n"
     "WHAT\u2019S MEASURED (tools/webgl/shots/DIET-F12/digest.txt + f12-swim-only-digest.txt): swim art halves 59.82 \u2192 29.93 MiB fleet-wide, per-species table included (moorish 5.61\u21922.80, parrotfish 3.59\u21921.80, \u2026); 24 gait GIFs on disk (tmp/diet_f12/). Frame-parity is exact by construction; nothing here changes pigment, silhouettes, or the turn2 contract. The runtime 24f contract rides any approval via fishFrames(), but PROMOTION IS NOT 2 LINES: the 24 law also lives in manifest_emit FRAMES (C6 regenerates the art table from it), zip_verify_art --frames, the sheet_facing probe - and the sheet_holes cell-count law, which would SILENTLY slice a 12-cell sheet as 24 half-cells (1320%24==0). Full ~5-file mechanical spec + facing recalibration requirement: DIET-W087/digest.txt promotion contract section; witness tree already proved the 12f runtime contract compiles clean. MULTI-SPECIES WITNESS (same digest, w087-witness.json): W0.87 re-bakes now measured for 12 species through canonical-by-reproduction proof - 11/12 byte-EXACT re-bakes of the promoted rounds (REPORT params + --close-sheet-holes; spotfin excluded from ratios, art edited post-film); combo ratio mean x0.3785 vs the x0.3804 quoted (numbers hold within 0.5%); all 12 candidate sheets PASS the real pigment gate (3rd-decimal window-quantization drift only). Reproduction also cures the old \u2018negatives not reconstructable\u2019 blocker: the fleet W re-bake is now a dispatchable promotion round. FINAL ROSTER + FILM GAP (same digest, w087-witness.json, 18 rows): 16/24 species now byte-exact canonical-by-reproduction re-bakes (added: yellow_tang maxdiff 0, convict, humuhumu, cleaner, queen - every one REPORT params + --close-sheet-holes), combo ratio mean x0.3786 HOLDS, covering 65% of swim bytes. The gap is decomposed: 6 species (flame_angel, milletseed, pyramid, clown_wrasse, pink_maomao, stripebelly - 15.84 MiB) have NO film negatives on disk (GLB-texture route): fleet-wide W needs a film round for those; achilles_tang (geom 61v62 vs shipped across all 4 prefixes) and spotfin (post-film pixel edit) are edit/film cases. KEY CONSEQUENCE FOR THE CHOICE: F12 alone halves the resident fishArtKiB class (46,322 KiB measured at the 16-set roster) -> artTotal ~26.4 MiB = zero evictions at the current roster law, but the worst observed transient reads ~39 MiB - at the 40 trigger edge, which the V-36 sweep (build 45) then guards. DEVICE-CURRENCY UPDATE (same digest): at the modal 16-species roster the wall number is artTotal 49.0 MiB = fish art 46.3 + LEGACY turn_ sheets 1.9 + turn2 1.8; applying the measured combo lands ~23.3 MiB - zero evictions at the current roster law (CORRECTED 2026-11-30: the legacy turn_ class is 3-cell art, not 24 - verified from bytes + the runtime fw=bw/3 law; combo fraction x0.4745 with only the swim class halving, superseding an earlier x0.439/21.5 figure; conclusion unchanged). A further lever the digest prices: retire the legacy turn class outright (turn2 already covers near; runtime-behavior, gated).\n"
     "OVERNIGHT STRENGTHENING (ROKU-03 FINAL digest, window closed 2026-11-30 08:13): the complete 18.3 h soak logged **535 eviction events across 23 species with peak artTotalKiB 62,003 KiB (+21.0 MiB over the 40 MiB law)** — the churn is now measured over a full night and day, 0 error lines throughout. Under this card's option (1)/(2) paths the resident fishArt class halves at the modal roster (~23.3 MiB combo / ~26.4 MiB F12-only), which puts the working set permanently below the 40 MiB trigger: the eviction churn this soak measured becomes structurally impossible, not just rarer.\n"
     "WHY THIS IS YOURS: the gait is an art-quality verdict (human law) and the pacing-floor note says the 24f cycle was chosen deliberately for smoothness; paths 1/2 also set which measured combo counts as \u2018fits with margin\u2019 for V-30 closure. VERDICT 2026-11-30 \u2014 APPROVED (human word, chat + OpenCode click): gait accepted; F12 promotion contract EXECUTED same round (12-cell sheets for all 24 species; fishFrames 12 + manifest_emit/zip_verify/sheet_holes/sheet_facing law updates + facing re-calibration + full fish_gate + legend + zero-eviction acceptance \u2014 DECISION-LOG 2026-11-30). W0.87 combo re-shrink stays its own future verdict.",
     "shots/DIET-F12/gait_ab_moorish_idol.gif shots/DIET-F12/fleet-cells.png tools/webgl/shots/DIET-F12/digest.txt shots/DIET-W087/yellow-cell4-ab.png tools/webgl/shots/DIET-W087/digest.txt shots/DIET-F12/f12-candidate-legend.png shots/DIET-F12/f12-motionstrip-moorish.png",
     "tools/webgl/pilot/diet_menu.py, tools/webgl/pilot/diet_f12_witness.py, source/fish_catalog.brs pacing comment, docs/APPROVALS.md row 36 (V-30)"),
    ("spotfin-band-39",
     "THE SPOTFIN RE-KEY PROPOSAL DOES NOT SURVIVE THE SHIPPED BYTES \u2014 the art ledger asked for a dark-ink re-key because the 0.55 ink pass 'darkens a species whose identity IS a dark eye band'. Measured on the shipped cruise cell: the eye band reads NEAR-BLACK against a WHITE head (column median 42 vs 179 = 0.23x contrast), and the whole-sheet luma distribution is statistically indistinguishable from the raw source cutout (sheet p5/p10/p50 = 84/103/169 vs cut 85/102/169). Inside the band there IS a bright structure (band-region luma p90 148, max 192) \u2014 the eye's outline read the 2026-11-28 reference law demands. The one true defect left on this species was the faceless head-on cell, and that is already covered by the YC1 45\u00b0 yaw cap (YC1-LAW PASS, UNDEPLOYED, rides the build-45 deploy word).\n",
     "WHAT YOU ARE BEING ASKED (look at the 8x head crop: dark band, bright eye inside it, white body): (1) ACCEPT AS-IS \u2014 the band is the identity and it reads; ticket closes with YC1 covering the face-cell defect, ink stays; (2) RE-KEY ANYWAY \u2014 you see the eye/band read as muddy at TV distance despite the numbers, and I run the bounded ink-reduction strike on the skin chain; (3) REJECT THE PROBE \u2014 column-profile heuristics are not a verdict on a 73 px sheet, spotfin gets a human-verified eye-gate anchor row first (per-species control, E1-style) before any call.\n"
     "WHY THIS IS YOURS: the ledger's premise (identity band crushed) is contradicted by measurement, but 'reads as a face at TV distance' is a human verdict, and re-baking the skin chain without it would repeat a strike the numbers say is unnecessary.\n",
     "shots/SPOTFIN/spotfin_head_band_8x.png shots/SPOTFIN/spotfin_c12_5x.png",
     "docs/stories/fish-anatomy-and-art.md spotfin ledger strike, tools/sim/spotfin_reference_recut_v0.25.24.json, tools/fish-3d/CREDITS.md spotfin lineage, tools/sim/yc1_yawcap_law.py"),
    ("landmark-pool-40",
     "THE FRAME DIET MOVED ONE LANDMARK NUMBER AND IT IS A GATE-LAW QUESTION, NOT AN ART ONE \u2014 after VERIFY-38 (signed) promoted the lossless 12-cell sheets, the whole fleet passes the six-stage fish gate EXCEPT yellow_tang LANDMARKS: BAND ink contrast dcon +0.31 vs TOL_CON 0.28. The ART DID NOT MOVE: keep is 77% in both runs, registration ncc 0.92 vs 0.91, and the new sheets are byte-exact even-cell selections of the old ones. What changed is what the detector POOLS - 12 even phases instead of 24, and the ~33 fps pacing floor means the device never showed 24 phases anyway. Measured fleet-wide shift: max |dcon| 0.05, mixed sign. yellow_tang\'s 24-cell margin was 0.02 under tolerance: thinner than that shift.",
     "WHAT YOU ARE BEING ASKED (one word; three roads, all gate-shaped, none re-bakes art): (1) RE-ANCHOR the landmark pool/TOL law to the runtime phase set - the honest fix if the detector\'s reference pooling must match what the device paces; gate calibration is yours, not mine. (2) WAIVE this signature (dcon +0.31 / keep 77%: contrast lift, not erasure - the VERIFY-33 queen_angelfish pattern) and the F12 fleet promotion commits and pushes as it stands with the red recorded. (3) BOOK AS ART DEBT - a third yellow_tang art strike, NOT recommended on measurement: the correction-loop cap on this species\' eye lane is spent, and your 2026-11-30 note (candidate eye way too large, ring/disc 3.57x vs 2.34x shipped) says its periocular contrast already reads over-bold, so a bolder strike moves the wrong way. THIS CARD, NOT VERIFY-37, IS WHAT HOLDS THE 12-COMPARTMENT FLEET COMMIT \u2014 the eye-anatomy lane and this detector number are different questions.\nSTATUS 2026-12-01 \u2014 THE FLEET SHIPPED, THE VERDICT IS STILL YOURS. On the human word \u201cget everything pushed to github and roku\u201d the 12-cell promotion committed and pushed WITH THIS RED RECORDED, which is road (2) as this card defines it. No road was named, so nothing was re-anchored and nothing was waived: `pigment_landmarks.TOL_CON` is untouched and yellow_tang still FAILs the gate on dcon +0.31 vs 0.28. Reverting that one commit is the clean unwind.\n",
     "shots/F12-LM/digest.txt shots/LEGEND-sheets.png",
     "tools/webgl/pilot/pigment_landmarks.py TOL_CON, tools/webgl/pilot/fish_gate.py landmarks stage, tools/webgl/shots/F12-LM/digest.txt, docs/APPROVALS.md row 46"),
    ("eyegap-yt-37",
     "THE 1.35x RING LAW IS SELF-DEFEATING ON SOLID-COLOURED HEADS \u2014 the funded EYE-GAP art lane ran two honest strikes on yellow_tang: periocular contrast moved 0.88x \u2192 1.23x \u2192 1.26x (disc-ratio 2.34 \u2192 3.57, the eye reads far better), but arc stays 0.00 because brightening the ring raises the head-mean the ring is measured against: at cell scale only ~1% of head pixels can clear the ~215 threshold where the law demands 35% of the annulus. Pure-white goggles are the only pixel-budget path that clears \u2014 not photo-honest.\n",
     "WHAT YOU ARE BEING ASKED: one word on the law-vs-anatomy conflict (gate law change = yours): (1) REFORMULATE \u2014 per-species reference instead of the head-mean self-reference (e.g. ring measured vs the species own pre-edit skin baseline, or vs a fixed sunlit reference): fleet-wide film numbers already exist (eye_readability_gate.json, 21 species) so calibration is a slice, not a study; (2) WAIVE WITH CANDIDATE \u2014 promote cand2 skin as an eye-readability improvement under an exact-signature waiver (like V-33) + fleet legend pass; (3) CATALOGUE AS DEBT \u2014 keep shipped bytes, note the law conflict per species.\n"
     "WHAT\u2019S MEASURED (tools/webgl/shots/EYEGAP-YT/digest.txt): shipped ring 132.7 vs head 150.7 = 0.88x; strike1 1.23x; strike2 202.6 vs 161.1 = 1.26x, disc-ratio 3.57; head-region luma p99 213, max 218 vs thr ~215-217. Skin-level arc 0.191 \u2192 0.476 (probe\u2019s own constants, embedded GLB texture reproduced the lane record exactly). Candidates filmed through the canonical chain (BAKE-02 consumed-URL witnessed; unregistered B2-EYEGAP prefixes; fish.js redirect reverted same command).\n"
     "WHY THIS IS YOURS: paths 1/2 change the gate law or sign an expected-red (AGENTS.md: gate calibration = human); path 3 leaves the TV eye reading soft on solid-colour species. The lane\u2019s two-strike cap is spent either way \u2014 only these three roads move. \u2014 FEEDBACK RECORDED 2026-11-30 (chat), measured same round: the human read the last card\'s candidate eye as WAY TOO LARGE. The shipped bytes say the same thing the eye did: the candidate (strike2) reads ring/disc 3.57x against SHIPPED 2.34x (measured today from eye_readability_gate.json), so the note is a verdict-shaped fact AGAINST the boldening roads and toward reformulate-or-wait. NOTHING SHIPPED CHANGED AND NOTHING IS FIXED here: the shipped eye is still 0.88x ring-over-head vs the 1.35x law, arc 0.00, FAIL - this fleet round touched none of its pixels. The F12 frame-diet question that briefly lived on this card now has its own item, VERIFY-40.",
     "shots/EYEGAP-YT/yt-headon-ab.png tools/webgl/shots/EYEGAP-YT/digest.txt",
     "tools/webgl/pilot/eye_readability_probe.py law block, tools/webgl/pilot/ring_survival_scout.json (V-34 basis), docs/DEVLOG.md \u00a718aq+"),
    ("retire-swing-36",
     "RETIREMENT SWING PUTS LIVE FISH ART ABOVE THE MEASURED ALLOCATION-FAILURE ONSET \u2014 the 40 MiB law is a per-activation TRIGGER; the soak witness shows retirement firing at 41,564\u201354,793 KiB of fish art (219 retire lines in one session) with observed art up to 53,611 KiB, against a 2026-11-21 measured failure-onset of 51.0\u201352.3 MiB + build transient. The guard has been outrunning the wall by a hair, not by margin.\n",
     "WHAT YOU ARE BEING ASKED: one word on retirement pacing (a runtime-behavior change, so gated): (1) MULTI-RETIRE \u2014 retire until art <= 37 MiB on activation (floor 4 unchanged; the peak drops below onset with transient margin); (2) LOWER THE TRIGGER \u2014 single-retire stays, trigger 40->36 MiB (simpler law, one more species churns); (3) ACCEPT THE MEASURED RISK \u2014 keep the law, rely on the eviction gate + soak alarms watching the wall. The V-30 byte diet proceeds under ALL paths; this item is only about the swing between triggers.\n"
     "WHAT\u2019S MEASURED (tools/webgl/shots/ROKU-RETIRE/retire-swing-digest.txt from the live recorder log): 219 retire lines; trigger KiB 41,564\u201354,793; fishArtKiB max 53,611. Failure-onset reference: DECISION-LOG 2026-11-21 (allocations began failing at 51.0\u201352.3 MiB + transient while the OS reported ~467 MiB free \u2014 the wall is the channel bitmap heap, no OS warning precedes it).\n"
     "WHY THIS IS YOURS: paths 1/2 change runtime behavior (AGENTS.md: gated); path 3 leaves the fleet living between trigger and wall, defended only by witness alarms.",
     "shots/ROKU-RETIRE/retire-swing-hist.png tools/webgl/shots/ROKU-RETIRE/retire-swing-digest.txt",
     "docs/DECISION-LOG.md 2026-11-21 OOM-wall entry, source/fish_catalog.brs artBudgetBytes comment"),
    ("c3-shadow-35",
     "C3 SHADOW HALF FAILS ON SHIPPED BYTES FOR A MODEL REASON, NOT AN ART DEFECT \u2014 the row-p80 sunlit reference sits on the bright mode of strongly bimodal sand: the deep-shade population it convicts is the shaft-cloud shading that lives IN the promoted floor bytes the REEF-06c-DAY verdict approved. The contact-pool half (the one that catches floating corals and the sticker collage) is clean: true pooled 1.000",
     "LANE CLOSED BY MEASUREMENT 2026-11-29 (A duty): the approved redesign ALREADY SHIPPED 2026-11-24 \u2014 `c68343c` minted the grain-free-cluster conviction law (the grounded-component + shade-tolerant hybrid of this menu; the shadow half prints a real PASS/FAIL again and the parking is superseded in the probe\u2019s own calibration comment). Live witness on shipped bytes today: C3 PASS \u2014 pool 0.963 PASS, shadow 0.309 PASS with 0 convicted components (34,027 strong-shadow px over 25 components); `--selftest` exit 0 with the controls still convicting (collage C3 FAIL; blob C3 shadow FAIL with pool clean \u2014 ungrounded dark mass on open sand is caught); check_all --full 27/0 the same evening including reef-density. The five grounded contact skirts the old law convicted are correctly legal now. Nothing remains to implement.\n"
     "WHAT YOU ARE BEING ASKED: a go/no-go on the C3 shadow-half law slice (parked since 2026-11-23 with \u2018needs explicit go\u2019). Three paths: (1) GO, REDESIGN \u2014 a scoped law-shape slice from the report\u2019s menu (grounded-component form, shade-tolerant sunlit reference, or re-pinned SHADOW_DIN; the local horizontal-window reference was already tested and is WORSE \u2014 58k strong px, hb 0.099 \u2014 rejected, not shipped); (2) KEEP PARKED \u2014 the verdict split stands: pool half drives C3, shadow half prints OPEN every run, documented and never silently green, never blocking; (3) ACCEPT THE ART CONTRACT \u2014 declare the broad baked-ambience shade population legal by design and shrink the shadow law to the grounded contact skirts only. Nothing has been tuned away and no gate softened: until your word the half just reports honestly as OPEN.\n"
     "WHAT\u2019S MEASURED (REEF05R-tooling-report.md Finding 2; post-split run REEF05R-tooling-cand-split.json): shadow_with_body_frac 0.141 on shipped bytes vs 1.000 on the calibration-era bytes; 12 strong-shadow components, 10 with <90% px in the caster zone; 36,664 strong-shadow px, 35,801 orphan px. The component population is BIMODAL: 5 grounded contact skirts at <=4 px (real physics) and 7 broad sheets at 34.5-95.0 px (baked ambience). The builder\u2019s documented contact field explains ~none of it: dip-vs-field corr 0.035, field ~0 over 80% of visible sand. Per-row p80 sits on the bright mode of bimodal sand (row 628: luma p50 ~112 vs p80 ~162) so ~54% of visible sand px flag as shadow. Pool half untouched and clean: pooled 1.000, coverage 0.390; selftest 11/11 both directions \u2014 the sticker collage control still FAILs.\n"
     "WHY THIS IS YOURS: it is a law-shape decision per AGENTS.md (gate calibration), and path 1/3 change what the fleet gate can ever see on future floors. The interim (path 2) is honest but leaves a permanent documented OPEN on every shipped-bytes run.",
     "shots/REEF05R-tooling-c3-overlay-crop.png shots/REEF05R-tooling-floor-only-crop.png shots/REEF05R-tooling-composite-crop.png",
     "tools/webgl/shots/REEF05R-tooling-report.md (Finding 2 menu + section 6 verdict-split ruling), tools/fish-render/scenery/reef_density_probe.py C3 calibration comments, coord/BOARD.md parked row 441"),
    ("ring-eyegap-34", "THE EYE LAW IS A FIDELITY CONFLICT AT SOURCE — the RING-SURVIVAL scout ran the gate's OWN law station-by-station through the byte-faithful film chain: the held eye defects fail at FULL FILM RESOLUTION (yellow_tang: arc 0.00 at every yaw, ring only 1.04\u20131.08x head vs the 1.35x law; humuhumu: fused band at film scale AND cell), and the production assembly merely transmits the verdict (rebuilt cell 2.344 == shipped 2.344, 1 paste-px diff) \u2014 so no supersample/resize lever can heal them; healing means bolding the periocular gap in the skin, which fights the photo-anchored pigment law on fish whose photos show a fused eye",
       "WHAT YOU ARE BEING ASKED: one word on the repair route for the ten human-verified eye defects now that the bake chain is exonerated: 'fund the eye-gap art lane' (per-species periocular contrast work on the skins, starting yellow_tang; every candidate still passes fish_gate + the fleet legend, two-strike cap applies), 'accept as permanent' (the defects stay on the verified baseline as catalogued art debt \u2014 honest, zero work, the TV keeps showing what it shows), or 'reformulate the eye law' (change the ring law's head-mean denominator \u2014 requires its own fleet-wide measurement first, per the E2g precedent, and weakens the fused-eye detector this baseline was human-verified with).\n"
       "WHAT THE SCOUT MEASURED (report-only probe pilot/ring_survival_scout.py, evidence pilot/ring_survival_scout.json): the production chain was rebuilt station by station and byte-compared \u2014 for yellow_tang the CBEND19 report row matches the shipped turn2 sheet (bytes_r 43814 == shipped size) and the cell reconstructed from the film negatives byte-compares to the shipped cell to 1 paste-rounding px. The gate law then FAILS on the FULL-RESOLUTION NEGATIVE at every yaw (arc 0.00 < 0.35; ring 1.04\u20131.08x head mean), on the downscaled station (ring/disc 1.42), on the rebuilt cell (2.344) and on the shipped cell (2.344) \u2014 the same verdict everywhere. humuhumu agrees: its ring/pupil contrast survives EVERY station (skin 4.31 -> master film 6.3, n=24 -> production-downscale reconstruction 4.08, n=20 -> shipped cell 4.21) while the gate law reads fused band at both scales.\n"
       "WHAT CHANGED IN THE PICTURE: earlier today the substrate-caveat measurement said the defects were 'downstream' \u2014 that attribution compared the skin's ring/PUPIL ratio against the sheet's HEAD-relative gate ratio (two denominators). The scout re-ran with the gate law itself at every station: both readings stand, but the failure the GATE sees is born at or before the render, not at the resize. The supersample/resize lever class is exonerated by measurement.\n"
       "FLEET SWEEP (pilot/film_scale_sweep.py, report-only, evidence pilot/film_scale_sweep.json): every held-defect species with a film master on disk was measured with the same gate law at native film resolution \u2014 anthias, convict_tang, ornate_butterfly, parrotfish, stripebelly_puffer and yellow_tang all FAIL on 6/6 sampled master frames, the same verdict class as their shipped cells, across a ~10x resolution gap (hawaiian_sergeant/garibaldi/mandarin: no master on disk, honest skips). humuhumu's swim master is pose-dependent (3/6 frames fail; its head-on film negative fails fused band per the scout). The source-level failure is fleet-wide, not two species' quirk.\n"
        "WHY THIS IS YOURS: the ten defects are human-verified on the TV, and the photos of these species genuinely lack a bright periocular gap \u2014 a skin that beats 1.35x head mean is bolder than the source photograph, the same fidelity seam as VERIFY-33. Bolden (art debt against photos), accept (art debt on the catalog), or bend the law (detector risk).\n"
       "YOUR CALL: reply 'fund the eye-gap art lane' / 'accept as permanent' / 'reformulate the eye law'.",
       "shots/RINGSURV/ring_survival_stations.png",
       "docs/stories/fish-anatomy-and-art.md FISH-ART-10 (RING-SURVIVAL scout result + fleet sweep), tools/webgl/pilot/ring_survival_scout.py, tools/webgl/pilot/ring_survival_scout.json, tools/webgl/pilot/film_scale_sweep.py, tools/webgl/pilot/film_scale_sweep.json, docs/DECISION-LOG.md 2026-11-29"),
    ("queen-pig-33", "QUEEN ANGELFISH v4 PIGMENT RED — the gate says the promoted v4 head band is BOLDER than the photo (head-dark contrast 0.54 vs the law's 0.47; coverage 127% passes — nothing is erased): accept v4 with a signed exact-signature waiver, fund a head desaturation art lane, or reformulate the lit-contrast law for the raw-sculpt class",
       "WHAT YOU ARE BEING ASKED: one word on the queen_angelfish pigment red — 'waive queen pigment' (record this exact measured signature in the pilot/GATES.md expected-reds table, same mechanism as the clown_wrasse keep-13% admission; art unchanged, numbers keep printing), 'desaturate the queen head' (fund an art lane: soften the v4 head-band contrast toward the photo; the stage stays red until it heals; two-strike cap applies), or 'change the law' (reformulate the contrast term for raw-sculpt textures — requires its own fleet-wide measurement first, per the E2g precedent; risk: it weakens the erasure detector this stage was minted by).\n"
       "WHAT THE GATE MEASURED (re-runnable: `.venv/bin/python tools/webgl/pilot/pigment_gate.py queen_angelfish`): the photo's head window holds 0.438 dark coverage at contrast 0.19 (87,203 dark px, registered ncc 0.73, h-margin 0.19, roll t-180). The shipped v4 sheet reads 0.557 coverage at contrast 0.54. keep = 127% PASSES the coverage floor (>= 65%) — the v4 head is MORE present than the photo, not less; the failing term is contrast: 0.54 > 0.19 + 0.28 tolerance = 0.47, over by 0.07.\n"
       "WHAT CHANGED AND WHEN: v4 (the raw-sculpt own-UV rebuild, promoted 2026-11-27 per your V-25 'promote queen v4' word — it fixed the fused goggle band and retired the yaw-cap) keeps the sculpt's saturated cobalt facial markings and bold scale speckle. Measured this round against the pre-V-25 v3 sheet (bytes from git 6c96c97~1, same script): 0.477 / contrast 0.45 = PASS keep 105%. So the step-change came with the promoted art but was invisible — pigment had not run fleet-wide since the promotion until the 2026-11-29 fleet fish_gate run that surfaced this row.\n"
       "WHAT TO LOOK AT: the head-window zooms on the A/B below — the photo's eye band and dark pectoral base sit on soft blue-green shading; the v4 sheet renders the same landmarks as high-contrast saturated cobalt with a dark cheek spot against a brighter head field. That difference is exactly what 'contrast' integrates. On TV the fish reads healthy and bold; the gate is flagging BOLDNESS, not the erasure class that minted the stage (the spotfin eye-band erasure, 2026-11-13).\n"
       "WHY THE GATE IS RED, NOT EXCUSED: the only recorded pigment waiver is clown_wrasse's keep-13% signature. An excuse is valid only on its exact recorded signature — a different fish with a different failure term (keep 127%, contrast term) correctly refuses the waiver, so the whole fleet fish_gate stays red on this stage until your word resolves it.\n"
       "YOUR CALL: reply 'waive queen pigment' / 'desaturate the queen head' / 'change the law'.",
       "shots/QUEEN-PIG-33/queen_pig_ab.png",
       "docs/stories/fish-anatomy-and-art.md FISH-ART-10 (fleet-gate law), tools/webgl/pilot/pigment_gate.py, tools/webgl/pilot/GATES.md Stage 4b/4c + expected-reds table, docs/DECISION-LOG.md 2026-11-29"),
    ("fa09-tail-32", "FA09 flame_angel tail — repaint arc CLOSED by two strikes; the defect was REFRAMED by the photo. Fund a texture lever, or accept the fan? Verdict V-32",
      "WHAT YOU ARE BEING ASKED: a funding call, not an art pick. Option A: 'fund the texture lever' (own brief for ray-striation preservation at bake scale); Option B: 'accept as-is' (closes FA09 with the geometry re-trace only); Option C: name a different lever.\n"
      "THE REFRAME (measured 2026-11-29): the source photo's caudal fan IS pale tan — mean (109,73,51) in the polygon-#2 region. The shipped bake is COLOUR-FAITHFUL. What downscale destroys is the ray striation: crisp alternating light/dark lines in the photo read as a smeared blob on the 52 px-tall sheet. The complaint was 'brown blob'; the honest defect is 'structureless blob'.\n"
      "WHAT WAS SPENT: T3e rock-only repaint (flame_angel-scoped fin_fill): tail R 137->154, rock fraction 34.8->30.6% — still tan, because the membrane itself is rock-tinted and was protected as 'rays'. T3f whole-fin flat-fill (anatomical polygon mask, vivid card orange (254,87,26) luminance-modulated, alpha kept): measured WORSE — tight-zone rminusb 74 vs the >=120 gate, rock fraction 30.6->40.9%, and visually it flattened the last ray texture into a darker smear (tile 4 vs tile 1 below). Two materially different failed repairs = correction-loop cap hit; the fin_fill mechanism sits dormant in code (flag False, out/ bytes verified == geometry-only candidate).\n"
      "WHAT TO LOOK AT: tile 1 (photo) vs tile 2 (shipped): same colours, lost striations — that gap is the whole remaining defect. Tiles 3-4 show why repainting cannot cross it.\n"
      "HONEST LIMITS: 'blob' severity at in-tank scale was judged from the legend, not a device frame; if the fish reads fine on TV, Option B may simply be right. Geometry re-trace (rim-rock eviction, 866 px) is committed and stands regardless."
       "WORD EXECUTED 2026-11-30 (STRIKE 1, CANDIDATES UNPROMOTED): re-traced the caudal-fan polygon to the rounded ray margin (26 pts vs 14), re-cut, re-baked swim/turn/turn2 (tmp/fa_v32/, --no-provenance). Measured: cut regains the full fan (+24,025 px, +20 px rear reach, largest added blob 10,720 px in the upper rear rays); pigment gate PASS; but at 101x51 sheet scale the bake fit re-normalizes cell geometry (rear x0 5->6, fan vertical identical 20..68) and the fan mean luma is UNCHANGED 89, because the pale striped photo region ALREADY averages to 90 in the cut (FA09b ray-striation finding confirmed from bytes). Ray edge energy moves +7.2%; the dormant --caudal-sharpen lever measured inert (+0.7 over plain, noise). No silent extra attempts. Digest + A/Bs served: shots/FA-V32/ (cut_ab_tail.png shows the true win — the full rounded fan in the cut). PROMOTION CHOICE IS YOURS (art-promotion law): promote the re-trace for the cut/silhouette win (contract in the digest, incl. the OX/OY=181,144 sharpen-mask remap the wider cut forces), or accept that the TV-visible mud is a downscale-average no polygon can fix and close FA09 with the re-trace banked.",
      "shots/FA09/fa09_ab3.png",
      "docs/DECISION-LOG.md 2026-11-29 FA09 close docs/stories/fish-anatomy-and-art.md FISH-ART-09"),
    ("marinesnow-31", "MS-01 marine-snow Roku clause COMMITTED AS UNDEPLOYED CANDIDATE — speck sizes [2,3,5]/[3,5,8] + depth-fade alphas + layer-scaled speeds; verdict V-31",
      "Closes the last studio particle law without a channel clause (V-28 did bubbles). Four functions touched in source/main.brs (particleLook/buildParticleKit/initPlankton/reskin+update indexing); counts, twinkle law, layers and sprites unchanged; kit regions 4->12 per level, +8 tiny bitmaps. Evidence harness tools/sim/ms01_snow_law.py mirrors the V-28 bubbles pattern: arithmetic law replica BEFORE(git HEAD)/AFTER(work tree) per light level, then instrumented Main-shimmed zips under brs-node — BEFORE kit dim=2/bright=2, AFTER 6/6 (harness bites, 3x), 26/26 particles, 0 error lines; frozen 1280x720 A/B + 4x center zoom, night AND day phase (dayCycleDebug forceHour=13; the day pair proves the day kit `kit lvl= 0 dim= 6 bright= 6 sz= 3` in real pixels). check_all 19/0. Telemetry fix included: diagnostics glowBitmaps= now counts the real kit (was a flat 4). Limits: day motes are sparse and low-contrast BY LAW in the same window (few of 26 specks land there), so the night zoom remains the strongest pixel evidence; fish cast differs between frames (engine Rnd is process-unstable, V-28 note) — judge the motes, not the cast. Lane run under the 2026-11-28 decomposition law: implementation + harness both executed by child model opencode-go/hy4-flash-free from pre-solved briefs, reviewed and re-run end-to-end by the orchestrator.",
      "shots/MS01/ms01_zoom.png shots/MS01/ms01_zoom_day.png shots/MS01/ms01_before_frozen.png shots/MS01/ms01_after_frozen.png shots/MS01/ms01_before_frozen_day.png shots/MS01/ms01_after_frozen_day.png",
      "tools/webgl/shots/MS01/ms01_law.json tools/webgl/shots/MS01/law_before_log.txt tools/webgl/shots/MS01/law_after_log.txt tools/sim/ms01_snow_law.py docs/stories/reef-and-water.md REEF-04"),
    ("deploy-43-29", "v0.25.43 DEPLOY WITNESS — bilinear scaling on every rotated/downscaled sprite + the far-fish band now tracks the reef: smooth edges and fish that pass behind coral on the TV",
        "WHAT YOU ARE BEING ASKED: an eye verdict on the two motion fixes that are NOW ON THE DEVICE (word given this session, installed 2026-11-28): 'v0.25.43 witnessed OK', 'rework <what you saw>', or 'uninstall it' (revert — also gated).\n"
        "WHAT CHANGED ON SCREEN: (1) FISH-MOVE-07 — every mid/far size step and every rotated pitch pose is resampled bilinearly (`SetScaleMode(1)`); before, nearest-neighbour stepped the outline ~7 px on diagonal poses, worst on high-contrast stripes (the queen angelfish is the test fish). Same commit also stops a pure climb/dived from latching the yaw pose, so the tail keeps beating on vertical moves. (2) FISH-MOVE-08 — the far-depth band's bottom cap now follows the live `mid_reef` top edge instead of a hardcoded `y=424`; before, far fish blinked out in open water below that line and could never swim above the coral crown. Deliberate z13 hide-to-dart behaviour is unchanged.\n"
        "ART STATE: zero art bytes moved this build — the on-device sheet md5s are byte-equal to the tree (`44904c5524c495cc`, `66194d6e33fc1296`, `9c917c5c9f900b41`). The build-43 fleet legend below is therefore identity evidence, not new art: 24 species + the cleaner, same cruise frame, both facings.\n"
        "WHAT TO CHECK ON THE TV: (1) queen angelfish edges during a climb or dive — smooth or still stair-stepped; (2) far fish against the reef silhouette — do they pass BEHIND coral, and do any surface above the crown; (3) nothing regressed — fin flutter, banked turns, shadow depth, the light taper at the glass.\n"
        "RUNTIME STATE: console `v0.25.43 start`, `stats t=60s fps=59.7` and `t=120s fps=60.0`, `fish=13 err=False`, uptime advanced across the re-push. Packaging deterministic (`md5 99ef2afd…`, 19,589,555 B, identical across rebuilds); `check_all --deploy` green.\n"
        "HONEST LIMITS: the screensaver was never idle-struck in the install window, so the long soak (ROKU-03) is still open; and a later re-read found the device holding a slightly different v0.25.43 package (`3a7d80ea…`, 398 B smaller) than our canonical zip — same commits, packaged by another slot. Recorded in `docs/DECISION-LOG.md`; the next device window settles it.",
        "shots/FLEET-catalog-v43.png",
        "docs/DECISION-LOG.md 2026-11-28 v0.25.43 entry, docs/stories/fish-motion.md FISH-MOVE-07/08"),
    ("reef04-bubbles-28", "REEF-04 BUBBLES — the runtime candidate paints real bubbles (clear centre, thin rim, off-centre glint) and recycles them all into two vent plumes: keep parked, reject, or schedule for the next package",
        "WHAT YOU ARE BEING ASKED: one word on the bubbles CANDIDATE — 'schedule bubbles for the next package' (promotion and deploy stay separately gated), 'keep parked' (the candidate stays committed but undeployed), or 'reject' (candidate dropped, a revert commit — also gated). This registration decides nothing else: the bubble code is COMMITTED on main (landed in `e28e17c`; this evidence refresh ran at tip `5859eca`) but nothing new was packaged or deployed — the rebuilt local `dist/aquarium.zip` (sha256 `39b4260b…`) carries it as an UNDEPLOYED candidate, and the on-device package (witnessed sha256 `817156aa…`, v0.25.41) is untouched; marine snow / plankton are untouched by this candidate.\n"
        "WHAT THE CANDIDATE IS: changes in the channel runtime (`source/main.brs`, committed on main via `e28e17c`, NOT on the device): (1) a studio-law bubble sprite — `paintBubbleBm()` draws a CLEAR centre (alpha 0, water reads through), a thin rim ring (1 px, 2 px at the largest size) and one small specular glint on the upper-left of the rim; before, the sprite was a filled translucent disc with a highlight blob near the centre — a dot, not a bubble; (2) a two-plume recycle law — every bubble that exits the top re-enters at one of TWO vent plumes (x=215, x=1010, ±15 px), and the startup seed pre-heats the plume columns; before, 1 in 3 recycled at a random tank-wide position (five scattered vents); (3) NEW SINCE THE ORIGINAL A/B — `e28e17c` added size-proportional buoyancy and per-size wobble (rise = 15 + 12·size + Rnd(14) px/s; wobble amp 6.0−1.6·size px at freq 3.8−0.7·size rad/s): bigger bubbles rise faster, micro-bubbles flutter wider and more often. The rim/glint optics and the two-plume recycle law are UNCHANGED — the optics/plume numbers below are the same law, revalidated at the current tip; only the motion is new, and the AFTER frame is re-shot at today's tip (motion is frozen out at dt=0 in the still — the buoyancy/wobble law is verified in the telemetry below).\n"
        "WHAT TO CHECK: the two frozen-sim frames below (BEFORE vs AFTER-re-shot-at-tip, same rig, 8 bubbles). Judge: (1) do the ring + off-centre glint read as a real bubble's optics, and does the glint sit believably on the rim; (2) is two-plume density right — do the plumes read as a leak without the rest of the tank feeling empty; (3) do the bubbles read as BUBBLES rather than the old glowing dots (the studio law names 'glowing bubble dots' as the failure mode).\n"
        "THE MEASUREMENTS (bub_law_before_after.json, refreshed 2026-11-28 at tip `5859eca`, BEFORE baseline pinned to its true snapshot `57a69bc`): paint law — UNCHANGED and revalidated at the tip: AFTER centre/rim/highlight luma 0/65.53/204 at r4, 0/99.61/204 at r8, 0/73.96/204 at r12, ALL PASS (clear centre below rim, glint above rim); BEFORE centre 136 = highlight, FAIL at every radius. Honest method note (unchanged): the brs engine has no bitmap pixel getters, so the luma numbers are an exact arithmetic replica of each variant's integer paint maths; the runtime zips prove the real code boots and drive the recycle law from live telemetry. Recycle law — AFTER (fresh log, current tip) 537 recycles, ALL 537 on the two plumes (|x−vent| ≤ 15), 0 tank-wide, 0 off-plume; BEFORE (the untouched original log re-tallied COMPLETE — the 2026-11-27 card's '61 of 160' was a mid-run read while the engine's orphaned writer was still appending; the full baseline log shows 185 tank-wide of 514 recycles). Buoyancy law (new, measured over the 537 live recycles) — mean rise 22.7 px/s at size 0 (n=133, 16–29), 34.5 at size 1 (n=149, 28–41), 46.3 at size 2 (n=255, 40–53): rise strictly increases with size, matching 15 + 12·size + Rnd(14). Determinism — two AFTER frozen runs produced byte-identical seed dumps, now carrying the buoyancy fields (wobF 380/310/240 and wobA 600/440/280 ×100 per size class); honest: the engine's Rnd stream is NOT stable across processes (measured 2026-11-28), so the byte-comparison covers only seed-constant fields and the Rnd-derived rise values are verified as distributions, not byte-equality. Harness fixes this round: BEFORE can no longer drift (pinned snapshot + `--after-only`), fresh-log truncation + process-group kill (the orphaned-brs bug above), buoyancy telemetry wired in. Gates: check_all 18/18 green, sim boots clean (before/after, no crash); on-device package untouched (`817156aa…`).",
        "shots/REEF04-BUBBLES/AB_before_frozen.png shots/REEF04-BUBBLES/AB_after_frozen.png shots/REEF04-BUBBLES/bubble_contact_sheet.png",
        "docs/stories/reef-and-water.md REEF-04 §Bubbles and particles, tools/sim/reef04_bubbles_ab.py (evidence refreshed 2026-11-28 at tip 5859eca via --after-only), docs/DECISION-LOG.md 2026-11-27"),
    ("moray-crevice-27", "LIFE-02 MORAY CREVICE ANCHOR — the pilot-derived crevice proof: does the anchored moray read as a real crevice dweller — keep parked, or promote to the later runtime PROMO",
       "WHAT YOU ARE BEING ASKED: an eye verdict on the crevice anchor PROOF only, then one of two words: 'keep parked' (candidate stays pilot-only) or 'promote to runtime PROMO' (schedules the LIFE-RUNTIME-PROMO slice — moray bytes + catalog row + manifest together; that slice stays its own gate, and this word does not touch it). This registration asks for NO verdict on the eel flag (V-17 keep-parked stands) and promotes nothing.\n"
       "WHAT THE CANDIDATE IS: pilot-only derivation data (tools/webgl/pilot/LIFE02-crevice-anchors.json, generated by tools/fish-render/scenery/creature_anchors.py --derive-crevice): an anchor point for the accepted LIFE-02 moray sheet (4 frames x 185x136, scale 1.0, sprite z 21) placed on a RECESS IN SHIPPED ROCK MATERIAL — the eel's base rests on the union of mid_reef + foreground alpha at (310, 542), inside a pocket x212–409 whose flanking lips overhang the floor by 65 px (law floor: >= 28 px within ±90 px). Facing -1 (loads the _l sheet). The promoted images/creatures/manifest.json and the runtime are NOT touched — the crevice role is still empty-emitting on TV.\n"
       "THE MEASUREMENTS ON THE PROOF FRAME: reef behind the extended silhouette 14.5%, higher-z foreground occlusion 0% (nothing paints over the eel), the silhouette sits inside the frame, and the pocket offers 62 law-passing positions. Sheet gates 4/4, creature_gate PASS, check_all 17/17.\n"
       "WHAT TO CHECK: the f0/f1 proof below. (1) Does the f0 peek head and the f1 extended body read as a moray ANCHORED in a real crevice — base on the rock floor, tail toward the pocket, not a fish pasted on rock? (2) The coral canopy overlaps the upper frame near the pocket — does that overlap betray the recess instead of framing it? (3) Do the head, mouth and facing (-1, head to the open-water span) read as believable anatomy at this placement?\n"
       "BYTE STATE: candidate only — pilot JSON + proof shot; no manifest, catalog row, runtime or package touched.",
       "shots/LIFE02-ANCHOR/moray-crevice-f0f1.png",
       "docs/stories/creatures.md LIFE-02, tools/webgl/pilot/LIFE02-crevice-anchors.json, docs/DECISION-LOG.md 2026-11-27"),
    ("eel2d-26", "GARDEN EEL ART, ROUND TWO — the direct-2D PD-pigment warp: swap the parked loft sheet for the real-photo eel (your queue-walk pick), or keep the loft sheet",
       "WHAT YOU ARE BEING ASKED: one word about WHICH art sits behind the parked eel flag — 'swap in the PD eels' (promote the candidate sheet; re-run the flag-on /tmp witness; the flag word itself stays V-17's), 'keep the loft sheet' (candidate shelved), or 'refine first' (name the frame that reads wrong).\n"
       "WHY ROUND TWO: your queue-walk word was 'pivot to 2D eel + moray crevice'. The parked sheet is a loft-era render with a baked ground plate; the 3D SCULPT1 lane was measured dead (worm-capped head — reverted 2026-11-27). The candidate abandons 3D entirely: the straightened public-domain Marco Almbauer photo (the pigment the cutout chain already vetted), stood head-up and warped per-row with a 1-D Lanczos3 arc anchored at the burrow.\n"
       "WHAT THE CANDIDATE IS: 4 frames x 71x206 — peek (top 35% of body above the burrow), sway left (head -10 px), sway right (head +10 px), retracted (fully empty cell). Every cell corner transparent, no ground plate (rows 196-205 alpha=0 — the exact defect class that got the procedural eels rejected), f3 empty, _l byte-exact mirror, 4/4 distinct frames. Pigment untouched: luma delta +0.3/+0.2 vs the PD source, hue preserved.\n"
       "WHAT TO CHECK: the sheet card (four frames at 4x on checker), the old-vs-new (parked loft sheet with its baked plate vs the PD-pigment eel), and the GIF (peek, sway L, sway R, retract). Judge whether the sway reads alive and the eel reads real against the sand.\n"
       "LIMITS, STATED: the peek pose is a static top-slice (a neck-bend pass could be added before promotion); the warp is a 1-D arc (no head lag); eels stay OFF either way (V-17 keep-parked); creature_gate green; dist v0.25.41 untouched.\n",
       "shots/LIFE01-2D/LIFE01-2D-sheet.png shots/LIFE01-2D/LIFE01-2D-vs-old.png shots/LIFE01-2D/LIFE01-2D-sway.gif",
       "docs/stories/creatures.md, docs/DECISION-LOG.md 2026-11-27"),
    ("queen-v4-25", "QUEEN ANGELFISH REBUILD — `queen_angelfish_v4` (40,977 verts / 81,974 tris, rebuilt from the raw sculpt keeping its OWN 3D UVMap + texture): nose-on reads two separate eyes, measured — promote v4 (fixes the goggles, retires the yaw-cap), keep v3 + yaw-cap, or iterate the texture filter first",
       "WHAT YOU ARE BEING ASKED: one of three words on the rebuilt queen angelfish: 'promote queen v4' (replace the studio GLB + swim/turn/v1-turn sheets with the candidate and retire the runtime yaw-cap; packaging stays separately gated), 'keep v3 + yaw-cap' (candidate shelved), or 'iterate the texture filter' (hold v4 for a stronger cell-scale speckle pass, then re-present).\n"
       "WHAT THE CANDIDATE IS: `queen_angelfish_v4.glb` (/tmp/opencode/queen-v4/), rebuilt from the raw 3D sculpt keeping its OWN 3D UVMap and OWN 3D texture — the flat side-projection UV of the v2/v3 export is what smeared the eye-ring yellow across the forehead (the goggles) and speckled the scales. Skin filtered (texture-level 3x3 sigma 0.0177 → 0.0127, −28.5%); the `fin_s` COLOR_0 flag (16.79% of verts) was transferred from production v3's own anatomical flags — no body false-positives.\n"
       "THE FIX (measured): head-on 6x eye-line pixel probe — shipped v3 reads ONE continuous 316 px dark segment straight across the forehead midline; v4 reads TWO separate segments with a 545 px bright forehead gap. Two real eyes, clean teal between. On promotion this makes retiring the yaw-cap (`source/main.brs:822`) possible.\n"
       "WHAT TO CHECK: the goggles A/B is the headline — v3's fused band vs v4's two eyes, same probe, same scale. The sheet A/B is shipped vs candidate swim + turn2 art with the gate metrics; the GIF loops the candidate's swim and turn arc; the turntable shows the candidate from every angle; the speckle A/B is the honest gap below.\n"
       "HONEST GAP — the 'pixellated in 2D' complaint is NOT proven fixed at cell scale: the texture filter measured −28.5%, but filmed cell-scale speckle moved only −5.1% (whole-cell metric A 6.6574 → 6.3203) and −3.8% (grain-only metric B with the pigment-band baseline removed, 6.1097 → 5.8756) — below the 15% target. Structure (pigment bands + rig sampling) dominates the grain at cell scale. This candidate fixes the goggles; it only marginally improves the pixelation complaint.\n"
       "GATES (on the candidate bytes): fish_topology_probe PASS (61% rays-in, 0% odd-parity, median lum 120); fish_fin_coverage PASS (16.79%); snout Law B/C PASS with mesh canyon 0.000 — Law A fails ONLY identically to shipped v3 (v4 0.305/0.495/0.604/0.709 vs v3 0.302/0.468/0.594/0.714: a pre-existing gap vs the AI reference photo, v4 marginally better at every band — a content note, not a regression); swim sheet 24x120x75 mirror-exact, 0 holes, corners clean, nose-right IoU gap 0.195 vs mirror control −0.195, wave sine R²=0.91, amp 5.13 px; turn2 5x120x75 bend=0.6, turn2_check G1–G6 PASS (tone ratio 0.929 is a content-review note — the shipped queen itself reads 0.939); 0 shader errors; filmed at registry-canonical amp 0.615 / bob 0.010, turn amp 0.1538.\n"
       "CONTENT DISCLOSURES: dorsal-fin mean luma 161.9 → 145.1 (v4's transferred flags read richer, less chalky, than v3's wash); candidate cell height 75 px vs the shipped 76 — promotion re-emits the queen `fish_art_table` fh and re-bakes v1 `turn_queen_angelfish` at 3x120x75 (same pattern as the signed Achilles t04 promotion).\n"
       "BYTE STATE: nothing promoted — no GLB, sheet, runtime or package file touched; `dist/aquarium.zip` build-39 sha `ad2395ef` unchanged. Promotion would include retiring the yaw-cap in `source/main.brs:822`; the uncommitted V-24 shaft hunk lives in different functions of that file — both can land.",
       "shots/FISHART07/FISHART07-goggles-ab.png shots/FISHART07/FISHART07-v4-evidence.png shots/FISHART07/FISHART07-sheet-ab.png shots/FISHART07/FISHART07-motion.gif shots/FISHART07/FISHART07-cell-speckle-ab.png",
       "docs/stories/fish-anatomy-and-art.md §FISH-ART-07, docs/APPROVALS.md row 33, docs/DECISION-LOG.md 2026-11-27"),
    ("shaft-motion-24", "LIGHT SHAFT MOTION — the sun shafts now sway around their anchors and breathe in and out of step: approve the subtle shaft motion for the next package, or keep constant linear drift",
       "WHAT YOU ARE BEING ASKED: one yes/no about the light shafts in the upper water. Today each column drifts sideways at a constant speed and every brightness cell is used; the candidate lets each column sway gently around its own anchor and fade in and out of step with the others. Fish, sand, caustics, shadows and reef art are untouched.\n"
       "WHAT THE CANDIDATE IS: placement maths in the channel runtime (source/main.brs, `initShafts`/`updateShafts`, a working candidate, NOT yet packaged): (1) four shafts sit on an anchor-spaced lattice across the water column (`0.10..0.73 W`); (2) each sways sinusoidally around its anchor (±4.2–5.4% of screen width) with `y` fixed at `-0.30 H`, so a shaft's bottom or top edge never crosses into the frame; (3) each column breathes independently across the existing `shafts.png` cells (day 0/1, twilight 1/2, night 2), so 2–3 columns stay bright while the others soften. Zero new texture bytes, zero new VRAM.\n"
       "WHAT TO CHECK: The A/B frame below — BEFORE (constant drift) vs CANDIDATE at t=5/13/21 s, with column mean-luma profiles and the verdict metrics on it. The random shaft pileup is gone: peak luma 241.9 → 190.8 (p99.9 229.1 → 183.1), and no hard edges appear (max adjacent row/col deltas 162/186 → 126/126). The GIF loops the sway and the staggered column breathing. The columns measurably move: shifts across t=5/13/21/29 s read 98.4/12c, 140.4/12c and 106.4/11c (cand_col_shift_ok=True).\n"
       "GATES: check_all quick suite 15/15; the dist build-39 zip is byte-identical (sha ad2395ef unchanged). Nothing has been packaged or deployed by this candidate.\n"
       "YOUR CALL: reply 'sway & breathe light shafts' to schedule the candidate for the next package (promotion and deploy stay separately gated), or 'keep constant linear drift' and the candidate is dropped.",
       "shots/REEF04/REEF04-shaft-motion-ab.png shots/REEF04/REEF04-shaft-motion.gif",
       "docs/stories/reef-and-water.md REEF-04 (shaft-motion clause), docs/APPROVALS.md row 32, docs/DECISION-LOG.md 2026-11-27"),
    ("achilles-t04-23", "ACHILLES TANG REBUILD — multi-part `achilles_tang_t04` (18.9k tris vs t01c1's 266k pancake), closed watertight head + separate fins, all gates green: promote into the studio GLB and swim/turn2 sheets, or keep t01c1",
      "WHAT YOU ARE BEING ASKED: one word — 'promote Achilles t04' (the rebuilt candidate replaces the studio achilles GLB and the swim/turn2 sheets get re-baked from it; packaging and deploy stay separately gated) or 'keep t01c1' (the candidate stays shelved, nothing moves).\n"
      "WHAT THE CANDIDATE IS: `achilles_tang_t04.glb` (/tmp/opencode/achilles-t04/, 18,914 tris, 9,477 verts, 2.06 MB — vs the shipped t01c1's 266K tris / 25.9 MB), built cleanly from the real *Acanthurus achilles* silhouette + the pinned PBR skin (md5 `27395c91…`). t01c1's head is a pancake with an open midline canyon; t04's trunk is closed and watertight — 3D lips, eye domes — with separate closed dorsal/anal/pelvic/3D pectoral/crescent caudal fins. A `COLOR_0` `fin_s` attribute (5.30% of verts: outer rim + caudal) keeps the black fin webs rich black under `fish-shader.js` instead of turning chalky grey.\n"
      "WHAT TO CHECK: The sheet A/B is the 24-cell swim + 5-pose turn2 bend vs the shipped t01c1, head-on A/B included, gate metrics printed on it. The GIF loops the swim and the turn arc. The 3D comparison is the point of the rebuild: t01c1's pancake canyon vs t04's closed head, lips, eyes and pectorals. The turntable shows the same candidate from four angles.\n"
      "GATES (all on the candidate bytes): fish_topology_probe PASS (72% rays-in, 0% odd-parity, median lum 20 under the pinned dark-skin waiver); fish_fin_coverage OK (all 10 uniforms wired — the FISH-ART-02 contract); snout_profile_gate PASS (A=True B=True C=True, f6% 1.151, canyon 0.000 — the FISH-ART-05 snout law); turn2_check PASS (G1–G6 candidate scope, foreshortening widths [103, 101, 88, 65, 44]; honest flag: tone ratio 0.914 is a content review note, not a seam failure); swim checks 0 fails (24×110×62, byte-exact mirror, 0 holes, nose_right IoU gap 0.281, wave sine R²=0.955).\n"
      "BYTE STATE: nothing moved — no GLB, sheet, runtime or package file touched; `dist/aquarium.zip` build-39 sha `ad2395ef` unchanged.\n"
      "YOUR CALL: reply 'promote Achilles t04' to schedule the studio GLB + sheet promotion (deploy stays separately gated), or 'keep t01c1' and the candidate is shelved.",
      "shots/ACHILLES_T04/ACHILLES_T04-sheet-ab.png shots/ACHILLES_T04/ACHILLES_T04-motion.gif shots/ACHILLES_T04/ACHILLES_T04-compare-3d.png shots/ACHILLES_T04/ACHILLES_T04-turntable.png",
      "docs/stories/fish-anatomy-and-art.md §FISH-ART-05 + §FISH-ART-02, docs/APPROVALS.md row 31, docs/DECISION-LOG.md 2026-11-27"),
    ("posture-bars", "FISH-MOVE-02 — scan-geometry posture bars, and whether the ±16° bank rung is worth a baked cell",
      "WHAT CHANGES: Nothing on the TV. This is the first step of the posture batch you released (VERIFY-11). The two proxy bars were calibrated on the rejected loft. On the shipped scan tang they false-fail a symmetric disc (pair gap 9 px and 8 px vs a floor of 15) and a pure rotation (box-fill, not area).\n"
      "WHAT TO CHECK: The first figure is the yellow tang at the 110 px catalog cell, one scale for every rung. The ±16 pair differs by 1.9 px of height. The ±31 pair is 7.6 and 10.5 px shorter than the yaw-only fish. The second figure is the old law versus the re-derived one: the new law still catches a copied-sign turn, an 11% dorsal erase, and the rejected loft's same-sign hardbank.\n"
      "GATE UPDATE (2026-11-26): the re-derived law is now the implemented gate. pitchbank_film.py scores the true-area band and the separation-channel bank law by calling posture_bars.py's own area_grade/bank_grade — no divergent copy. The roll sign now reads the 3D dorsal_deg_from_up probe, not the PCA tilt delta from the yaw ref (a yaw-only ref can itself sit off-level, which had been printing a false same-sign on the current bytes). On current bytes: the yellow film GATES PASS; achilles passes all 11 rungs (the old-fill false-miss steep_dive now passes); the copied-sign turn and the 11% dorsal erase still FAIL — the forgeries stay convicted. check_all quick 15/15, dist build-39 sha unchanged. Implementation complete, NOT signed: the pick below is still yours.\n"
      "YOUR CALL: 'adopt bars, drop ±16, keep ±31' (pitch stays a runtime rotation, not a baked cell), or name the rung you still want filmed.",
      "shots/FISHMOVE02/FISHMOVE02-rung16-catalog.png shots/FISHMOVE02/FISHMOVE02-bars-scan.png",
      "docs/stories/fish-motion.md FISH-MOVE-02, tools/webgl/pilot/posture_bars.py"),
    ("cbend-19", "FISH-MOVE-06 — C-bend turn2: yellow sheet BAKED and gate-green — approve baking the fleet, or keep the rigid card",
      "WHAT CHANGES: Nothing on the TV yet. The yellow tang scan snout is closed (mesh canyon 0.000, rendered hole at or under 0.01%), so the turn can bend. The prototype is an opt-in flag on the film rig (balance.bend, default off). Existing bakes are untouched.\n"
      "WHAT TO CHECK: The still is the head-on snout. The A/B is rigid card versus C-bend at the same head yaw. The strip is the five-cell arc. The GIF plays that arc at studio zoom and at the 110 px catalog cell, rigid on the left, C-bend on the right. The tail should trail. The nose should not jump.\n"
      "GATE UPDATE (2026-11-26): the C-bend is now a BAKED SHEET, not just a prototype. The yellow tang turn2 sheet baked from the current scan bytes: turn2_check 10/10 PASS (cell 110x78, tone ratio 0.959 vs the swim cell, byte-exact L/R mirror, pose0 reads as a swim frame, leak controls hold); fish_gate ALL GREEN on the baked bytes; turn2_pacing_check PASS (33 completed arcs, every one continued its travel, no pacing chains). One side-effect caught and fixed by the pacing run: hAbove was unset on the night path of the uncommitted shadow-skew candidate in source/main.brs (the night frames would have used a stale value) — hoisted above the day/night branch, no other changes. check_all quick 15/15, dist build-39 sha unchanged. The GIF below is regenerated from the baked C-bend frames; the sheet A/B shows production rigid vs the baked sheet. BAKE COMPLETE, AWAITING THE PICK — nothing signed, promoted, packaged or deployed; a 'bake C-bend' word now means fleet filming, promotion stays its own gate.\n"
      "FLEET PROMOTED (2026-11-27): the 'bake C-bend' verdict was executed — fleet filmed (bend=0.6, cleaner_wrasse=0.35) and the 18 3D species' turn2 sheets (36 PNGs) are now in images/fish/ and fish_manifest.json; the 4 direct-2D turn2 sheets (spotfin, pyramid_butterfly, flame_angel, clown_wrasse) are unchanged. turn2_check 22/22 GATE PASS on promoted bytes; manifest_check OK. dist/aquarium.zip stays build-39 (sha ad2395ef) — no new package or deploy; the C-bend reaches the TV at the next packaging round.\n"
      "YOUR CALL: signed 2026-11-26 ('bake C-bend'); fleet promoted 2026-11-27 — a 'keep rigid' word now means reverting the promotion before the next package.",
      "shots/FISHART05/FISHART05-snout-closed.png shots/FISHMOVE06/FISHMOVE06-cbend-ab.png shots/FISHMOVE06/FISHMOVE06-cbend-sheet-ab.png shots/FISHMOVE06/FISHMOVE06-turn-arc-strip.png shots/FISHMOVE06/FISHMOVE06-turn-arc.gif shots/FISHMOVE06/CBEND19/turn2_yellow_tang_r.png shots/FISHMOVE06/CBEND19/turn2_yellow_tang_l.png",
      "docs/stories/fish-motion.md FISH-MOVE-06, tools/webgl/pilot/turn_film_driver.js"),
    ("palette-ab", "PALETTE A/B: row-9 anchor audit -> five proposed rig-constant deltas (evidence frames + probes; two reverse recorded verdicts)",
      "Measured vs your picked anchors A1/A2/A4 (report shots/PALETTE-AB/README.md + shots/lane-reports/PALETTE-COMPARE.md). "
      "All five are DECISIONS, none applied: (1) violet ceiling uTop -> pale green reverses the PSYCHE pass; "
      "(2) warm sand tint (big visual gain, but near-sand dapple witness number re-baselines); "
      "(3) shafts x2.4 reverses your 2026-11-20 '0.045 stands' close - new evidence: the new pair reaches the A1-anchor level at 0 clipped px; "
      "(4) shaft lattice 3->5 needs a corrected v2 (lane caught itself: my columns land off-frame); "
      "(5) fog line needs the uMid!=uLow reading of law #2.",
      "shots/PALETTE-AB/PALETTE-AB-ship-full.png shots/PALETTE-AB/PALETTE-AB-cand-full.png shots/PALETTE-AB/PALETTE-AB-sand2x-PAIR.png shots/PALETTE-AB/PALETTE-AB-shafts-PAIR.png shots/PALETTE-AB/PALETTE-AB-seabed2x-PAIR.png shots/PALETTE-AB/README.md",
      "shots/lane-reports/PALETTE-COMPARE.md docs/DECISION-LOG.md 2026-11-24 palette entries"),
    ("reef07-eelsub", "REEF-07 SUBSTRATE RE-CAPTURE CANDIDATES: spacing law 76->160 (6->4 burrows) + procedural raking-grain sand floor (gate-complete, nothing promoted)",
      "Plan-gate option (d) executed on your VERIFY-05 picks. S1: SPACING_PX 160 (0.87x emergence = densest honest front pair in Bali-B; strictly stricter than the 74 px law floor) -> colony x 374/536/692/854 "
      "(gaps ~160 px vs old 6x78 picket fence). S2: offline procedural raking grain, pit/bump 0.77->1.07 (refs C 1.08 / E 1.26), luma ~neutral; x3-runs md5 4cf87f02; floor NOT overwritten (anchor stays 43f7f95d). "
      "Gates: floor_gate 10/10, creature_gate PASS, check_all --full 19/0/0; density probe's C3 shadow half REDESIGNED since (2026-11-24, real verdict, negative-control-proven): candidate floor = shadow PASS (44,340 flag px, 0 convicted). One honest deviation: fine-grain RMS 0.092->0.144 (instrument sweep says 1.05 floor unreachable at shipped fine amplitude - the 3x crop is the check).",
      "shots/REEF07-S2-MOTION/REEF07-S2-MOTION-strip-A.png shots/REEF07-S2-MOTION/REEF07-S2-MOTION-cand-A.gif shots/REEF07-S2-MOTION/REEF07-S2-MOTION-AB-t101.png shots/REEF07/REEF07-S2-AB-colony-3x.png shots/REEF07/REEF07-S2-AB-full.png shots/REEF07/REEF07-S2-delta-colony-3x.png shots/REEF07-S2-candidate-sand_floor.png shots/REEF07/REEF07-SUMMARY.md shots/REEF07-S1-anchors.md",
      "/tmp/opencode/reef07/PLAN.md docs/DECISION-LOG.md 2026-11-24 REEF-07 entries"),
    ("palette-ab2", "PALETTE A/B ROUND 2: what-if frames for every open option — uTop, fog-pair (strict uMid==uLow), corrected lattice-v2, and the combo",
      "Same frozen-session rig, 0 page errors, 0 clipped px, water.js md5-identical after both rounds. LATTICE-v2: 5/5 columns on-frame, p90 0.016->0.028 (A1 scale); honest cap: simultaneous STRONG count ~3 at a "
      "frozen instant is the breath law (untouched), not the lattice. DELTA 1 what-if: ceiling violet->pale green, zone luma 0.515->0.651 — the PSYCHE-pass reversal made visible. DELTA 5 what-if (fog quad ->0x6e98ad, "
      "uMid==uLow KEPT equal per strict law): seam step SOFTENS +11.0->+8.6, no new line; the gradient (uMid!=uLow) reading stays prose-only, it is your law-#2 interpretation to give. COMBO: deltas 2+4+5 under the "
      "violet ceiling kept — the 'all compatible at once' look incl. the hazier daylight-wash trade. Not shot, by design (README): delta1+delta5 together (confounds per-delta verdicts). APPLIED 2026-11-24 (VERIFY-09 word): deltas 2-5 in tree — lattice-v2 (i<5, cx 0.31+0.098fi, falloff 0.9-0.13fi) + amp 0.108 + sand 0xf7ddbe + fog quad 0x6e98ad with uMid==uLow==fog==bg all four moved (seamless-horizon law); uTop violet KEPT (delta 1 declined). Constants assert-verified against the AB3 candidate regexes byte-exact; check_all 14/14. AB3 honest costs recorded: fleet pigment -20..45% paler (identity survives; yellow tang luma margin +26.9->-2.5 rides on hue alone); breath: 1-3 strong columns any instant, never 4-5 — the busy-shaft look is a breath-law question, not lattice. POST-APPLY WITNESS RE-BASELINE (2026-11-24, shots/PALETTE-POST/): applied tree == judged bytes — 98.66% pixels byte-identical to the AB3 candidate frame, speck-masked max delta 2/255; seam top step IMPROVED +6.7->+5.7; dapple rhythm identical (2.1/2.0/2.1%), caustics audit all-laws green on the new rig; the one wrong-way mover stays logged: seabed-row step +0.8->+3.1 (2.7x under the +8.6 gate, fish-position sensitive).",
      "shots/PALETTE-AB3/PALETTE-AB3-LEGIBILITY-ship-vs-combo.png shots/PALETTE-AB3/PALETTE-AB3-BREATH-cand.gif shots/PALETTE-AB3/PALETTE-AB3-BREATH-ship.gif shots/PALETTE-AB2/PALETTE-AB2-d1-topband2x-PAIR.png shots/PALETTE-AB2/PALETTE-AB2-d5-seabed2x-PAIR.png shots/PALETTE-AB2/PALETTE-AB2-lat-shafts-PAIR.png shots/PALETTE-AB2/PALETTE-AB2-combo-full-PAIR.png shots/PALETTE-AB2/PALETTE-AB2-lat-full-PAIR.png shots/PALETTE-AB2/README.md",
      "shots/PALETTE-AB/README.md shots/lane-reports/PALETTE-COMPARE.md docs/DECISION-LOG.md palette entries"),
    ("reefbase-voids", "REEF BASE: three dark patches that hold NO light - intended openings, or holes in the sand?",
       "WHAT YOU ARE LOOKING AT: the day frame's reef base, with every dark pocket outlined. Nothing here is new - "
       "these pixels are in the build on the TV now (v0.25.35); it came up while shooting the depth-tint frames, and "
       "nobody has ever ruled on them, so they are logged as a question rather than a defect.\n"
       "WHAT I MEASURED: a real contact shadow still holds bounce light, so I classified every patch by whether any of "
       "its pixels are simply black (luma below 25). Six of the nine are ordinary soft shading - 0 to 3% near-black. "
       "Three are not: 59%, 34% and 19% of their pixels are solid black, and the worst sits 69% below the brightness of "
       "the sand around it. The two zooms are the worst offenders at 4x with no smoothing, so you can see there is no "
       "detail hiding in there.\n"
       "WHY IT MIGHT BE WRONG: our own laws say painted light tapers to zero AT the seabed line, and the fish-shadow "
       "reference depth on record is about 9.5% - nothing in a lit tank should be at zero. The grounding pass "
       "(REEF-06e L1) capped the brightness STEP where rock meets sand but never measured the FLOOR, so a fully black "
       "pocket slipped through that gate. And each of the three sits right above the brightest caustic pool in the "
       "frame, which is exactly the contrast that reads as a hole rather than a shadow.\n"
       "YOUR CALL: 'intended' if these are burrow or crevice mouths - I will log the ruling and stop asking. Or "
       "'holes', and pick the direction: give the contact shadow a floor so no reef-base pixel is fully black, or lean "
       "into it and let them read as real openings with a lit rim. Both are reef-bake art work, so it is its own slice "
       "either way, and build 39 is unaffected.\n"
       "VERDICT RECEIVED 2026-11-25 (human word: 'Lift shadow floor'): HOLES, floor direction - the patches are "
       "too dark; raise the darkest shadow floor while preserving natural overhang and contact shading. Not intended "
       "openings, and the lit-rim route is declined. The fix itself is the REEF-06e follow-up reef-bake lane: no "
       "reef bytes changed and nothing deployed by this verdict.",
       "shots/REEFBASE/REEFBASE-void-probe.png",
       "docs/stories/reef-and-water.md REEF-06e L1 grounding ruling, docs/CURRENT-STATE.md standing open items"),
    ("school-shadow-20", "SCHOOL SHADOWS — schools stack their fish shadows into near-black pools on the sand: approve the cap for the next package, or keep current shadows",
       "WHAT YOU ARE BEING ASKED: one yes/no on a measured shadow fix. It changes how dark a GROUP of fish "
       "gets on the sand; a single fish's shadow is untouched.\n"
       "WHAT THE CANDIDATE IS: two halves. (1) An overlap-count clamp in the runtime (source/main.brs, a working "
       "candidate, NOT yet packaged): each fish's shadow level is capped by how many live shadows actually cross "
       "its path, so a school can no longer composite multiplicatively into a black puddle. (2) The softer "
       "fish_shadow.png alpha ramp that already ships in the current package — unchanged by this candidate, it is "
       "part of what the A/B was shot against.\n"
       "WHAT I MEASURED (frozen sim, the reef-base A/B frame): across four after-frames the near-black pixels "
       "(luma below 20) drop to 682 / 1062 / 1916 / 1540 from 4670 before — near-black pools reduced 60-85%, and "
       "no fully black school pool remains. The darkest blob's mean brightness lifts from 7.3 to 12.6-19.2, i.e. "
       "the pool keeps bounce light instead of reading as a hole. The single-fish shadow is preserved at ~90k px. "
       "Honest limit, stated up front: the simulator spawns unseeded, so before and after frames hold different "
       "populations — this is a population-level measurement, not a matched-fish comparison.\n"
       "WHAT THIS IS NOT: two earlier ideas were tried and ruled out by measurement (a global tone floor, and "
       "lowering shadow intensity) — both fixed nothing because the root cause is STACKED fish shadows, not the "
       "baked reef voids of VERIFY-16 and not the overall tone.\n"
       "PACKAGE STATE: nothing has been packaged or deployed by this candidate — check_all quick 15/15, and the "
       "dist build-39 zip is byte-identical (sha ad2395ef unchanged). Your word decides whether the clamp joins "
       "the next package.\n"
       "YOUR CALL: reply 'cap school shadows' to schedule the clamp for the next package (promotion and deploy "
       "stay separately gated), or 'keep current shadows' and the clamp is dropped.",
       "shots/REEFBASE/REEFBASE-void-shadowAB-sim021-schoolcap.png",
       "docs/stories/reef-and-water.md REEF-04 (fish shadows clause), docs/APPROVALS.md row 28, docs/DECISION-LOG.md 2026-11-26"),
    ("caustics-evolving-21", "EVOLVING CAUSTICS — the light pattern on the sand now changes shape as it drifts: approve the evolving caustics for the next package, or keep the static pattern",
       "WHAT YOU ARE BEING ASKED: one yes/no about the light on the sand. Today the caustic pattern only slides sideways forever. The candidate lets it also change shape over time, the way a real tank's does. Nothing else changes.\n"
       "WHAT THE CANDIDATE IS: three parts. (1) Two extra caustic pattern sheets per layer — four new PNGs (caustic_a2/a3, caustic_b2/b3). The four caustic PNGs already in the package are byte-unchanged. (2) The channel runtime (source/environment.brs, a working candidate, NOT yet packaged) cycles each layer through its three sheets on a 12-second timer. (3) A 6-second stagger between the two layers, so they never swap pattern in the same frame.\n"
       "WHAT TO CHECK: The sand frame below, taken mid-cycle. It should read as the same kind of light as now — same softness, same fine net, no brighter, nothing baked-on. The numbers back the two things that matter: the pattern really changes shape rather than just sliding (best-shift correlation 0.678/0.693 between time points; pure translation would be 1.0), and it brings no brightness lift (sand-band mean 106.56 before, 103.51 and 93.28 at two points in the cycle).\n"
       "GATES: caustics_gate passes for both layers at cycle seeds 31/32 (A) and 52/53 (B); floor_gate all pass; check_all quick suite 15/15; the dist build-39 zip is byte-identical (sha ad2395ef unchanged). Nothing has been packaged or deployed by this candidate.\n"
       "YOUR CALL: reply 'evolve caustics' to schedule the sequence for the next package (promotion and deploy stay separately gated), or 'keep the static pattern' and the candidate is dropped.",
       "shots/REEF04/REEF04-evolving-caustics.png",
       "docs/stories/reef-and-water.md REEF-04 (caustics clauses), docs/APPROVALS.md row 29, docs/DECISION-LOG.md 2026-11-26"),
    ("depth-shadows-22", "FISH SHADOW DEPTH + LIGHT SKEW — a fish's shadow now falls under its virtual depth and leans with the sun: approve the virtual-depth shadows for the next package, or keep fixed-centre shadows",
       "WHAT YOU ARE BEING ASKED: one yes/no about where a fish's shadow sits on the sand. Today every shadow stays pinned at a fixed centre under the fish at all hours. The candidate lets it lean with the sun and step one level fainter for mid-depth fish. The shadow art itself is untouched.\n"
       "WHAT THE CANDIDATE IS: two lines of placement maths in the fish-shadow code (source/main.brs, a working candidate, NOT yet packaged): (1) the shadow's x shifts by 0.055 x the fish's height above the sand x the sun-hour direction, capped at 18% of the shadow-cell width — morning shadows fall left, afternoon shadows fall right; (2) a mid-depth fish's shadow is drawn one alpha level fainter, because it sits further back in the water. The VERIFY-20 school overlap cap is preserved exactly — this candidate stacks on top of it, it does not replace it.\n"
       "WHAT TO CHECK: The frame below. Shadows should still read as belonging under the fish — just offset with the light, and softer under mid-depth fish, never detached. The measurement: near-black pixels (luma below 20) drop from 6710 before to 5320/4626 in two after-frames. Honest limit, stated up front: the simulator spawns unseeded, so before and after frames hold different populations — this is a population-level measurement, not a matched-fish one.\n"
       "GATES: check_all quick suite 15/15; the dist build-39 zip is byte-identical (sha ad2395ef unchanged). Nothing has been packaged or deployed by this candidate.\n"
       "YOUR CALL: reply 'skew fish shadows' to schedule the candidate for the next package (promotion and deploy stay separately gated), or 'keep fixed-centre shadows' and the candidate is dropped.",
       "shots/REEF04/REEF04-depth-shadows.png",
       "docs/stories/reef-and-water.md REEF-04 (fish shadows clause), docs/APPROVALS.md row 30, docs/DECISION-LOG.md 2026-11-26"),
    ("creatures-39", "GARDEN EELS — art is now 1:1 and every burrow gets a ground mark: flip them on, and pick the mark's strength (v0.25.39, still OFF on the TV)",
      "WHAT YOU ARE BEING ASKED: two words, one card. (1) Whether to turn the garden-eel colony ON at all - the runtime flag is still false, so nothing on this card has ever appeared on the TV. (2) If yes, how dark the ground mark under each burrow should be.\n"
      "WHAT CHANGED SINCE THE LAST EEL VERDICT: the eel was being drawn 22% larger than the artwork you already signed off. That came from the front-of-tank depth value being applied as an upscale, and even fish never get that - the near band takes authored pixels 1:1. The runtime proves the fix with its own numbers: the shared eel art set goes from `set=682KiB` (build 37) to `set=457KiB` (build 39) in the boot log, and the four burrows still hit their promoted anchors (`4 anchors, 4 hit / 0 MISS`), so the animals land in the same real holes REEF-07 measured.\n"
      "WHAT I FOUND AND CHANGED MYSELF: the plan recommended the big shadow cell for the burrow mark. Measured against the 1:1 eel it is wrong twice over. Its 196 px width cannot fit the colony's own 162 px burrow spacing, so four marks merge into one dark band across the seabed - the open sand between burrows loses 39% of its brightness, and 49% of that sand row goes near-black against 3% with no marks at all. And its darkest level is what the runtime reserves for fish touching the sand. The small cell fits the spacing and stays on the mouth (gap sand -5%), so that is the shipped byte now; the strength question below is about it.\n"
      "WHAT TO CHECK: panel 1 vs 2 is the art fix - the same eel, same burrow, and the left one is the blur. Panels 2-5 are the mark: the rejected big row, then the shipped small row at its three sensible levels. The bottom strip is what a close-up hides: two burrows and the open sand between them.\n"
      "WHAT THE SIM CANNOT PROVE: it is not the TV - no bitmap-heap pressure, no device scaler, and spawns are unseeded, so each run shows a different population and extension state. The frames are for shape and look; the memory and anchor claims come from the runtime's own log lines.\n"
      "YOUR CALL: 'eels on' to flip the flag (it ships in the next build, never retroactively), or 'keep parked' and the lane stays closed. If on: 'mark OK' for the shipped small[0], 'softer' for small[1], 'faintest' for small[2], or 'no mark' to drop it - all four are the same resident asset, so none of them costs a byte.",
     "shots/LIFE01/LIFE01-scale-before-after.png shots/LIFE01/LIFE01-day-39-small0.png shots/LIFE01/LIFE01-day-old.png shots/LIFE01/LIFE01-night-new.png",
     "docs/stories/creatures.md LIFE-01, docs/stories/life-runtime-promo-plan.md option (i), docs/APPROVALS.md row 22"),
     ("depth-tint-39", "DEPTH TINT — mid and far fish now sit in the water (v0.25.39, nothing else changes)",
      "WHAT CHANGES ON TV: Fish that swim in the middle and back of the tank pick up a slight blue-green water cast and lose a little red, the way they do in a real aquarium. Fish in the front band are untouched by design - that is the control you can judge against. Nothing about behaviour, speed or size changes; it is colour only, and it is subtle on purpose.\n"
      "WHAT TO CHECK: The first figure is the honest instrument: the SAME fish, the actual shipped artwork, drawn through the actual shading maths at each depth, day and night. Judge whether the far fish reads as further away without going pale or ghostly, and whether night stays readable. The second figure is what the build looks like full-tank; its fish differ from any other run (the simulator does not spawn the same two fish twice), so use it for atmosphere, not for comparison.\n"
      "YOUR CALL: Reply 'tint OK' to ship these values, or 'softer' / 'harder' - name the bucket and what you want (for example 'far red too low' or 'mid too subtle'). Night legibility is the thing I would look at hardest.",
      "shots/ROKU06/ROKU06-TINT-PREDICTED.png shots/ROKU06/ROKU06-TINT-CONTEXT.png",
      "docs/DECISION-LOG.md 2026-11-24 depth tint, docs/stories/roku-runtime.md ROKU-06"),
    ("pkg-39-pending", "DEPLOY v0.25.39 — turn-art memory fix + depth tint (bundled; garden eels still OFF)",
      "WHAT CHANGES ON TV: Two things, one build. (1) The depth tint from the card above - mid and far fish sit into the water. (2) Nothing you can see: lazy turn art is now counted inside the channel's 40 MiB fish-art budget and freed when a species retires, instead of quietly piling up for the whole session. That protects the same bitmap-heap wall that caused the daytime wake-failure loop back in v0.25.29.\n"
      "WHAT TO CHECK: The depth tint verdict is in: VERIFY-15 TINT OK (human word, 2026-11-25). For the memory fix there is no frame to judge; the chart below IS the evidence: in a simulated run with the budget forced down to 6 MiB, the turn-art counters step down at every retirement and reach exactly 0 KiB once everything is evicted, then climb again as species re-wake. On the TV, the ordinary health check only: about 60 fps and fish still turning normally.\n"
      "YOUR CALL: Reply 'deploy 39' to put this bundled build on the TV, or 'hold' to keep v0.25.35 running while you sit on either half. Bundling is my recommendation - the memory fix has nothing to look at on its own, so it is nearly free to ride along with a change you do have to judge. Note this build also carries the LIFE-01 creature fix (eel art no longer upscaled 22%, plus a ground mark at each burrow) - but creaturesEnabled() is still false, so nothing about eels appears on the TV until you give that separate word (VERIFY-17).\n"
      "WHY THE NUMBER MOVED: this card was v0.25.37. The creature fix changes shipped bytes, so the candidate was renumbered rather than re-labelled - the tint and memory bytes you were shown are identical, and the re-numbering is the project's build-identity law, not a new change to judge.\n"
      "DEPLOY WORD RECEIVED + EXECUTED + WITNESSED 2026-11-25 (human word: 'Deploy 39'): v0.25.39 is on Melly's Roku - identity MATCH (zip 18,186,580 B, sha256 ad2395ef6daadbcf…, on-device md5 identical), check_all 18 pass / 0 fail before upload, uptime advancing, fps 56.9-59.9, fish 14-23 with territory/cleaning behaviors, zero error lines, screensaver auto-start with no PowerOff. Garden eels stay OFF: this word does not touch VERIFY-17 (or VERIFY-18/19).",
      "shots/ROKU05/ROKU05-turn-kib-witness.png",
      "docs/stories/roku-runtime.md ROKU-05 follow-up, docs/DECISION-LOG.md 2026-11-24 turn-art accounting + depth tint"),
    ("pkg-35-pending", "DEPLOY v0.25.35 — Raked-sand foreground floor (eels still OFF)",
      "WHAT CHANGES ON TV: Replaces the smooth foreground sand with procedural raked sand grain and updates hidden eel burrow spacing for a later release. Eels remain turned OFF in this build.\n"
      "WHAT TO CHECK: Look at the full-tank and 2x cove comparisons below. Note that the raked grain has a crisp transition edge near the foreground rocks where the rock-seam protection mask ends.\n"
      "YOUR CALL: Reply 'deploy 35' to ship to the TV as-is, or 'hold — blend sand edge' to soften that transition before deploying.",
      "shots/REEF07/REEF07-TANK-AB-v34-vs-v35.png shots/REEF07/REEF07-SAND-ZOOM-v34-vs-v35.png shots/REEF07-S2-MOTION/REEF07-S2-MOTION-cand-B.gif",
      "docs/DECISION-LOG.md 2026-11-24 REEF-07 promotion"),
    ("pkg-34-pending", "v0.25.34 PACKAGE PENDING DEPLOY WORD - queen frontal-face fix (two eyes nose-on) on top of the tang fleet",
      "Promotion evidence: six-stage chain green (v1-parity ALL PASS with Q2queen attestation, zip-vs-tree 140/0, check_all --full 19/19; tank J re-shoot = last due item, tracked on card queen-r2-e2/DECISION-LOG). The fix you signed (VERIFY-07) replaces images/fish/queen_angelfish* sheets and the studio GLB (v3, loader repointed); yaw cap stays shipped.",
      "shots/queen-r2/E2/legend/E2-queen-eyeread-strip.png shots/LEGEND-sheets-post-queen.png",
      "docs/DECISION-LOG.md 2026-11-23 queen promotion entry"),
    ("queen-r2-e2", "FISH-ART-07 route 2 E2 - queen candidate (v3 GLB face fix) six-stage gate round, gate-green vs its own production control - verdict frame + legend + yaw GIF on this card",
      "Eyes asked (VERIFY-07): the nose-on fix at production sheet scale. Legend row: candidate faces right, mirror exact, marks match shipped; eye-read strip: clean two-eye reads at 67.5/90 deg inside the yaw-45 cap frame box (cap STAYS shipped either way); GIF ends with labelled cap-lift preview cells. Orchestrator re-measured: bake x2 byte-identical, pigment 0.477/keep 105% vs shipped 0.474/104%, tone robust-ratio 1.44 vs 1.45 (LEVEL VOID is a standing property of the queen source photo, not a regression - flagged honestly), production tree untouched, fused centreline 47-50px fill -> 3px line-art. If promoted, the later slices are: registry flip + manifest + package (promotion) and, separately, the yaw-cap retirement slice with its own device witness.",
      "shots/J-fish-queen_angelfish.png shots/queen-r2/E2/legend/E2-queen-LEGEND-cand-vs-ship.png shots/queen-r2/E2/legend/E2-queen-eyeread-strip.png shots/queen-r2/E2/legend/E2-queen-eyeread.gif shots/queen-r2/E2/gates/E2-GATE-TABLE.md",
      "docs/APPROVALS.md row 20, DECISION-LOG slice-1/slice-2 entries"),
    ("row9-ref-sweep", "ROW-9 SHORTLIST: NOAA/SI substrate-palette refs (A1-A6) + humuhumu pose/pigment donors (B1-B5) - orchestrator-mined, licenses quoted, palette claims independently re-measured",
      "Picks feed the backdrop-palette law anchors and any future humuhumu art work (VERIFY-06). Honest gaps, measured this round: NOAA first-party usage pages sit behind a WAF wall, so license evidence is the official NOAA Photo Library Flickr mirror's machine-readable CC BY 2.0 strings (one archived first-party page cited); NO public-domain live humuhumu lateral exists anywhere - the only NOAA holding (B1) is a 65-degree tilt portrait frame; Smithsonian holds zero triggerfish photos (1905 plates only). All A-refs re-measured on orchestrator instruments: teal median hue 189-202deg, pale low-sat substrate, matching the reported law-anchor values.",
      "shots/ref/row9/ROW9-REF-shortlist.png",
      "docs/APPROVALS.md row 9 (RE-OWNED hybrid), DECISION-LOG row-9 sweep entry"),
    ("queen-frontal-plan", "FISH-ART-07 route 2 — SLICE 1 APPROVED (nose-on A/B: fused 47-50px fill -> 3px line-art; two pupils, gold bridge) — PLAN GATE APPROVED - queen frontal-face sculpt: measured 3-layer root cause (one painted eye shared by both head walls + asymmetric placement + ~11x oversized disc) - Option C (repaint + per-wall UV split, tang-script precedent) funded for execution",
      "No verdict owed - informational. Orchestrator re-measured the lane's claims on its own instruments (fused 12-16 px centerline dark bars at cells 2-4, 1910-px single pupil island, embedded==standalone texture sha). Yaw cap (route 1, v0.25.31) STAYS shipped during this lane; retirement is a separate later slice gated on on-device witness.",
      "shots/QUEEN-frontal-6x-fused.png shots/queen-r2/E1/04_hero_close_6x.png shots/queen-r2/E1/03_hero_nose_on_6x.png shots/QUEEN-frontal-MEASURE.json",
      "docs/APPROVALS.md row 20 (route 2 FUNDED), DECISION-LOG plan-approval entry below"),
    ("row10-eel-refs", "REEF-07 eel-substrate reference shortlist (orchestrator-mined, your pick) - 7 vetted refs with quoted licenses: NOAA public-domain anchor + six Commons candidates (CC BY/BY-SA), target-species H. hassi included",
      "Pick which references feed the eel re-capture lane (VERIFY-05). Honest gaps, quoted on this card's source: no NOAA/SI-held Hawaii/Indo-Pacific COLONY shot exists (NOAA's only garden-eel holding is a Caribbean single eel; SI returned zero) - Commons CC covers the rest; raking-light grain texture is UNMET (all refs are mid-depth), so the grain law needs procedural grain or a separate macro ref; two perfect-looking Commons uploads were checked and flagged suspected AI-generated and excluded. A/B/C/D/E/F/G labels match the shortlist sheet.",
      "shots/ref/eel/EEL-REF-shortlist.png",
      "docs/APPROVALS.md row 10 (RE-OWNED hybrid), DECISION-LOG 8c7db80 rows 9+10 verdict"),
    ("pkg-33-pending", "v0.25.33 PACKAGE PENDING DEPLOY WORD - tang fleet (scan-geometry art) + rebuilt manifests",
      "Promotion + full-suite plumbing are green (check_all --full 19/19, zip-vs-tree 140/0, v1-parity ALL PASS). Deploying replaces v0.25.32 on the device, so the word should come AFTER tonight's V-01 watching (that verdict is about 32). Legends below are the promoted production bytes: tang rows changed, everything else is the standing fleet.",
      "shots/LEGEND-sheets-post-tang.png shots/LEGEND-turn2-post-tang.png",
      "docs/DECISION-LOG.md 2026-11-23 promotion + plumbing entries, docs/APPROVALS.md row 4 (CLOSED)"),
    ("device-eyes-32", "v0.25.32–34 DEVICE EYES — humuhumu bob + FISH-MOVE-05 + queen nose-on eye check",
      "v0.25.32 humuhumu bob & FISH-MOVE-05 passed on TV (VERIFY-01). v0.25.34 queen nose-on eye check (VERIFY-13, 2026-11-24): two separate pupil dots, but one continuous dark band still bridges across both eyes — 45-deg yaw cap stays shipped.",
      "shots/queen-r2/E2/legend/E2-queen-eyeread-strip.png shots/V01-humuhumu-cruise.gif shots/HUMU-REFILM-bob-strip.png shots/C-wave2-raccoon-filmstrip-24f.png",
      "docs/CURRENT-STATE.md, docs/APPROVALS.md rows 16/20/21, DECISION-LOG 2026-11-24"),
    ("reef06ep-promoted", "REEF-06e-P PROMOTED `35566f1` — grounded sand floor (b01 seam pass) + per-instance sway rows; rides the NEXT gated package (no deploy yet) — eye: the 4x rim card + day tank frame below",
      "The authorized follow-through of your sticker-refinement arc, now in the tree (un-deployed). L1 grounding finished in ONE pass: the residual b01 rim (+4.55 vs the +3.0 sticker law) could not be reached by re-blending — the audit proved sandC2's rim pixels already sat at FULL builder bytes — so the lane accumulated the SAME documented builder shadow law a second time inside b01's contact seam only, via ONE calibrated constant (AO2_K=0.40, K-swept on the audit's own rim math, documented in the law script): +4.55 -> +0.83. No threshold shaved: the law is now MEET, not waived. Regression-checked with my own re-run of the contact audit on the promoted bytes (not just the lane's): wall p90 bit-identical 14.34, r07 still grounded -11.12, floor_gate 10/10, determinism x2, 2,741 px changed all-darkening within 22 px of the silhouette. sha-minimal proof: of the six scenery layers ONLY sand_floor.png differs (1b3c1d4f -> 43f7f95d). L3 sway ships as 2 manifest lines (rates 0.96/1.045 on the two front_mid seagrass colonies, inside the 0.92-1.08 identity band; non-configured instances tick frame-for-frame as before by the swayRate/swayPhase identity defaults); consumer verified in-tree: the CHANNEL runtime reads ins.rate, the studio JS never reads the scenery manifest. Full battery green on promoted bytes: quick suite 11/11 (orchestrator re-run), --full 17/17, caustics + density verdicts identical to deployed. NO build_version bump, NO deploy: this payload rides the next gated package under the row-21 standing order. Frames below: 4x rim card (deployed vs promoted under b01 and r07) + day tank frame.",
      "shots/REEF-06e-P-L1-GROUNDING-zoom4x.png shots/REEF-06e-P-TANK-day.png",
      "shots/REEF-06e-P-REPORT.md, docs/DECISION-LOG.md 2026-11-23 (REEF-06e-P executed + promoted, deploy sequencing), commit 35566f1"),
    ("reef05r-closed", "REEF-05R CLOSED with no art change: the fg_left '155 px bare sand run' you left labelled an art call is a per-layer DESCRIPTOR, not a visible defect — the composite the channel actually draws measures 0 px bare across the whole span (and did before 06d too) — eye: the crop below; the 11-16 flat-plate rejection was chasing an invisible metric",
      "Why this is a correction, not just a close: since 2026-11-16 the 0.454 sand-line coverage / 155 px bare run of build_fg_l() geometry sat in the record as an open art call, and one rejected fix attempt (flat plate) was spent on it. Lane N re-attacked it with the post-REEF-06 toolset as instructed - and the honest answer was measurement: on the C3 static composite (exactly what the Roku channel draws), union reef cover across the entire fg_left span is 1.000 with a 0 px worst bare run; the strip between reef bottom and sand top at x129-283 is 0 rows wide everywhere (bg_reef backs every column); and the same test on the pre-06d collage bytes also reads 0, so it was NEVER a frame edge the eye could find - then or now. Orchestrator re-ran the probe (numbers reproduce exactly) and eye-verified the crop below: it reads as a natural sand cove between the grounded foreground clump and the arch foot. The quality-loop law (no decorative plane edge ends inside the frame) is not fired. No scenery bytes were touched; the contingency boulder-shoulder plan stays archived in the plan report in case the composite read is ever disputed. The two tooling side-findings from this lane were subsequently CLOSED by lane P (2026-11-23): determinism_check.py RETIRED (composed bytes are only regenerable by the bake rig; x2-md5 bake laws + promotion md5 anchors are the real proofs), and the probe's C3 leg recalibrated with an honest verdict split (contact-pool half drives the verdict, true pooled 1.000; the shadow half reads OPEN on post-06c shaft-cloud art, never silently green)  REEF-05 CONTACTS CLOSURE (2026-11-29, A duty, same descriptor class): the two contacts the record still carried as open art calls are now MEASURED, not adjudicated by eye - tools/fish-render/scenery/reef_contact_visibility.py (report-only) reproduced the authoritative contact law (mid band: 1 seam at x=30, gap 6 px) and composed the union reef cover the channel actually draws: the seam gap columns are covered on every row of the 79-row mutual overlap (0 bare px, worst row run 0) - no visible referent, the fg_left class again. The far-band near-miss @ x=1118 does not exist on current geometry at all (bg law: 0 seams, 0 near-misses) - stale baseline text, caught before any silhouette was moved. Evidence: shots/REEF05R-contacts.json + the crop below; no scenery bytes touched.- selftest 11/11 both directions, check_all 13/13.",
      "shots/REEF05R-composite-left-x0-400.png shots/REEF05R-seam-2x.png shots/REEF05R-cand-shipped.json shots/REEF05R-contact-mid-0.png",
      "docs/DECISION-LOG.md 2026-11-23 (REEF-05R close), coord/BOARD.md row N + N-tooling-note, tools/fish-render/scenery/reef_contact_visibility.py, shots/REEF05R-contacts.json"),
    ("tang-s2c-ink-green", "TANG-01-S2c: convict ink defect CLOSED on attempt 1 — rear-thickness export knob (NOT a floor change): ink law now 0.82 vs floor 0.80, fleet ALL RETAINED, silhouette-invariant — eye: this convict legend row + ink A/B are the PROMOTION bytes for the tang fleet; your legend/f6 review (card tang-s2b-verdict) completes the gate",
      "The S2b plan-gate probe measured the true cause: the t01c1 loft's rear flanks sit 1.4-2.6x flatter than the v2 sculpt whose sheet passes, and all sheet-ink chroma is rig-light tinting, so flatter faces count thinner + desaturated. The fix stayed inside the loft law's own inflation budget: an export-local --thick-scale 1.6 over u 0.52-0.92 with a md5-proven inert default (t01c1 GLB byte-untouched). Orchestrator re-measurements: my own ink-count probe 0.816, the law's farm re-run ALL RETAINED + control convicted x3, bake x2 6/6 byte-identical, profile diff +1 px height (patch invisible in silhouette, exactly as planned), legend + ink A/B eye-verified (6 continuous bands, head right, reads CLOSER TO THE PHOTO than the shipped sheet). Two corrections to my own S2b verdict are folded into the record: the committed swim sheet was the v2-chain bake (not m1), and the ref-IoU citation is superseded by a reproducible decomposition (same 0.819 vs flipped 0.744 against the HEAD reference) - facing RIGHT stands. The cosmetic --dark-ink fallback was never needed. Convict promotion bytes = these S2c sheets; achilles + yellow = S2b sheets; all three now cleared on the full six-stage chain. Fleet promotion awaits your legend + f6 waiver word (APPROVALS row 4).",
      "shots/tang/S2c/legend/S2c-CONVICT-LEGEND-cand-vs-ship.png shots/tang/S2c/gates/S2c-convict-ink-ab.png shots/tang/S2c/legend/S2c-strip-convict_tang-24f.png shots/tang/S2c/legend/S2c-gait-convict_tang.gif shots/tang/S2c/S2c-REPORT.md",
      "shots/tang/S2c/S2c-REPORT.md, docs/DECISION-LOG.md 2026-11-23 (S2c plan-gate + verdict), coord/BOARD.md row M, commit b30b1c0"),
    ("tang-s2b-verdict", "SUPERSEDED FOR CONVICT by card tang-s2c-ink-green (ink defect CLOSED 11-23; read the legend here for achilles/yellow, the S2c card for convict). TANG-01-S2b verdict: 3/3 t01c1 films delivered as CANDIDATES (18 sheets, all determinism-x2 byte-identical — orchestrator-proven); convict facing RULED RIGHT; convict ink = OPEN DEFECT, one bounded warp fix before any floor talk — eye: legend below (also carries the f6 achilles-facing waiver review); fleet promotion is the later gated act",
      "Six-stage gate chain per species is in the report; what matters for your eyes: (1) FACING — the rise heuristic flipped convict left under the corrected warp while ref-IoU 0.976, gait sign, construction law and the legend all read RIGHT; four instruments beat one soft metric, ruled right, no re-film. If you disagree from the legend strip, say so before promotion. (2) INK — the candidate sheet's ink measures 0.79 vs the 0.80 fleet floor (committed sheet: 0.88). Skin ink is md5-bit-identical across all three model generations (art law intact); my px-count diagnostic shows the sheet-stage gap is thinning + threshold-set desaturation from how the t01c1 warp renders that identical ink (ink px 7897->7197, ship sat 43->31) — the ink A/B below shows bands keeping count, pattern and identity. Ruling: floor NOT lowered, no paper waiver — promotion prep gets ONE bounded warp-anchor refinement attempt, and if it misses, the floor-vs-individual-variation call is yours with the A/B evidence. (3) Yellow eye watch-item closed: zero isolated bright-ring specks in candidate bytes; head islands = eye+mouth continuum identical to shipped (head A/B below). (4) f6 waiver: achilles facing = ladder VOID + production parity (S2a chain reproduced it byte-identical) — your legend-stage review completes it here. Lane hygiene: 4 disclosed incidents all restored to HEAD (verified: achilles ship md5s + git-clean images/fish).",
      "shots/tang/S2b/legend/S2b-TANG-LEGEND-cand-vs-ship.png shots/tang/S2b/gates/S2b-convict-ink-ab.png shots/tang/S2b/gates/S2b-yellow-head-ab.png shots/tang/S2b/legend/S2b-strip-convict_tang-24f.png shots/tang/S2b/legend/S2b-gait-convict_tang.gif shots/tang/S2b/legend/S2b-gait-achilles_tang.gif shots/tang/S2b/legend/S2b-gait-yellow_tang.gif shots/tang/S2b/S2b-REPORT.md",
      "shots/tang/S2b/S2b-REPORT.md, docs/DECISION-LOG.md 2026-11-23 (S2b verdict), coord/BOARD.md row L, tools/fish-render/out/*_tang_t01c1{,_det2}/"),
    ("tang-s2a-cleared", "TANG-01-S2a CLEARED: convict + yellow t01c1 candidates produced and independently verified on the achilles-proven chain (achilles reproduces BYTE-IDENTICAL) — S2b filming proceeds unless you object — eye: the three head-profile montages below",
      "The headless half of slice 2 for the tang fleet, and the round's best validation result: the step-3 export script was LOST to the 11-22 reboot, and the lane reconstructed it from the shipped bytes' fingerprints — then PROVED the reconstruction by re-running the whole chain for achilles and getting the shipped `achilles_tang_t01c1.glb` + `_webgl` BYTE-IDENTICAL (md5 5fcda1db.. / 35018d6a..). That also exonerates the entire S1 evidence chain. New candidates: convict + yellow `t01c1{,_webgl}.glb`, every headline re-measured by me, not accepted on report. Wrong-fish law: I extracted the embedded textures myself — convict embeds md5 cd73778f.., yellow d1e15c72.., each EXACTLY its own species photo (the achilles-md5-pinned ink waiver is never consulted, so their PASS reads are generic-floor: ink 172 / 165 vs floor 24 — a genuinely healthy tone, the opposite of the achilles special case). Stage 1 solid 71-72% rays-in / 0% odd on all four files; stage 2 axis CLEAN x3 driven through the law's own implementation — the convict/yellow `[shape rule is the suspect]` bracket is the SAME note the shipped v2 fleet rows print, i.e. candidates read inside their own species class, verdict unaffected. Eye check per species below (production loft LEFT, candidate RIGHT, solid + wireframe, nose right): all three replace the production's long pointy snout spike with the specimen's steep convex forehead ramp — and convict IS the scanned specimen (UF:FISH:4456), so its match is direct anatomical authority, not a genus transfer. One watch-item handed to S2b: the yellow candidate solid panel shows a couple of dark specks at the eye region — overlay-panel class (stage-1 hole scan is clean), re-verify under real shading in the legend. Next: S2b films all three species through the six-stage gate chain + fleet legend + motion strips; promotion stays a separate gated act. Shipped bytes untouched throughout (v2 fleet + the whole fleet axis control re-run green).",
      "shots/tang/S2a/TANG01-S2a-HEAD-achilles_tang.png shots/tang/S2a/TANG01-S2a-HEAD-convict_tang.png shots/tang/S2a/TANG01-S2a-HEAD-yellow_tang.png",
      "shots/tang/S2a/REPORT-S2a.md, shots/tang/S2a/TANG01-S2a-gate-dump.txt, docs/DECISION-LOG.md 2026-11-23 (S2a verdict)"),
    ("creatures-p-anchors", "LIFE-RUNTIME-PARK PROMOTED `ecd1c9a` (flag stays false) — 6 measured burrows replaced the rotted hand-list (3 of 5 legacy holes sat behind fg rock); sim witness: day colony on the sand apron, night retract 15->0 eel pixels, 682 KiB shared vs ~2,047 KiB old (3.0x) — eye: day + retract frames below; device eyes only at the later gated PROMO",
      "The arc that started when the 11-22 plan gate measured 3 of 5 hand-listed eel holes inside the deployed foreground rock. That night's implementation lane died in the strixite crash with ZERO bytes landed (crash audit 11-23 — a stale EXECUTING claim had been hiding it); re-dispatched lane K finished the job end-to-end, and every headline is orchestrator-verified. ANCHORS: generator imports (never edits) the reef anchor law; --check 6 hit / 0 MISS, --check-legacy re-convicted x180 (60.4% of the body behind fg_left + mouth -17 px from the reef foot), x1140 (99.8% HIDDEN behind fg_right — the shipped code believed in a nearly invisible colony), x900 (mouth AT the rock face), while honestly passing x420/x660: the hand-list wasn't crazy, it ROTTED as the reef grew. Now a permanent ~6 s quick gate (the REEF-05 anti-drift law, extended to creatures). RUNTIME (code-reviewed line-by-line): spawnCreature picks a free GENERATED burrow, one shared art set per facing pair in ctx.creatureArt (deliberately outside the fish-walked artSets), creatureHoles deleted outright, retract-at-night ruling 2a with no moray inversion. WITNESS (staged flag-on, private ports): frames below show the colony on the sand apron at day and the SAME sand empty through deep night (programmatic scan: 15 -> 0 eel columns at phase=night light=2); memory proof: 682 KiB shared set built ONCE, constant across all spawns, vs ~2,047 KiB held on HEAD (3.0x, the 6x accounting bug gone) — and the HEAD-flag-on boot convicted the old world itself: four spawns printed on gated holes, the nudge-hack walking two more DEEPER into rock. New creature_gate.py pins flag=return false + holes-table-ban + facing-pair sizing. WHAT THIS IS NOT: the on-device look — flag byte stays false, ships dark and inert; LIFE-RUNTIME-PROMO (moray bytes, catalog row, flag flip, crevice substrate row-10 clause) is its own gated slice, and the deploy slice proceeds now with REEF-06e-P + humuhumu. Method + limits: CREATURES-P-REPORT.md; boot logs CREATURES-P-boot-{new,head}-flagon.log.",
      "shots/CREATURES-P-anchor-preview.png shots/CREATURES-P-day-172s.png shots/CREATURES-P-retract-strip.png shots/CREATURES-P-night-104s.png shots/CREATURES-P-REPORT.md shots/CREATURES-P-boot-new-flagon.log shots/CREATURES-P-boot-head-flagon.log",
      "shots/CREATURES-P-REPORT.md, docs/DECISION-LOG.md 2026-11-22 (7 rulings) + 2026-11-23 (crash audit, anchors verdict, PARK promotion), coord/BOARD.md row K, commit ecd1c9a"),
    ("device-oom", "v0.25.30 OOM-wall fix DEPLOYED + WITNESSED (row 1 CLOSED 11-21) — evidence record: the measured wall + how the budget fix defeated it",
     "The console watcher set up after the freeze report caught it in the act: from 08:48 the live v0.25.29 instance runs a permanent failure loop — `no bitmap memory`, then `FAILED to load` on parrotfish and queen_angelfish, ~every 2 min all day (46 FAILED wakes by mid-morning). fps held ~59.9 (the v0.25.29 alloc guards fail gracefully), but those two species simply are not in the tank during the day peak. Measured wall: allocations fail once fleet art sits at 51-52 MiB with a wake transient on top, while the OS still reports 467 MiB free — the ceiling is the channel's bitmap heap, so the OS memory warning NEVER fires and the existing LOW-MEMORY shed handler never runs. The count cap (23 species x ~2.6 MiB avg set) can't trip before the wall (artDrops stayed 0 — retirement is never asked to happen). Fix (candidate, green on quick suite + brs-node boot + forced-low-budget functional test on the engine): artBudgetBytes() = 40 MiB on fish art; over budget, the OLDEST species retires gracefully — one retirement per activation, floor 4 live, re-wake guard so a draining species is never rebuilt while its old set still counts. This is also the leading suspect mechanism for the earlier 'frozen' sighting — an instance walking the same wall. Post-deploy witness: dawn-to-day peak with artDrops>0, 'over budget' retire lines, and zero 'no bitmap memory'.",
     "oom_wall_chart.png",
     "DECISION-LOG 2026-11-21 (device OOM wall + v0.25.30 candidate), docs/CURRENT-STATE.md device table, docs/APPROVALS.md row 1"),
    ("reef06-iterations", "REEF-06b CLOSED: instrument had stored every bake pass UPSIDE-DOWN — C2/C3/G2 convictions were VOID; honest table = ONE real defect (C1 rock_09 clone wall); red-route-1 exonerated; corrected shots below",
      "History: three bake routes measured RED on 2026-11-21 (the old strip at bottom is from that flipped era, kept for the record only). The instrument fix + re-adjudication says: C2 mid<-fg 0.097 PASSES (was 0.046 FAIL); C3 NO-VERDICT (was orphaned-shadow FAIL); G2 151.16 PASSES (was 144.97). The committed candidate-C table was ONE defect from green all along: the C1 wall of rock_09 clones (pairs 0.919-0.943, confirmed on honest bytes; ID-forensics name the clone owners). Red-route-1 re-run on honest bytes PASSES (C2 0.179, no new C1 repeat, G2 bit-identical) — the 'vocabulary exhausted' conviction was the mirror, not the reef. Blast radius proven: shipped images/scenery shas identical before/after the fix; determinism holds on geometry (color jitter 0.018% texture-settle, gate numbers identical). Honest passes promoted over composed_c/ (void mirrored set preserved as composed_c.pre06b_void). New first-true-view defects: 5/6 mid-band hero corals float 86-128 px off pillar tops; mid_stag renders at wrong x. REEF-06c authoring dispatched: boulder_04 hero at the recommended base (-14.16: C2 0.115 PASS, G2 bit-identical, zero new C1, crown visible) + wall de-clone + float fixes.",
      "REEF-06b-BASELINE.png REEF-06b-C1WALL.png REEF-06b-BOULDER04.png shots/C-reef06-candidateC-iterations.png",
      "docs/stories/reef-and-water.md REEF-06b/06c, docs/DECISION-LOG.md 2026-11-22 x3, /tmp/opencode/reef06b/SUMMARY.json"),
    ("wave-direction", "FISH-MOVE-05 (your 'fish look towed tail-first when swimming left' report) — transplanted from the orphaned slot-C branch, re-verified GREEN on today's bytes",
     "Diagnosis rounds 1-3 lived unmerged on origin/live/c-qwen2 and predate the anthias weld, moorish v3 and the whole 2026-11-19+ art arc — so they proved nothing about what ships now. Lane transplanted (story + four probes) and re-measured on CURRENT production bytes: SHEET channel, all 23 shipped swim sheets cross-correlate peduncle->tail in frame order — zero species negative lag in BOTH directions (the only trustworthy reversal signature); 5 read clean head->tail, the rest sit inside the calibrated +/-2 instrument band and route to the tissue probe. MODEL channel: the shader's body-wave maths ported to CPU over the real GLB verts + resolved uniforms, all 20 studio species — +5 frames peduncle->caudal, +10 to the tail tip, |corr| 1.00 (spotfin and the flipped copperband +4 @0.99) — every one head->tail. The flipped-species hypothesis is measured dead; the wave sign stays exactly where it is (do-not-flip law). SCREEN channel: 24-phase filmstrips re-shot both facings under a new framing law (fit the mesh's own extent — the old fixed camera cropped the butterflyfish family). Rows below: raccoon cruising RIGHT then LEFT, phase 0..23 — head leads, caudal trails, wave travels head->tail in both facings. DEVICE ROUND the same day (clean-tree day-pinned sim zip; 6,900 frames across two rolls, zero console faults): the new cruise-filtering analyzer kept only TRUE-CRUISE tracks (the station-visit confound that voided the slot-C device xcorr) — of 133 tracks, five qualified across BOTH directions and NONE carries a reversal signature: one LEFT reads head->tail (+1), four sit in the calibrated +/-2 noise band. The device view of the shipped fleet agrees with the static channels; turn/dash/rest states ride the next deployed-device witness. Last two strips: the qualifying device cruise windows, LEFT then RIGHT.",
     "shots/C-wave2-raccoon-filmstrip-24f.png shots/C-wave2-yellow-filmstrip-24f.png shots/C-dev-cruise-L-filmstrip.png shots/C-dev-cruise-R-filmstrip.png",
     "DECISION-LOG 2026-11-21 (FISH-MOVE-05 transplant), docs/stories/fish-motion.md, docs/APPROVALS.md row 18"),
    ("fin-visibility", "FISH-MOVE-03 steps 5-6 priced: independent fin motion is SUBPIXEL in the shipped art; effort states cost an art doubling (APPROVALS 17)",
     "The last unpriced rig clauses, measured on production bytes. FIN MOTION: per shipped sheet, the dorsal/anal fin edge's vertical travel minus the trunk band (rigid bob/pitch cancel) - what survived shader, film, bake and downscale. Only 1/23 species reaches the 1.5 px visible law (anthias 2.2 - its fins are long enough for the ripple to land); the fleet median is 0.9 px and the stripebelly puffer, the clause's own motive case, reads 0.7: its flagged motion is membrane ART fidelity, not a displacement law the rig lacks. The live ripple term is ~2 px at cell scale before the downscale eats it. EFFORT STATES (slow/burst baked art): one added state is the whole swim fleet re-filmed at another amplitude - +6.1 MiB PNG and a doubling of the ~31.5 MiB decoded swim art the 3830R already carries behind its bitmap guards. Measured recommendation: close 5, defer 6; your call is the lane, the numbers are here.",
     "shots/FISHMOVE03_fin_visibility.png",
     "DECISION-LOG 2026-11-21 (steps 5-6 pricing), docs/stories/fish-motion.md, docs/APPROVALS.md row 17"),
    ("tang-ink-ruling", "TANG-01 gate-law RULING: the achilles candidate was convicted by a stale waiver, not a defect — ink waiver now follows the pinned source-skin md5 (floor 15 unchanged) — eye: A/B below, and S2 (film the cleared candidates) proceeds unless you object",
      "check_all --full is 17/17 for the first time, and the reason needs your eye because it is a GATE change, not an asset change. The TANG-01 finish lane was dispatched to fix a 'topology red' on achilles_tang_t01c1; measurement says no topology defect exists: solid reads 72% rays-in / 0% odd-parity — healthier than the SHIPPED achilles loft (60%/1%). The sole faulting law is INK: median luminance 20 under the generic floor 24 — convicting the REAL dark achilles photo. The probe already knew this photo is legitimately dark (floor-15 waiver) but the waiver was keyed to the FILENAME achilles_tang_v2, so every new bake of the RIGHT art reads as the spotfin black-diffuse fault. Orchestrator verified the identity claim independently, 3-way md5: embedded texture in the candidate == v2 GLB == build/skins/achilles_tang_skin.png (27395c91..). RULING: the waiver now follows the pinned md5 of the species source bytes (name clause kept as historical cover); floor stays 15, so a true black diffuse (median ~0) still fails — spotfin control re-run green. Brightening the art was REJECTED: median>24 achilles is the literal-yellow-impostor look TANG-01 exists to kill (crosses stage-7 tone authority). A/B frame below: LEFT the shipped loft with the median-164 yellow skin (the impostor look), RIGHT the candidate with the correct dark achilles photo the gate just forgave. Consequence: the tang fleet is cleared for S2 filming (convict + yellow candidates, then the six-stage gate chain + fleet legend). **S2a CLOSED 11-23: both new candidates CLEARED on independent re-measurement (card tang-s2a-cleared); S2b filming now executing (lane L).**",
      "shots/tang/TANG01-INK-AB.png",
      "shots/tang/TANG01-S1-REPORT.md, shots/tang/TANG01-gate-dump.txt, docs/DECISION-LOG.md 2026-11-23 (late-2), pilot/GATES.md stage-1 ink law"),
    ("reef06e-verdicts", "REEF-06e verdicts RULED: grounding re-bake ACCEPTED (one b01 seam pass owed), sway rows ACCEPTED, living-light + night-tint no-op — 5 frames + report; REEF-06e-P since PROMOTED `35566f1` (card reef06ep-promoted, no deploy yet)",
      "Post-deploy sticker-refinement against the literal v0.25.31 bytes (the candidate wall re-bakes byte-exact to deployed mid_reef 6b7f37db). Four levers, four rulings: (L1 grounding) the scoped contact-AO sand candidate sandC2 is ACCEPTED — wall rim p90 +23.7 -> +14.3, r07 fully grounded +15.2 -> -11.2, floor_gate 10/10, only 29k px painted, deterministic; residual b01 reads +4.55 vs the +3 sticker law on 63% of its edge columns, so ONE more scoped pass (b01 seam only) is owed before promotion — zoom card below shows shipped vs candidate rims at 4x. The full documented re-bake stays rejected (3 red laws, measured). (L2 living light) NO-OP, ships: all 4 CC0 boulder families take the shared caustic field, 0 clipped pixels; the one fish-carrier caveat since CLOSED (11-23): three-way `uCaustic` A/B proves the fish-side law live (white-vs-black moves the body window), the law bytes md5-unchanged through the promotion, and 12 fleet samples reading 0-0.2% is the law's honest size at fish cruising height — see DECISION-LOG. (L3 sway) ACCEPTED, 2 manifest rows only, zero art bytes: 5 -> 9 distinct inter-instance separations, 39.2 s beat, rates inside the 0.92-1.08 identity band — kills the one-plant-pasted-twice read. (L4 night tint) NO-OP: lum/sat ratios in the rock band, the hue outliers are angle artifacts on near-achromatic bodies. Frames: L1 4x rim card, L1 day tank, L2 boulder field, L3 sway A/B, L4 night A/B. **CLOSED 11-23: REEF-06e-P EXECUTED + PROMOTED `35566f1`** (b01 seam pass landed +0.83 vs the +3.0 law in ONE attempt, sha-minimal sand_floor + sway rows; card reef06ep-promoted) — rides the next gated package, no deploy performed.",
      "shots/REEF-06e-F-L1-GROUNDING-zoom4x.png shots/REEF-06e-F-L1-TANK-day.png shots/REEF-06e-F-L2b-BOULDERS.png shots/REEF-06e-L3-SWAY.png shots/REEF-06e-F-L4-NIGHT-AB.png",
      "shots/REEF-06e-F-REPORT-06e.md, docs/DECISION-LOG.md 2026-11-23 (late-2), coord/BOARD.md REEF-06e row"),
    ("bob-vs-propulsion", "Humuhumu bob RE-FILM (row 16) DONE + ALL GREEN — sholes regression caught and fixed via the canonical close law; rides the next gated package — eye: legend row + PRE/POST strip + sim witness frames",
     "Your re-film word executed: uBob 0.026 -> 0.012 (the 0.87 head-bob/tail-swing read, fleet worst). Lane re-filmed swim + turn 11-22 morning; the 23:00 reboot crash killed its report, and fleet-gate triage found a REAL defect in its uncommitted sheets: the bake chain ran WITHOUT --close-sheet-holes, so 2 enclosed dust islands sat in the swim _r and 4 in the turn _r (deployed bytes: 0). Fix was the canonical repair law re-run, not hand-editing: swim + turn re-baked from the registered negatives with the sheet-hole closure, which filled EXACTLY the flagged islands (probe + baker agree, one implementation); determinism x2 byte-identical; new provenance record chains to the on-disk bytes. Gates on final bytes: fish_gate humuhumu --photo ALL GREEN (14 stages), v1-parity FLEET ALL PASS (humuhumu prov=attested), zip 140/140, quick suite 11/11. Sim witness on a private engine instance: 6 art sets built by t=300s, artDrops=0, zero FAILED, zero bitmap errors; humuhumu did not win the wake lottery in 5 min, so the in-cruise eye rides the device on the next gated package (row 21 standing order — this art is queued for it). Rows below: PRE (uBob 0.026, deployed) vs POST (0.012) same-phase cruise filmstrip; fleet legend regenerated from the CURRENT production bytes (24 species); tank frames from the witness session.",
     "shots/HUMU-REFILM-bob-strip.png LEGEND-sheets.png shots/HUMU-REFILM-sim-t35.png shots/HUMU-REFILM-sim-t85.png shots/HUMU-REFILM-sim-t200.png shots/FISHMOVE03_bob_vs_propulsion.png",
     "DECISION-LOG 2026-11-23 (rescue + re-bake), docs/stories/fish-motion.md, docs/APPROVALS.md row 16"),
    ("tang-sweep", "Tang family route DECIDED 11-22: (b) UF:FISH:4456 scan geometry — TANG-01 param-map PLAN dispatched (measure-only, plan gate before edits)",
     "FLMNH Acanthurus triostegus scan (UF:FISH:4456) measured vs our three tangs (chart = snout profile, all four overlaid; full table in the story doc). Both complaints confirmed on numbers: the real snout blunts to ~58% of body depth by 8% length — ours take 13-16% (achilles worst); and the real dorsal-fin origin is at 0.14 L, forward of ours (0.19-0.24), with the eye at ~0.10 L low on a convex forehead ramp — the fin lands ABOVE the eye on a real tang, beside it on ours. Correction recipe (head ramp convex by 0.08 L; dorsal origin to 0.14-0.16; max depth forward to 0.36; anal + peduncle already match, untouched) is drafted and you approved it. First candidates (achilles, bake source) moved every metric toward the target — bluntness ~2x, dorsal origin 0.24->0.17 L — but READ WRONG (see A/B): the column-widen swells the mouth tip, while the real fish has a SMALL mouth behind a steep ramp (chart). Correction-loop cap reached; proposed fix is a method change (freeze the tip, follow the specimen's absolute curves per column, re-film skin), not a re-tune. YOUR VERDICT (2026-11-21): melted, not better — accepted; nothing promoted, shipped bytes untouched, deformation fields on this sculpt CLOSED (DECISION-LOG 2026-11-21). The measurement pass still paid off: target anatomy is now measured + charted. Future options when you want them: direct-2D using the chart, geometry built from the specimen scan itself, or a better sculpt (none found in the sweep).",
     "tang_shot_ab.png tang_snout_c3.png",
     "DECISION-LOG 2026-11-21"),
    ("achilles-sail", "CLOSED 11-22 — Achilles paler sail membrane KEPT (human batch)",
     "Not covered by the face decision: fleet-wide re-export is stopped on this call — accept the paler sail render from the 15%-flag envelope-ridge LOD, or keep the current live LOD?",
     "AB-envcand.png J-fish-achilles-envcand.png",
     "docs/stories/fish-anatomy-and-art.md (sail clause)"),
    ("fishmove02", "ROW 8 RE-PRESENT — posture cells re-filmed on the shipped scan-geometry tangs (was: HELD)",
     "The hold is cured on numbers: the two rejected-art defects are gone from the bytes the fleet now ships "
     "(cruise-sheet snout thickness ~x3.0 yellow / ~x2.0 achilles, re-measured in ROW8_metrics.json) — the 11-20 "
     "pilot was re-shot on the promoted t01c1 GLBs, same rig, same rungs (S2b route-intercept; GLB md5s recorded). "
     "Pitch reads 97-101% of rung on both species; the un-intercepted control arm re-prints the 11-20 labels to "
     "the decimal; the whole set is byte-deterministic across two passes (22/22 negatives). Two committed PROXY "
     "bars now miss on the NEW bytes (yellow bank pair-gap 9/8 px vs >=15; achilles steep_dive fill -23.2% vs "
     "+-20%) — both measured to be geometry of the correct new shell (the bars were calibrated on the rejected "
     "loft art); arithmetic in the README, and the misses are NOT hidden from the gates' history. SUB-RULING (a) DATA IN (2026-11-24): both bars re-derived on scan geometry (shots/lane-reports/posture-bars/PROPOSAL.md) — pair-gap becomes a separation-channel law (Δh/Δtop/Δθ), fill becomes true projected-AREA vs yaw-matched ref: 44/44 cells pass, and the new laws CONVICT the old loft pairs + a synthesized sign-lost bank + an 11% dorsal area loss the old bbox bar let through. Awaiting your pick when the batch opens: adopt, or keep current bars + documented misses. VERDICT 2026-11-24: RELEASE — fleet posture batch scheduled; proxy-bar re-derivation + ±16-rung call are its first two steps.",
     "shots/ROW8/ROW8_posture_yellow_tang.png shots/ROW8/ROW8_posture_achilles_tang.png shots/ROW8/ROW8_snout_ab_old_vs_new.png shots/ROW8/ROW8_bank_ab_old_vs_new.png shots/ROW8/README.md",
     "shots/ROW8/ROW8_metrics.json, docs/APPROVALS.md row 8, docs/DECISION-LOG.md 2026-11-20 (pilot PASS + hold) + 2026-11-24 (re-present)"),
    ("anthias-v2", "Anthias zoned tone PROMOTED — hue call CLOSED 11-22: violet KEPT (tank gate stays HELD)",
     "You said tone is good, so the zoned-tone fish shipped repo-side: candidate was vertex-welded (the loft shell carried 4x duplicate verts; the post-FISH-MOVE-03 normal law made its double-wall seams readable as your 'vertical lines' - the weld removes them, and they were never in the texture or the sprite cells), re-filmed through the production chain (24 swim + 5 turn2 + 3 v1-turn negatives, welded-GLB provenance sha 123716d6), and promoted through fish_gate (ALL GREEN, sheets line-free 0 hits on all 24 cells), fleet v1-parity ALL PASS, fleet legend below. The v1 turn sheet had to be re-filmed too - turn_bake never carried the swim bake's saturation boost (older art pairs were close enough to sit inside G2; the zoned palette exposed the gap). A/B rows: shipped blue wash vs promoted zoned fish. Deploy to the Roku still needs your word.",
     "anthias_promotion_rows.png fleet_legend_anthias.png",
     "DECISION-LOG 2026-11-21 (promotion), archive/anthias_promote_2026-11-21/"),
    ("pink-maomao", "Pink maomao — PROMOTED and DEPLOYED 11-22 (v0.25.31, witnessed): 24th species live on the device — fleet legend + tank stage below for your review",
     "The census convicted the palette gap (fleet pink 2.3% vs the 5% target; this species carries magenta 15.7% of body px) and the species was adopted by ruling with the ecology cost recorded on the ledger (anti-tropical, 1-400 m, Hawaiian records are deep-channel - a showcase-fidelity call). Direct-2D route per the disc-species law: cut card keyability fringe 0.0000 (the exact class that rejected the sergeant), swim/turn contract ALL PASS, fish_gate pigment PASS (keep 112%, reg ncc 0.91) and landmarks PASS. PROMOTE word (row 15) executed the same day it was given: 4 production sheets promoted byte-identical (mirror 0 px diff both facings, _r faces right proven THREE ways: silhouette IoU 0.948 vs mirrored Gratwicke lateral, gold eye-ring centroid, tank footage), 24th catalog row + maxLive 24, generated art-table row, fleet roll ALL GREEN (140 zip-vs-tree checked, dead-art 0), check_all --full 17/17 + --deploy 14/14, fleet legend + BAKE-04 drift re-check clean — then DEPLOYED in v0.25.31 (identity MATCH + runtime witness). Frames: candidate montage, 24f motion, tank stage both facings, full fleet legend.",
     "shots/direct2d/pink_maomao_candidate.png shots/direct2d/pink_maomao_motion.gif FLEETPROMO-maomao-tank-right-cruise.png FLEETPROMO-maomao-tank-left-cruise.png LEGEND-sheets.png",
     "docs/APPROVALS.md row 15 (closed), docs/DECISION-LOG.md 2026-11-22 (promotion + v0.25.31 deploy), docs/stories/direct-2d-audit.md"),
    ("moorish-v3", "Moorish idol v3 face skin: PROMOTED (you approved the candidate 2026-11-16)",
     "Rebuilt the approved v3 skin GLB (the candidate bytes were lost with the /tmp round - recreated byte-exact-to-texture from v2 geometry + the committed v3 texture, film provenance sha 2a47568c) and ran it through the full chain: swim24 + turn2 + v1-turn re-filmed, fish_gate moorish_idol ALL GREEN, fleet v1-parity ALL PASS (moorish prov=attested for the first time), tank stage OK, fleet legend regenerated from the new production bytes. Live studio fleet now renders v3 too, so page and art agree. Head A/B and cruise rows below; device deploy still needs your word.",
     "moorish_v3_head_ab.png moorish_v3_promotion_rows.png",
     "DECISION-LOG 2026-11-21 (moorish promotion), archive/moorish_v3_2026-11-21/"),
    ("humuhumu-delit", "Humuhumu de-lit round — diagnosis: shipped bytes already law-side, no candidate owed",
     "The named per-species de-lit slice, executed as measurement: the embedded GLB skin (37bb47b6 — note: NOT the disk skin) reads tan-family B/R 0.313, already law-side of the PD specimen's de-lit 0.367 (the anthias fault was B/R 0.96 — opposite direction), and the black identity band is alive in the sheet (dark share 0.230 vs the gate reference's 0.226). The PD specimen's band-less flanks (dark 0.004) confirmed it as a structure/tonal-value source only, exactly as the two rejected attempts logged 2026-11-20; the Gratwicke in-situ box measurements are background-confounded. Verdict: no UV-zoned op is lawful for this species — the wash law convicts nothing. The remaining named path for richer pigment stays a flat-lit straight-pose lateral (human browser pass, APPROVALS row 9).",
     "shots/FISHART_humuhumu_delit_diag.png",
     "DECISION-LOG 2026-11-21 (humuhumu de-lit diagnosis), docs/stories/fish-anatomy-and-art.md FISH-ART-06"),
    ("moray-sheet", "LIFE-02 giant moray — ACCEPTED 11-22; plan gate PASSED same night: runtime slice CLOSED (eel PARK promoted ecd1c9a; flag stays false); moray bytes promo = gated follow-up under LIFE-RUNTIME-PROMO (plan: docs/stories/life-runtime-promo-plan.md — moray NOT droppable: no crevice anchor mode yet)",
     "The PD lateral through the eel-proven chain, adapted to a HORIZONTAL fixed base: the crevice chord is a fixed canvas column, the nose emerges along it (f0 peek / f1,f2 extended sway pair / f3 hidden EMPTY per the ground-plate law; the tail enters the crevice and is never painted). Evidence gates: the pale jaw sliver zoom-verified as the animal's OWN TEETH; gold-speckle family measured alive (209/182/113 vs law 178/185/122); fish_gate moray ALL GREEN; sheet gates ALL OK (f3 empty, 0 interior holes, corner alpha 0, sway alternation 0.095). The contact sheet caught one rig bug before shipping: the first _l build mirrored whole-sheet AND per-cell, re-creating _r — fixed to per-cell mirror, frames keep index order. Candidate bytes stay in pilot/ until you accept; promotion adds images/creatures/ + a runtime row, and the crevice-rock anchor is a REEF-07-class pending clause like the eel burrow.",
     "shots/LIFE02-moray-sheet_r.png",
     "DECISION-LOG 2026-11-21 (LIFE-02 moray candidate), docs/stories/creatures.md LIFE-02"),
    ("spotfin-audit", "CLOSED 11-22 — AUDIT: your direct-2D verdict was ALREADY SHIPPED (11-19, on-device today); shipped sheet PASSES the ramp law (ratio 1.04 vs provenance alpha)",
     "Third stale-record find of the day (after the convict row and the upside-down reef bake). Row 12 was opened by the 2026-11-21 profile audit, which measured the ORPHANED LOFT GLB and stated spotfin 'lawfully stays out of the active roster'. Forensics tonight: the direct-2D replacement was promoted two days BEFORE that audit (9a8cd3c art, 11-19 01:01: photo-outline swim/turn sheets from the Jacobson CC BY 4.0 reference), and the roster was re-armed the same night (ebf8078, weight 8, fleet gate 20/20 PASS) — the audit's roster claim was already stale when written, and v0.25.30 (deployed 11-21) carries that art on the device. Orchestrator re-measurement on the SHIPPED bytes tonight: the audited defect (missing dorsal ramp, GLB read 0.175 vs photo 0.278) does NOT exist in the shipped art — column-span at the ramp band is 0.844 vs the keying-free provenance alpha's 0.814 (ratio 1.04, inside law); the photo cutout carries the photographed outline by construction, exactly what the direct-2D route was chosen for. The disc-family census is likewise already done: milletseed + pyramid butterfly, green chromis and Hawaiian sergeant all shipped via this route (fleet-palette census 11-20). Nothing to build — the row is closed; frame below: legacy loft (top) vs what the Roku shows (middle).",
     "SPOTFIN-direct2d-AB.png shots/FISHART_spotfin_profile_audit.png",
     "docs/APPROVALS.md row 12 (closed), docs/stories/direct-2d-audit.md, docs/stories/fish-anatomy-and-art.md audit paragraphs, docs/DECISION-LOG.md 2026-11-22"),
    ("eel-sheet", "Garden eel (LIFE-01): sheet ACCEPTED 11-22; runtime wiring RESTARTED 11-23 — crash audit proved the 11-22 lane landed ZERO bytes (creatureHoles still hand-listed with 3/5 inside rock, shared art set still dead code) — now lane K under the same 7 rulings, creaturesEnabled() stays false. Row-10 substrate clause still open: stays dormant by design",
     "The PD lateral ran the full canonical chain: luma-floor polygon matte (nape chord re-traced to the pixel edge after the device-scale render showed bokeh specks reading as black teeth), spine straightened, prep --nose right, thin closed loft (glb b93cce82), sway film rig anchored on the projected snout tip, fixed-base 4-cell sheet. Gates green on final bytes: faces right, sway pair mirrors, 0 holes, corner-transparency per cell, f3 empty (no painted sand), suite shows only the two documented standing reds. What stays gated: burrow/substrate contact (REEF-07 row 10) and creaturesEnabled() until you confirm the sheet reads as a garden eel at tank scale (gif = runtime sway alternation).",
     "shots/life01/garden_eel_sheet_sand.png shots/life01/garden_eel_sway.gif shots/life01/garden_eel_source_vs_loft.png shots/life01/garden_eel_loft_glb.png",
     "DECISION-LOG 2026-11-21 (LIFE-01 eel chain + promotion), shots/life01/"),
    ("loft-turn", "CLOSED 11-22 — loft/turn loops ACCEPTED (final verdict, human batch)",
     "Investigation done: static checks convict nothing in the art (zip-vs-tree byte-identical, canyon 0-0.7%, v1 parity attested, fish_gate ALL GREEN fleet-wide this promotion included). Both review loops were rebuilt straight from images/fish - the exact bytes the channel loads, not candidate files - and now include the promoted anthias (swim loop row 4, flip loop anthias row). If the loops look right to your eye now, the batch closes; if a specific row still reads wrong, name it and the probe starts on that species.",
     "loft_batch_review.gif turn_batch_review.gif",
     "coord/BOARD.md (LOFT PANCAKE FIX row), verdict round 2026-11-20"),
    ("human-hands", "Browser-only lanes — NOAA sweep SCHEDULED this week (human) — + residual decision list (row 17, 2 feat branches)",
     "Full human-decision list now lives in docs/APPROVALS.md (hub renders each open card below it). Browser items: (1) NOAA PD image-library sweep (~2 min, CloudFront blocks agents); (2) iNaturalist bottom-life candidates. (Loft/turn loops, anthias tail-hue, tang route and the achilles sail were all ANSWERED in the 11-22 human batch — history, not queue.) One tooling item waits only on a TUI restart: the roadmap sidebar plugin. It is fixed and improved (stale global duplicate disabled, header-name parsing, suffixed ids, status badges, collapsed Done rows). It is not in this repo: git added that path in `821e2c4` and deleted it in `d11da18` when the plugin moved to `~/opencode-plugins`. It loads now as `@jbhicks/opencode-roadmap` from GitHub, and the cached build matches that source byte-for-byte (md5 `c10ea49a…`, measured 2026-12-05). Restart the TUI and the sidebar should render with no 'Plugin failed' line.",
     "moray_eurostus_Meadows_NOAA_PD.jpg garden_eel_luteolus_Almbauer_PD.jpg",
     "docs/APPROVALS.md, docs/stories/creatures.md (LIFE-02), docs/stories/reef-and-water.md (REEF-07)"),
    ("tang-01-plan", "TANG-01: slice 1 DONE + slice 2a CLEARED (see cards tang-ink-ruling, tang-s2a-cleared) — all three t01c1 candidates verified, achilles chain reproduces byte-identical; slice 2b (filming the fleet) dispatching now; f6 head-wall collision resolved as ruled — specimen governs where photo and scan provably disagree",
      "Your row-4 route (b) planned. Two premises of the dispatch were corrected by the tree before any edits: (1) convict_tang IS Acanthurus triostegus — the scan's own species (provenance in REFERENCES.md), so the scan transfers at SPECIES level for convict, genus for achilles; (2) the 11-21 measurement table's convict row is STALE — it measured m1 bytes while live geometry is the v2 AI sculpt (re-measured; d22b69e0 on disk confirmed). The headline finding: the species' own PHOTO MASKS already satisfy the specimen snout law (convict's mask matches the scan to <=0.01 across all five bands) — the pointiness lives in the sculpt, not our references. So the rebuild is a silhouette loft (photo anchor behind every vertex — immune to the no-anchor root cause that stopped rounds 3/4) with the scan supplying head laws, eye/sail relation, and 3-D thickness. THE YELLOW NUANCE (please sanity-check): a literal geometry transplant onto Zebrasoma flavescens would violate the wrong-fish law (scan aspect 0.526 vs photo 0.676) — yellow ships the scan's head RATIOS on its own disc profile. (b) thus bites fully for two of three, law-level for yellow; marginal cost is one table row, so it stays in the batch. Chart: black = real specimen, wedge-shaped curves = our three live heads, verticals = dorsal origins (specimen 0.14 vs ours 0.19-0.24). Budget: ~12 headless runs, 9-18 film sessions, 18 sheets, full six-stage gate + legend. Sequence: headless GLB slice now; re-films after the studio/fleet lanes free; every gate honest, strike caps on. MID-RUN RULINGS 11-22 (logged DECISION-LOG): first collision resolved live — the achilles head hit the snout law at the f6 band because the REFERENCE PHOTO is pitched ~10 degrees and its head-wall column-span overstates the specimen ramp by ~0.24H there. Under your route-(b) decision the specimen governs where photo and scan provably disagree: the gate re-judges against the pitch-LEVELED mask (law unchanged, reference input corrected, both numbers reported), and only if it is still red does the scan-correct head ship under a documented waiver — which then waits for YOUR review at legend stage, never a silent override. INK-line species gap: measured on the old bytes before any expectation moves; candidate-only deltas count as build defects, not recalibrations. Spec table stays frozen law. **S1 CLOSED 11-23: achilles t01c1 candidates cleared on the corrected ink-waiver law (card tang-ink-ruling) — check_all --full 17/17 for the first time. S2a CLOSED 11-23: convict + yellow candidates CLEARED, chain validated by byte-identical achilles reproduction (card tang-s2a-cleared); S2b filming dispatching.**",
     "tang01_head_profile_LIVE.png tang_shot_ab.png snout_photo.png",
     "docs/APPROVALS.md row 4, docs/stories/fish-anatomy-and-art.md §FISH-ART-05, /tmp/opencode/tang-01/PLAN.md, docs/DECISION-LOG.md 2026-11-22"),
    ("fish-art07", "FISH-ART-07 queen cyclops — yaw cap DEPLOYED in v0.25.31 (witnessed on-device 11-22): review the PRE-vs-CAPPED filmstrips -> the ONLY open call: fund route 2 sculpt? (APPROVALS row 20)",
     "Route 1 shipped repo-side: the runtime now never PRESENTS the queen's fused-nose cells (cap 45 deg, pyawPose parks included; moorish/raccoon stay uncapped — photo-faithful). Witness: 511 capped flips with ZERO fused-cell presentations, flips complete on the 45-deg mirror seam, fused exposure 255.6->0 ms per turnaround, pacing law PASS, zero engine errors; flag-off control byte-reproduces PRE. Human-eye frames below: PRE max-nose = fused cyclops; CAPPED 45-deg = two-eye read; the seam is a 1-frame apparent 90-deg step, SMALLER than the 180-deg flash every other fish already ships. YOUR CALL (row 20): (a) review the filmstrips and decide whether to FUND ROUTE 2 (model/UV eye re-anchor — the true anatomy fix; you chose 'fund after R3 evidence' — the evidence is now on this card); (b) none — deploy is now a STANDING ORDER (row 21, 11-22): this cap ships with the reef package on the next gated deploy, no per-feature word needed. Route-3 (accept) stays rejected by the photo.",
     "max-nose-PRE90-vs-CAP45.png strip-queen-turn-PRE.png strip-queen-turn-CAP.png FISH-ART-07R-step0-yaw90-cyclops-2x.png",
     "docs/APPROVALS.md row 20, docs/stories/fish-anatomy-and-art.md §FISH-ART-07, /tmp/opencode/fish-art-07/R3/REPORT-R3.md, docs/DECISION-LOG.md 2026-11-22"),
    ("reef06a-intake", "REEF-06a COMPLETE: boulder_04 CLEAN source + sweep-optimized placement (base y -14.16)",
      "Full chain done: 10 Poly Haven CC0 boulders pre-vetted offline (6 pass the closed-body/slab/shard laws; the slab law independently re-flags rock_09's own 4.40 pathology), hero-frame measured, then the REEF-06b sweep at x27 z-15.5 yaw1.2 found the honest optimum: base y=-14.16 keeps a visible warm crown closing the right corner, C2 0.115 PASS, G2 151.16 bit-identical, ZERO new C1 repeats, max IoU 0.696 (clone line 0.90). The P2 stored frame was genuinely red (0.043 + a 0.873 brain-coral silhouette hit) — real, not instrument-shadowed. Authoring (REEF-06c) composes: hero boulder_04 + fix the C1 clone wall + land the 5 floating hero corals + mid_stag x anomaly. Provenance sidecar staged; CREDITS merge at promotion.",
      "REEF-06a-boulder04-HERO.png REEF-06b-BOULDER04.png",
      "tools/webgl/pilot/boulder_intake_report.json, docs/stories/reef-and-water.md §REEF-06a/06b/06c, docs/DECISION-LOG.md 2026-11-22"),
    ("reef-to-device", "REEF -> DEVICE: DONE 11-22 — v0.25.31 (new reef wall + queen yaw cap + maomao) DEPLOYED + WITNESSED on the living-room Roku; next = REEF-06e sticker-refinement, review frames below",
      "Your order (11-22): deploy after major features, bottom/rocks/coral first, then keep killing the sticker look. The plan (docs/stories/reef-and-water.md §REEF-06d, APPROVALS row 21): (1) REEF-06c returns the honest candidate — boulder_04 hero at the sweep optimum, the rock_09 clone wall de-cloned with the vetted CC0 boulders, 5 floating hero corals landed, mid_stag x anomaly resolved, all gates re-run on the fixed instruments; (2) I eye-check hero + day composites against REEF-06b-BASELINE (frames below) before anything moves; (3) promote the composed layers over images/scenery, re-derive reef_anchors, RE-PIN the determinism baseline (this ends the build_scene.py lineage for mid_reef — the 3D-baked wall replaces the collage band; recorded honestly, other layers stay builder-reproducible); (4) shipped-bytes gates (density/floor/caustics) become the new baseline; (5) build_version 31, check_all --deploy green (ROKU-01 law), deploy_roku.py, wait for idle, verify_deploy witness of the new boot line. Nothing in this chain needs a per-feature word under the standing order — if you want any step to stay gated, object on this card; otherwise it just ships and you review the witnessed result. EXECUTED 11-22 (steps 1-5): art verdict PASS (frames below); sha-minimal promotion (only mid_reef.png 23ccab68->6b7f37db + manifest changed); anchors re-derived 14/14 on the wider wall (1176/1280 surface columns); determinism re-pin recorded loudly (the 3D-baked mid_reef ends the build_scene.py lineage for that one layer, other layers stay bit-reproducible); shipped-bytes gates ALL PASS after a documented G2 RE-PIN (the arch undercuts opened ~40k px of inherently darker deep sand — the same old sand pixels under the new art still read 155.43, so nothing darkened). CREDITS merged (4 CC0 Poly Haven boulders, shas re-verified). Step 6 EXECUTED the same night: build_version 31, check_all --deploy 14/14 green (double-package byte-identical), deploy_roku install ok, on-device package identity MATCH (zip sha 6da53421, 18,265,251 B), runtime evidence <screensaver> id=dev v0.25.31: Aquarium RUNNING, VERIFY OK. Runtime health witnessed live on the console: stats uptime advancing 11403->11703s across connections, fps 59.8, roster churning (11->16 live fish, 3934->4005 flips), ZERO error lines. Your standing order first package is live on the television; REEF-06e (grounding rims, living light on the new boulder albedo, hero-coral sway, night-tint parity) now runs against the DEPLOYED composition. TOOLING NOTE 11-22: the deployer now self-guards its gate interpreter (fails fast with a named fix before any device contact — the false-red above cannot recur). One disclosed incident, ruled NO device impact: a tooling lane's broken test sentinel exec'd the full deploy flow and installed BYTE-IDENTICAL sanctioned v0.25.31 bytes (identity re-MATCHed after); full timeline DECISION-LOG 2026-11-22 + /tmp/opencode/deploy-guard/REPORT.md.",
      "REEF-06c-DAY.png REEF-06c-HERO.png REEF-06b-BASELINE.png REEF-06b-C1WALL.png",
      "docs/APPROVALS.md row 21, docs/stories/reef-and-water.md §REEF-06c/06d, docs/DECISION-LOG.md 2026-11-22"),
    ("eye-law-rule-card-76",
      "Which rule should the eye check use: the ring shape, the brightness, or your eye?",
            "WHAT THIS IS ABOUT. The fish have an eye check. It opens the head-on picture of each fish. There it looks for the dark pupil, and the ring of bright paint around that pupil. Two rules decide the answer, and only one of them is doing any work. The ring must wrap a good way round the pupil, and it must read far brighter than the head." + "\n" +
      "WHAT I MEASURED. I ran that check on all 24 fish, on the frame it is built for. The fleet reads 8 pass and 5 fail, with one fish that has no measurable spot at all. Another 8 are set aside, because their head is too bright for the ring rule to be proven there." + "\n" +
      "My own earlier numbers were wrong, and you should hear that first. I told you three fish could never pass the eye law. Those readings came from a badly cut frame, and I have withdrawn them. What is left is firmer than what I said that night, and it points where you pointed." + "\n" +
      "The ring shape does the work. Every passing fish sits at 0.35 or above on its arc, and the failing fish sit under it. Some fish clear that bar and still do not pass. Three have a head too bright to judge, and one has its pupil merged with the ring." + "\n" +
      "The brightness rule decides nothing today. Three fish you accepted pass the check below its number: they read 0.949, 1.021, and 1.115. The bar is 1.35, and the garibaldi, held as a defect, reads 1.334. So that rule fails no fish, and passes no fish either. All of this sits on eyes about 1 to 2.7 pixels across in the art that ships. The circles in the sheet below are the whole eye." + "\n" +
      "MEASURED UPDATE 2026-12-09. Every rule the check owns has now been replayed over the whole fleet. The three cells that decide this card carry a picture (second panel below). The digest: 21 fish carry a measurable eye. Three have no face and sit outside any rule. Counted rule by rule, the spot rule clears 17, the arc 9, the brightness rule 4, the fused-band rule 11. The published verdict stands at 13. The rules disagree 32 times across the fleet. The largest split is the one this card asks about. Four fish pass the arc and fail the brightness bar: flame_angel at 1.094 times its head, raccoon_butterfly 0.949, saddle_wrasse 1.115, moorish_idol 1.021. The three cells where the two rules disagree hardest are flame_angel cell 4 and stripebelly_puffer cells 0 and 2. There the ring makes almost no circle (arc 0.00 to 0.03). Yet it reads 1.20 to 1.33 times the head's brightness. Shape says dead. Brightness says near. One honest limit: the human-verified baseline is three rows, not twenty-four. Every other clearance is probe-derived. All numbers sit on the turn2 sheets at the adjudicated cell." + "\n" +
      "WHAT I HAVE NOT DONE. I have not changed a rule, and the check runs today exactly as it did. The 5 fish it fails stay failed, and nothing is deployed. This card asks what the check should bind on." + "\n" +
      "YOUR CALL." + "\n" +
      "A - make the ring shape the rule, so the arc decides for every fish. Three bright fish clear it today and would read as good. The other five have no ring at all, so they become named work instead of sitting unjudged. The brightness number stays on the report, but it never fails a fish." + "\n" +
      "B - leave the check as it is. The same 8 pass and the same 5 fail, with 8 bright fish kept outside the rule. That is cheap, but our most visible fish then have no eye rule at all." + "\n" +
      "C - take the number out of the rule. The check would only report, and the eye itself would be judged by looking. That means a contact sheet of every fish at tank size, which is how the fleet legend already works." + "\n" +
      "D - judge the dark pupil instead of the ring. I measured this one, and the answer was awkward. Five fish fail a pupil rule today, and two of them are fish you have accepted. So this rule would ask for repaints of work you already like." + "\n" +
      "WHAT THE WORDS MEAN." + "\n" +
      "Arc = how much of a circle the bright ring makes round the pupil, and 1.0 is a full circle. The check wants 0.35 or more." + "\n" +
      "Head-on = the frame where the fish faces the camera." + "\n" +
      "Ring = the lighter paint an artist puts around the eye, so the dark pupil reads as an eye.",
      "pilot/fixtures/v76_eye_law_panel_v1.png, pilot/fixtures/eye_regime_pair_v1.txt, "
      "pilot/fixtures/eye_gate_snapshot_reasons_v1.txt, pilot/fixtures/eye_gate_snapshot_catalog_v1.json, "
      "pilot/fixtures/v76_rung_digest_v1.txt, pilot/fixtures/v76_options_panel_v1.png, "
      "pilot/fixtures/v76_options_panel_v1.txt",
      "docs/APPROVALS.md, docs/DECISION-LOG.md, tools/webgl/coord/BOARD.md"),
('bank-restraint-choice-77',
 'Turn bank poses: keep 28 degrees, or use the calmer 40 degree entry?',
 '**WHAT YOU ARE BEING ASKED:** choose how sharply a fish must turn before it shows a banked turn picture.\n'
 'All 18 bank picture pairs already pass the size and alignment checks, and nothing from tonight is on the '
 'television yet.\n'
 'The real difference between settings shows up on gentle turns: the current 28 degree entry still banks '
 '4.16% of the time there, whereas 40 degrees drops that to 0.00%.\n'
 'Sharp turns still bank at 40 degrees, with a median hold of 0.99 s. In wide tests it used 5.35% of fish '
 'time against 7.13% at 28 degrees.\n'
 'Over 14 full tank windows of 45 s with every turn rule active, banking stayed rare under both settings (8 '
 'natural banks at 28 degrees and 6 at 40 degrees). Those random visits overlap too much to call a rate '
 'difference.\n'
 'Every bank session held one steady pose with 0 mid-bank pose changes.\n'
 'Option A keeps 28 degrees as today. Option B moves entry to 40 degrees. Option C uses 50 degrees, where '
 'sharp turns bank 3.57% of fish time.\n'
 'Run `.venv/bin/python tools/webgl/pilot/bank_art_check.py` or its `--selftest` flag to check the sheets '
 'yourself.\n'
 'WHAT THE WORDS MEAN\n'
 'bank = tilting the fish picture into a turn.\n'
 'entry = how far off heading a fish swings before banking starts.\n'
 'DURATION = median bank length in seconds.\n'
 'CHANGES = failed bank state checks, of which we saw 0.',
 'shots/BANKVIZ/bank_mild_strip_v2.png shots/BANKVIZ/bank_sharp_strip_v2.png '
 'pilot/fixtures/bank_threshold_menu_v1.txt',
 'Overnight run 2026-12-23 (bank restraint)'),
('near-fan-scale-trial-78',
 'The last close sea fan: keep the 3D model, or build a fresh flat card texture?',
 '**WHAT YOU ARE BEING ASKED:** decide what to do with the last close sea fan at position [3, 26].\n'
 'You asked for a trial of turning this fan into a flat picture card. I ran that trial without changing any '
 'studio file.\n'
 'The flat card we reuse for far fans is tiny next to this fan. At normal placement scale its height is '
 "0.051 units against the real model's 1.82 units.\n"
 'Matching its height needs a 35.66 times size increase. At that size the card still fills much more of the '
 'screen than the model it replaces.\n'
 "Against the real model's outline area, the card covers 2.875 times as much on the poster view and 3.271 "
 'times as much from the front.\n'
 'Just below height match it is still 2.271 times poster area. Worse, to my eye the card renders as a faint '
 'grey box instead of a fan shape.\n'
 'The open poster pair is below: left is the current 3D model, right is the resized card. The numbers are in '
 'the cited record.\n'
 'My recommendation is **A: keep the 3D model**. Option B authors a brand new close-up fan texture and tests '
 'it before anything changes.\n'
 'Nothing in the studio files changed for this trial.',
 'shots/V77/near_fan_baseline_scan.png shots/V77/near_fan_card_km1.png '
 'pilot/fixtures/near_fan_scale_trial_v1.txt',
 'Overnight run 2026-12-23 (REEF-09 scale trial)'),
('night-tint-polish-79',
 'Night brightness of turn and bank pictures: keep as is, or dim them like swim?',
 '**WHAT YOU ARE BEING ASKED:** decide whether special turn and bank pictures should dim at dusk and night '
 'like normal swim pictures.\n'
 'Swim art uses full brightness by day, 0.8 by dusk, and 0.6 by night. Turn, yaw and bank loaders all skip '
 'that dimming step, so a banking fish can briefly jump to 1.67 times its normal swim brightness at night '
 '(1.25 times at dusk).\n'
 'Look at the preview below, which puts those measured color factors onto real yellow tang pixels. The '
 "middle column shows today's bright bank picture against dimmed swim on the left.\n"
 'Turn and yaw poses already work this way in the build you have, so banking did not invent the gap.\n'
 'Option A keeps all three matching as they are. Option B dims all three together with the same color factor '
 'swim uses, which you can see in the right column.\n'
 'I already tested both loader changes for B outside the repo. For the 18 bank species, memory stayed at '
 '2058 KiB through day, dusk and night, and dropped back to 0 KiB after cleanup. Both stock tests failed as '
 'expected, showing the checks catch un-dimmed code.\n'
 'Nothing in runtime code is changed yet.',
 'shots/NIGHTTINT/tint_math_preview.png pilot/fixtures/night_tint_factors_v1.txt',
 'Overnight run 2026-12-23 (night tint audit)'),
('bank-tone-continuity-80',
 'Bank picture brightness: match each bank pose to its swim brightness, or keep lighting from the film?',
 '**WHAT YOU ARE BEING ASKED:** decide whether the two bank pictures should be brightness-matched to normal '
 'swim.\n'
 'The studio light leans to one side. Rolling a model by plus 31 degrees or minus 31 degrees turns one pose '
 'toward the lamp and the other away.\n'
 'On anthias, swim median brightness is 142. Cell 0 lands at 103 (-39), and cell 1 lands at 161 (+19). '
 'Raccoon butterfly spans 107 to 148, with max shift 25.33 from swim.\n'
 'Banking holds one pose until it ends. Climbing fish always pick cell 1 and other turns pick cell 0, so '
 'this lighting difference lands on screen as a brightness flash.\n'
 'Across the 18 catalog pairs, the largest mismatch against swim is 39.39 luma units. Cleaner bank art was '
 'retired because cleaner never banks.\n'
 'The widest brightness gap between the two poses of one species is 58.2 before matching.\n'
 'I tested a fix in scratch space without touching repo art. Each cell is scaled evenly to its own swim '
 'brightness, with no alpha pixel, shape, or pivot changed.\n'
 'That drops the worst mismatch against swim to 0.48 and the cell gap to 0.62. Every bank check and the art '
 'gate report 0 failures on all 36 sheets.\n'
 'Color hue stays put too: calibrated against a bad scaling method, this uniform scale keeps hue change '
 'within 4.286 degrees at the 95th percentile, where per-channel scaling hits 37.412 degrees.\n'
 'Calm species barely move. Yellow tang measured 179 and 174 against 176. Option A keeps current lighting as '
 'filmed; Option B promotes the matched sheets, logs credits, and runs all gates before any deploy.\n'
 'WHAT THE WORDS MEAN\n'
 'roll = sideways lean of the body into a turn.\n'
 'luma = brightness of one pixel.\n'
 'alpha = the transparent mask that sets the outline shape.\n'
 'CANDIDATE = trial change kept outside the repo until you choose.\n'
 'GATES = automated checks on sheet size, shape, and contract.\n'
 'PROMOTES = copies approved files into the repo art folder.',
 'shots/BANKTONE/tone_continuity_v1.png pilot/fixtures/bank_tone_continuity_v1.txt',
 'Overnight run 2026-12-23 (bank tone continuity)'),
('store-starter-bank-81',
 'Store starter package bank poses: include bank art for the five banked starter fish, or keep the smaller '
 'download?',
 '**WHAT YOU ARE BEING ASKED:** decide whether the small Roku Store starter package should carry bank '
 'pictures.\n'
 'Your television runs a sideload build, which already carries all 36 bank pictures. This choice matters '
 'only for a future Roku Store starter release.\n'
 'Today the starter archive packs 7 swim sheets and 7 turn sheets, but 0 bank sheets. Banking therefore '
 'never turns on in that package.\n'
 'The price helper also disagrees with the builder. It charges for two bank pictures per starter fish while '
 'the builder drops both.\n'
 'Because of that, 5 of the 7 starter fish are quoted as new additions rather than already bundled. That '
 'misleads anyone checking Store size budgets.\n'
 'A Store build creates its left-facing art by mirroring the right picture in memory. So it needs just one '
 'right-facing bank sheet per species, matching how turn sheets already ship there.\n'
 'I tested that change outside the repo. Adding the 5 right-facing bank sheets grows the archive by 112012 '
 'bytes (109.4 KiB), from 3505945 to 3617957 bytes.\n'
 'It leaves 282043 bytes of headroom under the 3900000 byte cap. That is still 77243 bytes above the '
 'required 204800 byte floor.\n'
 'The package self-test exited 0. Every one of the 7 starter fish now prices as already bundled, with a size '
 'increase of 0.\n'
 'The candidate Store build booted in BrightScript with 0 failed asset loads and no crash. Its loader opened '
 'all 5 starter bank sheets at the expected sizes and returned nothing for missing ones.\n'
 'Option A keeps the starter Store package without bank art. Option B adds the 5 right-facing bank sheets to '
 'its allowlist and re-runs every gate and Store boot check.\n'
 'WHAT THE WORDS MEAN.\n'
 'Sideload = installed straight from a computer, not from the Roku Store.\n'
 'Headroom = free bytes below cap.\n'
 "Self-test = the package script's built-in checks for archive layout, allowed sizes and file rules that run "
 'before anything touches hardware.\n'
 'Allowlist = permitted file names.',
 'shots/STOREBANK/store_bank_v1.png pilot/fixtures/store_starter_bank_v1.txt',
 'Overnight run 2026-12-23 (Store starter bank sidecars)'),
    ('reef06-floor-lift-82', 'Dark reef overhangs: lift shadows a little, lift them more, or keep them?', 'WHAT YOU ARE BEING ASKED.\nYou voted to lift dark reef shadows on VERIFY-16, and new reef layers replaced the old ones after that vote. Now black patches sit under the side ledges. Open middle sand already reads clean. Two lifted test renders passed every floor and light check. Compare them with the current picture.\n\nWHAT THE WORDS MEAN.\nLuma = pixel brightness from 0 black to 255 white.\nFloor lift = brightening dark pixels inside rocks only, without moving outlines or positions.\nDark pocket = touching pixels under luma 25 in a group of at least 50.\nCaustic = moving light patterns on sand. Sand image files were not changed.\n\nBEFORE THE LIFT.\nSolid left rock reads 36.52% under luma 25, while right rock reads 22.43%. Middle rock measures 18.72%. Large dark groups number 23 on the left, 11 on the right, and 24 in the middle. The full day reef base is 10.54% under luma 25 and forms 21 big black blobs.\n\nMILD LIFT (A).\nDark pixels drop to 1.68% on left rock and 0.82% on right rock. Middle rock falls to 0.46%. Every 50-pixel dark group count reaches 0. On the full day reef base, dark share becomes 2.99% with 9 large blobs. Stone texture returns without making the rocks bright.\n\nMEDIUM LIFT (B).\nLeft, right, and middle rock all measure 0.0% under luma 25. Group counts stay at 0 across those three layers. The full day dark share falls to 2.63%, leaving 8 big blobs. This is the brighter of the two tests.\n\nWHAT STAYS IDENTICAL.\nEvery alpha outline mask matches byte for byte. Sand, background rock, and layout tables keep identical bytes. Both versions pass all 10 floor checks and the caustic check suite.\n\nWHAT YOUR PICK DOES.\nPick A or B and I copy only those three rock layers into production, then run the full gates before committing. A television deploy still waits for your separate deploy word. Pick C if you prefer the deeper shadows as they are today.\n', 'shots/REEF06-LIFT/panel_overview.png shots/REEF06-LIFT/panel_zooms.png shots/REEF06-LIFT/ctrl_day.png shots/REEF06-LIFT/A_day.png shots/REEF06-LIFT/B_day.png pilot/fixtures/reef06_floor_lift_cand_v1.txt', 'Option A shadow-floor lift candidate (human word 2026-12-24, queue walk 11/14; executes V-16)'),
]

# tokens that live outside tools/webgl/shots: name -> token the resolver understands
EXTRA_PATHS = {
    "rock_scale_impact.py": "pilot/rock_scale_impact.py",
    "v1_parity_check.py": "pilot/v1_parity_check.py",
    "hero_tank_review.gif": "pilot/hero_tank_review.gif",
    "psy_tank_review.gif": "pilot/psy_tank_review.gif",
    "loft_batch_review.gif": "pilot/loft_batch_review.gif",
    "turn_batch_review.gif": "pilot/turn_batch_review.gif",
    "B-sheet-gait-ab-yellow_tang.gif": "pilot/B-sheet-gait-ab-yellow_tang.gif",
    "B-sheet-gait-ab-moorish_idol.gif": "pilot/B-sheet-gait-ab-moorish_idol.gif",
    "round3_tang_headloft_montage.png": "tang-face/round3_tang_headloft_montage.png",
    "round3_tang_after_three4_head.png": "tang-face/round3_tang_after_three4_head.png",
    "tang4c_montage_side_34.png": "tang-face/tang4c_montage_side_34.png",
    "snout_photo.png": "tang-face/snout_photo.png",
    "snout_shipped.png": "tang-face/snout_shipped.png",
    "tang_snout_profile.png": "archive/tang_anatomy_2026-11-21/tang_snout_profile_2026-11-21.png",
    "tang_shot_ab.png": "archive/tang_surgery_2026-11-21/shot_ab.png",
    "tang_snout_c3.png": "archive/tang_surgery_2026-11-21/tang_snout_c3_2026-11-21.png",
    "anthias_prod_scale.png": "archive/anthias_instcheck_2026-11-21/TONE_prod_scale_anthias.png",
    "anthias_bytes_1to1.png": "archive/anthias_instcheck_2026-11-21/anthias_bytes_1to1.png",
    "anthias_lines_evidence.png": "archive/anthias_lines_2026-11-21/anth_lines_evidence.png",
    "anthias_promotion_rows.png": "archive/anthias_promote_2026-11-21/anthias_promotion_rows.png",
    "fleet_legend_anthias.png": "archive/anthias_promote_2026-11-21/fleet_legend_anthias.png",
    "moorish_v3_head_ab.png": "archive/moorish_v3_2026-11-21/moorish_v3_head_ab.png",
    "moorish_v3_promotion_rows.png": "archive/moorish_v3_2026-11-21/moorish_v3_promotion_rows.png",
    "lobe-candidate.png": "reef-audit/lobe-candidate.png",
    "garden_eel_hassi_Zerpe_CC-BY2.jpg": "refs/garden_eel_hassi_Zerpe_CC-BY2.jpg",
    "garden_eel_hassi_Sonse_CC-BY2.jpg": "refs/garden_eel_hassi_Sonse_CC-BY2.jpg",
    "garden_eel_r.png": "creatures/garden_eel_r.png",
}


# ---------------------------------------------------------------------------
# VERIFY ITEMS (law 2026-11-23, human instruction): every open ask for a human
# sign-off is a numbered VERIFY item - numbered here, badged on its hub card,
# and listed on verify.html. Sign-offs are recorded with a dated verdict and
# then CLEARED from the verify page (history stays in the cards + DECISION-LOG),
# so after each round the page shrinks to what is actually owed.
# ---------------------------------------------------------------------------
VERIFY = [
    {"vid": "V-71", "card": "school-fusion-71", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - widen the school: raise the separation floor from 0.75 BL to ~1 body length (behaviour edit in tools/webgl/fish.js), then re-run pilot/school_overlap_probe.py as the check and re-shoot the witness frames. EXECUTED 2026-12-07 (c3c8c0e, child lane z13): the floor is raised to 1.0 BL as a positional constraint (forces alone cannot hold it: model 0.76, measured 0.77/0.63). Check re-run, three cert-CLEAN visits: median nearest-neighbour 1.00/1.19/1.01 spec BL - the 3D floor HOLDS. Fusion: 57.7/43.7/67.0%, above the 27.3% hand-spread price; the records name the residual - at a 1.0 BL 3D floor the median closest pair is 0.0 PROJECTED fish-widths apart (pairs sit off the broadside, median |cos| 0.64-0.95 to the sight line). Root eye on the re-shot witness frame: the four-tang school reads as separate animals with countable heads; one mid-school pair still shares an outline. A lateral (view-plane) floor, same widen intent, is running as candidate #2 (tmp/v71-camera-floor-brief.md). If it misses the bar the picture comes back as a NEW numbered ask with all numbers above. SHIPPED 2026-12-07 (fd7442b, suite 61/61): candidate #2, the camera-aware lateral floor, clears the fault - fusion 25.4/28.5% on two cert-CLEAN visits (bar <=40), median nearest 1.09/1.19 spec BL, projected-gap median 0.2/0.48 fish-widths; a third visit voided itself on its A/A control, as designed. Root eye: the 28.5% frame keeps every tang a distinct animal and still reads as a school; the 57.7% pre-floor layout was one yellow mass. Records: pilot/fixtures/school_lateral_floor_v14_{4,5}.txt at next publish.",
     "title": "A five-fish school renders as one connected animal",
     "short": "Measured on the television camera across two visits. A packed visit: 5 yellow tangs at a median 0.53 "
              "body lengths, and 95.7% of the school's own pixels (6,863 of 7,170) in ONE connected shape. A loose "
              "visit, page-load cert CLEAN: 4 tangs at a median 1.23 body lengths split at 51.1%. Same measure, same "
              "camera. The hand-spaced curve says the break is at one whole body length: 0.75 BL still fuses at "
              "94.1%, and 1.0 BL drops to 27.3%. Controls: A/A 0 px, fish pixels all returned, 23 of 23 planted "
              "analysis cases.",
     "ask": "WHAT YOU ARE BEING ASKED: whether a school that fuses into one outline is the look you want.\n"
            "A. Widen the school. That is a behaviour edit in tools/webgl/fish.js, so it waits for your word. "
            "Measured, A means nearest-neighbour spacing near one body length. At 0.75 the school still fuses at "
            "94.1%, and at 1.0 it drops to 27.3%. The code's own floor, 0.75 spec lengths, sits below the break. This "
            "probe is the check afterwards, and it re-shoots the witness frames.\n"
            "B. Keep the bunching. Real tangs do cluster, and the shipped look may want that. The probe then stays a "
            "reported number and nothing moves.\n"
            "C. Record it and move on.\n"
            "WHAT IS AT STAKE: crowding varies visit to visit, because the fleet reseeds randomly. The packed visits "
            "read 0.53-0.56 median spacing and fuse above 90%. This round's loose visit split at 51.1%, so the ruler "
            "tracks the school, not the species. The spawner in `fish.js` uses its own length-derived gap on a "
            "different ruler, so the safe statement is only that live behaviour brings them closer than they start. "
            "This round did not attribute that to a line, so option A starts with finding that line, not editing "
            "blind. Nothing here touches V-20, which ruled on school SHADOWS on the sand, not fish in open water.\n"
            "WHAT I DID NOT DO: no code, art, gate, manifest or deploy change. The probe edits no file, and its "
            "clean run returned every fish pixel of the school and left the camera and pause state where it found "
            "them.",
     "stories": ["WITNESS", "BEH", "FLEET"],
     "unblocks": ["a call on school spacing", "a spacing check that can run before a fleet verdict"],
     "created": "2026-12-06"},
{"vid": "V-72", "card": "far-fan-card-72", "status": "signed",
      "signed": "VERDICT 2026-12-08 (OpenCode click): E - accept the crossed-cutout far fans as the shipped look, and open a separate named story for the mid-distance un-converted scans. Attribution (pilot/fixtures/v72_fan_attribution_v1.txt) shows the object that prompted the question is not a cutout at all: hiding the crossed-cutout group changes 0 px in the box, while scan_fan_coral puts 1,174 of its 4,095 whole-frame pixels there. The far-fan route stands on its own measurements (coverage 1.078/1.129/1.103, no added shadow pixels, 8 faces against ~71,998).",
 "title": "The far sea fans now draw as flat cutouts - does the picture look right?",
 "short": "Six far sea fans now draw as an 8-face crossed cutout, not a 72,000-face scan. "
          "Shadow and wiring numbers are measured. Nothing ships until you accept.",
 "stories": ["REEF-05"], "unblocks": [],
 "options": [
   {"label": "A accept cutout", "verdict": "A - accept the crossed-cutout far fans and move them into the shipped art."},
   {"label": "B keep scans", "verdict": "B - keep the full scans for now; do not ship the cutouts."},
   {"label": "C thin it first", "verdict": "C - accept nothing yet; thin the cutout where it reads too thick from the side."}]},
{"vid": "V-73", "card": "gtao-seam-card-73", "status": "signed",
      "signed": "VERDICT 2026-12-08 (OpenCode click): A - accept the fogged-exclusion AO state into the shipped page: exclude the transparent backdrop/reef sheets from the AO depth prepass and fog the AO term by view distance, wired in production and witnessed against pilot/fixtures/gtao_horizon_seam_v2.txt.",
 "title": "AO no longer steps at the reef edge - is the fixed frame what you want shipped?",
 "short": "The fogged-exclusion AO state measures within 0.371 luma of the pass-off frame on all "
          "six seam bands, keeps coral contact shadows, and erases the far shelf. Your word ships it.",
 "stories": ["REEF-03", "REEF-06"], "unblocks": [],
 "options": [
   {"label": "A ship the fix", "verdict": "A - accept the fogged-exclusion AO state into the shipped page."},
   {"label": "B keep as is", "verdict": "B - keep today's AO pass as is; do not ship the fogged-exclusion state."},
   {"label": "C compare live", "verdict": "C - decide nothing yet; show me the live page side by side first."}]},
{"vid": "V-74", "card": "gate-cov-card-74", "status": "signed",
      "signed": "VERDICT 2026-12-08 (OpenCode click): B - keep the current look, log a named waiver, and extend the tone gate to all 24 species (waiver keyed to the shipped skin bytes, md5-pinned, per the waiver law; extension measured-ready: the 24-species median 1.158 is already computed by the same probe).",
 "title": "The green chromis is painted about twice as bright as its photo - fix it, waive it, or leave it?",
 "short": "A report-only audit scored every shipped sheet against its own photo. The green chromis "
          "reads 2.31 against a fleet median of 1.13. Fix the skin, waive the look, or leave it.",
 "stories": ["FLEET-01"], "unblocks": [],
 "options": [
   {"label": "A re-tone skin", "verdict": "A - re-tone the green chromis skin toward its photo, re-film, and re-measure with the same probe."},
   {"label": "B waive, extend", "verdict": "B - keep the current look, log a named waiver, and extend the tone gate to all 24 species."},
   {"label": "C report-only", "verdict": "C - change nothing; the tone audit stays report-only."}]},
{"vid": "V-75", "card": "paint-ceiling-card-75", "status": "signed",
      "signed": "VERDICT 2026-12-08 (OpenCode click): B - widen the rule's domain: bright-headed filmed fish are no longer judged by contrast ratio (the E1 posture, extended by tonight's eye-size finding) - clear these eyes by a tank-scale look plus pupil contrast; the ratio law still binds wherever the eye is large enough in the cell for the bar to be reachable.",
 "title": "The painted eye cannot pass the eye law at sprite size - repaint, re-domain, or accept?",
 "short": "The signed paint landed on the fish and still reads 0.95 against a law at 1.35. A white-hot "
          "calibration paint survives the 3D-to-sprite projection at ~13 luma of a needed 31. Three "
          "bright-headed fish sit at 0.85-0.95 on the shipped sheets. Repaint the face, widen the law's "
          "domain, or hold.",
 "stories": ["FISH-ART-08", "FISH-ART-10"], "unblocks": [],
 "options": [
   {"label": "A anatomical repaint", "verdict": "A - anatomical repaint: give the face a pale marking that covers area, not just amplitude, then re-film and re-measure."},
   {"label": "B widen the rule", "verdict": "B - widen the rule's domain: stop judging bright-headed filmed fish by contrast ratio; clear these eyes by a tank-scale look plus pupil contrast."},
   {"label": "C hold", "verdict": "C - hold: the ship stays, the check stays red on these three, and the call waits for a bigger-cell route."}]},
    {"vid": "V-70", "card": "ceiling-hue-tonemap-70", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - pre-compensate the authored ceiling so the shipped frame lands on violet: uTop 0x8630f0 (measured 274.8 deg against the authored 273.4), then re-run pilot/ceiling_hue_probe.py as the check",
     "title": "The ceiling renders mauve, not the authored violet",
     "short": "The rig authors hue 273.4, saturation 0.800. The shipped frame's top band reads hue 282.8 and "
              "saturation 0.599. Switching the tone map off returns hue to 269.9, so the tone map is +12.9 degrees "
              "of that, and 0.137 of the 0.201 saturation loss happens before it. Also: my eye's 'diagonal line' "
              "up there measures 0 candidate straight edges in rows 0..200 of six frames.",
     "ask": "WHAT YOU ARE BEING ASKED: what to do with the ceiling colour.\n"
            "A. Pre-compensate it. Measured candidate: 0x8630f0 renders at hue 274.8, 1.4 degrees off the authored "
            "violet. That is a light-rig edit, so it waits for your word and then re-shoots the witness frames.\n"
            "B. Keep the shipped mauve. The signed PSYCHE pass asked for an alien tint, and the tone map is doing "
            "most of the hue work, so this is a look, not a leak.\n"
            "C. Record it and move on.\n"
            "WHAT IS AT STAKE: the hue is 9.4 degrees from what was authored, but the saturation is 0.599 against "
            "0.800. Most of that paleness arrives before the tone map, in the gradient and the painted shafts, so a "
            "uniform edit fixes the colour name and not the strength. Nothing here is broken geometry: the line "
            "audit finds 0 candidate straight edges in the top 200 rows of all six frames.\n"
            "WHAT I DID NOT DO: no file edited, nothing promoted, wired or deployed. The sweep ran in the live "
            "page and the shipped uniform came back at 0.0 luma.",
     "stories": ["WITNESS", "PSYCHE", "LIVING LIGHT"],
     "unblocks": ["a call on the ceiling colour", "a measured line on the light rig's tone map"],
     "created": "2026-12-06"},
    {"vid": "V-69", "card": "fish-shadow-depth-69", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): B - soften the shadow light toward intensity 0.40 (ladder target 10.8% mean depth at 2.42% coverage, the 2026 figure), then re-witness the shadow list",
     "title": "Shadows are twice as dark as the notes say",
     "short": "Re-measuring a 2026-11-08 hand number: shadows cover 2.62% of the poster frame, matching the claim, "
              "but the mean depth is 23.3% against the 9.5% on the witness list. Geometry is fine: 18 of 18 fish "
              "shadows land within 0.6 px of where the light puts them.",
     "ask": "WHAT YOU ARE BEING ASKED: whether today's shadow depth is the look you want.\n"
            "A. Keep it, and I rewrite the claim to the measured numbers, dated, with the probe named.\n"
            "B. Soften the light. Measured ladder on the same reference: 0.85 ships 23.3%, 0.70 gives 18.9%, 0.55 "
            "gives 14.7%, and 0.40 gives 10.8% at 2.42% coverage, which is the 2026 depth. That changes the light "
            "rig, so it waits for your word and then re-shoots the frames.\n"
            "C. Record it and move on.\n"
            "WHAT IS AT STAKE: the depth was raised deliberately once, from 0.5 to 0.85, to make shadows visible at "
            "all. It has drifted again since, silently, along with the sand and the reef under it. The eye on the "
            "shipped frame does not call it broken; it simply is not the number we have been quoting.\n"
            "WHAT I DID NOT DO: no file edited, nothing promoted, wired or deployed. The ladder ran in the live "
            "page and the shipped value was restored, control 0.000 luma.",
     "stories": ["WITNESS", "LIVING LIGHT", "LAW INSTRUMENTS"],
     "unblocks": ["a re-runnable shadow-depth check", "an honest shadow number in the witness list"],
     "created": "2026-12-06"},
    {"vid": "V-68", "card": "far-reef-sheet-edge-68", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - widen the far reef layer 120 -> 140 (the first width with room; 0 sheet edges end in frame across 8 traced cameras) and re-shoot the witness frames",
     "title": "A faint far sheet still ends inside one frame",
     "short": "I asked the live scene what flat sheets it holds. Three. In the off-corner view the distant "
              "reef layer's right edge stops inside the picture after 266 px, 50 px deep. Priced against the "
              "same frame without the sheet, that edge dips 0.273 luma, under the 0.33 an ordinary column "
              "steps by itself, so nothing but the geometry knows. Sweeping widths: 130 only reaches the "
              "border, 140 clears it by 49 px.",
     "ask": "WHAT YOU ARE BEING ASKED: whether to close a plane edge you cannot currently see.\n"
            "A. Widen that layer from 120 to 140, the number the file already uses for its other background "
            "layer, and re-shoot the witness frames. Measured cost: 0.485 luma average, 7.85 at the 99th "
            "percentile, over 149,662 of the frame's 1,024,000 pixels. Measured benefit: the side edge moves "
            "from 50 px inside the picture to 49 px outside it, and 140 is the swept number with real room - "
            "130 lands on the border.\n"
            "B. Keep the width as it is, and keep the new scene trace as a report-only check that will say "
            "so if the seam ever grows.\n"
            "C. Record it and move on.\n"
            "WHAT IS AT STAKE: the rule is that no decorative plane edge may end inside the frame, because "
            "the eye always finds the line. Today the line is a dip of 0.273 luma, and an ordinary column of "
            "the same picture steps 0.33 with no sheet in it, so the eye does not find it. It would read the "
            "moment the sheet gets stronger or the camera gets closer.\n"
            "WHAT I DID NOT DO: no file edited, nothing promoted, wired or deployed. The widening in the "
            "evidence was done in the live page only.",
     "stories": ["WITNESS", "REEF-05", "LAW INSTRUMENTS"],
     "unblocks": ["a re-runnable plane-edge law check", "the line-free-frame witness item"],
     "created": "2026-12-05"},
    {"vid": "V-66", "card": "sea-fan-speckle-66", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - give the far sea fans a lighter model matched to their apparent size, landing in the same re-witness pass as V-68 and V-69",
     "title": "The reef's sea fan breaks up into speckles at poster distance",
     "short": "The fan 65 units back covers 57x56 px and carries 71,998 faces, about 22 in every pixel. "
              "Hiding the scan fans takes the speckle with them. Hiding the snow moved one pixel.",
     "ask": "WHAT YOU ARE BEING ASKED: what to do with the far sea fans.\n"
            "A. Give them a lighter model, so the fan keeps its shape when it is small. New art, then the "
            "reef gates again. Recommended if you want the poster frame clean.\n"
            "B. Move the fans nearer, where the shape already survives. Placement only, no new art.\n"
            "C. Keep as it is. At TV size the fan is a speck, and the panel shows the honest crop.\n"
            "WHAT IS AT STAKE: measured 2026-12-05, the fan at 65.0 units covers 57x56 px with 71,998 "
            "faces, about 22 faces per pixel. Hiding the scan fans changes 390 px of the suspect box, "
            "peak 139 luma. Hiding all 420 snow motes changed 1 px, so the snow is cleared.\n"
            "WHAT I DID NOT DO: no art, placement, manifest, gate or shipped byte was touched.",
     "stories": ["WITNESS", "REEF-03", "fan_med"],
     "unblocks": ["a speckle-free poster frame", "whether the reef scans need a lighter far level at all"],
     "created": "2026-12-05"},
    {"vid": "V-67", "card": "fish-face-density-67", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - wire pilot/reef_screen_density.py as a report-only check_all suite stage",
     "title": "The tank draws a near-million-face fish at 89 pixels wide",
     "short": "No check counts how thick the art is per pixel. The live page now does: the densest fish "
              "runs 402 faces per square pixel, and three fish models hold 993,280 faces each.",
     "ask": "WHAT YOU ARE BEING ASKED: whether the density census becomes a suite stage.\n"
            "A. Wire it as report-only. It prints faces per pixel and cannot fail a build. Recommended.\n"
            "B. Wire it with a hard limit, so a heavy model reddens the suite. We agree the number first.\n"
            "C. Leave it as a tool. I run it when a witness pass asks.\n"
            "WHAT IS AT STAKE: the scene renders 29,165,580 faces, and nothing counts what reaches the "
            "screen. That is how a 71,998-face fan ended up 57 px wide without anyone being told.\n"
            "WHAT I DID NOT DO: no stage added, no gate moved, and no model simplified.",
     "stories": ["WITNESS", "REEF-05", "STUDIO COST"],
     "unblocks": ["a measured density guard", "studio render-cost work"],
     "created": "2026-12-05"},
    {"vid": "V-65", "card": "pale-four-not-cutout-bakes-65", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - paint the eye into the GLB skin (the real 3d-film source) of one pale fish, the convict tang raycast-named in the production poster frame; re-film candidate through fish_gate + legend gate before any promotion word",
     "title": "The four pale fish do not ship from the file V-60 named",
     "short": "V-60 said paint the cutout and re-bake. I baked each cutout with no paint and "
              "compared it with the shipped art. Zero of twelve cells matched on all four. "
              "Three of them are film fish, so their eye lives on the skin instead.",
     "ask": "WHAT YOU ARE BEING ASKED: where the pale-fish eye gets painted.\n"
            "A. Paint the eye on the GLB skin for one film species, then film a new round. "
            "That is the route those fish already ship by. Recommended.\n"
            "B. Wait for the V-64 route answer first, since the sergeant has that same fault.\n"
            "C. Record the finding and stop; the pale eyes stay as they ship.\n"
            "WHAT IS AT STAKE: V-60 choice B named the cutout. Measured 2026-12-05, no pale "
            "sheet is a bake of its cutout: zero cells of twelve match on any of the four, and "
            "three of them are filmed from a model. Painting the cutout would change nothing "
            "that ships.\n"
            "WHAT THE TEST CAN STILL DO: on a fish that does ship from a cutout, the same "
            "comparison returned four identical cells out of twelve, so a zero is a real "
            "difference.\n"
            "WHAT I DID NOT DO: nothing painted, promoted or deployed, and no gate moved.",
     "stories": ["FISH-ART-10", "EYE ART", "V-60"],
     "unblocks": ["a paintable file for the three film species",
                  "whether the 2D fleet can be rebuilt from tracked inputs at all"],
     "created": "2026-12-05"},
    {"vid": "V-64", "card": "ring-or-route-64", "status": "signed",
      "signed": "VERDICT 2026-12-07 (OpenCode click): A - paint the periocular ring into the flat-render source art the garibaldi actually ships from (the V-61 word on the correct input); re-bake and pass fish_gate + legend gate before any promotion word",
     "title": "An unpainted re-bake already has the ring V-61 asked for, on a different fish",
     "short": "I built the eye paint V-61 signed, then measured a control with no paint. That control "
              "already clears the quoted figure. So the shipped fish and the file I painted are not the "
              "same fish. Paint the real source, change the route, or stop",
     "ask": "WHAT YOU ARE BEING ASKED: where the eye ring should actually be painted.\n"
            "A. Let me paint the flat-render source art, the one the shipped sheet really comes from. Same "
            "intent as V-61 choice A, moved onto the file that ships. Recommended.\n"
            "B. Change this fish's route: ship a bake of the cutout. The ring comes free, and the fish "
            "changes too, so it is your word and not mine.\n"
            "C. Stop here, and let the measurement stand as the record. The shipped eye stays as it is.\n"
            "WHAT IS AT STAKE: V-61 choice A assumes the keyed cutout is the shipped sheet's source. It "
            "is not. Measured again 2026-12-06, an unpainted bake of that cutout agrees with the shipped "
            "sheet in none of its twelve frames. Each frame's silhouette differs by 622 to 905 pixels out "
            "of about 4,595, and the bake reads 25 to 31 luma darker. So the signed instruction would "
            "replace the shipped fish, not heal its eye.\n"
            "WHAT I DID NOT DO: nothing promoted, no shipped byte touched, no gate changed. I stopped at "
            "two bake attempts, per the correction-loop cap, instead of hunting for the argument that "
            "reproduces the shipped fish.",
     "stories": ["FISH-ART-08", "FISH-ART-10"],
     "unblocks": ["where the garibaldi eye ring can be painted without changing the fish",
                  "whether the flat-render-2d sheets are reproducible from tracked inputs at all"],
     "created": "2026-12-05"},
    {"vid": "V-63", "card": "build-47-two-bytes-63", "status": "signed",
      "signed": "VERDICT 2026-12-05 (OpenCode click): A - BUMP THE LABEL TO 48, DEPLOY NOTHING: manifest build_version 47 -> 48; the television keeps the 47 accepted with V-51 and the running soak keeps the hours it has already recorded. Chosen in the 2026-12-05 queue walk, executed the same round.",
     "title": "Two builds answer to 47: the one on the TV, and the one the suite packs",
     "short": "A file changed after we shipped 47, and the version number did not move. "
              "The television runs 13,534,813 bytes; a pack from today is 13,535,208. One "
              "file differs, both say 47. Bump to 48, deploy, or record it",
     "ask": "WHAT YOU ARE BEING ASKED: what the number 47 should mean from now on.\n"
            "A. Bump `manifest` to 48 and deploy nothing. The pack the suite builds gets its own "
            "name; the television keeps the 47 you accepted with V-51, and the soak keeps the hours "
            "it has already recorded. Recommended.\n"
            "B. Bump to 48 and deploy. The new status line reaches the television, and the "
            "running session restarts, so the soak clock in ROKU-03 goes back to zero.\n"
            "C. Record only. 47 keeps two meanings, and every later note about it needs a hash.\n"
            "WHAT IS AT STAKE: a build number is a promise about bytes, and this one is broken "
            "today. Nothing moved on its own: I have bumped nothing and deployed nothing.\n"
            "HOW TO SEE IT: run `.venv/bin/python tools/verify_deploy.py` from the repo root. It "
            "prints the two identities and ends `FAIL: PACKAGE IDENTITY MISMATCH`, which is the "
            "tool being correct.",
     "unblocks": ["whether the ROKU-03 soak and the REL-07 release candidate describe one build or two",
                  "a clean identity for the next deploy word, instead of a number that means two things"],
     "stories": ["REL-07", "ROKU-03", "V-51", "V-45"]},
    {"vid": "V-62", "card": "anchor-guard-yes-or-no-62", "status": "signed",
      "signed": "VERDICT 2026-12-05 (OpenCode click): YES - WIRE IT INTO THE QUICK STAGES, BLOCKING EVERY RUN: (\"eye-anchor-record\", [PY, \"tools/webgl/pilot/eye_anchor_record_check.py\", \"--selftest\"], 60), measured 0.10 s slowest of five. Chosen in the 2026-12-05 queue walk, executed the same round.",
     "title": "One line would guard your eye anchor in the suite, and it is not there yet",
     "short": "You named the yellow-tang eye, it is recorded, and a checker proves it works. Nothing runs "
              "that checker. One line wires it, and it costs 0.1 seconds. Yes / no",
     "ask": "WHAT YOU ARE BEING ASKED: does the test suite run the checker for your anchor.\n"
            "Yes. The stage `eye-anchor-record` is added to `tools/check_all.py` exactly as written on the "
            "card, running the checker and its planted fakes on every suite run. Measured at 0.1 seconds, "
            "and it moves no art, no threshold and no pixel.\n"
            "No. The check stays a hand command, and the record says you chose that.\n"
            "WHAT IS AT STAKE: art changes under records. Today, if the shipped strip is re-cut and your "
            "marked pixel stops sitting on the pupil, only a hand run would notice.\n"
            "HOW TO SEE IT: run `.venv/bin/python tools/webgl/pilot/eye_anchor_record_check.py` from the "
            "repo root (plain `python3` has no imaging library here) and it prints the "
            "pixel, its brightness, and the cell floor it sits on, from the bytes on disk.",
     "unblocks": ["whether the fleet suite holds your one human-verified anchor, or it stays a hand run",
                  "what a second anchor is worth: the guard only pays for more anchors once it runs"],
     "stories": ["EYE ART", "FISH-ART-10", "V-53", "V-58"]},
    {"vid": "V-61", "card": "where-the-ring-goes-61", "status": "signed",
      "signed": "VERDICT 2026-12-05 (OpenCode click): A - THICKEN THE RING IN THE KEYED CUTOUT AND RE-BAKE, GARIBALDI FIRST: the bake reads the cutout, not the 3D skin, and the measured full band leaves 22 pixels at the eye where 2 ship today. The mandarin's two-colour mark is hand work and comes as its own look. Candidate passes fish_gate and the legend gate before any promotion word. Chosen in the 2026-12-05 queue walk.",
     "title": "The ring is painted, and the shake-down leaves 2 of its 353 pixels at the eye",
     "short": "Your V-56 answer rests on a number I got wrong, and on a file the bake never reads. "
              "Measured with the right colour: the ring is in the art, and the shrink keeps 2 of 353 "
              "pixels at the eye. A thicken and re-bake, B film it, C record the limit. A / B / C",
     "ask": "WHAT YOU ARE BEING ASKED: which file gets the paint, now that the old answer named the "
            "wrong one.\n"
            "A. Thicken the ring in the keyed cutout, the file the bake really reads, at the measured "
            "spec. A solid band leaves 22 pixels at frame size; the shipped frame holds 2. Garibaldi "
            "first, because it is the one I can count.\n"
            "B. Film the head-on frames from the model. I ran it on four fish with the head tilt fault off: "
            "no pupil in any film, so it settles neither card now.\n"
            "C. Record the limit and close the lane. Ten luma over the head is what ships today, and "
            "that is a real ring, only faint.\n"
            "WHAT I GOT WRONG: I said the 3D skin held 593 pixels of the eye colour, densest on a fin "
            "edge. That colour came off the shipped frame, so it was paint mixed with lamp light. With "
            "the colour read off the cutout, that same skin holds 265 pixels at its pupil and 1,040 "
            "across the sheet. And the bake does not read that skin, so painting it could never have "
            "reached the frame.\n"
            "WHAT MAKES IT SAFE TO SAY NO: the lane is report-only until you pick. No asset has moved, "
            "and nothing ships on my word.\n"
            "HOW TO SEE IT: one sheet, both fish, every stage. The counted pixels are painted magenta "
            "on the crop, so you can check each pick with your own eyes.\n"
            "YOUR CALL: A / B / C, or A on the garibaldi alone.",
     "unblocks": ["the V-56 art word, which cannot be executed as signed",
                  "which file the periocular fix belongs in, and so whether a re-bake can help at all"],
     "stories": ["EYE ART", "FISH-ART-10", "V-53", "V-56", "V-60"]},
    {"vid": "V-60", "card": "pale-no-eye-60", "status": "signed",
      "signed": "VERDICT 2026-12-05 (OpenCode click): B - PAINT AN EYE IN, ONE SPECIES FIRST: road A is measured dead on all four pale fish, each failing for its own separate reason, so filming cannot supply an eye. One species painted in its cutout and re-baked first, then fish_gate, the legend gate and a human look before promotion. Chosen in the 2026-12-05 queue walk.",
     "title": "Three pale fish ship without an eye. Filming was tried, so: paint it or record it",
     "short": "Measured on all four fish, camera straight in front: no pupil in any film. "
              "Road A is out. B paints an eye in, C records that they ship without one. "
              "B / C",
     "ask": "WHAT YOU ARE BEING ASKED: how do we put an eye back on three pale fish?\n"
            "Three roads. A films the head-on frames from the 3D model, with a camera. B paints an eye in "
            "by hand, which is the road you already picked for the garibaldi and the mandarin. C leaves "
            "the art alone. It writes down, plainly, that these species ship without an eye, so the "
            "checker stops handing out a score for one.\n"
            "WHAT I MEASURED: our own source render has the eye, on all four. Every one. Each pupil is "
            "dark, and the band around it runs 10 to 49 times brighter than the pupil. Ship that same "
            "fish, and the spot is a stripe, 3 to 5 by 6.5 to 10 native pixels of face marking. One "
            "pixel, in fact, is all the yellow tang keeps.\n"
            "WHY DOING IT OVER CANNOT WORK: the head-on frame is only a warp of one side view, and a side "
            "view never shows us an eye that faces us. The stripe crosses. The pupil drops. Every run of "
            "the same drawing repeats the same loss.\n"
            "WHY I WOULD START WITH A: you already said yes to filming the spotfin head-on from a model we "
            "own, so one run settles both cards. It tells us whether a front view carries an eye, and "
            "that is the risk too. The sergeant is the faceless fish you named, and a big front view of a "
            "thin model will show you just that. Then B is what is left.\n"
            "WHAT MAKES IT SAFE TO SAY NO: nothing ships on my word. Candidate first, gate and legend "
            "next, your eyes last.\n"
            "HOW TO SEE IT: the card links the four source eyes beside the four shipped frames, with the "
            "plain numbers under each pair.\n"
            "WHAT THE FILMS SAID: I ran road A on all four fish with the camera straight in "
            "front, and the head tilt fault switched off. No pupil in any of them. Each fish "
            "fails its own way: one odd pair of marks, one pair of tall stripes, one matched "
            "pair that sits on fin tips. Road A is out, so this is now a choice between "
            "painting and recording.\n"
            "HOW TO SEE IT: the sheet draws a box on every mark my counter counted, on the "
            "fish, beside its own side view.\n"
            "YOUR CALL: B or C, for all four or one at a time.",
     "unblocks": ["whether the pale head-on frames get eyes at all, and by which route",
                  "the six OUT-OF-RANGE eye rows that are art losses rather than instrument gaps"],
     "stories": ["EYE ART", "V-53", "V-54"]},
    {"vid": "V-59", "card": "picker-answer-59", "status": "signed",
      "signed": "VERDICT 2026-12-04 (OpenCode click): A - ACCEPTED: yes, Aquarium was picked in Settings > Theme > Screensavers. Builds 46 and 47 are therefore IN USE on .158, not merely installed; SET-01 closes on this word, and the V-46 on-panel looks inherit that standing. The unassisted-start listener stays as a free cross-check for future deploys.",
     "title": "The aquarium is running as your screen saver, and nothing on the network can say you chose it",
     "short": "The install check asks every time whether Aquarium is picked in the menu, and that ask has "
              "gone unanswered over two installs. Measured tonight: the set names the saver that is "
              "running and never the one that was chosen. A / B / C",
     "ask": "WHAT YOU ARE BEING ASKED: did you pick Aquarium under Settings, Theme, Screensavers? A says "
            "yes, and builds 46 and 47 become in use rather than merely installed. B says you only ever "
            "saw it from the installing page, or never looked, and the row stays open with a listener "
            "waiting for the set to start it on its own after the next install. C says you will look now "
            "and tell me what the menu shows.\n"
            "WHY I CANNOT ANSWER IT MYSELF: measured at 02:45 against the television. The active-app door "
            "names the running saver, with our build number in it. The apps door does not list screen "
            "savers at all. Device-info has one screen-saver word and it is about phones. A fourth door is "
            "not there on this build. So the line the install check prints is true, and I left it alone.\n"
            "WHAT IS ALREADY PROVEN: the saver is live, not a stored answer. Its 90-second listen gave 8 "
            "complete readings and no broken lines, on the same run that has been going since the evening - "
            "27.8 hours of counted uptime, 27.1 hours past our first saved reading.\n"
            "WHAT MAKES IT SAFE TO SAY NO: a B answer costs nothing, and it stops me calling an install in "
            "use on borrowed confidence. Nothing ships on either answer.\n"
            "YOUR CALL: A / B / C.",
     "unblocks": ["whether builds 46 and 47 are in use or only installed, which the on-panel looks of V-46 "
                  "inherit",
                  "whether SET-01 can close on a listener instead of a person at the television"],
     "stories": ["SET-01", "V-48", "V-46"]},
    {"vid": "V-58", "card": "eye-fault-58", "status": "signed",
      "signed": "VERDICT 2026-12-04 (OpenCode click): A - RECORDED AS AN INSTRUMENT LIMIT. The puffer keeps its FAIL; the record now states the measured cause (an eye narrower than the width floor, not fused paint). No threshold, rule or pixel moves until the V-53 human-verified anchors land, per the E1 ruling that a pixel heuristic needs anchors before a fleet-wide verdict. The five striped passes are recorded as the same mechanism wearing a PASS.",
     "title": "The last eye failure is a blind spot in the check, not fused paint on the fish",
     "short": "The stripebelly puffer fails an eye test that blames its paint. Measured, its painted eye "
              "is one pixel wide and the test wants nearly four, so it can never pass. Ten fish pass this "
              "same test, and only five of them pass on the eye. A / B / C",
     "ask": "WHAT YOU ARE BEING ASKED: what to do with a test that cannot see the thing it is named "
            "after. A writes it up as a blind spot, and the puffer stays failed but explained. B pays for "
            "a bigger painted eye instead. C changes nothing and keeps the row as it reads now.\n"
            "WHY THE WORD IN THE LOG IS MISLEADING: the test prints 'fused band' whenever it finds fewer "
            "than two dark shapes wide enough to count. That is a count of shapes. It is not a look at the "
            "paint, and it prints the same words for fish whose paint is fine.\n"
            "WHAT I MEASURED: the painted eye is one pixel wide, two tall, on a head forty-six pixels "
            "across. The bar is nearly four pixels, set by the head rather than by the eye. I read every "
            "row, and the eye stayed short. The shape that did pass sits in front of the eye, on a body "
            "stripe. Across the fleet, ten records pass this test and only five pass on their own eye.\n"
            "WHAT MAKES IT SAFE TO SAY NO: nothing ships on this. No art, no threshold, and no verdict "
            "moved, so the puffer still fails exactly as it did. Saying no only leaves the wrong words in "
            "the log.\n"
            "WHY I DO NOT JUST FIX THE NUMBER: any new bar would set how many fish look approved, and we "
            "have eye anchors for two fish, not sixteen. That is the same trap we already ruled once.\n"
            "HOW TO SEE IT: the card links the panel, and the plain numbers beside it.\n"
            "YOUR CALL: A / B / C.",
     "unblocks": ["the FUSED-BAND row, the last shipped eye failure that is not a ring problem",
                  "whether a width test may keep grading striped fish before the V-53 anchors land"],
     "stories": ["FUSED-BAND", "EYE ART", "V-53", "V-56"]},
    {"vid": "V-57", "card": "reef-seam-57", "status": "signed",
      "signed": "VERDICT 2026-12-04 (OpenCode click): A - ACCEPTED: the built pair is the record. The fix is in shipped bytes and measured three independent ways (asset -10.1%, 0% with the code fix, model -25.0% against the photographed build-46 frame at -25.7%, and the blocking sim guard E6 measuring the same 64.0 -> 16.00 step), so no device photograph is owed and no dev-UI password enters the toolchain.",
     "title": "The reef seam is fixed and measured, but the after picture is built, not photographed",
     "short": "The dark line at the reef edge is gone in the code you are running now. I could not "
              "photograph it, so I built the before and after from our own files. It agrees with the "
              "one real photo we hold to half a point. A / B / C",
     "ask": "WHAT YOU ARE BEING ASKED: is a built pair enough to close REEF-07? A says yes, and the "
            "row closes on the numbers below. B gives me the screen-page password, and I send you a "
            "photograph of the same band off the running build. C waits for the next deploy and "
            "photographs it then.\n"
            "WHAT MAKES IT SAFE TO SAY NO: nothing here is shipped on the strength of this. The fix is "
            "already live, and a standing rule keeps the same strip gentle in every future art change. "
            "A refusal only keeps the picture question open.\n"
            "WHAT I MEASURED: the old line was a dip of 25.7 per cent in a real photo of build 46. My "
            "built rows say 25.0 per cent for the same pixels. The new art alone still leaves 10.1, and "
            "the code fix takes that to zero. The shipped file carries the change in all three copy "
            "places, and the device reports build 47 running now.\n"
            "WHY I COULD NOT PHOTOGRAPH IT: the screen page on the television asked for a password and "
            "refused ours. That is a decision about your device, not a bug I can work around.\n"
            "HOW TO SEE IT: the card links the panel, and the plain numbers beside it.\n"
            "YOUR CALL: A / B / C.",
     "unblocks": ["the REEF-07 row, the last open pixel question on the reef base",
                  "whether a device password is worth carrying in the toolchain"],
     "stories": ["REEF-07", "V-46"]},
    {"vid": "V-56", "card": "eye-ring-paint-56", "status": "signed",
      "signed": "VERDICT 2026-12-04 (OpenCode click): A - PAINT THE RING INTO THE SOURCE SKIN OF BOTH FISH AND RE-BAKE, so the ring survives on every frame. Art word given for garibaldi_damselfish and mandarin_fish: the measured cause is missing pigment, not a lost bake (593 eye-colour pixels in 2.7 million on the source skin, densest patch on a fin edge), so a re-bake alone is measured to change nothing. Both skins are ours, so this is an edit plus a provenance line. Candidate first: nothing is promoted until fish_gate.py and the legend gate pass and the human has looked. || PREMISE OVERTURNED THE SAME EVENING, BEFORE ANY PAINT MOVED (see V-61): the 593 px figure searched the GLB skin for the shipped sheet's shading colour, so it measured the wrong thing; and swim.py bakes tools/fish-photo/cut/<stem>.png, not the GLB skin, so painting the skin could never have reached the sheet. Re-measured with the bake input's own pigment, that skin holds 265 px of it at its pupil and 1,040 across the sheet, and the shipped cell is not ringless either (+10.0 luma over the head round the pupil for the garibaldi, +15.8 for the mandarin). The loss is the shake-down: 353 cutout pixels at the pupil become 2 in the shipped cell. The art word has to be re-given on the corrected diagnosis.",
     "title": "Two fish have no eye ring in the source art: paint it, re-bake, or wait",
     "short": "The three eye failures are three different things. The garibaldi's bright marking is "
              "one pixel, and its 3D skin has no ring either. The mandarin's is a stripe. The "
              "puffer's ring passes. A / B / C",
     "ask": "WHAT YOU ARE BEING ASKED: one letter, for the two fish whose periocular paint is "
            "genuinely thin. A paints the ring into the source skin, then re-bakes, and shows you "
            "the frames before anything is promoted. B re-bakes the head-on frames from the models "
            "we own and re-measures. The skin test says B changes nothing, which is why it is not my "
            "pick. C leaves both open until the pale-eye answers in V-53 land.\n"
            "WHAT MAKES IT SAFE TO SAY NO: nothing ships either way. These two fish keep the art they "
            "have, and the eye rule keeps reporting them exactly as it does today.\n"
            "WHAT I MEASURED: garibaldi, 30 lit pixels of 320, all from one painted pixel; its skin "
            "holds 593 pixels of that colour out of 2.7 million, and the densest patch is a fin edge. "
            "The live animal's ring covers 357 of 360 degrees. Mandarin, 84 lit of 456, over 71 "
            "degrees. Puffer, the ring rung passes at 0.365 and a different test fails.\n"
            "HOW TO SEE IT: the card links the sheet beside the live photo for each fish, plus the "
            "crop of the skin where the ring should be.\n"
            "YOUR CALL: A / B / C, or a pair.",
     "unblocks": ["the last two art-lane eye failures in the FISH-ART-10 fleet round",
                  "whether a skin repaint or a film run is the next art task"],
     "stories": ["FISH-ART-10"]},
    {"vid": "V-55", "card": "tv-looks-55", "status": "signed",
      "signed": "VERDICT 2026-12-04 (OpenCode click): YES ON ALL THREE, confirmed by the human in this session. (1) The horizontal line across the middle is gone and the middle reads clean - the reef seam, now independently closed as measured under V-57. (2) Fish tipping up and down, the turns, the plant sway and the reef base all look right on the panel - this is the on-screen witness V-46 has owed since 2026-12-02, and it lands as the human's own words about the deployed device, not a simulation. (3) Aquarium is listed and picked under Settings > Themes > Screen savers, which is V-59, signed A the same evening. Records that ran: FISH-MOVE-02/03/07/08, REEF-08, REEF-06e behaviour lanes, now witnessed on hardware.",
     "title": "Confirm three on-screen looks on build 0.25.47 that slot B relayed",
     "short": "A second session reports you looked at the television and cleared the reef line, the "
              "motion, and the screensaver entry. None of it is recorded as your word until you say "
              "so here. Reply yes, or name the one that is wrong.",
     "ask": "WHAT YOU ARE BEING ASKED: confirm or correct three on-screen looks on build 0.25.47, "
            "relayed by slot B on 2026-12-03. One, the dark line across the middle of the tank is "
            "gone. Two, the motion reads right: pitch, turns, plant sway, reef base. Three, Aquarium "
            "is listed and selected under Settings, then Themes, then Screen savers.\n"
            "WHY IT IS STILL OPEN: I was editing the eye rules when that walk happened, so I have "
            "the relay but not the words. A verdict I only half heard is not a verdict.\n"
            "WHAT IT CLOSES: the on-screen look VERIFY-46 owed, the reef seam question, and the "
            "screensaver entry check from the install.\n"
            "YOUR CALL: yes, or name the number that is not right.",
     "unblocks": ["the on-screen half of V-46, which needs your eyes and nobody else's",
                  "the reef seam line, and the screensaver entry check from the build 47 install"],
     "stories": ["REEF-07", "FISH-MOVE-05", "ROKU-01"]},
    {"vid": "V-54", "card": "no-face-three-54", "status": "signed",
      "signed": "VERDICT 2026-12-04 (OpenCode click): A + C - FILM THE SPOTFIN, AND RECORD THE OTHER TWO AS NOT JUDGEABLE. A: re-film the spotfin head-on frames from the GLB we own (one model, measured: spotfin.glb and spotfin_v24.glb are byte-identical, md5 1e18e433, so the card's 'two models' was one model counted twice), candidate first - the human sees the frames before anything is promoted, and fish_gate.py plus the legend gate run before promotion. C: clown_wrasse and pyramid_butterfly are recorded as not judgeable, with the reason printed every run, because no 3D model exists for either anywhere in this tree and inventing a face is the wrong-fish failure the gates exist to catch. B stays on the shelf until a real front-view photo turns up. No runtime change: all three are turned short, so the narrow cell is never drawn on the television.",
     "title": "Three fish have no front view: film the one we can, and name the other two",
     "short": "V-52 option C measured out. Two of the three fish have no 3D model at all, so their "
              "narrow frame is a squeezed profile with no face in it. The spotfin is the one fish we "
              "can film for real. A / B / C",
     "ask": "WHAT YOU ARE BEING ASKED: one letter. A films the spotfin from a model we already own "
            "and shows you the frame before anything is promoted. B buys a front-view photo of the "
            "clown wrasse and the pyramid butterfly, which is new art. C records all three as not "
            "judgeable, with the reason printed every run. Any pair works, like A and C.\n"
            "WHAT MAKES IT SAFE TO SAY NO: the runtime turns these three fish short, so the narrow "
            "frame never reaches your television. Nothing about the tank on the wall changes while "
            "this waits.\n"
            "WHAT I MEASURED: cell 4 is 28, 22 and 21 px against first cells of 131, 101 and 96, "
            "taken from the shipped sheets. No 3D model exists for two of them. The plan file cites "
            "every command, so you can re-run the whole thing.\n"
            "YOUR CALL: A / B / C, or a pair.",
     "unblocks": ["the last three of the nine fish with no eye verdict",
                  "whether a spotfin turn2 re-film enters the art lane at all"],
     "stories": ["FISH-ART-10", "FISH-MOVE-07"]},
    {"vid": "V-53", "card": "where-is-the-eye-53", "status": "signed",
      "signed": "VERDICT 2026-12-04 (human, queue walk): the four are not one case. The convict tang and "
     "the humuhumu show no eye because a dark stripe runs across the eye area and does not come through "
     "the bake; the Hawaiian sergeant model may itself be bad (no eyes, not much of a face); the yellow "
     "tang is being correctly targeted with a real eye. Recorded as an anchor for the yellow tang only. "
     "Measured after the answer: all four source renders DO carry an eye (pupil with a band 10 to 49x "
     "brighter), and the shipped head-on cell does not, so the loss is in the side-view warp, not in the "
     "paint - which moves the other three to V-60 as an art-route decision. The card's own claim that "
     "the yellow tang's circle sat on blank skin is corrected: the darkest opaque pixel at that disc is "
     "2.7 against a head mean of 150.7, so it sits on a pupil. And the yellow tang is a measured law gap, "
     "not a defect: the rule's disc is 0.67 native px in radius and its band reaches 1.33, inside an eye "
     "3.84 native px across, so it asks an iris to be as bright as skin. No threshold, rule or byte moves.",
     "title": "Four pale fish: tell me which square holds the eye",
     "short": "V-52 option A needs eye positions a person has verified. Open the picker sheet and "
              "answer once per fish: \"as marked\", or a square name like C2. Four words unblock the "
              "floor re-derivation, and no art changes for them.",
     "ask": "WHAT YOU ARE BEING ASKED: one short answer per fish, in this order: humuhumu, Hawaiian "
            "sergeant, convict tang, yellow tang. Say \"as marked\" if the red circle sits on the dark "
            "pupil. If it does not, name the square that holds the pupil, like C2.\n"
            "WHAT TO LOOK FOR: the dark pupil only. Do not follow the pale ring, and do not follow the "
            "bright band above the eye. On the yellow tang the circle sits in blank skin between two "
            "dark marks, so that panel is a fresh answer, not a yes or no.\n"
            "WHY IT HAS TO BE YOU: the ring test is set from head brightness, so a pale head is asked "
            "for a near-white band it can never reach. On the judged frame the yellow tang head reads "
            "150.7 and the rule asks 203.4 of 255, with no spot it may measure at all. Your eye "
            "positions are the anchors the replacement floor is tested against, which is the rule you "
            "set after the 15-of-21 false count.\n"
            "WHAT I DO NEXT: the square says where to look, and I take the exact point from the darkest "
            "shape inside it. I print that point back to you before any rule is scored against it.\n"
            "YOUR CALL: four answers, one word each.",
     "unblocks": ["re-deriving the head-relative ring floor against human-verified anchors",
                  "closing the six OUT-OF-RANGE eye verdicts as instrument gaps rather than art"],
     "stories": ["FISH-ART-10"]},
    {"vid": "V-52", "card": "unseeable-eyes-52", "status": "signed",
      "signed": "VERDICT 2026-12-03 (OpenCode click): A NOW, THEN C. First make the ring rule measurable for pale heads, using eye positions the human verifies on the two fish nearest the limit (humuhumu 121.7, hawaiian_sergeant 125.5). Then do the turn-path sheet work so the three NO FACE fish get a head-on frame at all. The six are treated as an instrument gap, not art, and the 3 real defects stay open.",
     "title": "Nine fish carry no eye verdict at all. Measured now, six have eyes the checker cannot "
              "see, and three have no head-on frame to judge.",
     "short": "The ring test is set from head brightness, so a pale fish cannot pass it. The yellow "
              "tang's head reads 150.7, so the rule wants a band of 203.4 of 255, and it never finds a spot "
              "it may measure. On humuhumu the same test returns 96 passes in the judged frame and 378 in "
              "another. Six bright-head fish look like "
              "an instrument gap, not art. The three no-face sheets have no frontal frame, only "
              "slivers 21 to 28 px wide. One trap caught first: the clown wrasse passes on its tail, so "
              "the report now grades only frames it may judge. Fund the checker, accept them "
              "unjudged, or fix the turn path -> A / B / C",
     "unblocks": ["the true size of the eye art lane beyond the 3 confirmed defects",
                  "whether the six pale-head species need art at all or only a measurable rule"],
     "stories": ["FISH-ART-10"]},
    {"vid": "V-51", "card": "deploy-47-51", "status": "signed",
      "signed": "VERDICT 2026-12-03 (OpenCode click): ACCEPT BUILD 47 AS COVERED BY THE BUILD-46 WORD. Installs are unblocked, and the V-46 on-screen look is judged on 0.25.47.",
     "title": "Slot B put build 47 on `.158` at 22:50, and that is what the TV is running now. The "
      "only deploy word on file (VERIFY-45) covers build 46. So tonight's on-screen look would judge "
      "bytes nobody signed.",
     "short": "The device answers version 0.25.47 after two installs in ten minutes. The 22:5x "
      "install from A was md5 b30e9f01…, which this round measured to be build 47's bytes, not 46's. "
      "Accept 47 as covered, roll back to what were said to be the 46 bytes, or hold the device and "
      "the V-46 on-screen look -> A / B / C",
     "unblocks": ["the V-46 on-screen witness, which needs to know which build it is about",
                  "whether the shared-device rule needs writing into coord README §7"],
     "stories": ["ROKU-01", "REL-01"]},
    {"vid": "V-50", "card": "halo-rule-50", "status": "signed",
      "signed": "VERDICT 2026-12-03 (OpenCode click): SHIP THE STRICT RULE: RING_BG_MAX 0.00, the whole halo on the fish. AND IT MUST NOT PRINT A FAKE DEFECT. When the only remaining spot is plain body, the report prints NO_LEGAL_SPOT, not FAIL. So green chromis becomes a fish to look at, not a fish to paint, and the 3 real art defects stand.",
     "title": "The eye rule that shipped is weaker than the rule you gave. Both are measured on the "
      "same 21 head-on fish, and 3 fail either way. The strict one cancels your cleared verdict on "
      "green chromis.",
     "short": "The shipped rule wants half the halo on the fish (RING_BG_MAX 0.50), and gives 3 "
      "fails. Yours wants all of it (0.00), and gives 4. The extra fish is green_chromis, which you "
      "cleared. Its arc falls from 0.355 to 0.0, because the strict rule moves the spot onto plain "
      "body. Keep the shipped rule, ship yours, or treat green_chromis as an open art question -> "
      "A / B / C",
     "unblocks": ["the eye lane's remaining art work (the 3 real defects get their tickets)",
                  "whether green_chromis needs new art or a false-alarm note in the law file"],
     "stories": ["FISH-ART-10"]},
     {"vid": "V-45", "card": "deploy-identity-45", "status": "signed",
     "signed": "VERDICT 2026-12-02 (human, queue walk): BUMP TO 46, THEN DEPLOY. Set `build_version` 45 to 46 so the label matches the bytes being signed, rebuild, re-run the deploy gate, then load <ROKU_DEV_IP> and witness it. That is the deploy word for that device only. VERIFY-45 CLOSED.",
     "title": "Deploy 45 as-is or re-label 46 first: the staged zip is b3422c4e (0.25.45) and "
      "contains B's merged 8-file runtime batch, not the 5ed73bc5 bytes you last gated; "
      "defaults byte-identical, suite 38/0 deploy + 47/0 full, living-room .158 is "
      "dev-enabled with a stored password",
     "short": "build 45's LABEL now covers different BYTES: md5 b3422c4e vs the 5ed73bc5 you "
      "authorised, +820/-135 across 8 runtime .brs files. Defaults are byte-identical, 0 art "
      "and 0 studio JS changed, deploy gate 38/0 and full 47/0, .158 dev-enabled with the "
      "password on file -> deploy 45 now / bump to 46 then deploy / hold",
     "unblocks": ["v0.25.4x on the device (recorded on TV is still 43)", "the eye lane's next witness (needs the device for on-screen reading)"],
     "stories": ["ROKU-01", "REL-01"]},
    {"vid": "V-46", "card": "merge-motion-witness-46", "status": "signed",
     "signed": "VERDICT 2026-12-02 (human, queue walk): SIM EVIDENCE ACCEPTED, WITNESS ON THE DEVICE. The law suites and their negative controls stand as proof of behaviour. The visual verdict is taken on the deployed Roku: a banked turn must read as banking, plant sway must not strobe at the runtime frame rate, and the reef-base pockets must read on a real panel. The frames come back here. VERIFY-46 CLOSED.",
     "title": "Slot B's motion + reef lanes are sim-proven and visually unwitnessed (0 image "
      "artifacts in 5,750 lines) - what proof before the TV: law suites, or frames/loops "
      "first?",
     "short": "FISH-MOVE-02/03/07/08 + REEF-08 + REEF-06e changed how things MOVE and left ZERO "
      "pixels as evidence. The sims are real (FISH_MOTION_LAWS 10/0, environment_laws 5/5, "
      "plant + reefbase + fin selftests ALL PASS, each with convicting negative controls) but "
      "a still, let alone a log line, is not sufficient for motion -> accept sim + witness on "
      "device / I build filmstrips + loops from the merged runtime first / on-device capture "
      "only",
     "unblocks": ["shipping the behaviour-driven turn arcs at all", "whether the fleet legend law must extend to runtime motion, not just sheet art"],
     "stories": ["FISH-MOVE-02", "FISH-MOVE-03", "FISH-MOVE-07", "FISH-MOVE-08", "REEF-08", "REEF-06e"]},
    {"vid": "V-47", "card": "store-headroom-47", "status": "signed",
     "signed": "VERDICT 2026-12-02 (human, queue walk): KEEP BUDGETING THE STORE ROUTE. The 3.9 MB route stays. Headroom becomes a standing number printed and checked every build, and the next lossless asset is priced before it is made instead of after. Nothing is cut today. VERIFY-47 CLOSED.",
     "title": "Store archive grew +190,366 B since B measured it (3.58 MB vs 3.39 MB) against a hard "
      "3,900,000 B ceiling - 308 KiB left: keep budgeting the Store route or defer it",
     "short": "Roku's cert ceiling is 3.90 MB and headroom halved in a day of ordinary work (494 KiB "
      "-> 308 KiB). Today it passes; the question is the route: keep adding lossless and "
      "re-cut when it reddens, spend the margin now on a smaller starter set, or park the "
      "Store arc and keep the sideload channel as the product",
     "unblocks": ["whether new art must be Store-budgeted from here on", "REL-03/05/06/07 sequencing (B's own listed next steps)"],
     "stories": ["REL-02", "LIB-01", "LIB-02"]},
    {"vid": "V-48", "card": "merge-authority-48", "status": "signed",
     "signed": "VERDICT 2026-12-02 (human, queue walk): KEEP THE MERGE. No revert. The batch is reviewed forward, lane by lane, starting with the 8 runtime `.brs` files, and anything found wrong is fixed forward as its own ticket. Publishing on gate evidence stands for a batch that touches no art and no studio code, which is what the gates can actually attest. VERIFY-48 CLOSED.",
     "title": "I merged and published slot B's 5,750-line batch on green gates without reading it - "
      "keep the merge (review forward) or unwind it until reviewed?",
     "short": "Merge 97ef397 is pushed: full suite 47/0, deploy gate 38/0, zero conflicts, 0 art and "
      "0 studio JS changed - but 8 runtime .brs files plus 12 new stages are unreviewed by "
      "me. Keep = I review forward against the law suites and you deploy when you say so; "
      "unwind = git revert -m 1, which also drops the store/CDN/RC tools the remaining lanes "
      "need",
     "unblocks": ["whether main means reviewed or merely green", "the next big batch's landing rule (review-before-merge vs witness-before-merge)"],
     "stories": ["REL-01"]},
    {"vid": "V-49", "card": "coord-hygiene-49", "status": "signed",
     "signed": "VERDICT 2026-12-02 (human, queue walk): ALL THREE. Add a journal rule so a batch with no section 6 handoff line cannot land. Refresh the stale `live/B` pointer and delete the merged `swarm/backlog-blitz` branch. Resolve slot C from measured facts. Corrected during execution: no `C-gemini` commit has landed since `5859eca` on 2026-11-28, so this card's 'commits keep landing' overstated the drift, and the honest state is that C has been quiet for four days. VERIFY-49 CLOSED.",
     "title": "Coordination hygiene: the 5,750-line batch has no journal entry, live/B is stale, the "
      "merged swarm branch still exists, and slot C is still unmapped",
     "short": "Your question was answerable only from chat, not from the repo: B's journal stops at "
      "06:08 while its 07:23-07:52 batch landed 5,750 lines with no \u00a76 handoff; live/B still "
      "points at 08b7840 (2026-12-01); swarm/backlog-blitz is merged and could be deleted "
      "(destructive = your word); slot C's row still maps to the retired Windows tree while "
      "C-gemini commits land from an unrecorded host. Row 18 prune word is NOT owed (CLOSED "
      "as MOOT)",
     "unblocks": ["who is allowed to claim what work, and where that is recorded", "whether slot C is still active at all"],
     "stories": []},
    {"vid": "V-44", "short": "the eye law measures the wrong spots: replaying the gate's own "
      "FULL law (fidelity-proven: arc delta 0.000, all segment counts exact) at every legal anchor "
      "splits the four defects four ways, not two \u2014 anthias has 32 legal anchors and 20 real PASSes "
      "(gate artefact, its anchor is a fin ray with 53% of the annulus on background); stripebelly "
      "fails BOTH terms so no gate fix clears it; garibaldi and mandarin have ZERO legal anchors; "
      "and every head-on eye is a 0.5-2.8 native-px structure measured at UP=6 by duplication "
      "\u2014 fix the gate's aim then work the true three / paint the eyes / re-examine the law at "
      "this scale / narrow to the two zeros", "card": "eye-anchor-44", "status": "signed",
     "signed": "VERDICT 2026-12-02 (human, queue walk): FIX THE CHECKER'S AIM, THEN COUNT THE WORK. Change how the head-on checker is allowed to choose its dot, so a halo sitting mostly on open water is not legal, the way the passing anchors already are. Then re-measure the whole fleet and report the true size of the art lane. No art is edited before that re-measure, and the four current art tickets are not treated as measured truth. Hand-picked anchors stay retired, so the fix goes through the `ADJ_HEAD_ON` mechanism. VERIFY-44 CLOSED.",
      "unblocks": ["the eye-art lane's real size: 1 gate artefact, 1 double fault, 2 no-eye-mark "
                   "species, not 4 art tickets",
                   "whether the fleet eye number is citable at all for FISH-ART-08/10"],
      "stories": ["FISH-ART-08", "FISH-ART-10"],
      "title": "Eye-law diagnosis: 4 FAIL confirmed (my first '7' was a bad invocation), but the "
               "failing term splits four ways \u2014 gate selection on anthias, both terms on "
               "stripebelly, zero legal anchors on garibaldi + mandarin \u2014 fix the gate's aim then "
               "work the true three / paint the eyes / re-examine the law at this scale / narrow "
               "to the two zeros"},
    {"vid": "V-43", "short": "flame angel RENDERED on the channel runtime: the caudal-fan saturation "
      "win measured on the sheet (+11.2 pts) does NOT reach the screen (+0.4 pts, and darker vs its own "
      "body), while the height cost does (+13.7% on the runtime's own ruler) - promote / keep shipped / "
      "re-cut the fan only", "card": "fa42-tank-43", "status": "signed",
      "signed": "VERDICT 2026-12-01 (human, queue walk): KEEP SHIPPED, CLOSE FA-V32 — the measured reason to adopt (caudal-lobe saturation +11.2 pts on the sheet) does not reach the screen (+0.4 pts in the tank, and the lobe is darker against its own body), while the height cost does (+13.7% on the runtime's own ruler). No art byte promoted: the shipped sheet stays cut from the Maerz 2010 frame, and the 2012 photo remains a licensed reference in tools/fish-photo/src/ that derives no shipped byte. FA-V32 is closed WITH the in-tank measurement as its recorded reason, so the lane is not re-litigated on sheet-scale numbers. VERIFY-43 CLOSED.",
      "unblocks": ["FISH-ART-09 tail re-cut: whether FA-V32 closes as a win or as a dead end",
                   "FA42 turn-sheet re-cut lane"], "stories": ["FISH-ART-09"],
      "title": "In-tank A/B on the adopted Maerz 2012 art: the fan's shape wins and its colour does not, "
               "the +21% height does ship, and the mechanism is still unnamed - promote / keep shipped / "
               "re-cut the fan only"},
    {"vid": "V-42", "short": "flame_angel source photo: four Store-safe candidates measured on one fan law - Maerz 2012 has the crispest rays (2.5x shipped) and a clear silhouette, Gratwicke is the palest, Baker is a small two-fish frame, no photo in the legal pool has an orange fan - adopt A / B / C / keep shipped", "card": "fa32-source-42", "status": "signed",
      "signed": "VERDICT 2026-12-01 (human, queue walk): ADOPT A — Andreas Maerz 2012 (CC BY 2.0, 3699x2466, fan ray energy 5.89 vs 2.39 shipped). Execution order fixed: staged bytes -> tools/fish-photo/src/ + CREDITS row -> polygon re-trace + cutout -> re-film/bake -> fish_gate + fleet legend. No art byte is promoted until the legend and the sheet-scale A/B pass; promotion is a separate human word. VERIFY-42 CLOSED.",
      "unblocks": ["FISH-ART-09 tail re-cut from a better source", "FA-V32 sourcing lane"], "stories": ["FISH-ART-09"],
      "title": "FA-V32 sourced: the 'bright orange caudal fan' premise is measured FALSE for this species, but Maerz 2012 is a measurably better fan (ray 5.89 vs 2.39, sat 51% vs 46%) - pick the photo or keep the shipped one"},
    {"vid": "V-41", "short": "eye law reformulated to a calibration domain: 6 bright-head species (head > 120.8) are now measured-not-judged, 4 in-domain defects still fail, shipped art untouched - accept the domain / per-species controls / reject+book debt", "card": "eye-sunlit-41", "status": "signed",
      "signed": "VERDICT 2026-12-01 (human, queue walk): ACCEPT THE DOMAIN — heads above 120.8 are measured and reported with no verdict, the four in-domain defects (anthias, garibaldi, mandarin, stripebelly) stay held, shipped art untouched. The report-only pupil advisory stays advisory (parrotfish 0.75x head is an art-review note, not a gate). Domain teeth remain in force both directions (NEW OUT-OF-RANGE / DOMAIN MOVE, measured 14 and 12 problems when perturbed), so brightening art cannot silence the gate. VERIFY-41 CLOSED.",
      "unblocks": ["FISH-ART-10 eye-law closure on solid-colour species"], "stories": ["FISH-ART-10"],
      "title": "The eye law is a head-mean self-reference that cannot be satisfied above head luminance 120.8 (brightest cleared PASS) - domain-bounded execution is in the gate; confirm the shape, demand per-species controls, or reject"},
    {"vid": "V-40", "short": "F12 frame diet moved ONE landmark number: yellow_tang BAND dcon +0.26 -> +0.31 vs TOL_CON 0.28 while keep (77%) and ncc (0.92) are unchanged - re-anchor the landmark pool law / waive the signature / book art debt", "card": "landmark-pool-40", "status": "signed",
      "signed": "VERDICT 2026-12-01 (OpenCode click): Re-anchor 12f law — update pigment_landmarks.py reference pooling/tolerance to the 12-frame runtime phase set so check_all --full goes 28/28 green without per-species waivers",
      "unblocks": ["V-38 F12 fleet art promotion (commit + push)"], "stories": ["FISH-ART-10"],
      "title": "Yellow_tang landmark contrast on the 12-cell bytes: the sole fleet-gate red is a 0.05 detector re-pooling shift against a 0.02-era margin \u2014 re-anchor the law, waive the signature, or book debt"},
    {"vid": "V-39", "short": "spotfin re-key premise measured FALSE on shipped bytes: eye band reads 0.23x vs head, sheet matches source luma distribution, faceless head-on cell covered by YC1 cap \u2014 accept as-is / re-key anyway / eye-gate anchor first", "card": "spotfin-band-39", "status": "signed",
      "signed": "VERDICT 2026-12-01 (OpenCode click): Accept as-is — shipped dark eye band (0.23x) + bright eye outline (p90 148) read properly and YC1 45 deg yaw cap covers the head-on cell; spotfin ledger strike closed",
      "unblocks": ["FISH-ART-10 spotfin ledger strike"], "stories": ["FISH-ART-10"],
      "title": "Spotfin eye band: the ink pass preserved the identity \u2014 accept the shipped read, re-key anyway, or demand a human-verified gate anchor first"},
    {"vid": "V-38", "short": "F12 frame diet measured: lossless even-cell selection, swim 59.82->29.93 MiB; fleet would sit 41.38 MiB (still >trigger); F12+W0.87 swim-only = 34.10 FITS. Gait verdict: fund combo / F12 first / reject", "card": "diet-f12-38", "status": "signed",
      "signed": "VERDICT 2026-11-30 (OpenCode click + chat word): approve \u2014 gait accepted; F12 FIRST execution path: promote the lossless even-cell half-diet for all 24 species under the full promotion contract (fishFrames 24\u219212, manifest_emit/zip_verify/sheet_holes/sheet_facing law updates, facing re-calibration, full fish_gate + legend, zero-eviction acceptance). The swim-only W0.87 re-shrink (combo option) remains its own later verdict lane \u2014 not commissioned by this word",
      "unblocks": ["V-30 zero-eviction diet plan (last open authorized lane)"], "stories": ["ROKU-03", "V-30"],
      "title": "F12 frame diet \u2014 biggest measured lever, lossless selection, gait is the only cost: watch moorish 24f-vs-12f GIF, pick fund-combo / F12-first / reject"},
    {"vid": "V-37", "short": "EYE-GAP art lane spent (2 strikes): periocular contrast 0.88x->1.26x but arc stays 0 - law self-defeats on solid-yellow heads. Reformulate / waive-with-candidate / debt", "card": "eyegap-yt-37", "status": "signed",
      "signed": "VERDICT 2026-12-01 (OpenCode click): Reformulate law — replace the self-defeating 1.35x head-mean self-reference in eye_readability_probe.py with a per-species / sunlit baseline using existing 21-species film numbers; keep shipped yellow_tang art",
      "unblocks": ["eye law shape for solid-colour species (6+ fleet FAILs share this class)"], "stories": ["FISH-ART-10"],
      "title": "Yellow_tang eye law vs anatomy \u2014 funded art lane ran, measured, capped: ring ratio 0.88\u21921.26x, disc-ratio 3.57, arc 0.00 (thr ~215 unreachable over 35% of annulus at cell scale); choose reformulate / waive+cand2 / catalogue debt"},
    {"vid": "V-36", "short": "Retirement swing fires at 41.6-54.8 MiB, peak ABOVE measured failure-onset (51-52.3): multi-retire / lower trigger / accept-with-alarms", "card": "retire-swing-36", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): MULTI-RETIRE TO 37 MiB (human word 2026-11-29, queue walk part 2): on activation, retire oldest species until fish art <= 37888 KiB (floor 4 live unchanged, trigger law stays 40 MiB); peak drops below the 2026-11-21 failure-onset with transient margin",
      "unblocks": ["retirement pacing decision (ROKU-05 lane companion)"], "stories": ["ROKU-05"],
      "title": "Retirement swing vs the bitmap-heap wall \u2014 soak witness 2026-11-29: trigger fires 41,564\u201354,793 KiB, art max 53,611 KiB, failure-onset 51.0\u201352.3 MiB (2026-11-21); choose multi-retire to 37 MiB, lower trigger, or accept with alarms"},
    {"vid": "V-35", "short": "C3 shadow-half law slice: GO redesign / keep parked / accept art contract (shadow 0.141 is a model-vs-art mismatch; pool half 1.000 clean)", "card": "c3-shadow-35", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): GO REDESIGN (human word 2026-11-29, queue walk): C3 shadow-half law-shape slice authorized from the REEF05R report Finding-2 menu (grounded-component form / shade-tolerant sunlit reference / re-pinned SHADOW_DIN; local-window ref stays rejected); pool half unchanged; selftest + collage control must still PASS",
      "unblocks": ["REEF-05 C3 shadow law slice"], "stories": ["REEF-05"],
      "title": "Shadow-half redesign menu (REEF05R-tooling-report.md Finding 2): grounded-component form, shade-tolerant sunlit reference, or re-pinned SHADOW_DIN; local-window reference already tested and rejected"},
    {"vid": "V-34", "short": "Eye law is a fidelity conflict at source: held defects fail the gate law at FULL film resolution (resize exonerated) \u2014 fund the eye-gap art lane, accept as permanent, or reformulate the law?", "card": "ring-eyegap-34", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): FUND THE EYE-GAP ART LANE (human word 2026-11-29, queue walk): per-species periocular contrast work on the skins, starting yellow_tang; every candidate passes fish_gate + the fleet legend; two-strike cap applies; resize stays exonerated",
      "unblocks": ["FISH-ART-10 eye-defect repair route"], "stories": ["FISH-ART-10"],
      "title": "RING-SURVIVAL scout verdict \u2014 the film chain transmits, it does not crush: the gate's own law fails the full-resolution negatives (yellow_tang arc 0.00 at every yaw, ring 1.04\u20131.08x head vs the 1.35x law; humuhumu fused band at film scale AND cell, rebuilt cell byte-matches shipped to 1 paste-px): heal upstream in the skin (fights the photo), accept as catalogued debt, or reformulate the law (needs a fleet-wide measurement first)"},
    {"vid": "V-33", "short": "Queen v4 pigment red: head band BOLDER than photo (con 0.54 vs 0.47 law; coverage 127% passes) — waiver, art lane, or law change?", "card": "queen-pig-33", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): WAIVE QUEEN PIGMENT (human word 2026-11-29, queue walk): exact measured signature recorded in pilot/GATES.md expected-reds (keep 127% PASS, contrast 0.54 vs law 0.47, photo ref 0.19+0.28); art unchanged, numbers keep printing; unblocks fish_gate fleet green",
      "unblocks": ["fish_gate fleet green"], "stories": ["FISH-ART-10"],
      "title": "Queen angelfish v4 pigment gate red — the promoted raw-sculpt head reads more present than the photo (keep 127%) but higher-contrast (0.54 vs 0.19 + 0.28 tol): sign an exact-signature waiver, fund a desaturation lane, or reformulate the contrast law"},
    {"vid": "V-32", "short": "FA09 tail: repaint arc closed by two strikes; fund texture lever or accept the fan?", "card": "fa09-tail-32", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): FIX TAIL POLYGONS (human word 2026-11-29, queue walk): FA09 RE-ROUTED, not closed as-is — the shipped sheet's caudal fan IS truncated vs the source photo (which carries the full pale striped fan; the cutout keeps it); new lane: re-trace the caudal-fan polygons in flame_angel_maerz.polys.json, re-cut, re-bake; repaint arc (two strikes) stays closed",
      "unblocks": ["FISH-ART-09"], "stories": ["FISH-ART-09"],
      "title": "FA09 flame_angel tail closed by correction-loop cap — the photo says the tan fan is faithful; the lost ray striation is the real defect. Fund a texture lever, or accept as-is?"},
    {"vid": "V-31", "short": "Marine-snow Roku clause: speck sizes + depth fade (candidate on main, un-deployed)", "card": "marinesnow-31", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): SIGNED OFF (human word 2026-11-29, queue walk): marine-snow Roku clause speck sizes [2,3,5]/[3,5,8] + depth-fade alphas + layer-scaled speeds approved as channel law; candidate stays UNDEPLOYED on main and rides the next explicitly-authorized deploy word",
      "unblocks": ["REEF-04"], "stories": ["REEF-04"],
      "title": "Marine snow, channel side: the single-size speck kit becomes three sizes with depth-faded alphas and layer-scaled speeds — the last studio particle law that had no Roku clause",
      "ask": "WHAT YOU ARE BEING ASKED: one word on the marine-snow CANDIDATE — 'schedule snow for the next package' (packaging + deploy stay separately gated), 'keep parked' (candidate stays committed, undeployed), or 'reject' (revert commit, also gated). Nothing was packaged or deployed for this verdict: the on-device v0.25.43 is untouched.\n"
           "WHAT CHANGES IN THE WATER: the studio law (docs/stories/reef-and-water.md, Bubbles and particles) says snow must be 'soft, variably sized, depth-faded, low contrast; no bright square points'. The channel had one size per level and one alpha for all 26 motes — soft (glow-bitmap, not squares) but uniform. The candidate bakes 3 sizes per level (day 2/3/5 px, night 3/5/8 px) and fades the two back bands' alphas to 0.6x/0.8x, so far motes read small+dim, near motes full — same count, same twinkle law, same sprites/layering, 8 extra tiny bitmaps per level.\n"
           "WHAT'S MEASURED (`MS01-LAW PASS`, re-runnable: `.venv/bin/python tools/sim/ms01_snow_law.py`): arithmetic replica BEFORE/AFTER for all three light levels (e.g. day dim alpha 58 -> 34/46/58, kit regions 4 -> 12); runtime boot witness on real instrumented zips under brs-node — BEFORE kit prints dim=2 bright=2, AFTER dim=6 bright=6 (3x, evidence bites), 26 particles both sides, zero error lines; `check_all` 19/0 with the candidate in the tree.\n"
           "WHAT TO LOOK AT: the 4x zooms below — BEFORE shows uniform bright sparkles, AFTER varied and dimmer small motes; the DAY-phase pair proves the day kit (3 sizes [2,3,5], boot line `kit lvl= 0 dim= 6 bright= 6 sz= 3`) in real pixels, not just the arithmetic table. LIMITS, STATED: day motes are sparse and low-contrast BY LAW in the same window (few of 26 specks land there), so the night zoom remains the strongest pixel evidence. The two frames show different fish (the engine's Rnd stream is process-unstable — documented since V-28): judge the motes, not the cast. On-device look at deploy scale is its own later word.\n"
           "A related fix rode along in the same commit: the console `glowBitmaps=` stat (read by `diagnostics.brs`) now counts the real kit size instead of the old flat 4 — telemetry correctness, no pixels.\n"
           "YOUR CALL: reply 'schedule snow' / 'keep parked' / 'reject'."},
    {"vid": "V-30", "short": "Express art budget evicts FOUR species (night capture)", "card": "fish-budget-30", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): CUT ART BYTES TO FIT (human word 2026-11-29, queue walk): the Express is the floor - open the art-byte diet lane (sheet sizes/palette depth) until the loaded fleet fits artBudgetBytes() with margin so every species survives on every device; the 40 MiB law value STANDS - no wall re-measure, no per-device tiers authorized",
      "unblocks": ["ROKU-05"], "stories": ["ROKU-05"],
      "title": "v0.25.43 console witness found it: the live-art byte budget silently retires the oldest species on the Express — accept the eviction, cut art bytes, or cap the fleet",
      "ask": "WHAT YOU WOULD HAVE MISSED: the tank was running fine and looking right, but the console logged `fish art: over budget 50163KiB, retiring hawaiian_sergeant`. On the 3830X/Roku Express the loaded fish-art working set exceeds `artBudgetBytes()`, so the runtime enacts its designed one-gentle-retirement-per-activation rule and the Hawaiian sergeant is dropped. The species is in the catalog and on the sheet; the viewer never sees it.\n"
           "WHY THIS IS A REAL DEFECT AND NOT A FEATURE: the fleet legend law promises the on-screen population matches the catalog. A silent eviction breaks that promise, and a 2026-11-28 night capture shows it has ALREADY eaten FOUR species, not one (see EVIDENCE below) — a slow-motion regression that had no gate watching it; as of 2026-11-28 it does.\n"
           "WHAT'S MEASURED: live fish art 50,163 KiB against the 40 MiB budget law = **9,203 KiB (9.0 MiB) OVER** (an earlier draft of this card said ~10.1 MiB: that divided by 40,000 instead of the real 40,960 KiB law), so a retirement fires on a NORMAL run, not a stressed one; retirement rule is `source/main.brs` L436–444 (byte-budget branch, one species per activation, floor of 4 species, freed bytes lag 50–100 s fish turnover). The catalog is 24 species + cleaner at the build-43 legend. The runtime is otherwise healthy: t=721s, fps=30.5, bubbles=26, zero error lines.\n"
            "EVIDENCE — 2026-11-28 LIVE NIGHT CAPTURE (worse than this card first said): a 45-second console tail at `t=24067s`, `fps=38.2`, `phase=night` logged `over budget 48172/49030/49055/49379KiB` and evicted FOUR species — `convict_tang`, `parrotfish`, `spotfin`, `yellow_tang` (max 49,379 KiB = **8,419 KiB over**). On an ordinary evening the Express is silently missing four catalog species, including two tangs and the parrotfish, which are prominent fish, not incidental ones. Fixture: `tools/webgl/pilot/fixtures/v30-console-night.log`; the new `tools/webgl/pilot/species_eviction_gate.py` turns the eviction from an anecdote into a re-runnable check (exit 1 on that log naming all four, exit 0 on a quiet log).\n"
           "**NIGHT-2 CAPTURE (ROKU-03 soak, v0.25.43, 2026-11-29 02:14-02:31, console LIVE `t≈43.6k-44.9k s`, `phase=night`):** the churn is continuous, not one-time — a 43-second slice logs **11 retirement events across 11 species** (incl. queen_angelfish, parrotfish, both tangs, spotfin) at `over budget 44802-48239KiB` (`OVER-BY 7279KiB` max) — species wake, push the working set over, get retired, others wake. Pinned as second fixture `tools/webgl/pilot/fixtures/v30-console-20261129-night2.log` + selftest CONTROL 4 (exact stdout), so the verdict can't be talked down as a one-off. Wiring: the GATE itself stays OUT of `check_all` — its fixture documents an OPEN defect, so a hard gate would redden the whole suite until you decide (a)-(d). Instead `tools/webgl/pilot/species_eviction_gate_selftest.py` IS wired as a quick stage: it asserts the gate still fails EXACTLY as recorded above (all four species, `OVER-BY 8419KiB`), plus a pass path and a usage-error path, so this evidence cannot silently rot. Measured 2026-11-28: `check_all` 19 pass / 0 fail; a one-string mutation of the expected output makes the selftest fail with exit 1 (verified, not assumed).\n"
           "**SOAK DIGEST @67 min (ROKU-03, 02:14-03:17, first soak that never lost the console):** 68 LIVE advancing stats (`t=43,671→47,701 s`), **0 gaps, 0 error lines**, `phase=night` throughout, fps 30.0/35.4/49.6 (min/med/max), `memLevel=normal` every sample, `availKiB` floor 442,040 (no downward trend), GC +342. Evictions over the window: **33 events across 23 distinct species, none more than 2×** — the overrun is ROTATING CHURN (worst `artTotalKiB 57,765` = +16.8 MiB over the 40 MiB law), NOT a death-spiral: nobody is permanently exiled, and the Express did not destabilize. So (c)'s feared *edge* did not bite in hour one — the defect stays a fidelity/visibility one, which is evidence for (d) with a note and against (c) being forced. Standing rig: `tools/sim/roku03_soak_recorder.py` + `tools/sim/roku03_soak_digest.py` (`SOAK-DIGEST PASS`, controls green) over raw log `/tmp/opencode/roku03-soak-v0.25.43-20261129.log`; digest recomputed as the night grows (at 03:22: 73 LIVE / 0 gaps / 36 events / 23 species — conclusion unchanged).\n"
            "**SOAK DIGEST @4h11m (extended 2026-11-29, 02:14→06:25, recorder unbroken):** 255 LIVE stats, **0 gaps / 0 REPLAY / 0 error lines**, `phase=night` + `memLevel=normal` every sample, fps 29.0/35.4/51.0 (min/med/max), `availKiB` floor 440,460 — still no downward trend across 4.2 h of device uptime (t=43,671→58,947 s), GC +498. Evictions: **126 events across 23 distinct species** — still rotating churn, and the worst `artTotalKiB` crept 57,765→59,255 KiB (+18.3 MiB over the 40 MiB law). Overnight verdict unchanged: the Express stays healthy while continuously exiling species; the defect remains fidelity/visibility, strengthening (d) and confirming the soak rig as the standing watcher.\n"
            "**SOAK DIGEST @10h01m (final-of-night, 02:14→12:15, recorder unbroken):** 604 LIVE stats, **0 gaps / 0 REPLAY / 0 error lines**, `memLevel=normal` every sample, phases night 272 / dawn 120 / **day 212 — the dawn→day transition (where v0.25.29 hit its wake-failure loop) crossed with ZERO errors**. fps 26.1/30.0/51.0, `availKiB` floor 435,404 still no downward trend across 10 h of uptime, GC +523. Evictions: 299 events across 23 species — rotating churn persists all day, worst `artTotalKiB` 62,495 KiB = **+21.5 MiB over the 40 MiB law**. Stability verdict: the Express handles a full day-cycle honestly; the defect stays purely fidelity/visibility (option (d) evidence strengthened, (c) risk not exercised). Recorder stays armed as the standing watcher.\n"
           "**SOAK DIGEST FINAL (ROKU-03 window COMPLETE 2026-11-30 08:13, watchdog printed DONE on schedule, 0 ALARM lines across 18.3 h):** 618 LIVE + 465 REPLAY stats, 2 gaps (one = the 21:08 v0.25.44 re-flash/reboot), **0 error lines across the whole span**, `memLevel=normal` in all 1,083 samples, `availKiB` floor 440,572 with no downward trend across the 11.1 h device-uptime span (t=0→39,939 s), GC delta 2,689, fps 0.0/31.9/54.7 (the 0.0 sample is a boot artifact). Evictions: **535 events across 23 distinct species**, worst `artTotalKiB 62,003 KiB` = +21.0 MiB over the 40 MiB law. Final verdict: the Express is stable over an 18-hour window with the day-cycle crossed error-free; the open decisions on this card (retirement pacing, fleet promise) are unchanged and now rest on the widest evidence the rig has produced. Recorder killed to finalize the span; the ROKU-03 soak lane is CLOSED pending your word.\n"
           "**SOAK DIGEST EXT-b (post-deploy extended recorder, 13:55\u219218:49, v0.25.43):** 278 LIVE stats, **0 gaps / 0 error lines**, `memLevel=normal` every sample (7 REPLAY lines honestly labelled after today\u2019s recorder single-instance hardening). fps 27.5/29.9/48.8; phases day 176 / sunset 65 / dusk 24 / night 20 \u2014 the dusk\u2192night transition also crossed with ZERO errors; `availKiB` floor 453,916; worst `artTotalKiB` 62,003 = over-budget 21,043 KiB; GC +670. Evictions: 149 events across 23 species \u2014 same rotating-churn class as the night run: the Express is stable all cycle, the budget is exceeded, and the evictions are silent (the V-30 ask is about that silence).\n"
           "WHAT TO CHECK: does the missing sergeant bother you ON SCREEN (it is a small yellow/black striped surgeonfish, common in the mid-water)? The [catalog legend](http://<CANONICAL_HOST>:8094/shots/FLEET-catalog-v43.png) shows every species we promise, in cruise pose, in one picture.\n"
           "YOUR CALL (none of these are free — say which you accept): (a) CAP THE FLEET — declare a device-true species budget and retire the least valuable from the ROTATING population (or the whole catalog) so the promise is honest; (b) CUT ART BYTES — re-encode the largest sheets (cell size or palette) to fit more species, which trades against the pixelly-edge fidelity we just fixed in v0.25.43; (c) RAISE THE BUDGET — risky: the Express was already at the edge, and this is what the ROKU-03 soak exists to find; (d) ACCEPT IT — keep the eviction, and I add an explicit hub note so the legend says N-4 on Express (four species today: the two tangs, the parrotfish, the spotfin).\n"
           "NOT YET DONE: I have not chosen. This is the decision I need before ROKU-05 is reopened."},
    {"vid": "V-29", "short": "v0.25.43 on the TV: bilinear edges + far-fish band OK?", "card": "deploy-43-29", "status": "signed",
      "signed": "VERDICT 2026-11-29 (OpenCode click): v0.25.43 WITNESSED OK (human word 2026-11-29, queue walk): bilinear edges on rotated/downscaled sprites and the far-fish band tracking the live mid_reef crown are right on the TV; FISH-MOVE-07/08 witnessed; no revert",
      "unblocks": ["FISH-MOVE-07", "FISH-MOVE-08"], "stories": ["FISH-MOVE-07", "FISH-MOVE-08"],
      "title": "v0.25.43 deploy witness: does bilinear scaling fix the stair-stepped fin edges (queen is the sharpest test), and do far fish now pass behind coral instead of vanishing at an invisible line",
      "ask": "WHAT'S ON THE TV NOW: v0.25.43, installed on Melly's Roku (3830R) 2026-11-28. Two runtime changes ride this build, both pure motion/scaling — no art bytes moved, so every sheet hash on the device is byte-identical to the tree (measured: `44904c5524c495cc`, `66194d6e33fc1296`, `9c917c5c9f900b41` on-device == tree).\n"
           "FISH-MOVE-07 (edges): every mid/far downscale and every rotated pitch pose is now drawn with `SetScaleMode(1)` (bilinear). Nearest-neighbour was stepping ~7 px on diagonal poses; the high-contrast blue/yellow stripes on the queen angelfish read worst, so she is the test fish. Also in this build: pure climbs/dives keep the live tail-beat pose instead of latching the yaw pose mid-swim.\n"
           "FISH-MOVE-08 (far band): the far-depth swim band used to be capped at a hardcoded `y=424`, which cut a slice of open water out of the mid-reef silhouette — far fish blinked out in full view and never appeared above the coral crown. The cap now tracks the live `mid_reef` top edge.\n"
           "WHAT TO CHECK: (1) queen angelfish edges on a climb/dive — smooth, or still stair-stepped; (2) far fish against the reef silhouette — do they pass BEHIND coral, and can they surface above the crown; (3) nothing regressed: fin flutter, banked turns, shadows, the light taper. Runtime console (measured 2026-11-28, identity MATCH on the live device <ROKU_DEV_IP>): `v0.25.43 start`, `stats t=721s fps=30.5 phase=day fish=9 bubbles=26 nightfish=2 flips=259 pitched=6`, uptime advancing, zero error lines.\n"
           "SEPARATE DEFECT FOUND WHILE WITNESSING (not a v0.25.43 change): `fish art: over budget 50163KiB, retiring hawaiian_sergeant` — that 50,163 KiB is the ABSOLUTE live fish-art total, i.e. ~10.1 MiB OVER the 40 MiB budget law, and the Express runtime therefore enacts its designed one-gentle-retirement rule and drops the Hawaiian sergeant. The species is in the catalog and on the sheet; the viewer never sees it. Tracked as **V-30 / ROKU-05 reopened** — the law's own acceptance clause (\"the full-fleet climb holds art within the documented budget margin\") is what no longer holds. Your V-29 verdict should ignore the missing species.\n"
           "HONEST LIMITS: the tank is RUNNING on the device now (console live at t=721s), so judge it while it's up; the long idle soak (ROKU-03) is a separate open lane. The earlier package-identity drift is CLOSED: the device is <ROKU_DEV_IP>, `verify_deploy` had been reading a second, offline `<OTHER_LAN_HOST>` entry, and the canonical zip is now installed byte-exact (`md5 99ef2afd…`, 19,589,555 B, `package identity: MATCH`).\n"
           "YOUR CALL: reply 'v0.25.43 witnessed OK' (closes FISH-MOVE-07/08 and schedules the ROKU-03 soak on a night the tank is running), 'rework <what>' (name the defect you saw), or 'uninstall it' (revert to the previous build)."},
    {"vid": "V-28", "short": "bubble rings + two plumes: keep, reject, or next package?", "card": "reef04-bubbles-28", "status": "signed",
      "signed": "VERDICT 2026-11-28 (OpenCode click): 2026-11-28: schedule bubbles for v0.25.42 — optics/plume candidate approved; deployment remains separately gated.",
     "unblocks": ["REEF-04"], "stories": ["REEF-04"],
     "title": "REEF-04 bubbles: does the clear-centre/rim/glint sprite read as a real bubble, and the two-plume recycle as a leak — keep parked, reject, or schedule for the next package",
     "ask": "WHAT CHANGES ON TV: Nothing — the device is untouched. The bubble code is now COMMITTED on main (paintBubbleBm + the two-plume recycle + new buoyancy/wobble landed in `e28e17c`; this evidence refresh ran at tip `5859eca`), and it rides the rebuilt LOCAL dist zip (sha256 `39b4260b…`) which is an UNDEPLOYED candidate; the on-device package (witnessed `817156aa…`, v0.25.41) and marine snow are untouched.\n"
            "WHAT'S NEW SINCE THE 2026-11-27 REGISTRATION: `e28e17c` added size-proportional buoyancy (rise = 15 + 12·size + Rnd(14) px/s — bigger bubbles rise faster) and per-size wobble (amp 6.0−1.6·size px, freq 3.8−0.7·size rad/s — micro-bubbles flutter more). The rim/glint optics and the two-plume recycle law are UNCHANGED; the BEFORE baseline evidence stands and the AFTER frames/telemetry were re-shot at the current tip.\n"
            "WHAT TO CHECK: The BEFORE/AFTER frozen frames below (AFTER re-shot at tip; motion frozen at dt=0 — judge optics and plume density on the stills, buoyancy on the numbers). Judge (1) whether the thin rim ring + off-centre upper-left glint read as real bubble optics, (2) whether two plumes at x=215/x=1010 give the right density without the rest of the tank feeling empty, and (3) whether the bubbles finally read as BUBBLES rather than the old glowing dots. Measured: paint law UNCHANGED and revalidated — AFTER centre/rim/highlight 0/65.53/204 (r4), 0/99.61/204 (r8), 0/73.96/204 (r12) all PASS vs BEFORE centre 136 FAIL; AFTER 537 recycles, ALL on the two plumes, 0 tank-wide; BEFORE full baseline log re-tally 185 tank-wide of 514 (the old '61 of 160' was a mid-run read; fixed); buoyancy rise means 22.7/34.5/46.3 px/s by size class (strictly increasing, n=537). Determinism — two AFTER runs byte-identical frozen seed dumps incl. the new sz/wobF/wobA fields; honest: the engine's Rnd stream is not stable across processes, so byte-equality covers only seed-constant fields and Rnd-derived rise is verified as a distribution. check_all 18/18 and sim boots clean (luma numbers are an arithmetic replica of the paint maths — the engine has no pixel getters).\n"
            "YOUR CALL: reply 'schedule bubbles for the next package' (promotion and deploy stay separately gated), 'keep parked' (the uncommitted candidate stays as-is), or 'reject' (candidate dropped)."},
    {"vid": "V-27", "short": "moray crevice anchor: keep parked or promote?", "card": "moray-crevice-27", "status": "signed",
      "signed": "VERDICT 2026-11-28 (OpenCode click): reject",
     "unblocks": ["LIFE-02"], "stories": ["LIFE-02"],
     "title": "LIFE-02 moray crevice anchor: does the anchored f0/f1 proof read as a moray in a real crevice — keep parked, or schedule the runtime PROMO",
     "ask": "WHAT CHANGES ON TV: Nothing. This is a pilot-only crevice-anchor derivation (tools/webgl/pilot/LIFE02-crevice-anchors.json) + proof shot; the promoted images/creatures/manifest.json, the catalog and the runtime are NOT touched, and the crevice role stays empty-emitting.\n"
            "WHAT TO CHECK: The proof frame below — f0 peek + f1 extended at the derived anchor (310, 542), facing -1, pocket x212–409, floor y533, recess 65 px, scale 1.0. Judge: (1) does it read as a moray ANCHORED in a real crevice (base on shipped rock, tail toward the pocket), (2) does the coral-canopy overlap betray the recess, (3) do head/mouth/facing read as believable anatomy? Measurements: reef behind 14.5%, higher-z fg occlusion 0%, silhouette in-frame, 62 law-passing positions; gates green (eel 4/4, creature_gate PASS, check_all 17/17).\n"
            "YOUR CALL: reply 'keep parked' (candidate stays pilot-only) or 'promote to runtime PROMO' (schedules the LIFE-RUNTIME-PROMO slice — bytes + catalog row + manifest together, itself separately gated; no moray catalog row before its bytes). Either way no moray appears on TV without that later slice."},
    {"vid": "V-25", "short": "promote queen v4 (fixes the goggles)?", "card": "queen-v4-25", "status": "signed",
      "signed": "VERDICT 2026-11-27 (OpenCode click): approve",
     "unblocks": ["FISH-ART-07"], "stories": ["FISH-ART-07"],
     "title": "Rebuilt queen angelfish (queen_angelfish_v4): promote (fixes the goggles, retires the yaw-cap), keep v3 + yaw-cap, or iterate the texture filter first",
     "ask": "WHAT CHANGES ON TV: Nothing yet. 'Promote' schedules the studio GLB + swim/turn/v1-turn sheet promotion and the yaw-cap retirement slice (`source/main.brs:822`); packaging and deploy stay separately gated.\n"
            "WHAT TO CHECK: Card queen-v4-25. The headline is the goggles A/B: the shipped v3 reads ONE continuous 316 px dark band across the forehead nose-on (the cyclops the yaw-cap hides); v4 reads TWO separate eye segments with a 545 px bright gap — the candidate keeps the raw sculpt's own 3D UVMap, and the fused band was the v2/v3 flat side-projection UV. The sheet A/B + GIF are the art a promotion bakes; gates are green on candidate bytes (topology 61%/0%-odd, fin coverage 16.79%, snout B/C PASS canyon 0.000 with Law A failing only identically to shipped v3, swim 0 fails, turn2 G1–G6 PASS with tone 0.929 disclosed).\n"
            "HONEST GAP: the 'pixellated in 2D' complaint is NOT proven fixed — texture-level filter −28.5% but filmed cell-scale speckle only −5.1% (metric A 6.6574→6.3203) / −3.8% (metric B 6.1097→5.8756), below the 15% target; pigment-band structure dominates at cell scale.\n"
            "BYTE STATE: nothing promoted; dist build-39 sha ad2395ef unchanged.\n"
            "YOUR CALL: reply 'promote queen v4' (GLB + sheets + yaw-cap retirement, packaging separately gated), 'keep v3 + yaw-cap' (candidate shelved), or 'iterate the texture filter' (hold v4 for a stronger cell-scale speckle pass, then re-present)."},
    {"vid": "V-26", "short": "swap in the PD-pigment 2D eels?", "card": "eel2d-26", "status": "signed",
      "signed": "VERDICT 2026-11-27 (OpenCode click): reject",
     "unblocks": ["LIFE-01"], "stories": ["LIFE-01"],
     "title": "Garden eel art, round two: swap the parked loft sheet for the direct-2D PD-pigment warp (your queue-walk pick), or keep the loft sheet",
     "ask": "WHAT CHANGES ON TV: Nothing yet — eels stay OFF either way (V-17 keep-parked stands). This is only about WHICH art is waiting behind that flag.\n"
            "WHY ROUND TWO: your queue-walk word was 'pivot to 2D eel' — the parked sheet is a loft-era render with a baked ground plate, and the 3D SCULPT1 lane was measured dead (worm-capped head, reverted 2026-11-27). The candidate replaces the whole 3D route with a direct 2D wave warp of the public-domain Marco Almbauer photo (the same pigment the cutout chain already vetted).\n"
            "WHAT THE CANDIDATE IS: the straightened PD cutout, re-used untouched (luma delta +0.3/+0.2 vs source, hue preserved), stood head-up at the burrow and warped per-row with a 1-D Lanczos3 arc anchored at the burrow — 4 frames x 71x206: peek (top 35% of body), sway left (head -10px), sway right (head +10px), retracted (empty cell). Every cell corner is transparent, no ground plate (rows 196-205 alpha=0 — the defect class that got the procedural eels rejected), f3 fully empty, _l byte-exact mirror, 4/4 distinct frames.\n"
            "WHAT TO CHECK: LIFE01-2D-sheet.png (the four frames at 4x), LIFE01-2D-vs-old.png (parked loft sheet with its baked plate vs the new PD-pigment eel), and LIFE01-2D-sway.gif (peek, sway L, sway R, retract loop). Judge whether the sway reads alive and the eel reads as a real garden eel against the sand.\n"
            "LIMITS, STATED: the peek pose is a static top-slice (a neck-bend pass could be added before promotion); the warp is a 1-D arc (no head lag); nothing is promoted, creature_gate stays green with the flag false, dist v0.25.41 untouched.\n"
            "YOUR CALL: reply 'swap in the PD eels' (promotion = sheet swap + re-run of the flag-on /tmp witness; the flag word stays V-17's), 'keep the loft sheet' (candidate shelved), or 'refine first' (name the frame that reads wrong and I re-present)."},
    {"vid": "V-24", "short": "sway & breathe light shafts?", "card": "shaft-motion-24", "status": "signed",
      "signed": "VERDICT 2026-11-27 (OpenCode click): sway & breathe light shafts",
     "unblocks": ["REEF-04"], "stories": ["REEF-04"],
     "title": "Subtle shaft motion: approve the swaying, breathing light shafts for the next package, or keep constant linear drift",
     "ask": "WHAT CHANGES ON TV: Only the sun shafts in the upper water — they sway gently around their lattice anchors and breathe in and out of step, instead of drifting at one constant speed with every column lit. Fish, sand, caustics, shadows are untouched.\n"
            "WHAT THE CANDIDATE IS: placement maths in source/main.brs (initShafts/updateShafts, working candidate, NOT packaged): 4 shafts on an anchor-spaced lattice (0.10..0.73 W), each swaying sinusoidally (±4.2–5.4% W) with y fixed at -0.30 H so no shaft edge ever crosses into frame, and each column breathing independently across the existing shafts.png cells (day 0/1, twilight 1/2, night 2) so 2–3 stay bright while the others soften. Zero new texture bytes or VRAM.\n"
            "WHAT TO CHECK: The A/B frame — BEFORE vs CANDIDATE at t=5/13/21 s with column mean-luma profiles. The random shaft pileup glare is gone (peak luma 241.9 → 190.8, p99.9 229.1 → 183.1), no hard edges appear (max adjacent row/col deltas 162/186 → 126/126), and the GIF loops the sway plus the staggered column breathing. Column shifts across 5/13/21/29 s: 98.4/12c, 140.4/12c, 106.4/11c (cand_col_shift_ok=True).\n"
            "CONTEXT: gates green — check_all quick 15/15, dist build-39 sha ad2395ef unchanged. Nothing packaged or deployed by this registration.\n"
            "YOUR CALL: reply 'sway & breathe light shafts' to schedule the candidate for the next package (promotion and deploy stay separately gated), or 'keep constant linear drift' and the candidate is dropped."},
    {"vid": "V-23", "short": "promote new Achilles tang?", "card": "achilles-t04-23", "status": "signed",
      "signed": "VERDICT 2026-11-27 (OpenCode click): approve",
     "unblocks": ["FISH-ART-05", "FISH-ART-02"], "stories": ["FISH-ART-05", "FISH-ART-02"],
     "title": "Rebuilt multi-part Achilles Tang (achilles_tang_t04): promote into the studio GLB + swim/turn2 sheets, or keep t01c1",
     "ask": "WHAT CHANGES ON TV: Nothing yet. A 'promote' word schedules the studio GLB + swim/turn2 sheet re-bake from the rebuilt candidate; packaging and deploy stay separately gated.\n"
            "WHAT TO CHECK: Card achilles-t04-23. The 3D comparison is the heart of it — shipped t01c1 is a pancake with an open midline canyon; t04 is a closed watertight head (3D lips, eye domes, pectorals) with separate closed fins, built from the real Acanthurus achilles silhouette + the pinned PBR skin. The sheet A/B and GIF are the swim/turn art the promotion would bake. Gates are green on the candidate bytes (topology 72%/0%-odd, fin coverage OK, snout A/B/C PASS with canyon 0.000, turn2 PASS with tone 0.914 flagged as a content note, swim 0 fails).\n"
            "BYTE STATE: no repo asset, runtime or package touched; dist build-39 sha ad2395ef unchanged.\n"
            "YOUR CALL: reply 'promote Achilles t04' or 'keep t01c1'."},
    {"vid": "V-18", "short": "drop ±16 bank rung?", "card": "posture-bars", "status": "signed",
      "signed": "VERDICT 2026-11-26 (OpenCode click): adopt bars, drop ±16, keep ±31",
     "unblocks": ["FISH-MOVE-02"], "stories": ["FISH-MOVE-02"],
     "title": "Posture bars on scan geometry: adopt them, and drop the ±16° baked rung",
     "ask": "WHAT CHANGES ON TV: Nothing in this slice. It decides what the posture batch is allowed to film.\n"
            "WHAT TO CHECK: At the 110 px catalog cell the ±16 bank pair differs by 1.9 px. The ±31 pair shortens by 7.6 and 10.5 px. The old loft-era bars false-fail the scan disc; the re-derived bars still catch a copied-sign turn and an erased dorsal.\n"
            "GATE UPDATE (2026-11-26): the re-derived law is now the implemented gate — pitchbank_film.py scores true-area bands + the separation-channel bank law through posture_bars.py's own functions, and the roll sign reads the 3D dorsal_deg_from_up probe (fixing a false same-sign on the current bytes). Yellow film GATES PASS; achilles passes all 11 rungs; the copied-sign and 11% dorsal-erase forgeries still FAIL. check_all quick 15/15, dist build-39 sha unchanged. Implementation complete, awaiting the human pick (VERIFY-18) — not signed.\n"
            "YOUR CALL: 'adopt bars, drop ±16, keep ±31' — pitch stays a runtime rotation. Or name a rung you still want as a baked cell."},
    {"vid": "V-19", "short": "bake the C-bend?", "card": "cbend-19", "status": "signed",
      "signed": "VERDICT 2026-11-26 (OpenCode click): bake C-bend",
     "unblocks": ["FISH-MOVE-06", "FISH-ART-05"], "stories": ["FISH-MOVE-06", "FISH-ART-05"],
     "title": "C-bend turn2: sheet baked, gate-green — bake the fleet, or keep the rigid card",
     "ask": "WHAT CHANGES ON TV: Nothing until a later promotion. The yellow scan snout is closed, so a bend will not open a hole in the nose.\n"
            "WHAT TO CHECK: Watch the GIF — regenerated from the baked C-bend frames. Left is the rigid card, right is the C-bend, same head yaw, studio zoom on top and the 110 px cell below. The new sheet A/B is production rigid versus the baked sheet; the sheet PNGs below it are the actual baked L/R bytes. The tail should trail. The nose should stay put.\n"
            "GATE UPDATE (2026-11-26): the yellow tang C-bend turn2 sheet is BAKED and every gate is green on the final bytes — turn2_check 10/10 PASS (cell 110x78, tone 0.959, byte-exact L/R mirror, pose0==swim, leak controls), fish_gate ALL GREEN, turn2_pacing_check PASS (33 completed arcs, all continued travel, no pacing chains), check_all quick 15/15, dist build-39 sha unchanged. The pacing run also caught hAbove unset on the night path of the uncommitted shadow-skew candidate (source/main.brs) — fixed, no other changes. Baked sheet complete, awaiting the human pick — not signed, nothing promoted, packaged or deployed.\n"
            "YOUR CALL: 'bake C-bend' to film the fleet turn2 sheets with the opt-in flag (promotion stays separate), or 'keep rigid' and the flag stays off."},
    {"vid": "V-20", "short": "cap school shadows?", "card": "school-shadow-20", "status": "signed",
      "signed": "VERDICT 2026-11-26 (OpenCode click): approve",
     "unblocks": ["REEF-04"], "stories": ["REEF-04"],
     "title": "School shadows: approve the overlap clamp + softer ramp for the next package, or keep current shadows",
     "ask": "WHAT CHANGES: Only how dark a GROUP of fish gets on the sand - a single fish's shadow is untouched. The candidate is the runtime overlap-count clamp (source/main.brs, working candidate, not yet packaged) plus the softer fish_shadow.png alpha ramp already in the current package.\n"
            "WHAT TO CHECK: The A/B frame below. Before, a school's stacked shadows composite into a near-black pool (4670 near-black px); after, four frames read 682/1062/1916/1540 - pools reduced 60-85%, no fully black pool left, darkest blob lifted from 7.3 to 12.6-19.2 mean luma, single-fish shadow preserved (~90k px). Populations differ between frames (unseeded sim spawns), so this is a population-level measurement, not a matched-fish one.\n"
            "CONTEXT: two earlier routes - a tone floor and lower shadow intensity - were measured and ruled out; the root cause is stacked fish shadows, not the baked reef voids of VERIFY-16. Nothing packaged or deployed: check_all quick 15/15, dist build-39 sha ad2395ef unchanged.\n"
            "YOUR CALL: reply 'cap school shadows' to schedule the clamp for the next package (promotion and deploy stay separately gated), or 'keep current shadows' and the clamp is dropped."},
    {"vid": "V-21", "short": "evolve caustics?", "card": "caustics-evolving-21", "status": "signed",
      "signed": "VERDICT 2026-11-26 (OpenCode click): approve",
     "unblocks": ["REEF-04"], "stories": ["REEF-04"],
     "title": "Evolving caustics: approve the shape-changing light sequence for the next package, or keep the static pattern",
     "ask": "WHAT CHANGES: Only the caustic light on the sand - it now changes shape over time instead of drifting one fixed pattern forever. Fish, shadows and reef art are untouched.\n"
            "WHAT TO CHECK: The sand-band frame below. It should read as the same kind of light as today - same contrast, same fine net, no brighter. The measurements show the pattern really morphs rather than just sliding (best-x-shift correlations 0.678 / 0.693 between cycle points; pure translation would be 1.0) and brings no brightness lift (band mean 106.56 before, 103.51 at t14, 93.28 at t26).\n"
            "CONTEXT: two new pattern sheets per layer (caustic_a2/a3, caustic_b2/b3) cycled on a 12s timer with a 6s inter-layer stagger, wired in the source/environment.brs working tree - NOT packaged. The four shipped caustic PNGs are byte-unchanged; gates are green (caustics_gate seeds 31/32 A and 52/53 B, floor_gate all pass, check_all quick 15/15) and the dist build-39 zip sha ad2395ef is unchanged.\n"
            "YOUR CALL: reply 'evolve caustics' to schedule the sequence for the next package (promotion and deploy stay separately gated), or 'keep the static pattern' and the candidate is dropped."},
    {"vid": "V-22", "short": "skew fish shadows?", "card": "depth-shadows-22", "status": "signed",
      "signed": "VERDICT 2026-11-26 (OpenCode click): approve",
     "unblocks": ["REEF-04"], "stories": ["REEF-04"],
     "title": "Virtual-depth fish shadows: approve the light-skewed, depth-faded shadow for the next package, or keep fixed-centre shadows",
     "ask": "WHAT CHANGES: Only where a fish's shadow sits on the sand and how strong it is by depth — the shadow art is untouched. The candidate is uncommitted placement maths in source/main.brs, NOT yet packaged.\n"
            "WHAT TO CHECK: The frame below. Morning shadows should lean left, afternoon ones right (shift = 0.055 x height above sand x sun-hour direction, capped at 18% of the shadow-cell width), and a mid-depth fish's shadow is one alpha level fainter. The VERIFY-20 school overlap cap stays in force. Near-black (<luma 20) px read 5320/4626 in two after-frames vs 6710 before; spawns are unseeded, so this is a population-level measurement, not a matched-fish one.\n"
            "CONTEXT: gates green — check_all quick 15/15, dist build-39 sha ad2395ef unchanged. Nothing packaged or deployed by this registration.\n"
            "YOUR CALL: reply 'skew fish shadows' to schedule the candidate for the next package (promotion and deploy stay separately gated), or 'keep fixed-centre shadows' and the candidate is dropped."},
    {"vid": "V-01", "card": "device-eyes-32", "status": "signed",
     "title": "v0.25.32 device eyes (TV): humuhumu in-cruise bob + FISH-MOVE-05 turn/dash/rest + queen-turn read",
     "ask": "Leave the TV idle ~2 min to start Aquarium, then reply with three verdicts: "
            "(1) humuhumu cruising - does the bob read as swimming, not rocking (uBob 0.012 re-film, row 16)? "
            "(2) turns/dashes/rests - do fish look towed-along, bank into turns, settle at rest (FISH-MOVE-05)? "
            "(3) queen angelfish nose-on turns - any fused 'cyclops' eye frame (yaw cap, row 20 context)?",
     "signed": "VERDICT 2026-11-23 (device + cruise-GIF session): bob PASS, FISH-MOVE-05 PASS on TV, "
               "queen cyclops FAIL ('still a bit of a cyclops' despite the 45-deg cap). Device evidence "
               "folded into VERIFY-07 (route-2 candidate fix pending)."},
    {"vid": "V-02", "card": "tang-s2c-ink-green", "status": "signed",
     "title": "Tang fleet legend + f6 waiver -> promotion sign-off",
     "signed": "SIGNED OFF + EXECUTED 2026-11-23: 'Both look right - promote'. 18 sheets promoted "
               "(5e21846), attestations merged, all gates green (5B) - full record in DECISION-LOG."},
    {"vid": "V-04", "card": "pkg-33-pending", "status": "signed",
     "title": "DEPLOY WORD v0.25.33 (tang fleet art on device)",
     "ask": "Reply 'deploy 33' when the package should go to Melly's Roku. Recommended AFTER the V-01 "
            "watching, since deploying replaces the build you are judging. Evidence: hub card pkg-33-pending.",
     "signed": "DEPLOY WORD GIVEN + EXECUTED 2026-11-23: v0.25.33 (tang fleet art) installed md5-identical, identity MATCH, boot line v0.25.33 start, fps 59.8, uptime advancing - VERIFIED."},
    {"vid": "V-05", "card": "row10-eel-refs", "status": "signed",
     "title": "REEF-07 eel-substrate reference PICKS + grain-texture decision",
     "ask": "Open the shortlist sheet on card row10-eel-refs and reply with (1) your picks A-G "
           "(recommendation: C+A core, B composition, F anatomy; E as hi-res texture; G posture-only), "
           "and (2) sand-grain law: procedural grain in the bake (recommended - no ref is raking-lit) "
           "or defer grain and re-capture later.",
     "signed": "SIGNED 2026-11-23: recommendation taken - C+E core, B spacing, F anatomy, G posture-only; PROCEDURAL grain ruled (no raking-lit ref exists). REEF-07 re-capture lane unblocked."},
    {"vid": "V-06", "card": "row9-ref-sweep", "status": "signed",
     "title": "ROW-9 reference PICKS: substrate-palette anchors (A) + humuhumu donors (B)",
     "ask": "Open the shortlist sheet on card row9-ref-sweep and reply with (1) which A-refs become "
           "the palette law anchors (recommendation: A1 core teal/sand, A2 shaft structure, A4 brightness "
           "ceiling; A5/A6 optional), and (2) humuhumu donors (recommendation: B2 pose, B1 texture, "
           "B4+B5 anatomy/pigment truth - no PD live lateral exists, CC is reference-grade use only).",
     "signed": "SIGNED 2026-11-23: recommendation taken - palette anchors A1+A2+A4; humuhumu donors B2 pose / B1 texture / B4+B5 anatomy. LIFE-RUNTIME-PROMO upstream input unblocked."},
    {"vid": "V-07", "card": "queen-r2-e2", "status": "signed",
     "title": "Queen face-fix E2 verdict: PROMOTE / CORRECT / HOLD",
     "ask": "Look at card queen-r2-e2: the legend row (candidate vs shipped, production size) and the "
           "eye-read strip/GIF (does the nose-on face read as a fish, not a mask?). Reply promote (start "
           "the promotion slice: registry+manifest+package, deploy stays separately gated), correct "
           "(name what reads wrong), or hold. The 45-degree yaw cap stays shipped regardless.",
     "signed": "PROMOTE 2026-11-23: queen face-fix goes to production bytes (registry flip + manifest + package); yaw cap stays shipped; retirement = separate later slice; deploy separately gated."},
    {"vid": "V-08", "card": "pkg-34-pending", "status": "signed",
"stories": ["FISH-ART-07"], "title": "DEPLOY WORD v0.25.34 (queen face fix on device)",
     "ask": "Reply 'deploy 34' when the queen face-fix package should go to Melly's Roku. It also "
           "contains the already-signed tang art (33 shipped first, so this is the queen delta). "
           "After deploy: eyes on nose-on turns - the cyclops should be gone.",
     "signed": "DEPLOYED + WITNESSED 2026-11-24 (V-08 word). Identity MATCH md5 ce6fbd73 18131557 B; runtime live: boot v0.25.34 start, stats advancing t=60s fps=59.1 (the earlier BACKLOG-replay false-read did not recur). Incident, same evening: the first deploy run's --full gate re-baked the tree mid version-bump and briefly installed REEF-07 floor bytes labeled 34; rolled back and redeployed canonical 34 (floor 43f7f95d, queen sheets) with witness. Cyclops TV check rides tonight's viewing (unlocks yaw-cap retirement)."},
    {"vid": "V-09", "card": "palette-ab", "status": "signed",
     "stories": ["REEF-04"], "title": "PALETTE VERDICTS x5 (anchor audit A/B)",
     "ask": "Round-1 pairs on this card + round-2 what-ifs on card `palette-ab2` (ship left, candidate right; all pixel-registered, zero clips) — answer "
            "per delta: (1) uTop violet -> pale green? reverses the PSYCHE pass. (2) warm sand tint? (dapple "
            "witness number re-baselines if yes; fleet legend gate owed). (3) shafts x2.4? supersedes the "
            "11-20 '0.045 stands' close - that A/B read as imperceptible at its presentation; this one lands "
            "at your picked anchors' level. (4) if 3 is yes: lattice v2 (~0.31+0.098*i, flatter falloff) to "
            "put 4-5 columns on-frame. (5) fog line ~0x6e98ad + uMid!=uLow reading of law #2? No repo bytes "
            "moved; water.js md5 byte-identical throughout.",
             "signed": "VERDICT 2026-11-24 (walk-through session): APPLY 2-5, KEEP violet ceiling (delta 1 declined). Applied: warm sand 0x74b3b0->0xf7ddbe, shaft amp x0.108, lattice-v2 5 columns, fog quad 0x6e98ad (uMid==uLow kept). Execution queued behind the running AB3 temp-edit lane (water.js conflict law); witness numbers + combo frame on cards palette-ab/ab2."},
    {"vid": "V-10", "card": "reef07-eelsub", "status": "signed",
     "stories": ["REEF-07", "LIFE-01"], "title": "REEF-07 SUBSTRATE VERDICT (promote / correct / hold)",
     "ask": "(1) 3x colony crop: does the procedural grain read as raked sand at display size (your "
            "grain ruling 2026-11-23), or too busy? (2) A/B full floor + delta map: anything reading as "
            "speckle/dots? (3) the 4-burrow colony (374/536/692/854) vs your picked refs' spacing. If "
            "green: I promote candidate 4cf87f02 (one-file md5-anchored sand swap) + tool-regenerated "
            "4-anchor manifest for the next gated package; creatures stay dark-on until LIFE-RUNTIME-PROMO "
            "regardless. Note: a full-suite packaging side effect briefly baked the candidate manifest "
            "into dist - caught, reverted, production zip re-witnessed 175/0 byte-identical (see log).",
             "signed": "VERDICT 2026-11-24: PROMOTE. Raking-grain floor 4cf87f02 + spacing law 160/4 committed 114750b; first accidental full-suite pass of the promoted bytes inside the v34-repack incident; explicit battery + build-35 packaging tracked on pkg-35 card / V-12."},
    {"vid": "V-11", "card": "fishmove02", "status": "signed",
     "stories": ["FISH-MOVE-02"], "title": "ROW 8 posture re-present: RELEASE / CORRECT / STRIKE",
     "ask": "One word after ~2 minutes of looking. (1) The two 11-cell sheets: do climb / dive / bank read "
            "on the NEW heads — is the 11-20 'too pointy' objection gone? (2) Snout A/B: left = the art you "
            "rejected, right = what ships now, same rig same rung. (3) Bank A/B rows 1-2: same rungs, both "
            "byte generations. Verdict = RELEASE (schedule the posture fleet batch: more species + art-table/"
            "runtime selection, gates separate) | CORRECT (name the cell that reads wrong) | STRIKE (row "
            "considered answered). Two sub-rulings, answer with the verdict or defer: (a) the two proxy bars "
            "were calibrated on rejected art — re-derive on scan geometry, or keep and accept the documented "
            "misses; (b) at the 110 px catalog cell the +/-16 bank separates by 2.1 px (yellow) / 0.2 px "
            "(achilles) — keep that rung, or ship pitch + hardbank only.",
             "signed": "VERDICT 2026-11-24: RELEASE. Posture fleet batch scheduled (species spread + art-table/runtime cell selection); sub-ruling (a) proxy-bar re-derivation and (b) +/-16 rung ride that batch as its first steps. Slice plan: studio+bake lane, gates separate, no runtime until batch review."},
    {"vid": "V-17", "short": "eels on? mark strength?", "card": "creatures-39", "status": "signed",
      "signed": "VERDICT 2026-11-26 (OpenCode click): keep parked",
     "unblocks": ["LIFE-01"], "stories": ["LIFE-01"],
     "title": "Turn the garden-eel colony on (creaturesEnabled -> true), and pick the burrow-mark level",
     "ask": "WHAT THE FLAG DOES: it is the last byte between the promoted eel art and your TV. Everything else on this story is signed already - the sheet (2026-11-21), the display size (2026-11-22, ACCEPT), and the raked sand it sits in (v0.25.35). The runtime spawns at the four promoted burrows and the colony cap is 4 members.\n"
            "WHAT I WITNESSED, FLAG ON, IN A /tmp COPY (the tree keeps the flag false): the build boots clean and the eels appear at all four burrows - `creature art: built garden eel set=457KiB`, four `at burrow x374/536/692/854` prints, and zero `no bitmap memory`, zero `no burrow mark`, zero page errors. At night the colony retracts into its holes and nothing new spawns after dusk (the transition run's last spawn was 35 s before the light bucket flipped). The art-set fix also cut the eels' footprint from 682 KiB to 457 KiB.\n"
            "WHAT I CHANGED ON MY OWN CALL: the plan's burrow mark used the big shadow cell. Against the 1:1 eel that is a defect, not a taste call - a 196 px mark on burrows 162 px apart merges into one dark band along the seabed (measured: open sand between burrows -39% brightness, 49% of that row near-black vs 3% unmarked). I switched it to the small cell, which fits the spacing (gap -5%) and keeps the collar on the mouth. Strength is still your word: small[0] ships now, small[1] and small[2] are softer, or no mark at all.\n"
            "LIMITS, STATED: the simulator is not the TV. No bitmap-heap pressure, no hardware scaler, and spawns are unseeded so every run differs. A hold is cheap - parked costs nothing.\n"
            "YOUR CALL: reply 'eels on' (with 'mark OK' / 'softer' / 'faintest' / 'no mark') to have the flag flipped in the next build and witnessed on the device per the runbook, or 'keep parked' to leave this closed and logged."},
    {"vid": "V-15", "short": "depth tint OK?", "card": "depth-tint-39", "status": "signed",
     "unblocks": ["ROKU-06"], "stories": ["ROKU-06"],
     "title": "Depth tint on mid and far fish: right, softer, or harder",
     "ask": "WHAT CHANGES ON TV: Fish swimming in the middle and back of the tank take on a slight water cast and lose a little red; front-band fish are deliberately untouched so you have a control.\n"
            "WHAT TO CHECK: The first figure is the instrument to judge - the SAME fish (real shipped artwork) drawn through the real shading maths at each depth, day and night. The far fish should read as further away, not pale or ghostly, and night must stay readable. The second figure is the full tank for atmosphere only; the simulator never spawns the same two fish twice, so it cannot be a before/after.\n"
            "YOUR CALL: 'tint OK' to ship these values as tuned, or 'softer' / 'harder' naming the bucket and the fault (for example 'far red too low', 'mid too subtle'). Night legibility is the risk I would look at hardest.",
     "signed": "VERDICT 2026-11-25 (human word: 'Pass on VERIFY-15 on my end'): TINT OK — ship as tuned. Mid/far fish read as more distant without pale/ghost wash; night silhouettes and eye/body markings remain legible, and dimming stays consistent with the near control. Full-tank day/night context is clean. Evidence (ROKU06-TINT-PREDICTED.png + ROKU06-TINT-CONTEXT.png) matches the shipped tint values, so no re-shoot is needed."},
    {"vid": "V-16", "short": "reef-base dark patches: intended or holes?", "card": "reefbase-voids", "status": "signed",
      "unblocks": ["REEF-06e"], "stories": ["REEF-06e"],
      "title": "The near-black patches along the reef base: shadow, burrow, or a hole in the sand",
      "ask": "WHAT YOU ARE LOOKING AT: this is NOT new and NOT a regression - the same pixels are in the build "
             "running on the TV right now (v0.25.35). It surfaced while I was shooting the depth-tint frames.\n"
             "WHAT I MEASURED: I split every dark patch along the reef base into two classes by whether the pixels "
             "hold any light at all. Six of nine are ordinary soft shading (0-3% near-black). THREE are not: they "
             "hold solid black - 59%, 34% and 19% of their pixels are below luma 25, and the worst is 69% darker than "
             "the sand around it. A real contact shadow keeps bounce light; these do not.\n"
             "WHY IT MIGHT BE WRONG: the law on record says painted light tapers to zero AT the seabed line, and the "
             "fish-shadow reference depth is ~9.5%. REEF-06e L1 capped the seam STEP where rock meets sand but never "
             "measured the FLOOR, so a fully black pocket under a rock foot passed that gate unseen. Each of the three "
             "also sits directly above the brightest caustic pool in the frame, and that contrast is what makes the "
             "eye read 'hole' rather than 'shadow'.\n"
             "YOUR CALL: 'intended' (they are burrow or crevice mouths - leave them, I log the ruling and close the "
             "question), or 'holes' - and if holes, name the fix you prefer: put a floor under the contact shadow so "
             "no reef-base pixel is fully black, or let them read deliberately as openings (dark but with a lit rim). "
             "Either way it is art work on the reef bake: a separate slice, and it does not touch build 39.",
      "signed": "VERDICT 2026-11-25 (human word: 'Lift shadow floor'). Reviewed the void-probe figure "
             "(shots/REEFBASE/REEFBASE-void-probe.png) and ruled HOLES, floor direction: the three solid-black "
             "reef-base patches are too dark — raise the darkest shadow floor while preserving natural "
             "overhang/contact shading. Not intended openings, and the lit-rim route is declined. Implementation "
             "is the REEF-06e follow-up reef-bake art lane: this verdict changes no reef bytes and deploys "
             "nothing; no art fix has shipped yet."},
     {"vid": "V-14", "short": "deploy 39 (bundled)?", "card": "pkg-39-pending", "status": "signed",
     "unblocks": ["ROKU-05", "LIB-01"], "stories": ["ROKU-05", "LIB-01"],
     "title": "Deploy v0.25.39 - the bundled build (turn-art memory fix + depth tint)",
     "ask": "WHAT IS IN IT: The invisible half is the turn-art memory fix - lazy turn sheets are now counted in the 40 MiB fish-art budget and freed when a species retires, instead of piling up for the whole session (it protects the same bitmap-heap wall behind the v0.25.29 wake-failure loop). The visible half is the depth tint, whose verdict is in: VERIFY-15 TINT OK (human word, 2026-11-25).\n"
            "WHAT TO CHECK: Nothing to eyeball for the memory fix - the chart below is the witness (a 382-second simulated run with the budget forced to 6 MiB so retirements had to happen; the counters reach exactly 0 KiB, then re-climb as species wake). On the TV: about 60 fps and fish still turning normally.\n"
            "YOUR CALL: Reply 'deploy 39' to put the bundled build on the TV, or 'hold' to leave v0.25.35 running. VERIFY-15 came back TINT OK (2026-11-25), so the tint half is no longer holding this word. The garden-eel work in this build is invisible (the flag is still false), so it does not change what you would see on the TV; the eel decision is VERIFY-17.",
      "signed": "DEPLOYED + WITNESSED 2026-11-25 (human word: 'Deploy 39'). Identity MATCH v0.25.39 — dist/aquarium.zip 18,186,580 B sha256 ad2395ef6daadbcf… installed on Melly's Roku (3830R, OS 16.0.4) with identical on-device md5; check_all 18 pass / 0 fail before upload; verify_deploy --observe=8 exit 0: active app dev/ssvr Aquarium, uptime advancing 420→480→540→660 s, fps 56.9–59.9, fish 14–23 with territory/cleaning behaviors, zero error/panic/exception lines; screensaver auto-started after ~140 s idle, no PowerOff. Deploy word only — garden eels stay OFF (flag false) and the open words VERIFY-17/18/19 are unaffected by this verdict."},
    {"vid": "V-13", "short": "queen eyes OK?", "unblocks": ["FISH-ART-07"], "card": "device-eyes-32", "status": "signed",
     "stories": ["FISH-ART-07"], "title": "TV EYEBALL: queen nose-on turns on v0.25.34 (cyclops gone?)",
     "ask": "Watch the queen angelfish turn toward camera on v0.25.34: CLEAN (cyclops gone) or STILL FUSED.",
     "signed": "VERDICT 2026-11-24: PARTIAL / STILL BRIDGED — 'two different dots, but still one dark band around both'. Yaw cap stays shipped (cap-slice NOT retired)."},
    {"vid": "V-12", "short": "deploy 35", "card": "pkg-35-pending", "status": "signed",
     "unblocks": ["LIFE-01", "REEF-07"], "stories": ["REEF-07", "LIFE-01"],
     "title": "Deploy v0.25.35 to TV (raked foreground sand)",
     "ask": "Updates the smooth foreground sand to raked grain texture (eels stay OFF). Check the Before vs After tank comparison and 2x foreground cove zoom below — note the crisp edge near the rocks where the raked grain mask ends. Reply 'deploy 35' to ship as-is, or 'hold — blend sand edge' to soften that transition first.",
     "signed": "DEPLOY WORD GIVEN + EXECUTED 2026-11-24: v0.25.35 installed on <ROKU_DEV_IP>, identity MATCH md5 1342dd46 18184501 B, runtime LIVE (boot line v0.25.35 start, fps 59.7, stats advancing, zero errors), ROKU-01 gate 17/17 green first."},
    {"vid": "V-03", "card": "reef05r-closed", "status": "signed",
     "title": "fg_left 'bare sand run' art call",
     "signed": "CLOSED 2026-11-23: measured not-a-visible-defect (composite 0 px); no art. Related "
               "tooling findings ruled same round (determinism_check retired, C3 verdict split)."},
 {"vid": "V-76", "card": "eye-law-rule-card-76", "status": "signed",
      "signed": "VERDICT 2026-12-09 (OpenCode click): A - make the ring shape the rule: the arc decides for every fish, bright ones included, and the brightness number is reported but never fails a fish. Evidence on the card: per-rung fleet digest (pilot/fixtures/v76_rung_digest_v1.txt) and the discriminating-cells panel (v76_options_panel_v1.png) - the four shape-PASS/brightness-FAIL fish and the three shape-dead/brightness-near cells are measured there. Human-verified baseline is 3 rows, stated on the card.",
  "title": "Which rule should the eye check use: the ring shape, the brightness, or your eye?",
  "short": "I measured the eye check on all 24 fish. The ring shape decides it, and the brightness rule "
            "does not decide anything today - so the question is what the gate should bind on. Three fish "
            "you accepted pass below the brightness bar, and 8 bright fish are never judged at all.",
  "stories": ["FISH-ART-10", "FISH-ART-08"], "unblocks": ["FISH-ART-10"],
  "options": [
    {"label": "A ring shape rules", "verdict": "A - make the ring shape the rule: the arc decides for every fish, bright ones included, and the brightness number is reported but never fails a fish."},
    {"label": "B leave it", "verdict": "B - leave the check as it is: same 8 pass, same 5 fail, and 8 bright fish stay outside the rule."},
    {"label": "C report and look", "verdict": "C - the check reports only, and eyes are signed off by looking at a contact sheet of every fish at tank size."},
    {"label": "D pupil rule", "verdict": "D - judge the dark pupil instead of the ring, knowing two accepted fish already fail that bar."}],
  "ask": "See the card body: the hub renders the curated card text, not this field."},
{'ask': 'Choose A to keep the 28 degree entry, B to move entry to 40 degrees, or C to move entry to 50 '
        'degrees. On 50 degree entry sharp turns used 3.57% of fish time. Changing threshold is a code edit '
        'that waits for your word and runs all test suites after applying.',
 'card': 'bank-restraint-choice-77',
 'created': '2026-12-23',
 'options': [{'label': 'A keep 28 deg',
              'verdict': 'A - keep bank entry at 28 degrees and leave fish_behavior.brs unchanged.'},
             {'label': 'B set entry 40 deg',
              'verdict': 'B - set bank entry to 40 degrees and update the FM09 boundary probes as measured.'},
             {'label': 'C set entry 50 deg',
              'verdict': 'C - set bank entry to 50 degrees and update the FM09 boundary probes to match.'}],
 'short': 'All 18 bank picture pairs are ready and pass size checks. On gentle test turns 28 degrees banks '
          '4.16% of time while 40 degrees banks 0.00%. On sharp turns 40 degrees still banks cleanly.',
 'signed': "VERDICT 2026-12-24 (OpenCode click): B - set bank entry to 40 degrees and update the FM09 boundary probes as measured.",
 'status': "signed",
 'stories': ['FLEET', 'BEH'],
 'title': 'Turn bank poses: keep 28 degrees, or use the calmer 40 degree entry?',
 'unblocks': ['a calm choice for how often fish bank on turns'],
 'vid': 'V-77'},
{'ask': 'Choose A to keep the full 3D fan scan at [3, 26], or B to author a fresh close-range fan texture '
        'and trial it first. No studio file was edited by the trial.',
 'card': 'near-fan-scale-trial-78',
 'created': '2026-12-23',
 'options': [{'label': 'A keep 3D scan',
              'verdict': 'A - keep the full 3D scan on the near [3, 26] fan; leave reef.js unchanged.'},
             {'label': 'B new near texture',
              'verdict': 'B - author a fresh near-range fan cutout texture and run a scale trial before any '
                         'reef.js edit.'}],
 'short': "Scaling the far fan card to match the close fan's height needs a 35.66 times increase and renders "
          'as a faint grey box with 2.875 times poster outline area.',
 'signed': "VERDICT 2026-12-24 (OpenCode click): A - keep the full 3D scan on the near [3, 26] fan; leave reef.js unchanged.",
 'status': "signed",
 'stories': ['REEF-05'],
 'title': 'The last close sea fan: keep the 3D model, or build a fresh flat card texture?',
 'unblocks': ['closing the near-fan holdout for REEF-09'],
 'vid': 'V-78'},
{'ask': 'Choose A to leave all special turn, yaw and bank art as it is today, or B to apply night tint '
        'across all three with the pre-tested loader changes. Applying B changes runtime code only after '
        'your word and runs all gates.',
 'card': 'night-tint-polish-79',
 'created': '2026-12-23',
 'options': [{'label': 'A leave as is',
              'verdict': 'A - leave turn, yaw and bank loaders un-dimmed to match current shipped turn '
                         'behavior.'},
             {'label': 'B fix night tint',
              'verdict': 'B - dim bank and turn/yaw sheets with the same light factor as swim using the '
                         'tested loader changes.'}],
 'short': 'Swim art dims to 0.8 at dusk and 0.6 at night. Turn, yaw and bank art skip that dimming, giving a '
          '1.25 times dusk and 1.67 times night brightness jump.',
 'signed': "VERDICT 2026-12-24 (OpenCode click): B - dim bank and turn/yaw sheets with the same light factor as swim using the tested loader changes.",
 'status': "signed",
 'stories': ['FLEET'],
 'title': 'Night brightness of turn and bank pictures: keep as is, or dim them like swim?',
 'unblocks': ['even night and dusk brightness across swim and turn poses'],
 'vid': 'V-79'},
{'ask': 'Choose A to keep current bank lighting as filmed, or B to match bank cells to swim brightness. '
        'Option B brings max swim mismatch from 39.39 to 0.48 and pose-to-pose gap from 58.2 to 0.62 with 0 '
        'gate fails on 36 sheets, then runs all gates.',
 'card': 'bank-tone-continuity-80',
 'created': '2026-12-23',
 'options': [{'label': 'A keep film lighting',
              'verdict': 'A - keep current bank sheet lighting as filmed; no image files change.'},
             {'label': 'B match swim brightness',
              'verdict': 'B - promote the hue-preserving swim-brightness-matched bank sheets and re-run full '
                         'gates and credits.'}],
 'short': 'Film lighting makes one bank pose darker and the other brighter by up to 39.39 luma units against '
          'swim on 18 catalog species. A hue-preserving candidate brings the worst swim gap to 0.48.',
 'signed': "VERDICT 2026-12-24 (OpenCode click): B - promote the hue-preserving swim-brightness-matched bank sheets and re-run full gates and credits.",
 'status': "signed",
 'stories': ['FLEET', 'FISH-ART'],
 'title': 'Bank picture brightness: match each bank pose to its swim brightness, or keep lighting from the '
          'film?',
 'unblocks': ['even brightness when a fish enters a bank pose on climb vs non-climb'],
 'vid': 'V-80'},
{'ask': 'Choose A to keep the Store starter without bank art (headroom stays 394055 bytes), or B to bundle '
        'the 5 right-facing starter bank sheets (package becomes 3617957 bytes, headroom 282043 bytes '
        'against the 204800 byte floor, self-test exit 0).',
 'card': 'store-starter-bank-81',
 'created': '2026-12-23',
 'options': [{'label': 'A keep Store lean',
              'verdict': 'A - keep Store starter allowlist without bank sheets; bankPose stays off on Store '
                         'starter builds.'},
             {'label': 'B bundle 5 bank R sheets',
              'verdict': 'B - include bank_<stem>_r.png in Store starter allowlist and price only _r bank '
                         'files, then run full gates and Store boot.'}],
 'short': 'The Store starter archive bundles 0 bank sheets and mis-prices 5 of its 7 starter fish as '
          'additions. Adding 5 right-facing bank sheets costs 112012 bytes and leaves 282043 bytes of '
          'headroom.',
 'signed': "VERDICT 2026-12-24 (OpenCode click): B - include bank_<stem>_r.png in Store starter allowlist and price only _r bank files, then run full gates and Store boot.",
 'status': "signed",
 'stories': ['REL-02', 'FLEET'],
 'title': 'Store starter package bank poses: include bank art for the five banked starter fish, or keep the '
          'smaller download?',
 'unblocks': ['Store starter decision on bank turn sidecars and store pricing consistency'],
 'vid': 'V-81'},
    {'vid': 'V-82', 'card': 'reef06-floor-lift-82', 'status': "signed",
      "signed": "VERDICT 2026-12-24 (OpenCode click): V-82 = A (mild floor lift): promote fg_left.png, fg_right.png, mid_reef.png from tools/webgl/pilot/fixtures/reef06_lift_cand/A/ into images/scenery/ (sha256 pinned in pilot/fixtures/reef06_floor_lift_cand_v1.txt), run full release gates, commit on main; no TV deploy without separate deploy word.", 'title': 'Dark reef overhangs: lift shadows a little, lift them more, or keep them?', 'short': 'Two lifted Option A rock-layer versions pass all floor and light checks. Pick mild lift A, medium lift B, or keep current overhang shadows C.', 'ask': 'Choose A (mild floor lift), B (medium floor lift), or C (keep current shadows). A or B copies only fg_left.png, fg_right.png, and mid_reef.png from the pinned fixture folder, then runs full gates. Television deploy stays separately gated.', 'options': [{'label': 'A mild floor lift', 'verdict': 'V-82 = A (mild floor lift): promote fg_left.png, fg_right.png, mid_reef.png from tools/webgl/pilot/fixtures/reef06_lift_cand/A/ into images/scenery/ (sha256 pinned in pilot/fixtures/reef06_floor_lift_cand_v1.txt), run full release gates, commit on main; no TV deploy without separate deploy word.'}, {'label': 'B medium floor lift', 'verdict': 'V-82 = B (medium floor lift): promote fg_left.png, fg_right.png, mid_reef.png from tools/webgl/pilot/fixtures/reef06_lift_cand/B/ into images/scenery/ (sha256 pinned in pilot/fixtures/reef06_floor_lift_cand_v1.txt), run full release gates, commit on main; no TV deploy without separate deploy word.'}, {'label': 'C keep shadows', 'verdict': 'V-82 = C (keep current Option A shadows): close REEF-06 floor-lift item keeping shipped Option A layers; record choice on REEF-06 and APPROVALS; no art change, no deploy.'}], 'stories': ['REEF-06'], 'unblocks': ['REEF-06 shadow-floor closure after promotion or C close', 'REL-07 reef shadow visual clause'], 'created': '2026-12-24'},
]


def vlabel(v):
    """THE label humans see and quote: VERIFY-NN (law 2026-11-23)."""
    return "VERIFY-" + v["vid"].split("-")[1]


# ---------------------------------------------------------------------------
# PROSE LEFTOVER GUARD (ROKU-06 half 1, 2026-11-24). The hub page renders ONLY
# from CARDS + VERIFY above — the old --with-scanned mode that merged phrase-mined
# prose rows into the card queue was retired (nothing ran it; the generated page
# had zero auto- entries). scan_docs() now exists for one job: proving that no
# still-open human ask lives only in prose. Every line it finds must be covered:
#   (1) the line itself cites a live verify id (VERIFY-NN / V-NN from VERIFY), or
#   (2) PROSE_LEDGER has a fragment of the line pointing at its registry home.
# An uncovered line shows up in the 🔈 PROSE LEFTOVERS section on index.html and
# makes --check FAIL, until the orchestrator converts it into a VERIFY entry
# (preferred — the registry is the single source of truth) or, if a registry item
# already supersedes it, adds a ledger note naming that item. Never add a ledger
# row silently: the note must cite the VERIFY id / card that really covers it.
# ---------------------------------------------------------------------------
PROSE_VID = re.compile(r"\b(?:VERIFY-\d+|V-\d\d)\b")

PROSE_LEDGER = {  # lowercase fragment of the prose line -> superseded by
    "film remaining species with the tang5-corrected":
        "history (11-13 filming batch): fleet art arc closed via VERIFY-02 + cards tang-s2c-ink-green / pkg-33-pending",
    "loft-species filming batch":
        "card loft-turn (loft/turn loops ACCEPTED, closed 2026-11-22)",
    "loft pancake fix batch done":
        "card loft-turn (loft/turn loops ACCEPTED, closed 2026-11-22)",
    "black pixels are a resampler artifact":
        "cards tang-ink-ruling / tang-s2c-ink-green + VERIFY-02 (tang fleet promoted)",
    "eye residual: authored skin yellow excess":
        "history (11-12 tone residuals): fleet re-gated since, VERIFY-02 signed",
    "final six: all green":
        "VERIFY-02 signed + fleet legend cards (anthias-v2 / moorish-v3 / pink-maomao)",
    "moorish face candidate":
        "card moorish-v3 (v3 skin PROMOTED, approved 2026-11-16)",
    "lobe containment measured":
        "history (11-15 hero-lobe era): reef art arc closed via VERIFY-03 + card reef-to-device",
    "lobe strict-containment variant":
        "history (11-15 hero-lobe era): reef art arc closed via VERIFY-03 + card reef-to-device",
    "direct-2d turn sheet + full gate on final bytes":
        "direct-2d route promoted — cards pink-maomao / anthias-v2 / spotfin-audit",
    "155 px bare stretch at the sand line":
        "VERIFY-03 CLOSED (measured not-a-visible-defect) + card reef05r-closed",
    "fish-collision proxies: closed measured":
        "card device-oom (row 1 CLOSED 11-21); device eyes now VERIFY-12 / VERIFY-13",
    "three shoulders measured, one rejected":
        "same art-call class closed by VERIFY-03 + cards reef06e-verdicts / reef-to-device",
    "still open in reef-05":
        "VERIFY-03 CLOSED + card reef-to-device (REEF-06c/d shipped the replacements)",
    "'art call' framing corrected":
        "VERIFY-03 CLOSED + card reef05r-closed",
    "fleet legend) awaits":
        "history (11-18 pre-promotion state): fleet promoted, VERIFY-02 signed",
    "call to refine/revert":
        "card bob-vs-propulsion (humuhumu re-film executed) + VERIFY-01 signed",
    "pending eye review of the paler 15%-flag sail":
        "card achilles-sail CLOSED 2026-11-22 (sail KEPT, human batch)",
    "nose-on fusion is geometric":
        "cards fish-art07 / queen-r2-e2 (VERIFY-07 signed; device re-check open as VERIFY-13)",
    "re-sculpt budget (2) are the human":
        "queen arc registry: VERIFY-07 signed; device eye open as VERIFY-13",
    "candidate eye review pending":
        "VERIFY-07 signed (queen R3 evidence on card queen-r2-e2)",
    "awaits the human eye gate on the pilot":
        "VERIFY-11 signed (ROW 8 RELEASE) + card fishmove02",
    "integration needs the human word":
        "VERIFY-11 signed (ROW 8 RELEASE) + card fishmove02",
    "changed and need the eye on hardware":
        "open device eyes are VERIFY-12 (deploy 35) + card creatures-p-anchors (gated promo)",
    "needs its own bake + the human":
        "card moray-sheet (sheet ACCEPTED 11-22; bytes promo gated under LIFE-RUNTIME-PROMO)",
    "device deployment still needs the human word":
        "VERIFY-12 open (deploy word for v0.25.35)",
    "rglob`-searching":
        "meta: ROKU-06 story text describing this scanner itself — not a pending item",
}


def prose_leftovers():
    """Prose-found pending lines whose open-ask status has no registry home.
    Returns (leftovers, scanned_count)."""
    ids = {v["vid"].upper() for v in VERIFY} | {vlabel(v) for v in VERIFY}
    leftovers = []
    scanned = scan_docs()
    for e in scanned:
        if any(m.group(0).upper() in ids for m in PROSE_VID.finditer(e["line"])):
            continue
        low = e["line"].lower()
        if any(frag in low for frag in PROSE_LEDGER):
            continue
        leftovers.append(e)
    return leftovers, len(scanned)


EVIDENCE_CAPTIONS = {
    "baked_cells.png": "Four ways of looking at one garibaldi eye, all measured by the same probe on cell 0 of a "
                       "12-frame sheet. Row 1 is the shipped art: 2 ring pixels near the pupil, ring step -49.6. Row "
                       "2 is an UNPAINTED bake of the keyed cutout V-61 named: 22 pixels and +5.3, so the ring is "
                       "already there with no paint at all. Row 3 is the flat band the verdict quoted (44 pixels) and "
                       "row 4 the fish's own ring grown 10 pixels outward (50). Note what the control also shows: a "
                       "duller, browner fish than row 1, which is the evidence that the shipped bytes did not come "
                       "from this cutout.",
    "build47_split.png": "The two archives that both answer to 0.25.47, re-packaged from git for this panel: the "
                          "television's 13,534,813 B (md5 b30e9f01…) above, HEAD's 13,535,208 B (md5 545d6742…) below. "
                          "All 188 files were compared and one differs, `source/diagnostics.brs`, which carries the "
                          "`sswait=` line. Judge which pack the number 47 should name: the device reports 0.25.47 and "
                          "has emitted that line 0 times in the 93 console reports recorded up to 01:03, so it is the "
                          "first archive, and the "
                          "deploy checker says so in its own words at the foot of the panel.",
    "AB_before_frozen.png": "BEFORE — the current runtime, frozen simulator at the same stage: bubbles are filled translucent discs with a near-centre highlight blob (the law's 'glowing dot' failure mode), and 61 of 160 recycles re-entered at random tank-wide positions instead of at a vent. Judge the sprite optics and where bubbles come from.",
    "AB_after_frozen.png": "AFTER — the candidate, frozen simulator: each sprite is a clear centre (water reads through) with a thin rim ring and a small specular glint on the upper-left rim, and all 185 recycles re-enter in the two plume columns (x=215, x=1010, ±15 px). Judge whether this reads as bubbles rising from vents rather than dots drifting anywhere.",
    "moray-crevice-f0f1.png": "The crevice-anchor proof, f0 (peek) and f1 (extended) on the shipped reef: the derived anchor (310, 542) puts the eel's base on real rock material inside a pocket x212–409 whose flanking lips overhang the floor by 65 px; facing -1, scale 1.0, reef behind 14.5%, higher-z foreground occlusion 0%. Judge whether the eel reads as anchored in a crevice, whether the coral-canopy overlap betrays the recess, and whether head/mouth/facing read as anatomy.",
    "LIFE01-2D-sheet.png": "The direct-2D candidate's four frames at 4x on checker: peek (top 35% of the body above the burrow), sway left (head -10px), sway right (head +10px), retracted (empty). Every corner is transparent and there is no ground plate - the sprite paints eel only, the sand stays the sand's.",
    "LIFE01-2D-vs-old.png": "Left: the parked loft-era sheet with its baked ground plate. Right: the PD-pigment candidate - the same public-domain Marco Almbauer photo pigment the cutout chain vetted, stood up and warped. Judge which one reads like a garden eel against your raked sand.",
    "LIFE01-2D-sway.gif": "The candidate's cycle, looping: peek, sway left, sway right, retract into the burrow. The arc is anchored at the burrow so the body never peels off its hole; pigment flows with the warp (luma delta +0.3/+0.2 vs source).",
    "REEF04-shaft-motion-ab.png": "BEFORE (constant drift) vs CANDIDATE at t=5/13/21 s, noon sim, upper-water band y20..220 with fish and clock masked, plus column mean-luma profiles and the verdict metrics. Judge what disappeared: the random shaft pileup glare (peak luma 241.9 → 190.8, p99.9 229.1 → 183.1) and any hard edges (max adjacent row/col deltas 162/186 → 126/126).",
    "REEF04-shaft-motion.gif": "The candidate's upper-water band, looping: each column sways around its lattice anchor while the columns breathe in and out of step — 2–3 stay bright while the others soften. Staggered breathing, never a synchronized blink.",
    "ACHILLES_T04-sheet-ab.png": "The sheet contract on the candidate bytes: the 24-cell t04 swim cycle and the 5-pose turn2 bend (bend=0.6) above the shipped t01c1 art at the same cell scale, the head-on A/B, and the gate metrics. Judge silhouette, fin read and the head-on body against the shipped fish — this is the art a promotion would bake.",
    "ACHILLES_T04-motion.gif": "The t04 candidate looping its swim cycle and turn arc, same rig and pacing law as the shipped fleet. The wave should travel head-to-tail and the turn should bank with the separate fins staying attached — no card flap.",
    "ACHILLES_T04-compare-3d.png": "The point of the rebuild: head-on and 3/4 renders, shipped t01c1 (left) vs candidate t04 (right). t01c1 is a pancake with an open midline canyon; t04 is a closed watertight trunk — 3D lips, eye domes, pectorals — with separate closed fins.",
    "ACHILLES_T04-turntable.png": "The t04 candidate from four angles on the turntable: closed trunk, separate dorsal/anal/pelvic/3D pectoral/crescent caudal parts, and the pinned dark achilles skin under studio light.",
    "LIFE01-scale-before-after.png": "The garden-eel verdict. Top row: the same burrow (x374) in five builds, each panel that build's most-extended frame of that eel, at 2x with no smoothing. Left is build 37, where the near depth value upscaled the signed sheet to 87x251 - the eel is bigger and softer. The four panels after it are the 1:1 art, differing only in the ground mark: the rejected big cell, then the small cell at levels 0/1/2. The numbers under each panel are measured darkening of the sand at the burrow and, more importantly, in the gap between burrows. Bottom strip: two adjacent burrows and the open sand between them, 1x, which is where the big-cell stripe shows.",
    "LIFE01-day-39-small0.png": "Build 39 flag-on, full tank, day: the colony at its burrows with the shipped small-cell mark. Spawns are unseeded, so the population in this frame is not the population in any other capture.",
    "LIFE01-day-old.png": "Build 37 flag-on, full tank, day, same rig. For atmosphere comparison only - different animals, different poses.",
    "LIFE01-night-new.png": "Night, flag on: the colony retracts and the burrows stay marked. What to look for is that no eel is standing above a hole in the dark.",
    "REEFBASE-void-probe.png": "The reef base in the day frame, with every dark pocket outlined. Yellow marks the class that holds NO light at all (at least 15% of their pixels below luma 25, which no bounce-lit shadow reaches); the six outlined in cyan are ordinary soft shading and are not in question. Below the frame: the two worst at 4x with no smoothing. Judge whether those black pockets read as burrow or crevice openings you would expect, or as a hole punched in the sand.",
    "REEFBASE-void-shadowAB-sim021-schoolcap.png": "The school-shadow A/B, frozen simulator, one frame: the same reef-base stretch before (left) and after (right) the overlap-count clamp. Before, the school's stacked shadows composite into a near-black pool with no bounce light; after, the pool lifts to 12.6-19.2 mean luma while single fish keep their full shadow. Different frames spawn different fish populations (the simulator is unseeded), so compare the pools, not individual fish.",
    "REEF04-evolving-caustics.png": "The sand under the evolving-caustics candidate, captured mid-cycle in the frozen simulator. Judge the quality of light, not the position of the web: same contrast and fineness as the shipped caustics, no brightness lift. The morphing itself is what the numbers on the card measure (shape correlation and band means across the 12 s cycle).",
    "ROKU06-TINT-PREDICTED.png": "Judge this one. The same fish - the real shipped artwork - drawn through the channel's actual shading maths at each depth, over the real day and night water colours. Near is the control (unchanged); mid and far carry the new tint. Red comes down, blue stays, and the day/night dimming applies equally to all three, so depth cannot compound with night.",
    "ROKU06-TINT-CONTEXT.png": "The candidate build running full-tank, day and night, for atmosphere only. The fish differ from every other capture - the simulator spawns unseeded - so this is not a before/after. The numbers below it are the measured shift across whole fish populations, with an open-water control showing the backdrop itself did not move.",
    "ROKU05-turn-kib-witness.png": "Memory witness, not a picture of the tank: turn-art bytes held (top) and graceful retirements (bottom) over a 382 s simulated run with the budget forced to 6 MiB. Both byte counters reach exactly 0 KiB at 145-155 s, then climb again as species re-wake.",
    "REEF07-TANK-AB-v34-vs-v35.png": "Full tank comparison: currently on TV (v0.25.34) vs Build 35 (v0.25.35). Eels remain OFF.",
    "REEF07-SAND-ZOOM-v34-vs-v35.png": "2x zoom on the foreground sand cove. Look at the sand grain and the crisp edge near the rocks.",
    "REEF07-S2-MOTION-cand-B.gif": "Caustic light drifting over the Build 35 raked sand (6x speed so motion is easy to see).",
    "E2-queen-eyeread-strip.png": "Queen angelfish nose-on yaw cells (0° to 90°). Note the two pupil dots with a dark band bridging across them at 67.5°–90°.",
    "V01-humuhumu-cruise.gif": "Humuhumu triggerfish in-cruise motion check (v0.25.32).",
    "HUMU-REFILM-bob-strip.png": "Humuhumu bob reduction before vs after strip.",
    "C-wave2-raccoon-filmstrip-24f.png": "Raccoon butterflyfish 24-frame swim direction check.",
    "FISHMOVE02-rung16-catalog.png": "Yellow tang at the 110 px catalog cell, one scale for every rung. ±16 differs by 1.9 px. ±31 shortens by 7.6 and 10.5 px.",
    "FISHMOVE02-bars-scan.png": "Old loft-era posture bars versus the scan-geometry replacement. The new law still catches a copied-sign turn and an erased dorsal.",
    "FISHART05-snout-closed.png": "Shipped yellow tang scan body, yaw 67.5 and 90. The snout is one solid volume. The midline is a seam, not a hole.",
    "FISHMOVE06-cbend-ab.png": "Same head yaw. Left column is the rigid card. Right column is the C-bend: the tail trails, the nose stays.",
    "FISHMOVE06-turn-arc-strip.png": "Five-cell turn2 arc. Top row rigid, bottom row C-bend, same scale, pivot held.",
    "FISHMOVE06-turn-arc.gif": "The turn, looping, cut from the BAKED C-bend frames. Left rigid, right C-bend. Studio zoom on top, 110 px catalog cell below.",
    "FISHMOVE06-cbend-sheet-ab.png": "Production rigid sheet (left) versus the baked C-bend sheet (right), the actual catalog bytes side by side at their shipped cell size.",
    "turn2_yellow_tang_r.png": "The baked C-bend turn2 sheet, right-facing: five poses 0-90 deg in a 550x78 sheet, 110x78 cells, pivot held. Gate numbers are on the card.",
    "turn2_yellow_tang_l.png": "The baked C-bend turn2 sheet, left-facing: byte-exact mirror of the right sheet (turn2_check mirror check PASS).",
    "FISHART07-goggles-ab.png": "THE headline: queen head-on, candidate v4 (RAW 3D UV, left) vs shipped v3 (flat projection UV, right), with a 6x eye-line zoom row. v3's side-projection skin paints one continuous 316 px dark band straight across the forehead midline — the goggles. v4 keeps the sculpt's own 3D UV and reads as two separate eye segments with a 545 px bright forehead gap: two real eyes, clean teal between.",
    "FISHART07-v4-evidence.png": "The v4 candidate on the turntable — rebuilt from the raw 3D sculpt keeping its own 3D UVMap + texture (40,977 verts / 81,974 tris, filtered skin, fin_s transferred from production v3's anatomical flags). This is the geometry a promotion would bake.",
    "FISHART07-sheet-ab.png": "The sheet contract: shipped v3 vs v4 candidate swim (24 cells) and turn2 (5 poses, bend 0.6) at production cell scale, with the full gate-metrics block — mirror-exact, 0 holes, nose-right IoU gap 0.195, wave R²=0.91, turn2 G1–G6 PASS, and the WARN lines (speckle −3.8% vs the 15% target; dorsal wash −16.7 luma) printed honestly.",
    "FISHART07-motion.gif": "The v4 candidate looping its swim cycle and turn arc on the canonical rig (amp 0.615, bob 0.010, turn amp 0.1538). Judge the gait and the nose-on read through the arc: the eyes stay two separate reads — no fused band.",
    "FISHART07-cell-speckle-ab.png": "The honest gap: 4x cell crops, v3 shipped above v4 candidate. Texture-level filtering measured −28.5%, but filmed cell-scale body speckle moved only −5.1% (metric A 6.6574 → 6.3203) and −3.8% (grain-only metric B 6.1097 → 5.8756) — below the 15% target. Pigment-band structure + rig sampling dominate at cell scale: this candidate fixes the goggles, it only marginally improves the pixelation complaint.",
}


def caption_for(url):
    name = Path(url).name
    if name in EVIDENCE_CAPTIONS:
        return EVIDENCE_CAPTIONS[name]
    stem = Path(url).stem.replace("-", " ").replace("_", " ")
    return stem


def curated_entries():
    entries = []
    vopen = {v["card"]: v["vid"] for v in VERIFY if v["status"] == "open"}
    vsig = {v["card"]: v for v in VERIFY if v["status"] == "signed"}
    for eid, title, ask, ev, src in CURATED:
        status = "open" if eid in vopen else ("signed" if eid in vsig else "info")
        vid = vopen.get(eid) or (vsig[eid]["vid"] if eid in vsig else None)
        if eid in vopen:
            badge = f"VERIFY-{vopen[eid].split('-')[1]} · NEEDS DECISION"
        elif eid in vsig:
            badge = f"SIGNED OFF · {vsig[eid]['signed'].split('.')[0]}"
        else:
            badge = "LOGGED"
        text = " ".join(EXTRA_PATHS.get(t, t) for t in ev.split())
        entries.append({
            "id": eid, "pinned": True, "status": status, "vid": vid,
            "badge": badge, "title": title, "ask": ask,
            "evidence": resolve_evidence(text, cap=8), "src": src,
            # every text file the card NAMES, counted before resolve_evidence trims the list: --check compares the two
            # so a citation the human is never given cannot pass as a citation that exists
            "cited_text": TEXT_EVIDENCE.findall(text),
        })
    entries.sort(key=lambda e: 0 if e["status"] == "open" else 1)
    return entries


CSS = """
* { box-sizing: border-box; }
body {
  font: 16px/1.55 system-ui, -apple-system, sans-serif;
  margin: 0;
  background: #081c26;
  color: #e6f2ef;
}
a { color: #a5dcff; text-decoration: none; text-underline-offset: 2px; }
a:hover { text-decoration: underline; }
a:focus-visible { outline: 2px solid #e0a642; outline-offset: 2px; border-radius: 2px; }
html { scrollbar-color: #244f63 #081c26; }
::selection { background: #e0a642; color: #081c26; }
main { max-width: 920px; margin: 0 auto; padding: 20px 16px 48px; }
h1 { font-size: 1.5rem; margin: 0 0 6px; letter-spacing: -0.01em; color: #e6f2ef; }
h2.section-head {
  font-size: 0.9rem; text-transform: uppercase; letter-spacing: 0.08em;
  color: #c4ded7; margin: 28px 0 12px; border-bottom: 1px solid #244f63; padding-bottom: 6px;
}
.meta { color: #c4ded7; font-size: 0.9rem; margin: 0 0 18px; }
article {
  background: #0f2a38;
  border: 1px solid #244f63;
  border-radius: 10px;
  padding: 16px 18px;
  margin: 14px 0;
}
article.open {
  background: #123444;
  border: 2px solid #e0a642;
}
.badge {
  display: inline-block;
  font-size: 0.78rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  padding: 2px 8px;
  border-radius: 4px;
  margin-bottom: 8px;
}
.badge-open { background: #3a2d10; color: #ffd27a; border: 1px solid #e0a642; }
.badge-signed { background: #10382a; color: #9ef2cc; border: 1px solid #2f7d68; }
.badge-info { background: #10304a; color: #a5dcff; border: 1px solid #2a5a7d; }
article h2, article h3 { font-size: 1.12rem; margin: 0 0 8px; color: #e6f2ef; }
.ask { margin: 0 0 14px; color: #e6f2ef; white-space: pre-line; max-width: 72ch; }
.ask strong { color: #fff; font-weight: 650; }
.src { color: #c4ded7; font-size: 0.8rem; margin-top: 12px; word-break: break-word; }
.ev-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 12px; }
.ev-stack { display: flex; flex-direction: column; gap: 16px; }
figure.shot {
  margin: 0;
  background: #091d27;
  border: 1px solid #244f63;
  border-radius: 8px;
  overflow: hidden;
}
figure.shot img { width: 100%; height: auto; display: block; }
figure.shot figcaption {
  padding: 8px 10px;
  font-size: 0.86rem;
  color: #c4ded7;
  border-top: 1px solid #244f63;
}
.miss { font-size: 0.85rem; color: #ffd27a; }
.py, code {
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 0.86em;
  background: #16302e;
  padding: 1px 5px;
  border-radius: 4px;
  color: #bff2e4;
}
.status-bar {
  display: flex; flex-wrap: wrap; gap: 12px 20px;
  font-size: 0.9rem; color: #c4ded7;
}
.ledger-list { margin: 8px 0 0; padding-left: 20px; max-width: 72ch; }
.ledger-list li { margin: 6px 0; color: #c4ded7; }
.ledger-list li b { color: #e6f2ef; }
article.leftover { border-color: #c25742; background: #261419; }
article.leftover h2 { color: #fca5a5; }
"""


# Cards are written in markdown-lite (**bold**, `code`) — 20 literal ** pairs were being served
# as text across the hub. Escape FIRST, then substitute: the input to these patterns can never
# contain markup, and only these two tag pairs are ever emitted.
_MD_CODE = re.compile(r"`([^`\n]{1,160})`")
_MD_BOLD = re.compile(r"\*\*([^*\n]{1,400})\*\*")
_MD_EM = re.compile(r"(?<![\w*])\*([^*\s](?:[^*\n]{0,118}[^*\s])?)\*(?!\w)")


def prose(s):
    """html-escape a card's prose and render its **bold** / *em* / `code` markers."""
    s = html.escape(s)
    s = _MD_CODE.sub(r"<code>\1</code>", s)
    s = _MD_BOLD.sub(r"<strong>\1</strong>", s)
    return _MD_EM.sub(r"<em>\1</em>", s)


def _img_dims(url):
    """(width, height) of a served evidence image, read from its header, or None.

    Lets the browser reserve the box before a lazy image loads (no layout shift on
    the long history page). Stdlib probes for the three formats the fleet emits.
    """
    import struct
    parts = Path(url.lstrip("/")).parts
    f = None
    for mount, dirrel in ROUTES:
        m = mount.lstrip("/")
        if parts and parts[0] == m and len(parts) > 1:
            p = REPO / dirrel / Path(*parts[1:])
            if p.is_file():
                f = p
            break
    if f is None:
        return None
    try:
        head = f.open("rb").read(64 * 1024)
    except OSError:
        return None
    try:
        if head[:8] == b"\x89PNG\r\n\x1a\n" and len(head) >= 24:
            return struct.unpack(">II", head[16:24])
        if head[:6] in (b"GIF87a", b"GIF89a") and len(head) >= 10:
            return struct.unpack("<HH", head[6:10])
        if head[:2] == b"\xff\xd8":
            i = 2
            while i + 9 < len(head):
                if head[i] != 0xFF:
                    i += 1
                    continue
                marker = head[i + 1]
                if marker in (0xC0, 0xC1, 0xC2):
                    h, w = struct.unpack(">HH", head[i + 5:i + 9])
                    return (w, h)
                seg = struct.unpack(">H", head[i + 2:i + 4])[0]
                i += 2 + seg
    except (struct.error, IndexError):
        return None
    return None


def render_figures(evidence, full_width=False):
    items = []
    for u, ok in evidence:
        if not ok:
            items.append(f'<div class="miss">evidence off-disk: {html.escape(str(u))}</div>')
        elif u.endswith(IMG_EXT):
            cap = html.escape(caption_for(u))
            dims = _img_dims(u)
            size = (f' width="{dims[0]}" height="{dims[1]}"' if dims else "")
            items.append(
                f'<figure class="shot"><a href="{u}" target="_blank" title="Open full size">'
                f'<img loading="lazy" src="{u}" alt="{cap}"{size}></a>'
                f'<figcaption>{cap}</figcaption></figure>'
            )
        else:
            items.append(f'<a class="py" href="{u}">{html.escape(Path(u).name)}</a>')
    cls = "ev-stack" if full_width else "ev-grid"
    return f'<div class="{cls}">{"".join(items)}</div>'


def render(entries, leftovers=()):
    open_entries = [e for e in entries if e["status"] == "open"]
    hist_entries = [e for e in entries if e["status"] != "open"]

    def card_html(e):
        cls = "open" if e["status"] == "open" else "pinned"
        bcls = "badge-open" if e["status"] == "open" else ("badge-signed" if e["status"] == "signed" else "badge-info")
        figs = render_figures(e["evidence"], full_width=(e["status"] == "open"))
        return (
            f'<article class="{cls}" id="{e["id"]}">'
            f'<div class="badge {bcls}">{html.escape(e["badge"])}</div>'
            f'<h3>{prose(e["title"])}</h3>'
            f'<p class="ask">{prose(e["ask"])}</p>'
            f'{figs}'
            f'<div class="src">source: {html.escape(e["src"])}</div></article>'
        )

    open_block = (
        f'<h2 class="section-head">Needs Your Decision ({len(open_entries)})</h2>'
        + ("".join(card_html(e) for e in open_entries) if open_entries else '<article><p class="ask">Nothing awaiting your sign-off right now.</p></article>')
    )
    hist_block = f'<h2 class="section-head">Signed-off &amp; History ({len(hist_entries)})</h2>' + "".join(
        card_html(e) for e in hist_entries
    )
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    if leftovers:
        guard = (f'<article class="leftover" id="prose-leftovers"><h2>PROSE LEFTOVERS ({len(leftovers)})</h2>'
                 '<p class="ask">Prose lines that look like open asks but have no VERIFY/card entry. '
                 'Flag to the orchestrator to convert or retire.</p>')
        for e in leftovers:
            guard += (f'<p><b>{prose(e["title"])}</b><br>{prose(e["ask"])}'
                      f'<br><span class="src">guard source: {html.escape(e["src"])}</span></p>')
        guard += "</article>"
        gmeta = f' · <a href="#prose-leftovers">prose-guard: {len(leftovers)} uncovered</a>'
    else:
        guard = ""
        gmeta = " · prose-guard clean"
    return f"""<!doctype html><html lang="en"><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Aquarium review hub</title><style>{CSS}</style>
<main><h1>Aquarium Review Hub</h1>
<p class="meta">{len(open_entries)} open sign-off(s) · {len(hist_entries)} history cards · <a href="/verify.html">Open sign-off checklist →</a> · updated {now}{gmeta}</p>
{open_block}{hist_block}{guard}</main></html>"""


PLAIN_BAR = {"grade": 10.0, "ease": 55.0, "avg_words": 20.0, "max_words": 35.0}


def plain_language(text):
    """Readability of one card body, using the unslop scanner the standard names.

    Returns None when the scanner is not installed, so --check prints N/A instead of
    quietly passing (docs/SIGNOFF-ASSETS.md §1: an absent instrument is never a green).
    """
    script = os.path.expanduser("~/dev/prose-scanners/scripts/readability_metrics.py")
    if not os.path.exists(script):
        return None
    # the scanner reads stdin when given no path; it exits 1 when it FLAGS the text,
    # which is a finding, not a failure, so only a bad payload means "unavailable"
    p = subprocess.run([sys.executable, script], input=text, capture_output=True, text=True)
    try:
        j = json.loads(p.stdout)
    except (json.JSONDecodeError, ValueError):
        return None
    if "error" in j or "flesch_kincaid_grade" not in j:
        return None
    return {"grade": j["flesch_kincaid_grade"], "ease": j["flesch_reading_ease"],
            "avg_words": j["avg_sentence_length"], "max_words": j["max_sentence_length"],
            "flags": j.get("flags") or []}


def card_prose(e):
    """The words a human reads for this card, with markup and paths stripped so the
    readability score is about the English, not about `snake_case.py` tokens."""
    body = re.sub(r"`[^`]*`", "X", e["ask"])
    body = re.sub(r"\*\*|\*", "", body)
    body = re.sub(r"https?://\S+", "X", body)
    return "%s. %s" % (e["title"], body)


# The jargon test, made enforceable (human law 2026-12-02, after the walk). A walk question scored
# Flesch-Kincaid grade 6.3 with reading ease 79, which is comfortably inside the bar, and the reviewer
# still answered "I have no idea what most of these choices are". Sentence weight was never the whole
# problem: undefined nouns were. So any domain word a card leans on has to be glossed in the card, in
# the same screen, or the card fails the check.
JARGON = (
    "anchor", "annulus", "arc", "attestation", "bake", "caustic", "cleared", "delta",
    "gait", "halo", "legality", "legal spot", "negative control", "replay", "silhouette",
    "content-attest", "provenance", "witness",
)
GLOSS_HEAD = "WHAT THE WORDS MEAN"


def undefined_jargon(e):
    """Terms this card uses but never defines. A card passes a term by glossing it in a
    `WHAT THE WORDS MEAN` block as `term = plain words`, one per line."""
    text = e["ask"]
    low = text.lower()
    used = [t for t in JARGON if re.search(r"\b%s\b" % re.escape(t), low)]
    if not used:
        return []
    i = text.find(GLOSS_HEAD)
    gloss = text[i:] if i >= 0 else ""
    return [t for t in used
            if not re.search(r"(?m)^\W*%s\s*=" % re.escape(t), gloss.lower())]


def check(entries, leftovers=()):
    """--check: the hub is an instrument (lesson of 2026-11-22: the resolver
    silently dropped subdir thumbnails and 5 verdict cards asked for human eyes
    with ZERO images). Fail if any card has no resolvable IMAGE evidence, or
    names evidence tokens that don't resolve, or the prose guard finds a pending
    line with no VERIFY/CARDS home, or an OPEN card reads above the plain-language
    bar (docs/SIGNOFF-ASSETS.md, human law 2026-12-02). Exit 1 on any finding."""
    bad = 0
    for e in entries:
        ok = [u for u, good in e["evidence"] if good]
        missing = [u for u, good in e["evidence"] if not good]
        has_img = any(u.lower().rsplit(".", 1)[-1] in
                      {"png", "jpg", "jpeg", "gif", "webp"} for u in ok)
        if missing:
            bad += 1
            print(f"UNRESOLVED {e['id']}: {' '.join(map(str, missing))}")
        if not has_img:
            bad += 1
            print(f"NO IMAGE   {e['id']}: {e['title'][:70]}")
        shown_text = [u for u, good in e["evidence"] if good and u not in
                      {x for x in e["evidence"] if x[0].lower().rsplit(".", 1)[-1] in
                       {"png", "jpg", "jpeg", "gif", "webp"}}]
        if len(e.get("cited_text") or []) > len(shown_text):
            bad += 1
            print("CAPPED     %s: cites %d text file(s), the page shows %d - a citation nobody can open is not "
                  "evidence" % (e["id"], len(e["cited_text"]), len(shown_text)))
    for e in leftovers:  # prose pending-line without a registry home (guard law)
        bad += 1
        print(f"LEFTOVER   {e['src']}: {e['title'][:70]}")
    # plain-language audit: only OPEN items, because those are the ones being read now
    opened = [e for e in entries if e["status"] == "open"]
    unexplained = 0
    for e in opened:
        unjust = undefined_jargon(e)
        if unjust:
            bad += 1
            unexplained += 1
            print("JARGON     %s: used but never defined: %s  (add a %s block)"
                  % (e["vid"] or e["id"], ", ".join(unjust), GLOSS_HEAD))
    scored = 0
    no_scanner = 0
    for e in opened:
        r = plain_language(card_prose(e))
        if r is None:
            no_scanner += 1
            scored_or_not = ""
        else:
            scored += 1
            fails = [("grade %.1f>%.0f" % (r["grade"], PLAIN_BAR["grade"])
                      if r["grade"] > PLAIN_BAR["grade"] else None),
                     ("ease %.1f<%.0f" % (r["ease"], PLAIN_BAR["ease"])
                      if r["ease"] < PLAIN_BAR["ease"] else None),
                     ("avg %.0fw>%.0f" % (r["avg_words"], PLAIN_BAR["avg_words"])
                      if r["avg_words"] > PLAIN_BAR["avg_words"] else None),
                     ("max %.0fw>%.0f" % (r["max_words"], PLAIN_BAR["max_words"])
                      if r["max_words"] > PLAIN_BAR["max_words"] else None)]
            fails = [f for f in fails if f]
            # unslop (poteto/noodle) rule 11: pick ONE term and repeat it. That is exactly what the
            # repetition metric punishes in technical prose, because "eye", "checker" and "law" have
            # no better synonyms, so repetition is advisory. Cadence tells stay blocking: the skill's
            # "vary rhythm" and the scanner's staccato flag name the same real defect.
            hard = [f for f in r["flags"] if "repetition" not in str(f)]
            soft = [f for f in r["flags"] if "repetition" in str(f)]
            if soft:
                print("ADVISORY   %s: %s" % (e["vid"] or e["id"], "; ".join(map(str, soft))))
            if hard:
                fails.append("cadence tell: " + "; ".join(map(str, hard)))
            if fails:
                bad += 1
                print("TOO HARD   %s (%s): %s" % (e["vid"] or e["id"], e["title"][:44],
                                                 ", ".join(fails)))
            else:
                print("READS OK   %s (%s): grade %.1f, %.0f w/sentence"
                      % (e["vid"] or e["id"], e["title"][:44], r["grade"], r["avg_words"]))
    if no_scanner:
        bad += no_scanner
        print("PLAIN-LANG n/a  %d open item(s) could not be scored (~/dev/prose-scanners missing or "
              "bad payload) - an unenforced bar is not a met one" % no_scanner)
    print("plain-language audit: %d/%d open items measured against the bar "
          "(grade <=%.0f, ease >=%.0f, <=%.0f words/sentence)"
          % (scored, len(opened), PLAIN_BAR["grade"], PLAIN_BAR["ease"], PLAIN_BAR["avg_words"]))
    print(f"review_page --check: {'FAIL ' + str(bad) + ' finding(s)' if bad else 'PASS'} "
          f"({len(entries)} cards, prose-guard {len(leftovers)} uncovered)")
    return 1 if bad else 0


def main():
    cur = curated_entries()
    # ROKU-06 half 1 (2026-11-24): prose rows are NO LONGER merged into the card
    # queue (the old --with-scanned mode had zero callers and its output was never
    # in the generated page). scan_docs only feeds the leftover guard below.
    if "--with-scanned" in sys.argv:
        print("note: --with-scanned was retired; prose scans now only feed the "
              "PROSE LEFTOVERS guard (page + --check fail if it finds uncovered lines)")
    leftovers, scanned = prose_leftovers()
    if "--check" in sys.argv:
        return check(cur, leftovers)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(cur, leftovers), encoding="utf8")
    (OUT.parent / "verify.html").write_text(build_verify(cur), encoding="utf8")
    print(f"wrote {OUT.relative_to(REPO)}: {len(cur)} entries + verify.html")
    print(f"prose-guard: {scanned} prose pending-line(s) scanned, {len(leftovers)} uncovered "
          f"by VERIFY/CARDS {'— see the PROSE LEFTOVERS section' if leftovers else '(guard clean)'}")
    for e in cur:
        print(" -", e["title"])
    return 0


def build_verify(entries):
    """/verify.html - every asset a human needs to complete a verdict, in one
    route: candidate artifact identity + each open card's full-size evidence."""
    import hashlib
    man = {}
    for ln in (REPO / "manifest").read_text().splitlines():
        if "=" in ln:
            k, _, v = ln.partition("=")
            man[k.strip()] = v.strip()
    ver = f'{man.get("major_version")}.{man.get("minor_version")}.{man.get("build_version")}'
    zp = REPO / "dist" / "aquarium.zip"
    # The zip IS the deployed artifact only when its sha matches what the last
    # on-device witness identity-MATCHed (update this constant at each witnessed
    # deploy; a rebuilt zip must never be labeled "deployed").
    # v0.25.47, the bytes the TV actually runs: 13,534,813 B md5 b30e9f01…,
    # sha256 8f306fa9f5b8721a486de35aa020b6aea0dd2980e9c4caa00e7154f0bf0d00db —
    # re-derived byte-exact 2026-12-05 by running tools/package.py on a clean export
    # of 2e8d599 (the 47 commit), so the literal is a reproduction, not a guess.
    # Witnessed as RUNNING, not just installed: ECP /query/active-app answers
    # <screensaver id="dev" type="ssvr" version="0.25.47">Aquarium, and the console
    # carries an advancing t= under a `SOAK IDENTITY Aquarium build 0.25.47` header
    # (tmp/logs/roku03-soak-v0.25.47-20261204a.log, t=174,957->178,080 s, 0 errors).
    # Previous literal (v0.25.43, sha 69704767af2723…, commit 9ecf2eb, witnessed
    # 2026-11-28 and re-confirmed 2026-11-29) stood here from 2026-11-29 to
    # 2026-12-05 — four builds after the TV moved to 46 then 47, which is the same
    # class of stale-label defect V-45/V-51 were raised over. Predecessor v0.25.41
    # (817156aa…, commit bdb7035) = deployed EXTERNALLY 2026-11-27.
    DEPLOYED_SHA = "8f306fa9f5b8721a486de35aa020b6aea0dd2980e9c4caa00e7154f0bf0d00db"
    # Update this literal at each witnessed deploy (VERIFY law: the hub must never
    # claim a build the device hasn't been seen running). Witnessed: 2026-12-04
    # ECP + advancing console t= (chain above); installed 2026-12-02 and accepted by
    # the human as V-51 on 2026-12-03 (APPROVALS row 60).
    DEPLOYED_VERSION = "v0.25.47"
    if zp.is_file():
        sha = hashlib.sha256(zp.read_bytes()).hexdigest()
        # A candidate that is not the witnessed bytes must say so on the page. The reason
        # this line exists: 7af9433 moved a source file without moving build_version, so from
        # then until V-63 was answered the tree packed under the TV's own 0.25.47 label. V-63 A
        # (signed 2026-12-05) moved the label to 48 and deployed nothing, so the two builds are
        # named apart again - and the hash comparison stays, because a label is a promise, not
        # a proof.
        same = sha == DEPLOYED_SHA
        state = ("same bytes as the build on the TV" if same else
                 f"<b>not the build on the TV</b> (sha256 {sha[:8]}…, TV runs {DEPLOYED_SHA[:8]}…)")
        deploy = (f'<span>On TV: <b>{DEPLOYED_VERSION}</b></span>'
                  f'<span>Candidate zip: <a href="/dist/aquarium.zip">v{ver}</a> '
                  f'({zp.stat().st_size / (1024*1024):.1f} MB) — {state}</span>')
    else:
        deploy = f'<span>On TV: <b>{DEPLOYED_VERSION}</b></span><span>Candidate zip: not built (v{ver})</span>'
    # VERIFY-items page (law 2026-11-23): open sign-offs, numbered, first.
    bycard = {e["id"]: e for e in entries}
    open_html = []
    for v in VERIFY:
        if v["status"] != "open":
            continue
        e = bycard.get(v["card"])
        figs = render_figures(e["evidence"], full_width=True) if e else ""
        body = f'<p class="ask">{prose(e["ask"] if e else v.get("ask", ""))}</p>'
        open_html.append(
            f'<article class="open">'
            f'<div class="badge badge-open">{html.escape(vlabel(v))} · OPEN SIGN-OFF</div>'
            f'<h2><a href="/#{v["card"]}">{html.escape(v["title"])}</a></h2>'
            f'{body}{figs}</article>'
        )
    if not open_html:
        open_html.append('<article><p class="ask">All sign-offs are cleared. Nothing waiting on you right now.</p></article>')
    ledger = (
        '<article><h2>Signed Off &amp; Cleared</h2><ul class="ledger-list">'
        + "".join(
            f'<li><b>{html.escape(vlabel(v))}</b> — <a href="/#{v["card"]}">{html.escape(v["title"])}</a>: '
            f'{prose(v["signed"])}</li>'
            for v in VERIFY if v["status"] == "signed"
        )
        + '</ul></article>'
    )

    return f"""<!doctype html><html lang="en"><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Sign-off checklist</title><style>{CSS}</style>
<main><h1>Sign-off Checklist</h1>
<p class="meta"><a href="/">← Review hub</a> · {len([v for v in VERIFY if v["status"] == "open"])} open item(s) · updated {datetime.datetime.now():%Y-%m-%d %H:%M}</p>
<article><div class="status-bar">{deploy}
<span>Device: <a href="http://<ROKU_DEV_IP>:8060/query/active-app" target=_blank>Roku status</a></span>
<span>Studio: <a href="http://<CANONICAL_HOST>:8091/tools/webgl/index.html" target=_blank>:8091 3D view</a></span>
<span>Sim: <a href="http://<CANONICAL_HOST>:8093/" target=_blank>:8093</a></span></div></article>
<h2 class="section-head">Open Decisions</h2>
{"".join(open_html)}
<h2 class="section-head">History</h2>
{ledger}</main></html>"""


if __name__ == "__main__":
    sys.exit(main())
