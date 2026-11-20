#!/usr/bin/env python3
"""Generate the human-review hub page (tools/review_page/index.html).

Scans BOARD.md, docs/stories/*.md and docs/CURRENT-STATE.md for rows awaiting
a human verdict/eye/word, merges them with the orchestrator-curated entries,
resolves evidence files against the known shot/pilot dirs, and writes a
phone-friendly static page. Re-run any time:  python3 tools/review_page.py
Served by tools/review_page/server.py (stdlib, :8083). No dependencies.
"""
import datetime
import html
import re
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
]
IMG_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp")

SCAN_FILES = [
    REPO / "tools/webgl/coord/BOARD.md",
    REPO / "docs/CURRENT-STATE.md",
] + sorted((REPO / "docs/stories").glob("*.md"))

PENDING = [  # phrases marking a row as waiting on the human
    "human verdict pending", "human verdicts", "re-verdict pending", "verdicts pending",
    "awaiting the human", "awaits the human", "awaiting human", "pending the human",
    "needs the human word", "need the human word", "awaits the human word",
    "needs human eyes", "needs the human eye", "needs the eye", "need the eye",
    "eye review pending", "pending eye review", "human's call", "human choice",
    "outstanding item", "the human's art verdict", "art call", "eye-verdicts",
    "review, not a parameter", "queued with the verdict",
]
NEAR_NEGATED = re.compile(r"(?i)\b(closed|resolved|retracting|landed|moot)\b")
IMG = re.compile(r"[A-Za-z0-9_.{}-]+\.(?:png|jpg|jpeg|gif|webp|py)\b")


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
                    return f"{url}/{rp.relative_to(root)}"
    return None


def resolve_evidence(text, cap=6):
    out, seen, missing = [], set(), []
    for tok in IMG.findall(text):
        if "{" in tok:
            missing.append(tok)  # brace-globbed series, bytes on another machine
            continue
        url = resolve_token(tok)
        if url and url not in seen:
            seen.add(url)
            out.append(url)
    return [(u, True) for u in out[:cap]] + [(m, False) for m in missing[:2]]


def clean_ask(line, pos):
    start = line.rfind(". ", max(0, pos - 200), pos) + 2
    end = line.find(". ", pos)
    s = line[start:len(line) if end < 0 else end + 1].strip(" -*\t")
    s = re.sub(r"`([^`]*)`", r"\1", s)
    s = re.sub(r"\*\*|\\[pvf]", "", s)
    return (s[:260] + "…") if len(s) > 260 else s


def scan_docs():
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
                entries.append({
                    "id": f"auto-{f.stem}-{n}", "pinned": False,
                    "title": (bold.group(1) if bold else heading)[:90],
                    "ask": clean_ask(line, pos),
                    "evidence": resolve_evidence(line),
                    "src": f"{f.relative_to(REPO)}:{n}",
                })
                break
    return entries


