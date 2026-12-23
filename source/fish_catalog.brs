' Aquarium catalog + tuning tables (P2 extraction, 2026-11-15).
' Moved verbatim (with their comments) from source/main.brs. BrightScript
' resolves functions globally across source/*.brs, so call sites are unchanged.


function fishFrames() as integer
    ' F12 frame diet (VERIFY-38 signed 2026-11-30): shipped swim sheets are lossless
    ' even-cell selections of the 24f film (cell k = film frame 2k), halving resident
    ' fish art. Pacing floor measures ~33 fps so only ~15 of 24 poses reached the
    ' screen at 24f; 12f at the same animPh law swaps every produced frame.
    ' (turn/turn2 sheets keep their own 3- and 5-cell laws - unaffected.)
    return 12
end function


' Frame pacing floor, in ms. Measured 2026-11-09 on Melly's 3830X: fps sat at a
' rock-steady 33.1 for 180 s with 12 fish at night - i.e. the loop was ASLEEP,
' not busy, so this number (not the baked art) was the animation ceiling.
' Why it matters more than the frame count: the sprite law advances
' nFrames * cycleHz swaps/s, but only fps / cycleHz of those poses can reach the
' screen - at 33 fps and a ~2.2 Hz stroke that is 15 of our 24 frames. At ~60
' the whole baked cycle is shown, for zero extra art and zero extra RAM.
' Everything in the update path is dt-scaled, so this changes smoothness only,
' not speed. Do not "bake more frames" to chase smoothness while this is 30.
function frameFloorMs() as integer
    return 16
end function


' Depth buckets: scale of the native sprite, multiplicative tint toward the
' water color (modulate), speed factor (parallax), base z, spawn weight %.
' z (v0.8.0): far fish (8-13) swim behind the midground reef (15); mid and
' near fish (21-34) in front of it but behind the foreground rocks (36+).
' Depth tints (ROKU-06 half-2): a hue-only blend toward the measured day mid-water
' color &H0B5FB0FF (environment.brs:251) at 8% (mid) / 16% (far). Hue only:
' brightness stays with coolDim's lf, so the night dimming cannot crush red twice.
' coolDim + the night cast apply to all three buckets alike, so the depth offset is
' the same at day and night. Baked per light bucket by artMaintenance (main.brs:419)
' - zero per-frame cost. Also reaches the visitor mid skin (fish_behavior.brs:1494).
' near stays identity: its bucket path skips bk.tint entirely (main.brs:227).
function depthBuckets() as object
    return [
        { name: "near", scale: 1.22, tint: &HFFFFFFFF, speed: 1.0, z: 30, weight: 40 },
        { name: "mid", scale: 0.76, tint: &HECF6FFFF, speed: 0.85, z: 22, weight: 35 },
        { name: "far", scale: 0.54, tint: &HD9ECFFFF, speed: 0.7, z: 9, weight: 25 }
    ]
end function


' FA-LIFT-1 per-species fan-region brightness lift (runtime compensation).
' Measurement source: tmp/v77/fa_tail_v1.txt (-14.0 val in-tank fan darkening,
' 2026-12-10): the sheet win survives the 0.76x paste (+7.3 of +8.3 sat) but
' the runtime depth-tint + value-darkening stage erases it in-tank.
' The constant is the multiplier that recovers +14.0 val points on the fan
' band's drawn value: shipped cell-0 16%-band sheet val 82.0 x mid-bucket
' tint R (236/255) = 75.9 drawn; (75.9 + 14.0) / 75.9 = 1.184.
' (band val and tint byte: tmp/v77/fa_tail_probe_out2.txt STAGE 1/3.)
' liftedSheetColor() MUST be applied AFTER the depth-tint/value-darkening
' composition (col = coolDim(bk.tint, lf) at main.brs:306 and
' fish_behavior.brs:2236) - that stage is the killer named in the record, so
' lifting the tint before it would be re-erased. roBitmap modulate colors
' cannot exceed the &HFF identity byte, so the per-channel clamp caps the
' realized lift at full tint cancellation (day mid +6.1 val, day far +12.2
' on the shipped band); the rest of the -14.0 is bake-time art, out of this
' lane's bounds. Wiring the two call sites is a device-visible runtime
' change: gates + deploy word owed (orchestrator), per THE_LEVER in the
' measurement record.
' Table pattern follows speciesHeldOut(): per-species, default identity.
function fanLift(file as string) as float
    if file = "flame_angel" then return 1.184
    return 1.0
end function


