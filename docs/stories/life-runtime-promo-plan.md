# LIFE-RUNTIME-PROMO — decision-ready plan (plan-gate lane, 2026-11-24)

Read-only lane. Sources: `docs/APPROVALS.md`, `docs/DECISION-LOG.md` (LIFE-RUNTIME
entries 4383/4585/4648/4703/5007/5060), `docs/CURRENT-STATE.md`, `tools/creature_gate.py`,
`source/{main,fish_catalog,fish_behavior}.brs`, `images/creatures/*`, `fish_shadow.png`,
`dist/aquarium.zip`, `tools/webgl/shots/CREATURES-P-*`, `shots/REEF07/*`,
`/tmp/opencode/reef07/PLAN.md` (+ `REEF07-SUMMARY.md`).
All measurements re-runnable; instruments listed inline.

**Headline:** the flag flip is ~1 byte of channel text — the entire eel fleet
(sheets + 6-anchor manifest, 67,104 B of art) is ALREADY shipped inside the
18,131,557 B zip. PROMO's real content is the **burrow-mark element** (§2,
recommend runtime-drawn, reuse of `fish_shadow.png` precedent, 0 new asset bytes)
and the **gate re-arm** (`creature_gate.py` check 1 actively FAILS the flip today).

---

## 0. What PROMO officially is (record trace)

- Ruling 4 (DECISION-LOG 2026-11-22 plan gate, :4403): `LIFE-RUNTIME-PROMO =
  moray bytes + moray catalog row + manifest_build prose`, split from PARK.
- Park-closure entry (:4723): `LIFE-RUNTIME-PROMO (moray bytes, flag flip,
  crevice substrate row-10 clause) stays its own gated slice.`
- REEF-07 plan-gate §4 + DECISION-LOG 11-24 (:5060): PROMO's inputs = **(a) the
  regenerated 4-anchor manifest (VERIFY-10)** and **(b) the burrow-mark element
  decision** — runtime-owned, "deliberately not solved by floor pixels."
- Therefore PROMO = flag flip + burrow mark + gate re-arm (+ docs), with the
  **moray bundle severable** (§1.4 — it has its own unresolved prerequisite).

---

## 1. FLAG-FLIP SCOPE — exact bytes

### 1.1 The flip itself

| file | line | change | zip delta |
|---|---|---|---|
| `source/main.brs` | 1641–1643 | `creaturesEnabled()` `return false` → `return true` (5→4 chars, −1 B) | deflate noise only |
| `source/main.brs` | 1633–1640 | comment block above the function ("Flipping the shipped byte is a separate human decision") — update prose to the promo ruling | ~0 |

That is the complete **channel** byte set for the eel fleet to go live. Proof:
`initCreatures` (main.brs:1573) runs unconditionally and already prints
`creatures: catalog= 1` on today's dark builds; every spawn path is flag-guarded
(`loadCreatureSites` main.brs:1595, `spawnCreature` fish_behavior.brs:1609, main loop
cap main.brs:2041). Sheets + manifest ship today: `unzip -l dist/aquarium.zip` →
`images/creatures/garden_eel_{l,r}.png` (32,764 / 32,859 B) + `manifest.json`
(1,481 B), inside 175 entries / **18,131,557 B** (build_version=34, sha256
`fb848c60…`, queen-only per V-08 promise).

**Catalog-vs-sheets frame count (measured, matches):** `creatureCatalog()`
(fish_catalog.brs:209) row = `frames: 4, fw: 71, fh: 206` → wants 284×206.
Both shipped sheets measure **284×206 RGBA** (PIL). `creature_gate.py` check 3
(lines 54–72) already pins `width == frames*fw` for both facings — gate green today,
green after the flip (the gate has no flag-dependent sheet check besides check 1).

### 1.2 The gate re-arm (mandatory same round)