CURATED = [
    ("fishmove02", "FISH-MOVE-02 pitch/bank posture pilot",
     "Do the filmed pitch/bank partial-pose cells (yellow_tang pilot) look alive? Yes starts the fleet batch; the device-path art-table integration needs your word too.",
     "FISHMOVE02_posture_yellow.png",
     "docs/stories/fish-motion.md (FISH-MOVE-02), DECISION-LOG 2026-11-20"),
    ("achilles-sail", "Achilles LOD: paler sail membrane",
     "Fleet-wide re-export is stopped on this call: accept the paler sail render from the 15%-flag envelope-ridge LOD, or keep the current live LOD?",
     "AB-envcand.png J-fish-achilles-envcand.png",
     "docs/stories/fish-anatomy-and-art.md (sail clause)"),
    ("rock-scale", "Reef rock scale: options A/B/C",
     "Rocks are placed 4.4x too wide (502 u² footprint, 118/52 instances overlapping): (A) scale to plan extent but rocks 0.23x shorter, (B) clamp plan to 1.6x height, or (C) A plus re-authored heights?",
     "rock_scale_impact.py REEF03_PROD_ABwide.png REEF03_SWAP_ABwide.png",
     "coord/BOARD.md (rock-scale row)"),
    ("v1-parity", "v1-parity gate red: restore vs retire",
     "108 archival turn negatives never transferred from the other machine: restore them into shots/, or accept the recorded registry decision (declare archival + synthetic control)?",
     "v1_parity_check.py",
     "coord/BOARD.md (FULL CHECK_ALL row)"),
    ("moorish-face", "Moorish face candidate A/B (v3 skin)",
     "Candidate passes the landmark + rim gates, unpromoted: approve it (promotion re-films the sheets), or an alternative (manual repaint / head-loft rebuild)?",
     "J-fish-moorish.png J-fish-moorish-ship.png",
     "coord/BOARD.md (MOORISH FACE CANDIDATE); montage in shots/tang-face/"),
    ("tang-headloft", "Tang head-loft: STOP decision",
     "Six loft variants failed the head gates; surgery on this asset is exhausted. Commission a new source scan / topology change, or accept the shipped head?",
     "round3_tang_headloft_montage.png round3_tang_after_three4_head.png",
     "coord/BOARD.md (TANG HEAD-LOFT STOP)"),
    ("tang-snoutext", "Tang snout-extension: STOP decision",
     "The extension buys tip/eye/void but thins the head (fails G, H, A). Fork: (a) new source scan for the 3D head, or (b) the roadmap P1 direct-2D cutout for baked tang art?",
     "tang4c_montage_side_34.png snout_photo.png snout_shipped.png",
     "coord/BOARD.md (TANG SNOUT-EXTENSION STOP)"),
    ("lobe", "LOBE strict-containment variant",
     "Strict variant stays inside the old element's pixels (131 px spill vs 5,471) but is a 39%-scale hero that loses the tall-coral read. Which hero?",
     "lobe-candidate.png",
     "coord/BOARD.md (LOBE STRICT-CONTAINMENT)"),
    ("shaft", "Light-shaft boldness (0.045)",
     "Backdrop shafts run at the new constant 0.045: right boldness, too strong, or too faint? A/B shots below.",
     "SHAFTAB-ab.png SHAFTAB-045.png SHAFTLOCK-045.png",
     "coord/BOARD.md:88"),
    ("hero-loop", "HERO LOOP tank review",
     "Watch the looping hero-tank capture end to end: does the whole frame read as the finished product?",
     "hero_tank_review.gif psy_tank_review.gif",
     "coord/BOARD.md (photo-real fleet row)"),
    ("loft-turn-gifs", "Loft batch + turn batch review GIFs",
     "Re-verdict after the pancake / low-poly fixes: do the rebuilt swim rows and ping-pong flip loops read as real fish?",
     "loft_batch_review.gif turn_batch_review.gif",
     "coord/BOARD.md (LOFT PANCAKE FIX row)"),
    ("humu-pitch", "Humuhumu pitch flag",
     "Flagged from the fleet review: does the humuhumu's head pitch during cruise read right?",
     "B-pilot-humuhumu-f0.png B-pilot-humuhumu-f6.png B-pilot-humuhumu-f12.png B-pilot-humuhumu-f18.png",
     "coord/BOARD.md (photo-real fleet row)"),
    ("gait", "Gait liveliness A/B",
     "Wave amplitude vs the old art: is the new gait lively enough (or too much) on tang and moorish?",
     "B-sheet-gait-ab-yellow_tang.gif B-sheet-gait-ab-moorish_idol.gif",
     "coord/BOARD.md (photo-real fleet row)"),
    ("reef-eyes", "Reef grade / density wide shots",
     "Post-fusion eye evidence: do the density pass + tone grade read right? (Density before/after PNGs live on the other machine.)",
     "REEF03_tone_wide_BEFORE.png REEF03_tone_wide_AFTER.png REEF03_PROD_WIDE.png",
     "coord/BOARD.md (REEF DENSITY / post-fusion rows)"),
    ("eel", "Garden eel: photo-real source status",
     "Placeholder stays gated off ('absolutely awful'). The two adopted CC BY refs are head-on/actinic only: hunt more laterals, or flip the species to H. luteolus (a PD lateral exists)?",
     "garden_eel_hassi_Zerpe_CC-BY2.jpg garden_eel_hassi_Sonse_CC-BY2.jpg garden_eel_r.png",
     "DECISION-LOG 2026-11-20 (LIFE-01), coord/BOARD.md (garden eels row)"),
    ("facing", "Facing calibration confirmation",
     "All three controls drifted from their calibration pins but face right (orchestrator's read). Confirm and the probes re-calibrate.",
     "FACING_REVIEW.png",
     "DECISION-LOG 2026-11-20 (2)"),
    ("deploy-word", "Pending device delta: sim witness + deploy word",
     "Slice-3 art-table + LAW T saddle re-grade are offline-proven but never booted: run the sim witness and give (or withhold) the deploy word.",
     "",
     "docs/CURRENT-STATE.md (device pending row), DECISION-LOG 2026-11-20"),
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
    "lobe-candidate.png": "reef-audit/lobe-candidate.png",
    "garden_eel_hassi_Zerpe_CC-BY2.jpg": "refs/garden_eel_hassi_Zerpe_CC-BY2.jpg",
    "garden_eel_hassi_Sonse_CC-BY2.jpg": "refs/garden_eel_hassi_Sonse_CC-BY2.jpg",
    "garden_eel_r.png": "creatures/garden_eel_r.png",
}