' The bucket modulate color with the species' fan-region lift applied,
' clamped per channel to the identity ceiling. `color` is the shipped
' composition coolDim(bk.tint, lf); alpha stays &HFF as coolDim leaves it.
function liftedSheetColor(color as integer, file as string) as integer
    k = fanLift(file)
    if k = 1.0 then return color
    r = int(((color >> 24) and &HFF) * k)
    g = int(((color >> 16) and &HFF) * k)
    b = int(((color >> 8) and &HFF) * k)
    if r > 255 then r = 255
    if g > 255 then g = 255
    if b > 255 then b = 255
    return rgb(r, g, b)
end function


' Species catalog. Sprite sizes are baked into the sheets
' (tools/fish-render/make_sheets.py TARGET_W: 75-150 px wide at 720p).
' speed is px/s at 720p (near bucket); group = fish per spawn [min, max]
' (butterflies travel in pairs).
'
' v0.13.0 behavior traits (docs/ROADMAP.md has the table):
'   size    1 small, 2 medium, 3 large (who can scare whom)
'   threat  0..1, how scary it is to smaller/equal prey (0 = harmless)
'   dash    true: makes the occasional short chase at a prey fish
'   prey    true: veers away and speeds up near a threat
'   aggr    0..1 aggression (dash rate, how long it chases)
'   bold    0..1 bold fish linger near the reef and flee late; shy fish keep
'           higher in open water and flee early
'   school  0..1 cohesion with same species (0 = solitary)
'   band    preferred depth [top, bottom] as a fraction of the screen height
'   curious 0..1 chance of short pauses to hover / pick at things
'   diet    drives feeding (v0.15): "herbivore..." grazes, "planktivore" picks
'   terr    0..1 (optional, v0.16) territorial: claims and guards a reef zone
function fishCatalog() as object
    return [
        ' BAKE-05 behaviour emit (yellow_tang, convict_tang, achilles_tang): keys in the
        ' generated regions come from fish_manifest.json `behavior` (manifest_emit.py);
        ' band is gated against the manifest by C9 but stays hand-placed in the
        ' trait line below until the pilot widens. Traits stay hand-authored.
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "yellow tang", file: "yellow_tang", group: [2, 3], speed: [38, 58], weight: 11,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.2, bold: 0.6, school: 0.35, band: [0.15, 0.66], curious: 0.3, diet: "herbivore (turf algae)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "anthias", file: "anthias", group: [4, 6], speed: [55, 85], weight: 14, night: true,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.05, bold: 0.25, school: 1.0, band: [0.12, 0.60], curious: 0.1, diet: "planktivore" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "convict tang", file: "convict_tang", group: [2, 3], speed: [40, 60], weight: 10,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.35, band: [0.20, 0.68], curious: 0.2, diet: "herbivore (turf algae)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "achilles tang", file: "achilles_tang", group: [1, 1], speed: [45, 65], weight: 8, terr: 0.6,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.5, bold: 0.7, school: 0.0, band: [0.20, 0.68], curious: 0.3, diet: "herbivore (algae)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "moorish idol", file: "moorish_idol", group: [1, 2], speed: [30, 45], weight: 9,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.4, school: 0.15, band: [0.15, 0.62], curious: 0.5, diet: "omnivore (sponges, algae)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "humuhumu", file: "humuhumu", group: [1, 1], speed: [28, 42], weight: 9, terr: 0.9,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.45, dash: true, prey: false, aggr: 0.6, bold: 0.9, school: 0.0, band: [0.35, 0.76], curious: 0.8, diet: "carnivore (urchins, crabs)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "raccoon butterfly", file: "raccoon_butterfly", group: [1, 2], speed: [30, 45], weight: 8,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.2, band: [0.30, 0.72], curious: 0.6, diet: "corallivore / omnivore" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "ornate butterfly", file: "ornate_butterfly", group: [1, 2], speed: [30, 45], weight: 8,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.2, band: [0.30, 0.72], curious: 0.6, diet: "corallivore (coral polyps)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "milletseed butterfly", file: "milletseed_butterfly", group: [1, 2], speed: [30, 45], weight: 8,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.2, band: [0.28, 0.70], curious: 0.6, diet: "corallivore / omnivore" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "saddle wrasse", file: "saddle_wrasse", group: [1, 1], speed: [70, 100], weight: 9, bottom: true,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.8, dash: true, prey: false, aggr: 0.8, bold: 0.8, school: 0.0, band: [0.28, 0.82], curious: 0.4, diet: "carnivore (small inverts, fish fry)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "parrotfish", file: "parrotfish", group: [1, 1], speed: [36, 52], weight: 9,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 3, threat: 1.0, dash: false, prey: false, aggr: 0.3, bold: 0.8, school: 0.0, band: [0.30, 0.78], curious: 0.2, diet: "herbivore (scrapes coral rock)" },
        ' Spotfin re-armed 2026-11-19: the direct-2D cutout DID replace the
        ' procedural loft (FLEET-01, DECISION-LOG) - photo art shipped, fleet
        ' gate PASS. Held-out comment retired with the defect.
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "spotfin butterfly", file: "spotfin", group: [1, 3], speed: [35, 55], weight: 8,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.25, band: [0.25, 0.70], curious: 0.5, diet: "corallivore / omnivore" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "pyramid butterfly", file: "pyramid_butterfly", group: [2, 4], speed: [40, 60], weight: 8,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.45, school: 0.5, band: [0.15, 0.60], curious: 0.35, diet: "planktivore / coral omnivore" },
        ' Flame angelfish 2026-11-19 (FLEET-01): closes the red census gap
        ' (2.8% -> target 4%). Small deep-bodied angelfish, mid-water near
        ' structure, like the queen but faster and shyer.
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "flame angelfish", file: "flame_angel", group: [1, 2], speed: [30, 48], weight: 7,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.15, bold: 0.4, school: 0.1, band: [0.20, 0.65], curious: 0.5, diet: "omnivore (algae, coral tunicates)" },
        ' Clown wrasse 2026-11-19 (FLEET-01): terminal-phase Coris gaimard,
        ' closes the magenta/pink census gap (2.0% -> want 5). Solitary
        ' sand-and-reef forager on invertebrates; bold, not a fish predator.
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "clown wrasse", file: "clown_wrasse", group: [1, 1], speed: [45, 70], weight: 7,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: false, aggr: 0.3, bold: 0.7, school: 0.0, band: [0.30, 0.75], curious: 0.4, diet: "carnivore (crabs, snails, sea urchins)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "hawaiian sergeant", file: "hawaiian_sergeant", group: [3, 6], speed: [40, 65], weight: 9,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.35, school: 0.9, band: [0.12, 0.58], curious: 0.25, diet: "planktivore" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "green chromis", file: "green_chromis", group: [4, 8], speed: [45, 70], weight: 10,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.05, bold: 0.3, school: 1.0, band: [0.10, 0.55], curious: 0.2, diet: "planktivore" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "garibaldi damselfish", file: "garibaldi_damselfish", group: [2, 4], speed: [35, 55], weight: 11,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.4, bold: 0.6, school: 0.2, band: [0.18, 0.62], curious: 0.4, diet: "omnivore (algae, inverts)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "mandarin fish", file: "mandarin_fish", group: [1, 1], speed: [20, 32], weight: 8, night: true, bottom: true,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.0, bold: 0.15, school: 0.0, band: [0.45, 0.78], curious: 0.1, diet: "carnivore (small inverts)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "queen angelfish", file: "queen_angelfish", group: [1, 2], speed: [30, 45], weight: 9,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.15, band: [0.25, 0.70], curious: 0.5, diet: "omnivore (sponges, algae)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "pacific blue tang", file: "pacific_blue_tang", group: [2, 4], speed: [38, 58], weight: 11,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.15, bold: 0.55, school: 0.4, band: [0.15, 0.66], curious: 0.3, diet: "herbivore (turf algae)" },
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "puffer", file: "stripebelly_puffer", group: [1, 1], speed: [20, 32], weight: 7, night: true, bottom: true,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 2, threat: 0.0, dash: false, prey: false, aggr: 0.1, bold: 1.0, school: 0.0, band: [0.55, 0.84], curious: 0.7, diet: "carnivore (toxic; ignored by predators)" },
        ' Pink maomao 2026-11-22 (FLEET-01 magenta census closer, human promote
        ' word): Caprodon longimanus, anthiid body plan - lawful neighbour of the
        ' shipped lyretail anthias (family Anthiadidae). Diurnal water-column
        ' planktivore, schooling over structure; direct-2D photo-route art
        ' (Gratwicke CC BY 2.0, DECISION-LOG 2026-11-20 adoption ruling).
