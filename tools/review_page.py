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
                title = (bold.group(1) if bold else heading).strip()
                if title.startswith(":") or title in ("Volatile runtime state",):
                    break  # fragment or board boilerplate, not a review row
                entries.append({
                    "id": f"auto-{f.stem}-{n}", "pinned": False,
                    "title": title[:90],
                    "ask": clean_ask(line, pos),
                    "evidence": resolve_evidence(line),
                    "src": f"{f.relative_to(REPO)}:{n}",
                })
                break
    return entries


CURATED = [
    ("deploy", "DEPLOY: approved by the human — blocked on the dev password",
     "Deploy word GIVEN 2026-11-20. dist/aquarium.zip is built from the committed tree (crash fix + art table + saddle turn pair; 4 files vs face8ee). But this Linux box has no roku_dev credential (Windows Credential Manager is gone): run  ROKU_DEV_PASSWORD=... python3 tools/deploy_roku.py --witness=20  or hand the password to the agent. Then the screensaver starts only on device idle — witness needs the fresh boot line on :8087.",
     "SIMBOOT_v02529.png",
     "DECISION-LOG 2026-11-20 (verdict round), tools/deploy_roku.py"),
    ("tang-snout3", "Tang snout round 3: the surgical path is capped — what instead?",
     "Your verdict 2026-11-20: yellow tang snout 'still unrealistically pointy'; achilles 'maybe too pointy'. Two prior surgical approaches (head-loft x6 variants, snout-extension) already hit the correction-loop cap. Options: (a) commission a new 3D source asset for the tang family, (b) roadmap P1 direct-2D: bake tang art from photos instead of the 3D model, (c) accept shipped heads and stop.",
     "round3_tang_headloft_montage.png tang4c_montage_side_34.png snout_photo.png snout_shipped.png",
     "coord/BOARD.md (TANG HEAD-LOFT / SNOUT-EXTENSION STOP rows)"),
    ("achilles-face", "Achilles: 'a fin where there should be an eye' — restart?",
     "Your report: face no longer blocky (good) but a fin-like structure reads where the eye should be, plus over-pointy snout. The achilles head shares the tang-family sculpt. Start over with a NEW achilles source asset, or fold into the tang-family decision above?",
     "AB-envcand.png J-fish-achilles-envcand.png",
     "eye verdict 2026-11-20; coord/BOARD.md (per-species tang morphs)"),
    ("fishmove02", "FISH-MOVE-02 posture pilot — HELD pending the snout fix",
     "Not approved yet per your word: fix the yellow tang's face (too-pointy snout) before the posture verdict. The posture pilot itself stays queued; nothing else about the banked-turn evidence was rejected.",
     "FISHMOVE02_posture_yellow.png",
     "docs/stories/fish-motion.md (FISH-MOVE-02), verdict round 2026-11-20"),
    ("anthias-v2", "Anthias tone: zoned candidate REJECTED — v2 owed",
     "Your word: 'still a lot of scan lines and rough edges'. v2 must fix the banding/edge artifacts (are they in the candidate bytes or only in the upscaled A/B render? — to be measured) and re-present. The colour-collapse defect stays open meanwhile.",
     "TONE_AB_anthias_zoned.png",
     "docs/stories/fish-anatomy-and-art.md (FISH-ART tone), verdict round 2026-11-20"),
    ("loft-turn-gifs", "Loft/turn batch — humuhumu defect logged, re-verdict owed",
     "Your word: the humuhumu faces the other way / texture reads both directions in the turn loop. NOT reproduced from static frames yet (all 4 sampled frames face right); the GIF rig or a sheet-pair mismatch is suspect. Investigation (per-frame yaw vs art side) then a corrected re-capture before this card can be voted.",
     "loft_batch_review.gif turn_batch_review.gif",
     "coord/BOARD.md (LOFT PANCAKE FIX row), verdict round 2026-11-20"),
    ("hero-loop", "HERO LOOP tank review",
     "Watch the looping hero-tank capture end to end: does the whole frame read as the finished product? (Nothing else on this page gates the shipped look like this does.)",
     "hero_tank_review.gif psy_tank_review.gif",
     "coord/BOARD.md (photo-real fleet row)"),
    ("lobe", "LOBE: which tall-coral hero stands?",
     "LOBE = the tall leaf-coral hero instance in the reef (the silhouette coral guests notice). The current one spills 5,471 px outside its old element footprint; a stricter variant stays inside (131 px) but shrinks to 39% scale and loses the tall read. Which wins: spill or presence?",
     "lobe-candidate.png",
     "coord/BOARD.md (LOBE STRICT-CONTAINMENT)"),
    ("achilles-sail", "Achilles LOD: paler sail membrane",
     "Fleet-wide re-export is stopped on this call: accept the paler sail render from the 15%-flag envelope-ridge LOD, or keep the current live LOD?",
     "AB-envcand.png J-fish-achilles-envcand.png",
     "docs/stories/fish-anatomy-and-art.md (sail clause)"),
    ("shaft", "Light shafts at 0.045: verdict = 'no difference seen'",
     "You cannot tell the A/B shots apart — the change is not perceptible to the eye. Either close this as ship-as-is (the constant stays, no more review time) or order a deliberately exaggerated A/B (e.g. half vs double) so the difference becomes visible. 0.045 is ALREADY what production runs.",
     "SHAFTAB-ab.png SHAFTAB-045.png SHAFTLOCK-045.png",
     "coord/BOARD.md:88, verdict round 2026-11-20"),
    ("humu-pitch", "Humuhumu pitch flag: verified imperceptible",
     "The four cruise frames differ in bytes but the head angle is visually identical (orchestrator check, same conclusion as yours). The flagged 'head pitch during cruise' is below perceptual threshold at device cell size. Proposed: close as no-action unless you want a deliberate nose-down variant filmed.",
     "B-pilot-humuhumu-f0.png B-pilot-humuhumu-f6.png B-pilot-humuhumu-f12.png B-pilot-humuhumu-f18.png",
     "coord/BOARD.md (photo-real fleet row), verdict round 2026-11-20"),
    ("human-hands", "Browser-only lanes waiting on you",
     "Still human-browser work: (1) iNaturalist source-art sweep for bottom-life; (2) REEF-07 asset re-capture; (3) on-device simulator-composite witness (do it while the new build screensavers after deploy). NOTE: the garden-eel item was DECIDED 2026-11-20 — flip to H. luteolus; finding its PD lateral photo is now an agent web-sweep, not yours.",
     "",
     "docs/stories/creatures.md (LIFE-02), docs/stories/reef-and-water.md (REEF-07)"),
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