`tools/creature_gate.py` check 1 (lines 35–44) **fails the release the moment the
flag reads `return true`** — it is a *park* guard, wired as QUICK member
"creature-gate" (`tools/check_all.py:54`). The promo slice must flip the pin
(`returnfalse` → `returntrue` expectation, docstring 1–19 reworded) and keep
negative controls (a `return false` build must now be convicted pre-flip / the
true-pin convicted post-flip). Checks 2 (`creatureHoles` ban, :45–53) and 3
(sheet sizing) stay as-is. Without this the suite blocks packaging: quick 13/13
goes red at creature-gate.

### 1.3 Runtime RAM (restate the 682 KiB vs zip law)

The park witness number is **resident art, not package size** — do not confuse
them in the deploy ledger:
- zip delta of the flip: **−1 B text** (zip stays ~18,131,557 B, ±deflate noise).
- RAM delta after first spawn: **+682 KiB shared art set**, constant across all
  spawns (boot-log proven: `creature art: built garden eel set= 682KiB`,
  `creatureKiB= 682` on every spawn — `CREATURES-P-boot-new-flagon.log`;
  arithmetic 87×251 scaled cells × 4 frames × 4 B × 2 facings = 698,784 B,
  `artSetForCreature` main.brs:1694). Pre-flip it is 0. It counts into the
  art-peak budget (`artTotalBytes` main.brs:1567–1569) — the v0.25.30 OOM wall
  means the promo device witness must watch the `stats` art figure and
  `no bitmap memory` lines (§4).

### 1.4 Moray bundle (severable — and currently blocked)

Candidate bytes exist and were ACCEPTED (APPROVALS row 14):
`tools/webgl/pilot/moray_creature_{r,l}.png`, 740×136 (4 cells of 185×136),
98,585 + 99,047 B → zip delta **+197,632 B** (→ ~18,329,189 B), RAM
87→226×166 cells → **~1,172 KiB** shared set on first moray spawn.
**Blocker:** a moray needs a *crevice* anchor clause that does not exist —
`creature_anchors.py` has no crevice mode (grep "crevice" = 0 hits) and row 14
keeps "crevice substrate anchor stays row-10-class". A catalog row without
anchors = dead art (ruling 4 forbids it on contract grounds; and
`spawnCreature`/`loadCreatureSites` only ever use `creatureCat[0]`,
fish_behavior.brs:1613 / main.brs:1603 — a second species needs a real
dispatch change too). **Recommendation: PROMO ships eels-only; moray rides its
own slice after a crevice-anchor substrate slice.**

### 1.5 Gates that re-run on the flip

`creature-anchors --check` (against the **promoted** floor+manifest if V-10
landed), `creature_gate` (re-armed), `check_all` QUICK 13, `check_all --full` 19
(package×2 byte-identity + brs-sim boot), `check_all --deploy` (ROKU-01, needs
local brs-node, check_all.py:141–170), then the device :8087 witness (§4).
Fish gates (fish_gate/turn2/v1-parity) are untouched by creature bytes but
re-run as suite members regardless.

---

## 2. BURROW-MARK ELEMENT — measured options + recommendation

Why it must exist (hard numbers, PIL alpha maps of the shipped sheets):

| fact | measurement |
|---|---|
| bottom rows do NOT fade | `garden_eel_{r,l}.png` f1/f2 at rows 205→166-from-top carry **alpha 255, 29–32 px/row** (body width) straight to the sheet's bottom edge — a hard-cut cylinder |
| hidden state leaves nothing | **f3 = 0 non-zero px** on both facings ("hidden frame must not paint sand; burrow contact is a separate substrate element" — `eel_film_run.py` docstring, the ground-plate law) |
| refs show a mouth | REEF-07 picks: "a dark mouth + raised collar at every burrow" (reef07 PLAN §4) |

### Option (i) — runtime-drawn dark ellipse sprite (PRECEDENT: `fish_shadow.png`) — RECOMMENDED