' BEGIN GENERATED (fish_manifest.json via manifest_emit.py) - DO NOT EDIT BY HAND
        { name: "pink maomao", file: "pink_maomao", group: [3, 6], speed: [42, 66], weight: 8,
' END GENERATED (fish_manifest.json via manifest_emit.py)
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.05, bold: 0.3, school: 0.85, band: [0.12, 0.60], curious: 0.2, diet: "planktivore" }
    ]
end function


' Live species at once (each has one art set; retiring sets linger only
' until their last fish swims off).
function maxLiveSpecies() as integer
    return 24
end function

' Fleet-art bitmap budget (bytes), not a species count. Measured on-device
' 2026-11-21 (v0.25.29 console): allocations began failing once fish art sat
' at 51.0 MiB with a wake build's transient pushing past ~53.5 MiB; the OS
' memory warning never fired, so the app must self-gate. The count cap above
' (23 x ~2.6 MiB avg set) cannot trip before that wall - artDrops stayed 0
' while two species failed every wake for hours. Budget is on FISH ART: since
' 2026-11-24 (ROKU-05 follow-up) fishArtBytes also counts the lazy turn
' tables (turn2 + turn), i.e. swim sheets AND turn art. The measured overhead
' note below (scene+cleaner+turn2 ~13 MiB) predates that accounting - the
' turn2 piece is now inside the budget, so real non-fish overhead is lower.
' Transient builds add up to ~6, so retiring at 40 MiB keeps the worst artTotal
' (~59 MiB) a safe margin under the measured failure point (~63-66 MiB - and
' note the OS
' still reported ~467 MiB availKiB: the wall is the channel's bitmap heap,
' not system memory, so no OS warning ever precedes it).
' Re-measure the wall if set sizes grow materially.
function artBudgetBytes() as integer
    return 40 * 1048576