def curated_entries():
    entries = []
    for eid, title, ask, ev, src in CURATED:
        text = " ".join(EXTRA_PATHS.get(t, t) for t in ev.split())
        entries.append({"id": eid, "pinned": True, "title": title, "ask": ask,
                        "evidence": resolve_evidence(text, cap=8), "src": src})
    return entries


CSS = """
body{font:16px/1.5 system-ui,sans-serif;margin:0;background:#0b2733;color:#dcebe6}
main{max-width:760px;margin:0 auto;padding:12px}
h1{font-size:1.4em;margin-bottom:2px} .meta{color:#8fb8ab;font-size:.85em;margin-top:0}
article{background:#12323f;border:1px solid #1e4c5e;border-radius:10px;padding:14px;margin:14px 0}
article.pinned{border-color:#2f7d68}
h2{font-size:1.05em;margin:0 0 6px} .ask{margin:0 0 10px}
.src{color:#7ea89b;font-size:.78em;margin-top:8px;word-break:break-all}
.ev{display:flex;flex-wrap:wrap;gap:8px} .ev a{flex:1 1 220px;min-width:160px}
.ev img{width:100%;border-radius:6px;border:1px solid #2a5a6b;display:block}
.miss{font-size:.8em;color:#c9a15e;align-self:center}
.py{font-family:ui-monospace,monospace;font-size:.85em;background:#0d242e;padding:2px 6px;border-radius:4px;color:#9fd3c2}
"""


def render(entries):
    arts = []
    for e in entries:
        ev = []
        for u, ok in e["evidence"]:
            if not ok:
                ev.append(f'<span class="miss">evidence off-disk: {html.escape(str(u))}</span>')
            elif u.endswith(IMG_EXT):
                ev.append(f'<a href="{u}"><img loading="lazy" src="{u}" alt="{html.escape(Path(u).name)}"></a>')
            else:
                ev.append(f'<a class="py" href="{u}">{html.escape(Path(u).name)}</a>')
        arts.append(
            f'<article class="{"pinned" if e["pinned"] else ""}" id="{e["id"]}">'
            f'<h2>{"📌 " if e["pinned"] else ""}{html.escape(e["title"])}</h2>'
            f'<p class="ask">{html.escape(e["ask"])}</p>'
            f'<div class="ev">{"".join(ev)}</div>'
            f'<div class="src">source: {html.escape(e["src"])}</div></article>')
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")
    return f"""<!doctype html><meta charset=utf-8>
<meta name=viewport content="width=device-width,initial-scale=1">
<title>Human review hub</title><style>{CSS}</style>
<main><h1>🐠 Needs Joshua's eyes</h1>
<p class="meta">{len(entries)} open review items · generated {now} · re-run
<span class="py">python3 tools/review_page.py</span></p>
{"".join(arts)}</main>"""


def main():
    cur = curated_entries()
    have = {u for e in cur for u, ok in e["evidence"] if ok}
    auto = [a for a in scan_docs()
            if not any(ok and u in have for u, ok in a["evidence"])][:20]
    entries = cur + auto
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(entries), encoding="utf8")
    print(f"wrote {OUT.relative_to(REPO)}: {len(entries)} entries "
          f"({len(cur)} curated + {len(auto)} scanned)")
    for e in entries:
        print(" -", e["title"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