Precedent asset (already ships, 980×114, zip 25,372 B): two rows of a soft
ellipse at 5 alpha levels — small cells 130×48, big cells 196×66
(`ctx.shadowCellW/H`, `shadowBigW/H` main.brs:1893; loader `initFishShadows`
main.brs:1166–1190; **draw call site** main.brs:746–747 spawn + 2226–2260
per-frame `MoveTo`/`SetRegion`, z **7**: above caustics z6, below mid-reef z15).
Measured cell geometry (PIL, alpha-extent per column):

| cell | peak α | ≥128 core | α≥50 feather width |
|---|---|---|---|
| small lvl0 | 157 | 42×14 px | 86 px |
| **big lvl0** | **158** | **64×20 px** | **130 px** |

Fit: eel body at the near bucket = 31–32 sheet px × bk.scale 1.22 ≈ **38 dpx**;
the big-row darkest core (64 px ≈ 1.7× body) with feather to 130 px reads exactly
as "mouth + collar shadow" at the anchor point. z 7 < creature z 20 < nothing
else nearby conflicts; the mark sits at
`(a.x*ctx.scale − cw/2, a.y*ctx.scale − ch/2)` (same coord law as the sprite,
fish_behavior.brs:1634).

> **CORRECTED BEFORE SHIPPING (2026-11-25) — the fit above is wrong twice, and the
> shipped mark uses the SMALL row.** (1) It sized against the 1.22-scaled eel; with the
> 1:1 fix the body is ~30 px, so the big core (64 px) is 2.1x the animal — outside this
> plan's own 1x–1.7x band. The "body 62 px" quoted while implementing it was the *sway
> envelope* printed by `creature_anchors.py`, not the body. (2) Worse and decisive: the
> big cell is 196 px wide while the colony law spaces burrows 162 px apart
> (x374/536/692/854), so four marks overlap by 34 px and read as one continuous dark
> band, not four mouths. Flag-on sim, averaged over every frame of each run and compared
> at the same anchors against build 37: big row costs the *open sand between* burrows
> 39% of its brightness and pushes 49% of the seabed row near-black (3% unmarked); the
> small row (130 px, fits the spacing) measures −5% at the same gap. The plan's own
> recommendation is therefore superseded on its own geometry, not on taste.