end function

' V-36 (human word 2026-11-29): once over the trigger, retire until fish art is
' back at or below THIS target (the wall math: target + <=6 MiB transient stays
' under the measured 63-66 MiB artTotal failure point). Trigger law unchanged.
function artRetireTargetBytes() as integer
    return 37 * 1048576
end function


function maxFish() as integer
    return 45
end function


' ---------- tuning ----------

' Seconds between edge spawns (a spawn may be a small group).
function spawnDelay() as float
    return 4.0 + Rnd(0) * 4.0
end function


' Fish lifetime before it heads for an edge.
function fishLifetime() as float
    return 50.0 + Rnd(0) * 50.0
end function


' Seconds between new species.
function speciesDelay() as float
    return 90.0 + Rnd(0) * 60.0
end function


' Species held out of the tank because their ART is not fit to ship. This is the
' single place a species becomes live, so the gate lives here (same pattern as
' creaturesEnabled for the placeholder eels).
' spotfin: the fishcore GLB is a photogrammetry shell with no closed surface -
' filmed through the studio rig it rasterises as a wireframe (5.2% of its own
' silhouette; the open board task "spotfin GLB rework"). The painted fishcore
' sheet that used to stand in is solid but carries an opaque water background,
' i.e. exactly the box bug. One species short beats a transparent fish on screen.
' Remove the entry when a closed solid mesh exists; the behaviour row stays.
' 2026-11-12: EMPTY. The last entry, spotfin, shipped its closed loft rebuild
' (photo-loft pipeline, topology probe 0% odd thick-rays, sheet fill 0.62-0.71
' vs the photogrammetry ghost's 8.3%) - the holdout it was born from is gone.
function speciesHeldOut(file as string) as boolean
    held = []
    for each h in held
        if h = file then return true
    end for
    return false
end function


function visitorCatalog() as object
    ' Empty on purpose (2026-11-13): no large visitor is at the fish line.
    ' startVisit keeps the schedule harmless for an empty catalog.
    return []
end function


' ---------- Phase 8: creature variety (bottom dwellers & slow life) ----------
'
' Creatures are resident tank life: they spawn at fixed spots (sand holes,
' grass blades, rocks) and stay in the tank. Unlike visitors they do not
' enter/exit edges; unlike fish they do not school or dash. They sway,
' peek out of holes, and retract when predators pass close.
' Art sheets live in images/creatures/<file>_r.png / _l.png.

function creatureCatalog() as object
    return [
        { name: "garden eel", file: "garden_eel", frames: 4, fw: 71, fh: 206,
          speed: 0.0, threat: 0.0, bottom: true, night: false,
          peeking: true, retractWhenScared: true, colony: true,
          weight: 8, z: 20, swayAmp: 6, swayFreq: 0.9,
          emergeT: 3.0, hideT: 8.0, peekT: 2.0 },
    ]
end function