Cost: **0 new asset bytes** (region reuse of the already-resident shadow bitmap —
`bitmapBytes` already counted in `shadowBytes`), +1 roRegion +1 sprite per anchor
(4 post-V-10); **~8–12 lines of .brs** in `spawnCreature` (create beside the body
sprite) — the mark outlives the eel (a hole is a hole at night: frame-3 empty +
night retract leave the mouth visible, matching the refs' empty-burrow look).
The fish-shadow precedent disarms the "light painted into surfaces, never onto
translucent sheets crossing the tank" law — that law targets frame-spanning
sheets; a 196×66 ground patch is the sanctioned pattern.
Alt within (i): a dedicated 1-cell burrow PNG (~96×32, ~3–5 KiB zip, ~12 KiB
RAM) if the owner wants a wider/flatter mouth than the shadow cell — still
uncoupled from floor pixels; recommend shadow-cell reuse for the first slice.

### Option (ii) — pre-painted marks on the CANDIDATE floor — REJECTED, quantified

Painting mouths into `sand_floor.png` (candidate md5 `4cf87f02`) couples the two
artifact families that the REEF-07 law deliberately separated:
- **Gate breakage, measured bounds:** 4 mouths of big-cell footprint = 196×66
  ≈ 51.7k px of the 30,096-px colony window at partial coverage (core ≥128 α
  alone ≈ 5.1k px, 17 % of the window; full-feather coverage up to 43 %). G2
  open-sand p50 pin is **112.77 ± 4** — the candidate already moved p50
  115.33→113.98 (−1.35) from a *zero-mean* field; deliberate ~40–60-luma spots
  over 17–43 % of the window blow the ±4. G3 worst-pocket ratio is **2.55 against
  a 2.6 bound** (REEF07-SUMMARY) — four painted dark pockets cannot pass law
  they were measured to fail by construction. Every such change forces: new
  candidate md5 → x2-md5 determinism re-run → full `floor_gate --cand` battery →
  re-`creature_anchors --check` → **a new VERIFY item each time**.
- **Anchor-law poisoning:** `creature_anchors.py` re-derives from *floor bytes*
  (open-sand class, `>= 24 px below reef foot`, reef-behind %). Painted dark
  ellipses change the very pixels the law measures at every anchor row → future
  derivations (e.g. the 190/3 C-conservative alternative) can reject the painted
  sites, and the floor can never again be regenerated without re-checking against
  the manifest. That is the coupling the PROMO gate explicitly owns and refuses.
- Verdict: floor stays **mark-free**; marks live with the anchors.

### Option (iii) — none — REJECTED by measurement

Section head numbers: bottom row α=255 hard cut at the burrow row, f3 empty.
"None" ships floating cut-off tubes by day and vanishing colonies by night/
retract — the exact sticker-look the shadow law exists to kill (main.brs:1153–1155
rationale, applied one level down).

**RECOMMENDATION: (i), `fish_shadow.png` big-row lvl0 reuse.** *(Shipped 2026-11-25
as (i) with the row corrected to the SMALL cell, level 0 — see the correction note in
the option-(i) section; the level itself is the open human call, VERIFY-17.)*
Zip +0 B, RAM +0 B (bitmap already resident), ~10 .brs lines, zero new md5
anchors, zero gate coupling. This is the decision being asked of the human at
the PROMO card; options (ii)/(iii) are evidenced-rejected above.

---

## 3. ANCHOR CONTRACT — 4 vs 6 anchors needs ZERO runtime bytes

Proven from source (not inferred):
- `loadCreatureSites` builds the site list **dynamically**: `for each col in
  man.colonies` / `for each an in col.anchors` → `out.Push(...)`
  (main.brs:1605–1611). No count constant anywhere in the function; empty list →
  one console line + fleet off (1612–1615).
- `spawnCreature` treats 6 as a **ceiling, never a floor**:
  `if ctx.creatures.count() >= 6 then return` (fish_behavior.brs:1610); the free-
  burrow loop walks `sites` and returns when none are free (1616–1626). 4 anchors
  → colony of 4, no code change. The loop cap in the update tick is likewise
  `< 6` (main.brs:2041).
- `creature_gate.py` never reads anchor **count** — check 3 parses only catalog
  rows and sheet pixels (lines 54–72).
- The 6-vs-4 number lives only in the **tool law**: `SPACING_PX = 76` /
  `COLONY_SIZE = 6` (creature_anchors.py:71–72) — stashed to 160/4 in
  `shots/REEF07/REEF07-S1-candidate.patch`; the manifest is `--write`
  tool-regenerated (zero hand edits).
- Evidence it boots: REEF-07 `check_all --full` ran with the 4-anchor manifest in
  the tree — "**brs-sim booted, crashed=False — the 4-anchor colony boots the
  runtime**" (REEF07-SUMMARY.md, `/tmp/opencode/reef07/check_all_full.log`).

So VERIFY-10 promoting x 374/536/692/854 (gaps 162/156/162, y 710, facing
+1/+1/−1/−1, reef-behind ≤41.4 %, collar ≥94) changes only
`images/creatures/manifest.json` (+ tool law lines on commit). The one promo-side
expectation to re-pin: sim witness grep lines now show **x374/536/692/854**, four
burrows max (old witness frames say 422/500/578/650).

---

## 4. SEQUENCE on the human's words (no order choice is free — packaging pitfall)

Current reality: device **v0.25.33 live+witnessed**; dist zip = **v0.25.34,
18,131,557 B, "queen delta ONLY", awaiting VERIFY-08**. Open VERIFY set =
V-08 / V-09 / V-10 (review_page.py:378/383/392).

1. **V-08 deploy first (recommended).** 34 is already packaged + re-witnessed
   175/0; deploying it keeps its promise honest. If V-10 is promoted first,
   `dist` MUST be rebuilt from the promoted tree (packaging-pitfall law,
   DECISION-LOG 11-24: never `check_all --full` with uncommitted channel bytes;
   always finish on production `package.py`) and the V-08 word then covers a
   *different* zip — restate it explicitly.
   Device act (human-authorized): `check_all --deploy` green →
   `deploy_roku.py` → wait idle → `verify_deploy.py --observe=8`.
2. **V-10 promote.** Apply stash: law lines 160/4 into `creature_anchors.py`,
   `--write` regenerate `images/creatures/manifest.json` (tool, never patch
   text), copy candidate floor `4cf87f02…` over `images/scenery/sand_floor.png`
   (md5 recorded at copy time, RESCENE byte-identity law), re-run
   `creature_anchors --check` (grain-invariance proof) + `floor_gate`/`caustics_gate`
   + quick suite, commit, **production `package.py` last** → package 35; record
   verdict in APPROVALS row 10 + DECISION-LOG + clear the VERIFY-10 entry same round.
3. **PROMO slice** (needs 1–2 landed so it ships ON the promoted anchors+floor):
   amend `creature_gate.py` check 1 (flag pin true) + comment block; flip
   `creaturesEnabled()`; add the burrow-mark element per §2(i); staged-copy sim
   witness (private verified-free ports per CREATURES-P method — flag-on NEVER
   lives in the working tree witness path); `check_all` quick + `--full`
   (package×2 + brs-sim); `check_all --deploy`; package; **deploy word** (V-08
   style, or the row-21 standing order — orchestrator's call, deploy itself is
   human-authorized); device witness:

   :8087 telnet console grep lines (per AGENT-RUNBOOK §4):
   - `[aquarium] v0.25.3X start screen=1280x720 ui=FHD display=1920x1080 model=3830X` (fresh version boot line)
   - `[aquarium] creatures: catalog= 1`
   - `[aquarium] creature art: built garden eel set= 682KiB` — printed ONCE
   - `[aquarium] creature: garden eel at burrow x374 facing 1 creatureKiB= 682`
     …and x536 / x692 / x854 (facing −1 on the last two) — colony max **4**
   - `[aquarium] stats t=…s fps=… phase=day …` uptime advancing, zero error
     lines; **no** `FAILED to load` / `no sprite` / `no bitmap memory`
   - across dusk: `phase=night` with **no new spawn lines** (ruling 2a retract).
   - Eye verdict on TV: burrow mouths read as mouths (the §2 mark), colony spaced
     as a colony not a picket fence; frame evidence to the hub card + `grab()`
     links per quality-loop law.

---

## 5. ROW-11 SHEET FINDINGS — bounded re-film slice (plan only, no pixels)

Findings escalated (REEF07-SUMMARY, owned by CLOSED row 11 → **re-opening is a
human act**): (a) sheet luma **1.26×** its floor (refs 0.80–0.94×; against the
V-10 candidate floor p50 113.98 the eel reads even brighter); (b) extended
emergence/body width **4.8** (147–150 px / 31–32 px) vs refs **8.5–12**.

Bake route = the LIFE-01 creature film rig (NOT the fish swim rig):
`?bake=garden_eel` in `tools/webgl/main.js:428/523` (filmOnly loft row, GLB
`tools/fish-3d/build/gltf/garden_eel.glb`, 7.8 MB) → `pilot/eel_film_run.py`
(4 negatives f0/f1/f2/f3, fixed film window, `EMERGE = {f0:2.0, f1/f2:4.6}`,
SCALE 0.3; needs studio `serve.py :8091` + shot server `:8082`) →
`pilot/eel_sheet.py` (window ÷ DIV 6.6 → cells 71×206; `_l` per-cell mirror;
corner-alpha law; f3 synthesized EMPTY per ground-plate law).

- **Width fix (finding b):** body width comes from the loft thickness constant
  `fish_cfg.py:68 garden_eel: dict(loft=True, …, thick=0.9)` → re-loft at
  `thick ≈ 0.36–0.50` lands width 12–18 px → ratio 8.3–12.5 at unchanged
  emergence. GLB re-export (git-ignored artifact; deterministic build) + re-film.
  Emergence could instead be raised via `EMERGE`, but 147→~160 px is all the
  206-px cell headroom allows (f1/f2 tops already at row 56) — width is the
  correct lever. Keep the 71×206 cell contract so the catalog row and
  `creature_gate` check 3 stay byte-stable.
- **Tone fix (finding a):** sheet lum 142 → target 0.80–0.94 × 114 ≈ **91–107**
  (−25…−36 %). Grading belongs at film/skin stage (source-photo skin or a flat
  window grade in the sheet assembly); it must then re-pass the stage-6
  tone-vs-photo law against `garden_eel_luteolus_Almbauer_PD.jpg` (CREDITS #263) —
  i.e. a fresh tone verdict, which is exactly why this is human-gated.
- **Frames:** 4 negatives per candidate × 2 candidates (slenderness-only;
  slenderness+graded) = **8 captures + calibration**, plus a sway/motion strip
  check (≈4–6 stills or one GIF). One rig session; ~2–4 min bake wait per run;
  half-day lane.
- **Gates/evidence:** LIFE-01 probe suite (facing mirror exact, sway envelope,
  `sheet_holes_probe.py`, corner-alpha, f3-empty), `creature_gate` sizing (cells
  unchanged → should stay green by construction), orchestrator re-measure of the
  two headline ratios, labeled contact sheet + motion strip (never a single
  still), hub VERIFY card, DECISION-LOG/APPROVALS row-11 re-open + verdict record,
  CREDITS untouched (same source art).
- **Sequencing:** strictly **post-promo** — it re-films art the promo witness is
  about to bless on-device; running it before promo would change the very bytes
  the flag flip ships.

---

## 6. Stale-row scan (as requested)

`docs/APPROVALS.md` contains **no row labeled EXECUTING** — the live-word rows are
9/10/20/21 (yours) plus, still carrying an owed human word but not executing:
**row 8** (FISH-MOVE-02 posture pilot — "releases with row 4's scan-derived
heads"; row 4 fleet promoted 11-23, so this row should be re-checked/struck —
likely stale). Stale *prose* instead of stale rows:
- hub card `moray-sheet` (review_page.py:261) still says **"runtime slice
  EXECUTING"** — LIFE-RUNTIME-PARK closed+promoted `ecd1c9a` on 11-23; text is a
  stale claim on the human-facing hub (historically the stale-EXECUTING pattern is
  INCIDENT-flagged).
- row 9's "palette-measure lane running" — the lane returned and became VERIFY-09
  (all five deltas escalated); the running claim is stale.
- row 21's payload list predates builds 33/34.

## 7. Blockers that make PROMO "not ready" even when the words land

1. **The burrow-mark decision is not yet a recorded human word** — it is a new
   numbered VERIFY item (recommend §2(i)); flipping without it ships hard-cut
   tubes + vanishing colonies (§2 head numbers).
2. **`creature_gate.py` check 1 FAILS the flip** — suite goes red until re-armed
   §1.2; flip-and-gate must be one commit or check_all blocks packaging.
3. **Moray bundle is not droppable into PROMO**: no crevice anchor mode exists,
   and `creatureCat[0]`-only spawn paths — ship eels-only (§1.4).
4. **Order hazard:** V-10-first invalidates V-08's "queen-only 18,131,557 B"
   promise → repackage + restate (pitfall law 11-24).
5. **Witness must run on the PROMOTED floor** (`4cf87f02`), not the shipped one —
   the 1.26× luma-order read differs between floors (§5a); and the device RAM
   headroom (682 KiB after first spawn) must show in `stats` without any
   `no bitmap memory` line (v0.25.30 OOM precedent).
6. Row-11 findings stand as a **post-promo re-film decision** (§5) — promo ships
   the current sheets knowingly; the human eye at the promo card is what
   re-opens row 11 if the 1.26× reads badly on the TV.
