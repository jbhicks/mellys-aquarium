' Aquarium screensaver - procedural 2D reef tank using roScreen/roCompositor.
' Hawaiian reef edition (v0.18.0): pre-rendered reef fish, reef scenery,
' a cleaning station and feeding, territory and hiding, a rare-visitor
' system (currently idling - see visitorCatalog), schooling, scatter, and
' bubble blowing. Runs as both the screensaver entry point and the channel
' UI for preview.

sub RunScreenSaver()
    runAquarium()
end sub

' NO RunUserInterface/Main on purpose (2026-11-13): Roku OS 16.0.4 (and the
' current docs: "RunUserInterface() or Main() is prohibited") does not list a
' screensaver that declares one - the picker stayed empty for every 15.3.4-era
' build and Aquarium appeared the moment the declaration was removed (proved
' on Melly's 3830R: variant C install -> listed after reboot).

' ---------- color helpers ----------

' 32-bit-safe color packing (multiplication overflows signed int for r>127).
function rgb(r as integer, g as integer, b as integer) as integer
    ret = ((r << 8) or g) << 8
    ret = (ret or b) << 8
    return ret or &hFF
end function

function scaleColor(color as integer, f as float) as integer
    r = int(((color >> 24) and &hFF) * f)
    g = int(((color >> 16) and &hFF) * f)
    b = int(((color >> 8) and &hFF) * f)
    if r > 255 then r = 255
    if g > 255 then g = 255
    if b > 255 then b = 255
    return rgb(r, g, b)
end function

function lerpColor(c1 as integer, c2 as integer, f as float) as integer
    r = int(((c1 >> 24) and &hFF) * (1.0 - f) + ((c2 >> 24) and &hFF) * f)
    g = int(((c1 >> 16) and &hFF) * (1.0 - f) + ((c2 >> 16) and &hFF) * f)
    b = int(((c1 >> 8) and &hFF) * (1.0 - f) + ((c2 >> 8) and &hFF) * f)
    return rgb(r, g, b)
end function

function alphaColor(color as integer, a as integer) as integer
    return (color and &hFFFFFF00) or a
end function

' ---------- drawing helpers (all clamp to target bounds; see DEVNOTES) ----------

sub fillEllipse(target as object, cx as integer, cy as integer, rx as integer, ry as integer, color as integer)
    if rx < 1 then rx = 1
    if ry < 1 then ry = 1
    maxW = target.GetWidth() - 1
    maxH = target.GetHeight() - 1
    for dy = -ry to ry
        yy = cy + dy
        if yy >= 0 and yy <= maxH then
            t = dy / (ry * 1.0)
            halfW = int(rx * Sqr(1.0 - t * t))
            x0 = cx - halfW
            x1 = cx + halfW
            if x0 < 0 then x0 = 0
            if x1 > maxW then x1 = maxW
            if x1 >= x0 then target.DrawLine(x0, yy, x1, yy, color)
        end if
    end for
end sub

' ---------- realistic fish (v0.7.0): pre-rendered sprite sheets ----------
'
' Art comes from tools/fish-render (offline renderer, see its README). Each
' species ships two 4-frame horizontal swim-cycle sheets in images/fish/:
'   <file>_r.png  faces right (renderer output)
'   <file>_l.png  faces left, every frame mirrored in place (same phase order)
' Roku can't mirror at draw time (DrawScaledObject requires scale > 0 and
' DrawTransformedObject only rotates), so mirrorMode() picks:
'   "sheets" (default) load the pre-flipped _l sheet
'   "load"             fallback: mirror the _r sheet at load time, one
'                      1-px column at a time into a new bitmap
'
' An "art set" per species holds every bitmap a fish of that species can
' show: depthBuckets() (near = native size, mid, far = smaller and tinted
' toward the water) x 2 directions, with one roRegion per swim frame.
' Sets are built once, staged over several frames by dayMaintenance (one
' step per frame), and shared by every fish of the species. When the light
' bucket changes the set is rebuilt into NEW bitmaps with the night dimming
' baked in (zero per-frame cost) and the fish are pointed at it. A set is
' dropped when its species retires and its last fish has left. Nothing is
' drawn into a bitmap after it is in use (Roku OS 16 rule).

function mirrorMode() as string
    return "sheets"
end function

function fishFrames() as integer
    ' studio fleet: 24-frame filming round (film art native 24f; smoother swim
    ' gait than 12f). 24f at ~2.2Hz animPh law ~= 52 swaps/s - well above flicker
    ' fusion for the swim gait.
    return 24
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
function depthBuckets() as object
    return [
        { name: "near", scale: 1.22, tint: &HFFFFFFFF, speed: 1.0, z: 30, weight: 40 },
        { name: "mid", scale: 0.76, tint: &HDCEAF2FF, speed: 0.85, z: 22, weight: 35 },
        { name: "far", scale: 0.54, tint: &HA9C9DDFF, speed: 0.7, z: 9, weight: 25 }
    ]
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
        { name: "yellow tang", file: "yellow_tang", group: [2, 3], speed: [38, 58], weight: 11,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.2, bold: 0.6, school: 0.35, band: [0.15, 0.66], curious: 0.3, diet: "herbivore (turf algae)" },
        { name: "anthias", file: "anthias", group: [4, 6], speed: [55, 85], weight: 14, night: true,
          size: 1, threat: 0.0, dash: false, prey: true, aggr: 0.05, bold: 0.25, school: 1.0, band: [0.12, 0.60], curious: 0.1, diet: "planktivore" },
        { name: "convict tang", file: "convict_tang", group: [2, 3], speed: [40, 60], weight: 10,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.35, band: [0.20, 0.68], curious: 0.2, diet: "herbivore (turf algae)" },
        { name: "achilles tang", file: "achilles_tang", group: [1, 1], speed: [45, 65], weight: 8, terr: 0.6,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.5, bold: 0.7, school: 0.0, band: [0.20, 0.68], curious: 0.3, diet: "herbivore (algae)" },
        { name: "moorish idol", file: "moorish_idol", group: [1, 2], speed: [30, 45], weight: 9,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.4, school: 0.15, band: [0.15, 0.62], curious: 0.5, diet: "omnivore (sponges, algae)" },
        { name: "humuhumu", file: "humuhumu", group: [1, 1], speed: [28, 42], weight: 9, terr: 0.9,
          size: 2, threat: 0.45, dash: true, prey: false, aggr: 0.6, bold: 0.9, school: 0.0, band: [0.35, 0.76], curious: 0.8, diet: "carnivore (urchins, crabs)" },
        { name: "raccoon butterfly", file: "raccoon_butterfly", group: [1, 2], speed: [30, 45], weight: 8,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.2, band: [0.30, 0.72], curious: 0.6, diet: "corallivore / omnivore" },
        { name: "ornate butterfly", file: "ornate_butterfly", group: [1, 2], speed: [30, 45], weight: 8,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.2, band: [0.30, 0.72], curious: 0.6, diet: "corallivore (coral polyps)" },
        { name: "saddle wrasse", file: "saddle_wrasse", group: [1, 1], speed: [70, 100], weight: 9, bottom: true,
          size: 2, threat: 0.8, dash: true, prey: false, aggr: 0.8, bold: 0.8, school: 0.0, band: [0.28, 0.82], curious: 0.4, diet: "carnivore (small inverts, fish fry)" },
        { name: "parrotfish", file: "parrotfish", group: [1, 1], speed: [36, 52], weight: 7,
          size: 3, threat: 1.0, dash: false, prey: false, aggr: 0.3, bold: 0.8, school: 0.0, band: [0.30, 0.78], curious: 0.2, diet: "herbivore (scrapes coral rock)" },
        { name: "spotfin butterfly", file: "spotfin", group: [1, 3], speed: [35, 55], weight: 7,
          size: 2, threat: 0.0, dash: false, prey: true, aggr: 0.1, bold: 0.5, school: 0.25, band: [0.25, 0.70], curious: 0.5, diet: "corallivore / omnivore" },
        { name: "puffer", file: "stripebelly_puffer", group: [1, 1], speed: [20, 32], weight: 5, bottom: true, night: true,
          size: 2, threat: 0.0, dash: false, prey: false, aggr: 0.1, bold: 1.0, school: 0.0, band: [0.55, 0.84], curious: 0.7, diet: "carnivore (toxic; ignored by predators)" }
    ]
end function

' Live species at once (each has one art set; retiring sets linger only
' until their last fish swims off).
function maxLiveSpecies() as integer
    return 5
end function

function maxFish() as integer
    return 16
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

' ---------- art sets ----------

function bitmapBytes(bm as object) as integer
    return bm.GetWidth() * bm.GetHeight() * 4
end function

' Copy src into a new bitmap with a modulate color (dimming / tint).
function modulatedCopy(src as object, color as integer) as object
    bm = CreateObject("roBitmap", { width: src.GetWidth(), height: src.GetHeight(), AlphaEnable: true })
    bm.Clear(0)
    bm.DrawObject(0, 0, src, color)
    return bm
end function

' mirrorMode "load": mirror every frame of a right-facing sheet in place.
function mirrorSheet(src as object, frames as integer) as object
    sw = src.GetWidth()
    sh = src.GetHeight()
    fw = int(sw / frames)
    bm = CreateObject("roBitmap", { width: sw, height: sh, AlphaEnable: true })
    bm.Clear(0)
    for x = 0 to fw * frames - 1
        col = CreateObject("roRegion", src, x, 0, 1, sh)
        fi = int(x / fw)
        bm.DrawObject(fi * fw + fw - 1 - (x - fi * fw), 0, col)
    end for
    return bm
end function

' Scaled, tinted copy of a sheet; each frame is scaled into its own slot.
function scaledSheet(src as object, frames as integer, fw as integer, fh as integer, bw as integer, bh as integer, color as integer) as object
    bm = CreateObject("roBitmap", { width: bw * frames, height: bh, AlphaEnable: true })
    bm.Clear(0)
    sx = bw / (fw * 1.0)
    sy = bh / (fh * 1.0)
    for i = 0 to frames - 1
        reg = CreateObject("roRegion", src, i * fw, 0, fw, fh)
        bm.DrawScaledObject(i * bw, 0, sx, sy, reg, color)
    end for
    return bm
end function

function frameRegions(bm as object, frames as integer, bw as integer, bh as integer) as object
    regs = []
    for i = 0 to frames - 1
        regs.push(CreateObject("roRegion", bm, i * bw, 0, bw, bh))
    end for
    return regs
end function

' Start building an art set for catalog entry cat at the current light.
function newArtJob(ctx as object, cat as object, replaces as dynamic) as object
    return {
        cat: cat, light: ctx.lightBucket, step: 0, failed: false, replaces: replaces,
        rawR: invalid, rawL: invalid, fw: 0, fh: 0, sheets: [], bytes: 0
    }
end function

' Run one step of an art job. Returns true when the job is finished.
function artJobStep(ctx as object, job as object) as boolean
    nf = fishFrames()
    buckets = ctx.buckets
    lf = lightFactor(job.light)
    dimCol = coolDim(&HFFFFFFFF, lf)
    st = job.step
    job.step = st + 1
    if st = 0 then
        job.rawR = CreateObject("roBitmap", "pkg:/images/fish/" + job.cat.file + "_r.png")
        if job.rawR = invalid then
            print "[aquarium] fish art: FAILED to load "; job.cat.file; "_r.png"
            job.failed = true
            return true
        end if
        job.fw = int(job.rawR.GetWidth() / nf)
        job.fh = job.rawR.GetHeight()
        ctx.artBitmaps = ctx.artBitmaps + 1
        return false
    else if st = 1 then
        if mirrorMode() = "load" then
            job.rawL = mirrorSheet(job.rawR, nf)
        else
            job.rawL = CreateObject("roBitmap", "pkg:/images/fish/" + job.cat.file + "_l.png")
            if job.rawL = invalid then
                print "[aquarium] fish art: no "; job.cat.file; "_l.png, mirroring at load"
                job.rawL = mirrorSheet(job.rawR, nf)
            end if
        end if
        ctx.artBitmaps = ctx.artBitmaps + 1
        return false
    end if
    ' steps 2.. : one bitmap per (bucket, direction)
    k = st - 2
    total = buckets.count() * 2
    if k < total then
        b = int(k / 2)
        src = job.rawR
        if (k mod 2) = 1 then src = job.rawL
        bk = buckets[b]
        if b = 0 then
            if lf > 0.99 then
                bm = src
            else
                bm = modulatedCopy(src, dimCol)
                ctx.artBitmaps = ctx.artBitmaps + 1
            end if
            bw = job.fw
            bh = job.fh
        else
            bw = int(job.fw * bk.scale + 0.5)
            bh = int(job.fh * bk.scale + 0.5)
            col = coolDim(bk.tint, lf)
            bm = scaledSheet(src, nf, job.fw, job.fh, bw, bh, col)
            ctx.artBitmaps = ctx.artBitmaps + 1
        end if
        job.sheets.push({ bm: bm, w: bw, h: bh })
        job.bytes = job.bytes + bitmapBytes(bm)
        return false
    end if
    ' final step: regions, install
    set = {
        key: job.cat.file, cat: job.cat, light: job.light, refs: 0, live: true,
        fw: job.fw, fh: job.fh, buckets: [], bytes: job.bytes
    }
    for b = 0 to buckets.count() - 1
        sr = job.sheets[b * 2]
        sl = job.sheets[b * 2 + 1]
        set.buckets.push({ w: sr.w, h: sr.h, right: frameRegions(sr.bm, nf, sr.w, sr.h), left: frameRegions(sl.bm, nf, sl.w, sl.h) })
    end for
    old = ctx.artSets[set.key]
    if old = invalid and job.replaces <> invalid then
        ' the species retired and was dropped while we were rebuilding it
        job.sheets = []
        job.rawR = invalid
        job.rawL = invalid
        return true
    end if
    if old <> invalid then
        set.refs = old.refs
        set.live = old.live
        for each f in ctx.fish
            if f.artKey = set.key then
                f.art = set
                f.frame = 0
            end if
        end for
    end if
    ctx.artSets[set.key] = set
    job.rawR = invalid
    job.rawL = invalid
    job.sheets = []
    ctx.artBuilds = ctx.artBuilds + 1
    tot = fishArtBytes(ctx)
    if tot > ctx.artPeakBytes then ctx.artPeakBytes = tot
    print "[aquarium] fish art: built "; set.cat.name; " light="; job.light; " set="; int(set.bytes / 1024); "KiB total="; int(tot / 1024); "KiB sets="; ctx.artSets.count()
    return true
end function

function fishArtBytes(ctx as object) as integer
    t = 0
    for each k in ctx.artSets
        t = t + ctx.artSets[k].bytes
    end for
    return t
end function

sub dropArtSet(ctx as object, key as string)
    if ctx.artSets.DoesExist(key) then
        ctx.artSets.Delete(key)
        ctx.artDrops = ctx.artDrops + 1
    end if
end sub

sub releaseArt(ctx as object, set as object)
    set.refs = set.refs - 1
    if set.refs <= 0 then
        set.refs = 0
        if not set.live then dropArtSet(ctx, set.key)
    end if
end sub

' Retire the oldest live species (its set is freed once its fish are gone).
sub retireOldestSpecies(ctx as object)
    if ctx.liveOrder.count() = 0 then return
    key = ctx.liveOrder[0]
    ctx.liveOrder.delete(0)
    set = ctx.artSets[key]
    if set <> invalid then
        set.live = false
        if set.refs = 0 then dropArtSet(ctx, key)
    end if
end sub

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

' Pick a catalog species that isn't live yet (weighted) and queue its art.
' The first species is always a schooler so the tank opens with a school.
sub addSpecies(ctx as object)
    cands = []
    totalW = 0
    for each c in ctx.catalog
        isLive = false
        for each k in ctx.liveOrder
            if k = c.file then isLive = true
        end for
        for each q in ctx.artQueue
            if q.cat.file = c.file then isLive = true
        end for
        if speciesHeldOut(c.file) then isLive = true
        if not isLive and (ctx.liveOrder.count() > 0 or c.school > 0) then
            cands.push(c)
            totalW = totalW + c.weight
        end if
    end for
    if cands.count() = 0 then return
    r = Rnd(totalW)
    pick = cands[0]
    for each c in cands
        r = r - c.weight
        if r <= 0 then
            pick = c
            exit for
        end if
    end for
    ctx.artQueue.push(newArtJob(ctx, pick, invalid))
end sub

' Called when a queued (new species) job finishes.
sub activateSpecies(ctx as object, key as string)
    if ctx.visitCat.count() > 0 then notePeak(ctx)
    ctx.liveOrder.push(key)
    set = ctx.artSets[key]
    if set <> invalid then set.live = true
    while ctx.liveOrder.count() > liveCap(ctx)
        retireOldestSpecies(ctx)
    end while
end sub

' Synchronously run every queued job (startup only).
sub runArtQueue(ctx as object)
    while ctx.artQueue.count() > 0
        job = ctx.artQueue.shift()
        while not artJobStep(ctx, job)
        end while
        if not job.failed and job.replaces = invalid then activateSpecies(ctx, job.cat.file)
    end while
end sub

' One art step per frame (called from dayMaintenance). Returns true if it
' did any work.
function artMaintenance(ctx as object) as boolean
    if ctx.artJob = invalid then
        if ctx.artQueue.count() > 0 then
            ctx.artJob = ctx.artQueue.shift()
        else
            for each k in ctx.artSets
                s = ctx.artSets[k]
                if s.light <> ctx.lightBucket then
                    ctx.artJob = newArtJob(ctx, s.cat, k)
                    exit for
                end if
            end for
        end if
        if ctx.artJob = invalid then return false
        ' current light may have moved on since the job was queued
        ctx.artJob.light = ctx.lightBucket
    end if
    job = ctx.artJob
    if artJobStep(ctx, job) then
        ctx.artJob = invalid
        if not job.failed and job.replaces = invalid then activateSpecies(ctx, job.cat.file)
    end if
    return true
end function

' Memory of the job in flight (transient) - included in the logged peak.
function artJobBytes(ctx as object) as integer
    job = ctx.artJob
    if job = invalid then return 0
    t = job.bytes
    if job.rawR <> invalid then t = t + bitmapBytes(job.rawR)
    if job.rawL <> invalid then t = t + bitmapBytes(job.rawL)
    return t
end function

' ---------- marine snow / bioluminescence (v0.6.1) ----------
'
' Art direction "snorkeling in Hawaii": color comes from the fish, coral and
' plants, not glow effects. Fish halos and the big neon orbs are gone. What's
' left is a small fixed set of particle sprites:
'   day/twilight - faint neutral white-ish marine snow (tiny, low alpha,
'                  sinking slowly, no twinkle)
'   night        - a sparse, gentle blue-green bioluminescent sparkle (mostly
'                  invisible-dim, an occasional brief brighter flash)
' The particle bitmaps are tiny and baked per level as NEW bitmaps (glowJob),
' then every sprite is pointed at them (Roku OS 16 rule respected).
' Glow bitmaps are scanline rings drawn as non-overlapping DrawRect segments,
' so every pixel is written exactly once with its ring's alpha onto a
' transparent bitmap (same technique as the fins/bubbles).

sub drawGlow(bm as object, gx as integer, gy as integer, rx as integer, ry as integer, color as integer, peak as integer, rings as integer, coreWhite as float, soft as boolean)
    ' Per-ring colors (outer ring = index rings).
    cols = [0]
    for i = 1 to rings
        t = (i - 0.5) / rings
        if soft then
            fall = (1.0 - t * t)
        else
            fall = (1.0 - t)
        end if
        fall = fall * fall
        a = int(peak * fall)
        if a > 255 then a = 255
        col = color
        if coreWhite > 0 then col = lerpColor(color, &HFFFFFFFF, coreWhite * (1.0 - t) * (1.0 - t))
        cols.push(alphaColor(col, a))
    end for
    maxW = bm.GetWidth() - 1
    maxH = bm.GetHeight() - 1
    if rx < 1 then rx = 1
    if ry < 1 then ry = 1
    for dy = -ry to ry
        yy = gy + dy
        if yy >= 0 and yy <= maxH then
            tv = dy / (ry * 1.0)
            tv2 = tv * tv
            prevHalf = -1
            ' inner -> outer; ring i spans normalized radius ((i-1)/rings, i/rings]
            for i = 1 to rings
                rf = i / (rings * 1.0)
                q = rf * rf - tv2
                if q > 0 then
                    half = int(rx * Sqr(q))
                    if half > prevHalf and (cols[i] and &hFF) > 0 then
                        if prevHalf < 0 then
                            x0 = gx - half : x1 = gx + half
                            if x0 < 0 then x0 = 0
                            if x1 > maxW then x1 = maxW
                            bm.DrawRect(x0, yy, x1 - x0 + 1, 1, cols[i])
                        else
                            x0 = gx - half : x1 = gx - prevHalf - 1
                            if x0 < 0 then x0 = 0
                            if x1 >= x0 then bm.DrawRect(x0, yy, x1 - x0 + 1, 1, cols[i])
                            x0 = gx + prevHalf + 1 : x1 = gx + half
                            if x1 > maxW then x1 = maxW
                            if x1 >= x0 then bm.DrawRect(x0, yy, x1 - x0 + 1, 1, cols[i])
                        end if
                    end if
                    if half > prevHalf then prevHalf = half
                end if
            end for
        end if
    end for
end sub

function makeGlowBitmap(fw as integer, fh as integer, color as integer, peak as integer, rings as integer, coreWhite as float, soft as boolean) as object
    bm = CreateObject("roBitmap", { width: fw, height: fh, AlphaEnable: true })
    bm.Clear(&H00000000)
    drawGlow(bm, int(fw / 2), int(fh / 2), int(fw / 2) - 1, int(fh / 2) - 1, color, peak, rings, coreWhite, soft)
    return bm
end function

' Per-level particle look: two tints, sizes, dim/bright alpha, twinkle rates
' (per second: chance to flash on, chance to fade back off).
function particleLook(level as integer) as object
    if level = 2 then
        return { tints: [&H46F0C8FF, &H3CC8F0FF], size: 8, dimA: 34, brightA: 175, core: 0.35, onRate: 0.10, offRate: 2.5 }
    else if level = 1 then
        return { tints: [&HEEF3F5FF, &HD8E2E8FF], size: 5, dimA: 48, brightA: 70, core: 0.0, onRate: 0.0, offRate: 0.0 }
    end if
    return { tints: [&HF4F8FAFF, &HDCE6EBFF], size: 5, dimA: 58, brightA: 80, core: 0.0, onRate: 0.0, offRate: 0.0 }
end function

' Bake the particle bitmaps (2 tints x dim/bright) for the current level.
sub buildParticleKit(ctx as object)
    look = particleLook(ctx.glowLevel)
    sp = int(look.size * ctx.scale)
    if sp < 4 then sp = 4
    ctx.speckDim = []
    ctx.speckBright = []
    for each c in look.tints
        dimBm = makeGlowBitmap(sp, sp, c, look.dimA, 4, look.core * 0.5, false)
        ctx.speckDim.push(CreateObject("roRegion", dimBm, 0, 0, sp, sp))
        brt = makeGlowBitmap(sp, sp, c, look.brightA, 4, look.core, false)
        ctx.speckBright.push(CreateObject("roRegion", brt, 0, 0, sp, sp))
    end for
    ctx.particleOn = look.onRate
    ctx.particleOff = look.offRate
    ctx.glowBitmaps = look.tints.count() * 2
end sub

sub reskinParticles(ctx as object)
    for each pk in ctx.plankton
        pk.bright = false
        if ctx.particleOn <= 0 and pk.tint = 1 then pk.bright = true
        if pk.bright then
            pk.sprite.SetRegion(ctx.speckBright[pk.tint])
        else
            pk.sprite.SetRegion(ctx.speckDim[pk.tint])
        end if
    end for
end sub

' Fixed set of particles; sprites made once and re-skinned per level.
sub initPlankton(ctx as object, count as integer)
    ctx.plankton = []
    for i = 1 to count
        z = 4
        if Rnd(3) = 1 then z = 45
        vx = (2 + Rnd(0) * 6) * ctx.scale
        if Rnd(2) = 1 then vx = -vx
        px = Rnd(ctx.W) * 1.0
        py = (Rnd(int(ctx.H * 0.8)) + int(ctx.H * 0.06)) * 1.0
        tint = Rnd(2) - 1
        ctx.plankton.push({
            x: px, baseY: py, vx: vx, vy: (2 + Rnd(0) * 5) * ctx.scale,
            amp: (4 + Rnd(12)) * ctx.scale,
            freq: 0.15 + Rnd(0) * 0.35, phase: Rnd(0) * 6.2832,
            tint: tint, bright: false,
            sprite: ctx.compositor.NewSprite(int(px), int(py), ctx.speckDim[tint], z)
        })
    end for
    reskinParticles(ctx)
end sub

sub updatePlankton(ctx as object, nowS as float, dt as float)
    wMax = ctx.W + 10.0
    yMax = ctx.H * 0.9
    yMin = ctx.H * 0.03
    onP = ctx.particleOn * dt
    offP = ctx.particleOff * dt
    for each p in ctx.plankton
        p.x = p.x + p.vx * dt
        if p.x > wMax then p.x = -10.0
        if p.x < -10.0 then p.x = wMax
        ' marine snow sinks slowly; recycle at the top
        p.baseY = p.baseY + p.vy * dt
        if p.baseY > yMax then p.baseY = yMin
        if onP > 0 then
            if p.bright then
                if Rnd(0) < offP then
                    p.bright = false
                    p.sprite.SetRegion(ctx.speckDim[p.tint])
                end if
            else if Rnd(0) < onP then
                p.bright = true
                p.sprite.SetRegion(ctx.speckBright[p.tint])
            end if
        end if
        p.sprite.MoveTo(int(p.x), int(p.baseY + Sin(nowS * p.freq + p.phase) * p.amp))
    end for
end sub

' ---------- spawning & behavior ----------

' Pick a weighted random live art set (only sets whose species is live).
function pickLiveSet(ctx as object) as dynamic
    totalW = 0
    for each k in ctx.liveOrder
        s = ctx.artSets[k]
        if s <> invalid then totalW = totalW + s.cat.weight
    end for
    if totalW = 0 then return invalid
    r = Rnd(totalW)
    for each k in ctx.liveOrder
        s = ctx.artSets[k]
        if s <> invalid then
            r = r - s.cat.weight
            if r <= 0 then return s
        end if
    end for
    return invalid
end function

function pickBucket(ctx as object) as integer
    r = Rnd(100)
    for b = 0 to ctx.buckets.count() - 1
        r = r - ctx.buckets[b].weight
        if r <= 0 then return b
    end for
    return ctx.buckets.count() - 1
end function

' Spawn one fish, or a small group for schoolers / butterfly pairs. If atEdge
' is false the group starts inside the tank (initial population); otherwise
' it swims in from off-screen. Art is never created here: the fish points at
' its species' shared art set.
sub spawnFish(ctx as object, atEdge as boolean)
    set = pickLiveSet(ctx)
    if set = invalid then return
    ' variety: reroll once if this is the same species as the last spawn
    if set.key = ctx.lastSpawnKey then
        alt = pickLiveSet(ctx)
        if alt <> invalid then set = alt
    end if
    ctx.lastSpawnKey = set.key
    cat = set.cat
    b = pickBucket(ctx)
    bk = ctx.buckets[b]
    art = set.buckets[b]
    w = art.w
    h = art.h
    n = cat.group[0] + Rnd(cat.group[1] - cat.group[0] + 1) - 1
    room = fishCap(ctx) - ctx.fish.count()
    if n > room then n = room
    if n < 1 then return
    dir = 1
    if Rnd(2) = 1 then dir = -1
    ' a group shares heading, depth and roughly a cruise speed
    sc = ctx.scale
    cruise0 = (cat.speed[0] + Rnd(0) * (cat.speed[1] - cat.speed[0])) * sc * bk.speed
    ' open water above and among the reef top (reef starts ~y 420 at 720p);
    ' bottom dwellers may go lower among the rocks; far fish (behind the
    ' midground reef) a little lower too
    yMin = ctx.H * 0.06
    bot = 0.70
    if cat.DoesExist("bottom") then bot = 0.84
    if b = 2 then bot = bot + 0.06
    yMax = ctx.H * bot - h
    if yMax < yMin then yMax = yMin
    ' v0.13: preferred depth band (fish top-left y), inside the old limits
    bandT = ctx.H * cat.band[0]
    bandB = ctx.H * cat.band[1] - h
    if b = 2 then bandB = bandB + ctx.H * 0.06
    if bandT < yMin then bandT = yMin
    if bandB > yMax then bandB = yMax
    if bandB < bandT + 10 then bandB = bandT + 10
    y0 = bandT + Rnd(0) * (bandB - bandT)
    if atEdge then
        if dir = 1 then
            x0 = (-w - 10) * 1.0
        else
            x0 = (ctx.W + 10) * 1.0
        end if
    else
        x0 = Rnd(ctx.W - w) * 1.0
    end if
    cohesion = cat.school
    for i = 0 to n - 1
        cruise = cruise0 * (0.92 + Rnd(0) * 0.16)
        fx = x0 - dir * i * w * (0.55 + Rnd(0) * 0.5)
        if not atEdge then fx = x0 + (Rnd(0) - 0.5) * w * 1.6
        fy = y0 + (Rnd(0) - 0.5) * h * 1.4
        if fy < yMin then fy = yMin
        if fy > yMax then fy = yMax
        f = {
            artKey: set.key,
            art: set,
            bucket: b,
            schoolKey: set.key + "|" + stri(b).trim(),
            school: cohesion > 0,
            cohesion: cohesion,
            size: cat.size, threat: cat.threat, canDash: cat.dash, prey: cat.prey,
            aggr: cat.aggr, bold: cat.bold, curious: cat.curious,
            nocturnal: cat.DoesExist("night"), resting: false,
            bandT: bandT, bandB: bandB, ty: fy, tyT: 2.0 + Rnd(0) * 5.0,
            fear: 0.0, fearX: 0.0, fearY: 0.0, pauseT: 0.0, spdPh: Rnd(0) * 6.2832,
            dashT: 0.0, dashCD: 6.0 + Rnd(0) * 14.0, target: invalid,
            feed: feedKind(cat), terr: catTerr(cat), terrCD: 5.0 + Rnd(0) * 10.0, task: invalid, calm: false, cleanCD: Rnd(0) * 20.0, grazeCD: 5.0 + Rnd(0) * 25.0, pickCD: Rnd(0) * 3.0, ttx: 0.0, tty: 0.0, tkr: 0.0,
            face: dir, flipT: 0.0, seen: false, cx: 0.0, cy: 0.0, turnT: 0.0, turnArt: invalid,
            turn2: invalid,
            dir: dir,
            speed: cruise,
            cruise: cruise,
            vx: dir * cruise,
            vy: 0.0,
            fleeX: 0.0,
            fleeY: 0.0,
            id: 0,
            x: fx,
            y: fy,
            baseY: fy,
            yBot: yMax + h,
            wobAmp: (3 + Rnd(7)) * sc * bk.scale,
            wobFreq: 0.3 + Rnd(0) * 0.5,
            phase: Rnd(0) * 6.2832,
            w: w,
            h: h,
            age: Rnd(0) * 10.0,
            maxAge: fishLifetime(),
            leaving: false,
            frame: 0,
            animPh: Rnd(0) * fishFrames(),
            animK: 1.0 / (55.0 * sc * bk.speed),
            shadow: invalid,
            shadowLvl: -1,
            shadowBig: false,
            sprite: invalid
        }
        if not atEdge then f.seen = true
        if dir = 1 then
            reg = art.right[0]
        else
            reg = art.left[0]
        end if
        f.sprite = ctx.compositor.NewSprite(int(f.x), int(f.y), reg, bk.z + Rnd(6) - 1)
        ' a shadow on the sand under the fish (near and mid fish only: the
        ' far ones are behind the reef and never reach the sand)
        if ctx.shadowRegs.count() > 0 and b < 2 then
            f.shadow = ctx.compositor.NewSprite(int(f.x), int(ctx.H * 0.82), ctx.shadowRegs[2], 7)
        end if
        set.refs = set.refs + 1
        ctx.nextId = ctx.nextId + 1
        f.id = ctx.nextId
        ctx.fish.push(f)
    end for
end sub

sub spawnBubble(ctx as object, x as float, y as float, sizeIdx as integer)
    if ctx.bubbles.count() >= 26 then return
    t = ctx.bubRegions[sizeIdx]
    b = {
        x: x,
        y: y,
        rise: (18 + Rnd(30)) * ctx.scale,
        wob: Rnd(0) * 6.2832,
        sprite: ctx.compositor.NewSprite(int(x), int(y), t.reg, 40)
    }
    ctx.bubbles.push(b)
end sub

' Schooling aggregates (centroid + average velocity per species x depth
' bucket). Reuses ctx.schools across frames so the hot loop does not
' allocate; entries are only created for new keys and pruned by
' pruneSchools() from the periodic housekeeping pass.
function computeSchools(ctx as object) as object
    schools = ctx.schools
    for each k in schools
        s = schools[k]
        s.cx = 0.0 : s.cy = 0.0 : s.vx = 0.0 : s.vy = 0.0 : s.n = 0
    end for
    for each f in ctx.fish
        if f.school then
            s = schools[f.schoolKey]
            if s = invalid then
                s = { cx: 0.0, cy: 0.0, vx: 0.0, vy: 0.0, n: 0 }
                schools[f.schoolKey] = s
            end if
            s.cx = s.cx + f.x
            s.cy = s.cy + f.y
            s.vx = s.vx + f.vx
            s.vy = s.vy + f.vy
            s.n = s.n + 1
        end if
    end for
    for each k in schools
        s = schools[k]
        if s.n > 0 then
            s.cx = s.cx / s.n
            s.cy = s.cy / s.n
            s.vx = s.vx / s.n
            s.vy = s.vy / s.n
        end if
    end for
    return schools
end function

sub pruneSchools(ctx as object)
    dead = []
    for each k in ctx.schools
        if ctx.schools[k].n = 0 then dead.push(k)
    end for
    for each k in dead
        ctx.schools.Delete(k)
    end for
end sub

' ---------- behavior (v0.13.0): traits, schooling, predator / prey ----------
'
' Every fish steers with the same cheap model (<= 16 fish, O(n^2) with
' squared-distance rejects): relax toward its cruise velocity along its
' heading and toward a slowly wandering target depth inside its band;
' schoolers cohere/align with the same species+depth bucket and keep a
' little separation; prey get a flee acceleration away from any threat
' (bigger or equal-size predator-class fish) within a radius that grows
' for shy fish; dashers now and then make a 1-2 s chase at a prey fish
' ahead of them (the prey always escapes - the dash speed is capped below
' the prey's flee speed once it is close). No horizontal wall steering:
' fish come and go freely off both edges. Facing only flips after the
' velocity has pointed the other way for a while (hysteresis).

' Threat pass: fish centers, flee accelerations, dash starts.
sub behaviorPass(ctx as object, dt as float)
    sc = ctx.scale
    for each f in ctx.fish
        f.cx = f.x + f.w * 0.5
        f.cy = f.y + f.h * 0.5
        f.fearX = 0.0
        f.fearY = 0.0
    end for
    for each p in ctx.fish
        if p.threat > 0 then
            ' maybe start a dash at a prey fish ahead
            if p.canDash then
                if p.dashT > 0 then
                    p.dashT = p.dashT - dt
                    t = p.target
                    near = false
                    if t <> invalid then
                        if t.sprite = invalid then t = invalid
                    end if
                    if t <> invalid then
                        ' got within a snap of it: the prey darts clear, the chase ends
                        if Abs(t.cx - p.cx) < p.w * 0.45 and Abs(t.cy - p.cy) < p.h * 0.6 then near = true
                    end if
                    if p.dashT <= 0 or t = invalid or near then
                        if near then t.fear = 1.0
                        p.dashT = 0.0
                        p.target = invalid
                        p.dashCD = (14.0 + Rnd(0) * 20.0) * (1.4 - p.aggr)
                    end if
                else
                    p.dashCD = p.dashCD - dt
                    if p.dashCD <= 0 and not p.leaving and p.seen and p.task = invalid and (ctx.lightBucket < 2 or p.nocturnal) then
                        best = invalid
                        bestD = 1.0e9
                        for each q in ctx.fish
                            if q.prey and q.size <= p.size and q.bucket = p.bucket and q.seen and not q.calm then
                                dx = q.cx - p.cx
                                dy = q.cy - p.cy
                                if dx * p.face > 0 and Abs(dx) < 300 * sc and Abs(dy) < 130 * sc then
                                    d2 = dx * dx + dy * dy
                                    if d2 < bestD then
                                        bestD = d2
                                        best = q
                                    end if
                                end if
                            end if
                        end for
                        if best <> invalid then
                            p.target = best
                            p.dashT = 1.0 + p.aggr * 1.0
                            ctx.dashes = ctx.dashes + 1
                            print "[aquarium] dash: "; p.art.cat.name; " -> "; best.art.cat.name
                            hideNear(ctx, best.cx, best.cy, 260 * sc)
                        else
                            p.dashCD = 3.0 + Rnd(0) * 4.0
                        end if
                    end if
                end if
            end if
            ' prey around this threat veer away
            for each q in ctx.fish
                if q.prey and q.size <= p.size and Abs(q.bucket - p.bucket) <= 1 and not q.calm then
                    dx = q.cx - p.cx
                    dy = q.cy - p.cy
                    R = (110 + 45 * p.size) * sc * (1.35 - 0.7 * q.bold) * (0.6 + 0.4 * p.threat)
                    if p.dashT > 0 then R = R * 1.4
                    if q.bucket <> p.bucket then R = R * 0.6
                    if Abs(dx) < R and Abs(dy) < R then
                        d2 = dx * dx + dy * dy
                        if d2 < R * R then
                            d = Sqr(d2) + 1.0
                            k = (1.0 - d / R) * p.threat
                            if k > q.fear then q.fear = k
                            ' away, plus a bias to keep going the way it was heading
                            acc = 520 * sc * k
                            q.fearX = q.fearX + (dx / d) * acc + q.face * acc * 0.35
                            q.fearY = q.fearY + (dy / d) * acc * 0.8
                        end if
                    end if
                end if
            end for
        end if
    end for
    territoryPass(ctx)
    visitorPass(ctx)
end sub

sub steerFish(ctx as object, f as object, schools as object, nowS as float, dt as float)
    sc = ctx.scale
    cr = f.cruise
    ' curiosity: short hover pauses (not while scared or leaving)
    if f.pauseT > 0 then
        f.pauseT = f.pauseT - dt
        cr = cr * 0.3
    else if f.fear < 0.05 and not f.leaving and f.seen and Rnd(0) < dt * 0.035 * f.curious then
        f.pauseT = 1.0 + Rnd(0) * 2.5
    end if
    ' bold fish linger (slow down) while low over the reef
    if f.bold > 0.6 and f.cy > ctx.H * 0.56 then cr = cr * (1.0 - 0.5 * (f.bold - 0.6))
    if f.leaving then cr = f.cruise * 1.25
    ' burst and glide: a fish does not hold one speed for minutes. The
    ' factor never changes sign, so the facing logic is untouched, and
    ' because the swim cycle is driven by speed the tail beat breathes
    ' with it (v0.24.1).
    f.spdPh = f.spdPh + dt * 0.62
    if f.spdPh > 6.2832 then f.spdPh = f.spdPh - 6.2832
    cr = cr * (0.84 + 0.26 * Sin(f.spdPh))
    ' v0.22.1: the whole tank calms at night. Species marked "night" in the
    ' catalog (anthias, puffer) keep their full pace; the rest slow down.
    night = ctx.lightBucket = 2
    if night and not f.nocturnal and not f.leaving then cr = cr * 0.45
    ' depth target wanders inside the band, and sits low at night
    f.tyT = f.tyT - dt
    if f.tyT <= 0 then
        if night then
            f.ty = f.bandT + (f.bandB - f.bandT) * (0.6 + Rnd(0) * 0.4)
        else
            f.ty = f.bandT + Rnd(0) * (f.bandB - f.bandT)
        end if
        f.tyT = 4.0 + Rnd(0) * 7.0
    end if
    tvx = f.dir * cr
    tvy = (f.ty - f.y) * 0.35
    lim = 0.45 * f.cruise
    if tvy > lim then tvy = lim
    if tvy < -lim then tvy = -lim
    kr = 0.9 * dt
    if f.dashT > 0 then
        ' chase: steer hard toward the target
        t = f.target
        dx = t.cx - f.cx
        dy = t.cy - f.cy
        d = Sqr(dx * dx + dy * dy) + 1.0
        ds = f.cruise * 2.4
        tvx = dx / d * ds
        tvy = dy / d * ds
        kr = 3.0 * dt
    end if
    ' v0.15: cleaning / grazing / plankton picks override the cruise target
    hasTask = false
    if f.task <> invalid then hasTask = taskSteer(ctx, f, dt)
    if hasTask then
        tvx = f.ttx
        tvy = f.tty
        kr = f.tkr * dt
    end if
    ' v0.22.1: at night the reef goes quiet. Most fish slow right down and
    ' hug the bottom of their depth band, spread out instead of schooling,
    ' and beat their tails slowly. They keep swimming - a parked sprite
    ' reads as broken, not asleep - and only the species marked "night" in
    ' the catalog (anthias, puffer) keep their full pace.
    resting = false
    if night and not f.leaving and f.seen and not f.nocturnal then
        resting = true
    end if
    f.resting = resting
    if kr > 1 then kr = 1
    f.vx = f.vx + (tvx - f.vx) * kr
    f.vy = f.vy + (tvy - f.vy) * kr
    ' schooling: cohesion + alignment with the school, separation. A resting
    ' school skips cohesion/alignment but still keeps its spacing.
    if f.school and not hasTask then
        if not resting then
            s = schools[f.schoolKey]
            if s <> invalid and s.n > 1 then
                c = f.cohesion
                f.vx = f.vx + ((s.cx - f.x) * 0.4 * c + (s.vx - f.vx) * 0.8 * c) * dt
                f.vy = f.vy + ((s.cy - f.y) * 0.4 * c + (s.vy - f.vy) * 0.8 * c) * dt
            end if
        end if
        minD = f.w * 0.7
        m2 = minD * minD
        for each o in ctx.fish
            if o.schoolKey = f.schoolKey and o.id <> f.id then
                dx = f.x - o.x
                dy = f.y - o.y
                d2 = dx * dx + dy * dy
                if d2 > 1.0 and d2 < m2 then
                    d = Sqr(d2)
                    f.vx = f.vx + (dx / d) * 110 * sc * dt
                    f.vy = f.vy + (dy / d) * 110 * sc * dt
                end if
            end if
        end for
    end if
    ' fear: flee acceleration; fear decays slowly so the burst lasts a moment
    f.vx = f.vx + f.fearX * dt
    f.vy = f.vy + f.fearY * dt
    f.fear = f.fear - dt * 0.6
    if f.fear < 0 then f.fear = 0.0
    if f.fear > 0.05 then f.pauseT = 0.0
    ' small wander; vertical soft limits (none horizontally: fish leave
    ' freely). A task may take a fish lower (station, grazing spots).
    if not hasTask and not resting then
        f.vx = f.vx + (Rnd(0) - 0.5) * 40 * sc * dt
        f.vy = f.vy + (Rnd(0) - 0.5) * 30 * sc * dt
        if f.y < ctx.H * 0.05 and f.vy < 0 then f.vy = f.vy + 240 * sc * dt
        if f.y + f.h > f.yBot and f.vy > 0 then f.vy = f.vy - 240 * sc * dt
    end if
    ' speed cap: faster when scared or dashing
    maxV = f.cruise * (1.5 + 1.3 * f.fear)
    if f.dashT > 0 then maxV = f.cruise * 2.4
    if hasTask then maxV = f.cruise * 2.0
    v2 = f.vx * f.vx + f.vy * f.vy
    if v2 > maxV * maxV then
        v = Sqr(v2)
        f.vx = f.vx / v * maxV
        f.vy = f.vy / v * maxV
    end if
    ' Facing must follow the direction of travel immediately. The old 0.45 s
    ' confirmation delay made every turn show the fish tail-first for almost
    ' half a second while its velocity had already reversed (v0.21.2).
    ' Threshold + the 0.21 s turn lock still keep it from flickering.
    want = f.face
    if f.vx > 14 * sc then want = 1
    if f.vx < -14 * sc then want = -1
    ' A fleeing fish has to turn even when it is slow. The velocity test
    ' above needs |vx| over the threshold, so a slow fish could drift away
    ' from a predator while still showing its old facing - backwards for
    ' as long as the flight lasted. The flee vector is the intent, so use
    ' it (v0.24.1).
    if f.fear > 0.12 then
        if f.fearX > 40 * sc then want = 1
        if f.fearX < -40 * sc then want = -1
    end if
    ' while a v2 arc is running the fish is mid-turn: the facing is already
    ' the arc's exit facing, so re-trigger requests wait (same lock role the
    ' v1 turnT flash played, for the longer arc time)
    if want <> f.face and f.turnT <= 0 and f.turn2 = invalid then
        oldFace = f.face
        f.face = want
        f.flipT = 0.0
        ctx.flips = ctx.flips + 1
        ' a fish that turned around keeps going that way
        if f.dashT <= 0 then f.dir = want
        ' v2 (two prototype species, near bucket): a real curved arc
        startTurn2(ctx, f, oldFace)
        if f.turn2 = invalid then
            ' v1 fallback: flash through the yaw poses (v0.21.0)
            ta = turnArtFor(ctx, f.artKey)
            if ta <> invalid then
                f.turnT = 0.21
                f.turnArt = ta
            end if
        end if
    else
        f.flipT = 0.0
    end if
end sub

' ---------- FULL-TURN V2 (prototype: yellow_tang + stripebelly_puffer) ----------
' v1 flips face instantly and flashes 3 yaw cells over 0.21 s, then restarts
' the swim cycle at frame 0. v2 instead steers the fish through a real curved
' arc and paints it with a 5-cell near-bucket sheet (yaw 0/22.5/45/67.5/90):
' first half from the OLD side's sheet cells 0..4, second half from the NEW
' side's cells 4..0 UNMIRRORED - turn2_<file>_l.png is the exact per-cell
' mirror of _r.png by bake law, so no runtime mirroring is needed and the
' 90 deg swap is seamless (both sides draw the same head-on). One law drives
' both sides of the turn: smoothstep-eased ANGULAR PROGRESS picks the cell and
' rotates the velocity vector by the same angle, so art and physics cannot
' disagree. animPh keeps running through the arc (no frame-zero restart).
' Only the near bucket gets v2: its art is native sheet size and turn2 cells
' match the near swim cells exactly; mid/far fish keep the v1 flash. Every
' other species is untouched v1 code.

' Which species have v2 art, and their arc shape. dur is the full 180-degree
' time; dip is the mid-arc speed trough (the faster fish banks harder).
function turn2MetaFor(key as string) as dynamic
    if key = "yellow_tang" then return { dur: 0.8, dip: 0.35 }
    if key = "stripebelly_puffer" then return { dur: 1.25, dip: 0.22 }
    return invalid
end function

' Lazy 5-cell turn2 sheet pair (near bucket only, native size). The _l sheet
' ships as the exact per-cell mirror; if it is missing we mirror at load,
' which is the same byte law mirrorSheet implements.
function turn2ArtFor(ctx as object, key as string) as dynamic
    if key = "" then return invalid
    if ctx.turn2Art.DoesExist(key) then return ctx.turn2Art[key]
    rx = CreateObject("roRegex", " ", "_")
    fname = rx.ReplaceAll(key, "_")
    rawR = CreateObject("roBitmap", "pkg:/images/fish/turn2_" + fname + "_r.png")
    ta = invalid
    if rawR <> invalid then
        rawL = CreateObject("roBitmap", "pkg:/images/fish/turn2_" + fname + "_l.png")
        if rawL = invalid then rawL = mirrorSheet(rawR, 5)
        fw = int(rawR.GetWidth() / 5)
        fh = rawR.GetHeight()
        ta = { fw: fw, fh: fh, right: frameRegions(rawR, 5, fw, fh), left: frameRegions(rawL, 5, fw, fh) }
        ctx.turn2KiB = ctx.turn2KiB + 2 * int(bitmapBytes(rawR) / 1024)
        print "[turn2] art loaded "; fname; " cell "; fw; "x"; fh; " turn2KiB="; ctx.turn2KiB
    end if
    ctx.turn2Art[key] = ta
    return ta
end function

' Begin an arc if this species/bucket/state qualifies. Runs INSIDE the facing
' flip: oldFace is the side the fish showed until this frame. Returning with
' f.turn2 = invalid means v1 takes the flip (its normal 3-cell flash).
sub startTurn2(ctx as object, f as object, oldFace as integer)
    m2 = turn2MetaFor(f.artKey)
    if m2 = invalid then return
    if f.bucket <> 0 then return                     ' near bucket only (art law)
    if f.resting then return                         ' bunched fish keep v1 flip
    if f.y + f.h * 0.5 > ctx.H * 0.82 then return   ' keep arcs off the sand
    ta2 = turn2ArtFor(ctx, f.artKey)
    if ta2 = invalid then return
    ' pivot of the arc = current velocity direction; a nearly-stationary fish
    ' starts from its facing instead
    v = Sqr(f.vx * f.vx + f.vy * f.vy)
    ux = oldFace
    uy = 0.0
    if v > 0.5 then
        ux = f.vx / v
        uy = f.vy / v
        ' The arc must pivot the PRE-reversal heading: the facing law that got
        ' us here fires only once velocity has already crossed to the new side,
        ' so a pivot agreeing with the NEW facing must be negated - else the
        ' 180-degree arc exits moving against the facing it turned to, which
        ' re-arms the velocity-threshold flip and paces the fish in place
        ' (v0.25.14; gate: pilot/turn2_pacing_check.py).
        if ux * oldFace < 0 then
            ux = -ux
            uy = -uy
        end if
    end if
    spd0 = v
    if spd0 < f.cruise * 0.45 then spd0 = f.cruise * 0.45
    ' curve toward where the fish is already drifting vertically; a flat one
    ' curls back toward open water (screen y grows downward)
    sgn = 1
    if f.vy < -1.0 then
        sgn = -1
    else if f.vy > 1.0 then
        sgn = 1
    else if f.y + f.h * 0.5 > ctx.H * 0.5 then
        sgn = -1
    end if
    if oldFace = 1 then sideMark = "R" else sideMark = "L"
    f.turn2 = { t: 0.0, dur: m2.dur, dip: m2.dip, ux: ux, uy: uy, sgn: sgn, spd0: spd0, art: ta2, oldRight: (oldFace = 1), deg: 0.0, dkey: -1, lastSide: (oldFace = 1), cells: sideMark, done: false }
    print "[turn2] "; f.artKey; " arc start t0 dur="; m2.dur; " sgn="; sgn; " spd0="; Int(spd0); " at "; Int(f.x); ","; Int(f.y)
end sub

' Advance the arc; writes the fish velocity from the SAME angle the art cell
' will be chosen from (achieved angular progress), so physics and art share one
' law. Called after steerFish, before position integration.
sub stepTurn2(ctx as object, f as object, dt as float)
    a2 = f.turn2
    a2.t = a2.t + dt
    e = a2.t / a2.dur
    if e > 1.0 then e = 1.0
    es = e * e * (3.0 - 2.0 * e)                    ' smoothstep: eases in and out
    deg = 180.0 * es
    a2.deg = deg
    rad = a2.sgn * deg * 0.0174532925199432954
    cs = Cos(rad)
    sn = Sin(rad)
    ' rotate the captured unit velocity by the achieved angle - at e=1 the
    ' rotation is exactly 180 deg, so the exit heading is the true reversal
    vv = a2.spd0 * (1.0 - a2.dip * Sin(3.1415926535897932384 * es))
    f.vx = vv * (a2.ux * cs - a2.uy * sn)
    f.vy = vv * (a2.ux * sn + a2.uy * cs)
    ' done is honored by the draw block, after the final cell is painted
    if e >= 1.0 then a2.done = true
end sub

' Lazy per-species turn sheet (turn_<file>_r.png rotated at load). Missing
' art is remembered as invalid so a fish with none just flips as before.
' Species keys ("moorish idol") use spaces; sheet files use underscores.
function turnArtFor(ctx as object, key as string) as dynamic
    if key = "" then return invalid
    if ctx.turnArt.DoesExist(key) then return ctx.turnArt[key]
    rx = CreateObject("roRegex", " ", "")
    fname = rx.ReplaceAll(key, "_")
    rawR = CreateObject("roBitmap", "pkg:/images/fish/turn_" + fname + "_r.png")
    ta = invalid
    if rawR <> invalid then
        bw = rawR.GetWidth()
        bh = rawR.GetHeight()
        fw = int(bw / 3)
        fh = bh
        right = frameRegions(rawR, 3, fw, fh)
        rawL = mirrorSheet(rawR, 3)
        left = frameRegions(rawL, 3, fw, fh)
        ta = { fw: fw, fh: fh, right: right, left: left }
    end if
    ctx.turnArt[key] = ta
    return ta
end function

' ---------- reef scenery (v0.8.0): pre-rendered layers ----------
'
' Art comes from tools/fish-render/scenery (offline 2.5D renderer) and lives
' in images/scenery/ with a manifest.json (positions, sizes, sheets, sprite
' placements, per-layer night tints). Draw order, back to front:
'   water + rays (game) -> bg_reef -> sand_floor     baked into the background
'   caustics "under_mid" (sand)                       z 6   (v0.12.0)
'   sprites "behind_mid" (limu behind the reef)      z 7
'   far fish                                          z 8-13 (behind mid reef)
'   mid_reef                                          z 15
'   caustics "over_mid" (faint, rock faces)           z 16  (v0.12.0)
'   sprites "front_mid" (sea grass)                   z 17
'   mid / near fish                                   z 21-34
'   fg_left, fg_right, sprites "fg" (anemone, limu)   z 36-38
'   bubbles 40, front particles 45, clock 60
' bg_reef and sand_floor are composited into each background band while it
' is (re)rendered, tinted with DrawObject's modulate color, so they cost no
' per-frame draws and need no dimmed copies. The other layers and sway
' sheets are compositor sprites; on a light-bucket change each one is
' rebuilt as a NEW tinted bitmap (load PNG, modulatedCopy), one step per
' frame, then the sprites are pointed at it and the old bitmap is released.

function sceneZ() as object
    return { behind_mid: 7, mid_reef: 15, front_mid: 17, fg_left: 36, fg_right: 37, fg: 38 }
end function

' Sway sheets: frames per second and play mode come from manifest "sway"
' (v0.8.2: 12-frame seamless surge loop played forward); older 6-frame
' sheets without it play ping-pong at the default rate.
function swayFps() as float
    return 3.5
end function

' Per-instance sway clock (v0.25.19): an optional manifest
' "rate" scales one instance's frame clock (1.0 = unchanged) and "phase"
' gives it a continuous sub-frame lead. Both default to the exact legacy
' values (rate 1.0, phase 0.0 multiply/add as identities in float math, so
' instances without them tick frame-for-frame as before); a missing or
' non-positive rate falls back to 1.0, so the frame index stays in range
' for any manifest.
function swayRate(ins as object) as float
    if ins.rate <> invalid then
        r = ins.rate * 1.0
        if r > 0.0 then return r
    end if
    return 1.0
end function

function swayPhase(ins as object) as float
    if ins.phase <> invalid then
        p = ins.phase * 1.0
        if p > 0.0 then return p
    end if
    return 0.0
end function

' 0 = day (no tint), 0.5 = twilight, 1 = full manifest night tint.
function sceneNightAmount(bucket as integer) as float
    return [0.0, 0.5, 1.0][bucket]
end function

' v0.16.0: per-channel shift toward indigo/violet for night copies (scenery
' night_tint, fish and cleaner dimming); 1 = neutral.
function nightCast() as object
    return [1.15, 0.94, 1.06]
end function

' Light-dimmed colour with a cool cast that grows as the light drops
' (lf 1 = day = unchanged; lf 0.6 = night).
function coolDim(color as integer, lf as float) as integer
    k = (1.0 - lf) / 0.4
    if k < 0 then k = 0.0
    if k > 1 then k = 1.0
    vio = nightCast()
    r = int(((color >> 24) and &hFF) * lf * (1.0 + (vio[0] - 1.0) * k * 0.5))
    g = int(((color >> 16) and &hFF) * lf * (1.0 + (vio[1] - 1.0) * k))
    b = int(((color >> 8) and &hFF) * lf * (1.0 + 0.12 * k))
    if r > 255 then r = 255
    if g > 255 then g = 255
    if b > 255 then b = 255
    return rgb(r, g, b)
end function

function sceneTint(ctx as object, key as string, bucket as integer) as integer
    n = sceneNightAmount(bucket)
    t = ctx.sceneMan.night_tint[key]
    if t = invalid or n <= 0.0 then return &HFFFFFFFF
    c = []
    vio = nightCast()
    for i = 0 to 2
        v = int((1.0 + (t[i] * vio[i] - 1.0) * n) * 255.0 + 0.5)
        if v < 0 then v = 0
        if v > 255 then v = 255
        c.push(v)
    end for
    return rgb(c[0], c[1], c[2])
end function

function sceneBitmap(file as string) as dynamic
    return CreateObject("roBitmap", "pkg:/images/scenery/" + file)
end function

' Regions for an item's bitmap (one for a layer, one per frame for a sheet).
function sceneRegions(item as object, bm as object) as object
    regs = []
    if item.frames <= 1 then
        regs.push(CreateObject("roRegion", bm, 0, 0, bm.GetWidth(), bm.GetHeight()))
    else
        for i = 0 to item.frames - 1
            regs.push(CreateObject("roRegion", bm, i * item.fw, 0, item.fw, item.fh))
        end for
    end if
    return regs
end function

' Install bitmap bm on item (and every sprite that shows it).
sub sceneInstall(ctx as object, item as object, bm as object, bucket as integer)
    item.bm = bm
    item.light = bucket
    item.bytes = bitmapBytes(bm)
    item.regs = sceneRegions(item, bm)
    for each inst in item.insts
        if inst.sprite = invalid then
            inst.sprite = ctx.compositor.NewSprite(inst.x, inst.y, item.regs[inst.frame], item.z)
        else
            inst.sprite.SetRegion(item.regs[inst.frame])
        end if
    end for
end sub

' Load the manifest, the two baked layers (kept for background re-renders)
' and every compositor item at the current light bucket.
sub initScenery(ctx as object)
    ctx.sceneBaked = []
    ctx.sceneItems = []
    ctx.sceneJob = -1
    ctx.sceneRaw = invalid
    ctx.sceneBuilds = 0
    ctx.sceneMan = invalid
    js = ReadAsciiFile("pkg:/images/scenery/manifest.json")
    man = invalid
    if js <> invalid and js <> "" then man = ParseJson(js)
    if man = invalid then
        print "[aquarium] scenery: manifest missing/invalid, running without reef"
        return
    end if
    ctx.sceneMan = man
    for each nm in ["bg_reef", "sand_floor"]
        L = man.layers[nm]
        if L <> invalid then
            bm = sceneBitmap(L.file)
            if bm <> invalid then
                ' v0.14.0: a layer may be stored at 1/scale resolution (manifest
                ' "scale"); it is drawn back up with bilinear filtering
                s = 1
                if L.scale <> invalid then s = int(L.scale)
                if s < 1 then s = 1
                ctx.sceneBaked.push({ name: nm, bm: bm, x: L.x, y: L.y, w: bm.GetWidth() * s, h: bm.GetHeight() * s, s: s, bw: bm.GetWidth() })
            else
                print "[aquarium] scenery: FAILED to load "; L.file
            end if
        end if
    end for
    zs = sceneZ()
    for each nm in ["mid_reef", "fg_left", "fg_right"]
        L = man.layers[nm]
        if L <> invalid then
            ctx.sceneItems.push({
                name: nm, file: L.file, frames: 1, fw: L.w, fh: L.h, tintKey: nm, z: zs[nm],
                insts: [{ x: L.x, y: L.y, offset: 0, frame: 0, rate: 1.0, ph: 0.0, sprite: invalid }],
                bm: invalid, regs: [], light: -1, bytes: 0
            })
        end if
    end for
    ' one item per (sheet, slot) so each slot gets its own night tint
    byKey = {}
    for each ins in man.instances
        sp = man.sprites[ins.sprite]
        if sp <> invalid then
            key = ins.sprite + "@" + ins.slot
            item = byKey[key]
            if item = invalid then
                item = {
                    name: key, file: sp.file, frames: sp.frames, fw: sp.frame_w, fh: sp.frame_h,
                    tintKey: "sprite_" + ins.slot, z: zs[ins.slot],
                    insts: [], bm: invalid, regs: [], light: -1, bytes: 0
                }
                byKey[key] = item
                ctx.sceneItems.push(item)
            end if
            item.insts.push({ x: ins.x, y: ins.y, offset: ins.frame_offset, frame: ins.frame_offset mod sp.frames, rate: swayRate(ins), ph: swayPhase(ins), sprite: invalid })
        end if
    end for
    for each item in ctx.sceneItems
        raw = sceneBitmap(item.file)
        if raw = invalid then
            print "[aquarium] scenery: FAILED to load "; item.file
        else
            col = sceneTint(ctx, item.tintKey, ctx.lightBucket)
            bm = raw
            if col <> &HFFFFFFFF then bm = modulatedCopy(raw, col)
            sceneInstall(ctx, item, bm, ctx.lightBucket)
            ctx.sceneBuilds = ctx.sceneBuilds + 1
        end if
    end for
    ctx.swayPP = []
    nf = 6
    if ctx.sceneItems.count() > 0 then
        for each item in ctx.sceneItems
            if item.frames > 1 then nf = item.frames
        end for
    end if
    ctx.swayFps = swayFps()
    loopMode = false
    sw = man.sway
    if sw <> invalid then
        if sw.fps <> invalid then ctx.swayFps = sw.fps
        if sw.mode = "loop" then loopMode = true
    end if
    for i = 0 to nf - 1
        ctx.swayPP.push(i)
    end for
    if not loopMode then
        for i = nf - 2 to 1 step -1
            ctx.swayPP.push(i)
        end for
    end if
    initCaustics(ctx)
    initFishShadows(ctx)
    initShafts(ctx)
    print "[aquarium] scenery: baked="; ctx.sceneBaked.count(); " items="; ctx.sceneItems.count(); " sprites="; sceneSpriteCount(ctx); " sceneKiB="; int(sceneBytes(ctx) / 1024)
end sub

' ---------- drifting light shafts (v0.24.0) ----------
' The reef's own shafts are baked into the background, so they never move.
' The original's moved with the water, and moving light is most of what
' makes a still frame feel alive. These are separate compositor sprites
' that drift on their own, so no background re-render is needed.
'
' shafts.png holds three cells of the same soft leaning wedge: bright,
' dim, and empty (used at night, when there is no sun to make a shaft).
sub initShafts(ctx as object)
    ctx.shaftRegs = []
    ctx.shaftBytes = 0
    ctx.shafts = []
    bm = sceneBitmap("shafts.png")
    if bm = invalid then
        print "[aquarium] shafts: FAILED to load shafts.png"
        return
    end if
    w = bm.GetWidth()
    h = bm.GetHeight()
    n = int(w / ctx.shaftCellW)
    for i = 0 to n - 1
        ctx.shaftRegs.push(CreateObject("roRegion", bm, i * ctx.shaftCellW, 0, ctx.shaftCellW, ctx.shaftCellH))
    end for
    ctx.shaftBytes = bitmapBytes(bm)
    for i = 0 to 3
        ctx.shafts.push({ x: Rnd(ctx.W) * 1.0, v: (Rnd(0) - 0.5) * 9.0, y: int(-ctx.H * 0.30), lvl: -1, sprite: invalid })
    end for
    print "[aquarium] shafts: "; ctx.shaftRegs.count(); " levels, "; ctx.shafts.count(); " drifting"
end sub

sub updateShafts(ctx as object, dt as float)
    if ctx.shaftRegs.count() = 0 then return
    ' bright in full sun, dim at twilight, gone at night
    lvl = 2
    if ctx.dayNow <> invalid then
        if ctx.dayNow.sun > 0.06 then
            lvl = 0
        else if ctx.dayNow.sun > 0.015 then
            lvl = 1
        end if
    end if
    for each s in ctx.shafts
        s.x = s.x + s.v * dt
        if s.x < -ctx.shaftCellW then s.x = s.x + ctx.W + ctx.shaftCellW
        if s.x > ctx.W then s.x = s.x - ctx.W - ctx.shaftCellW
        if s.sprite = invalid then
            s.sprite = ctx.compositor.NewSprite(int(s.x), int(s.y), ctx.shaftRegs[lvl], 35)
        else
            s.sprite.MoveTo(int(s.x), int(s.y))
        end if
        if lvl <> s.lvl then
            s.lvl = lvl
            s.sprite.SetRegion(ctx.shaftRegs[lvl])
        end if
    end for
end sub

' ---------- fish shadows (v0.23.0) ----------
' The reef is lit from almost overhead, so a fish throws a soft shadow onto
' the sand under it. That single cue is what stops the fish reading as
' stickers pasted on the background.
'
' fish_shadow.png holds two rows of cells: a small row (130x48) and a big
' row (196x66), each with the same soft ellipse at five alpha levels. The
' engine picks the level by how high the fish is above the sand (a fish
' near the sand casts a dark shadow, a high fish a faint one) and the row
' by the fish's width, so the shadow scales with the animal casting it.
' The faintest level is used at night, when there is no sun to cast one.
' The shadow sprite sits at z 7: above the caustic layer (z 6) so it
' darkens the light on the sand, and below the mid reef (z 15) so the reef
' still hides the shadow where the reef is in front of it.
sub initFishShadows(ctx as object)
    ctx.shadowRegs = []
    ctx.shadowRegsBig = []
    ctx.shadowBytes = 0
    bm = sceneBitmap("fish_shadow.png")
    if bm = invalid then
        print "[aquarium] shadows: FAILED to load fish_shadow.png"
        return
    end if
    w = bm.GetWidth()
    h = bm.GetHeight()
    n = int(w / ctx.shadowCellW)
    if n > ctx.shadowLevels then n = ctx.shadowLevels
    for i = 0 to n - 1
        ctx.shadowRegs.push(CreateObject("roRegion", bm, i * ctx.shadowCellW, 0, ctx.shadowCellW, ctx.shadowCellH))
    end for
    bw = int(w / ctx.shadowBigW)
    if bw > 0 and h >= ctx.shadowCellH + ctx.shadowBigH then
        y0 = h - ctx.shadowBigH
        for i = 0 to bw - 1
            ctx.shadowRegsBig.push(CreateObject("roRegion", bm, i * ctx.shadowBigW, y0, ctx.shadowBigW, ctx.shadowBigH))
        end for
    end if
    ctx.shadowBytes = bitmapBytes(bm)
    print "[aquarium] shadows: "; ctx.shadowRegs.count(); " levels, big row="; ctx.shadowRegsBig.count()
end sub

function sceneSpriteCount(ctx as object) as integer
    n = 0
    if ctx.caus <> invalid then
        for each L in ctx.caus
            n = n + L.sprites.count()
        end for
    end if
    for each item in ctx.sceneItems
        n = n + item.insts.count()
    end for
    return n
end function

function sceneBytes(ctx as object) as integer
    t = 0
    for each L in ctx.sceneBaked
        t = t + bitmapBytes(L.bm)
    end for
    for each item in ctx.sceneItems
        t = t + item.bytes
    end for
    if ctx.sceneRaw <> invalid then t = t + bitmapBytes(ctx.sceneRaw)
    if ctx.caus <> invalid then
        for each L in ctx.caus
            t = t + L.bytes
        end for
    end if
    return t
end function

' Composite the baked layers into rows [y0, y1) of a background bitmap.
sub drawBakedScenery(ctx as object, bm as object, pp as object, y0 as integer, y1 as integer)
    if ctx.sceneBaked.count() = 0 then return
    tb = lightBucketFor(pp.light)
    bm.SetAlphaEnable(true)
    for each L in ctx.sceneBaked
        ly0 = y0 - L.y
        ly1 = y1 - L.y
        if ly0 < 0 then ly0 = 0
        if ly1 > L.h then ly1 = L.h
        if ly1 > ly0 then
            if L.s = 1 then
                reg = CreateObject("roRegion", L.bm, 0, ly0, L.w, ly1 - ly0)
                bm.DrawObject(L.x, L.y + ly0, reg, sceneTint(ctx, L.name, tb))
            else
                ' half-res layer: band edges are even rows, so each band maps to
                ' whole source rows (no overlap, no double blending)
                sy0 = int(ly0 / L.s)
                sy1 = int((ly1 + L.s - 1) / L.s)
                reg = CreateObject("roRegion", L.bm, 0, sy0, L.bw, sy1 - sy0)
                reg.SetScaleMode(1)
                bm.DrawScaledObject(L.x, L.y + sy0 * L.s, L.s, L.s, reg, sceneTint(ctx, L.name, tb))
            end if
        end if
    end for
    bm.SetAlphaEnable(false)
end sub

' One step of the night/day re-tint of the compositor items (called from
' dayMaintenance). Even steps load the PNG, odd steps make the tinted copy
' and swap it in. Returns true if it did work.
function sceneMaintenance(ctx as object) as boolean
    if ctx.sceneJob < 0 then return false
    k = int(ctx.sceneJob / 2)
    if k >= ctx.sceneItems.count() then
        ctx.sceneJob = -1
        ctx.sceneRaw = invalid
        return false
    end if
    item = ctx.sceneItems[k]
    if item.light = ctx.lightBucket and ctx.sceneRaw = invalid then
        ctx.sceneJob = (k + 1) * 2
        return sceneMaintenance(ctx)
    end if
    if (ctx.sceneJob mod 2) = 0 then
        ctx.sceneRaw = sceneBitmap(item.file)
        if ctx.sceneRaw = invalid then
            ctx.sceneJob = (k + 1) * 2
            return true
        end if
        ctx.sceneJob = ctx.sceneJob + 1
        return true
    end if
    col = sceneTint(ctx, item.tintKey, ctx.lightBucket)
    bm = ctx.sceneRaw
    if col <> &HFFFFFFFF then bm = modulatedCopy(ctx.sceneRaw, col)
    ctx.sceneRaw = invalid
    sceneInstall(ctx, item, bm, ctx.lightBucket)
    ctx.sceneBuilds = ctx.sceneBuilds + 1
    ctx.sceneJob = ctx.sceneJob + 1
    return true
end function

' Sway (loop or ping-pong); SetRegion only when an instance's frame changes.
' Each instance advances its own clock: tt scaled by inst.rate and shifted by
' inst.ph (swayRate/swayPhase above). Both default to identities, so an
' instance without a manifest rate/phase produces the exact legacy frame
' sequence; only configured instances drift apart, slowly (0.92-1.08 = <±8%).
sub updateScenery(ctx as object, nowS as float)
    pp = ctx.swayPP
    n = pp.count()
    if n = 0 then return
    tt = nowS * ctx.swayFps
    for each item in ctx.sceneItems
        if item.frames > 1 and item.regs.count() > 0 then
            for each inst in item.insts
                idx = (int(tt * inst.rate + inst.ph) + inst.offset) mod n
                fi = pp[idx]
                if fi <> inst.frame then
                    inst.frame = fi
                    inst.sprite.SetRegion(item.regs[fi])
                end if
            end for
        end if
    end for
end sub

' ---------- caustics (v0.12.0) ----------
'
' Two horizontally tileable caustic nets (soft warm-white on transparent, low
' alpha, faded in toward the horizon) from manifest "caustics". Each is drawn
' as ceil(W / tile_w) + 1 compositor sprites side by side, slid by vx px/s
' (the two drift in opposite directions so their overlap keeps changing).
' "under_mid" sits on the sand under the mid reef; "over_mid" is fainter and
' also lights the mid-reef rock faces. Light bucket 0 uses the day bitmap,
' 1 the half-alpha twilight bitmap, 2 (night) removes the sprites and frees
' the bitmaps. A bucket change loads a NEW bitmap and repoints the sprites
' (one layer per maintenance step); drawn bitmaps are never modified.
sub initCaustics(ctx as object)
    ctx.caus = []
    man = ctx.sceneMan
    if man = invalid then return
    c = man.caustics
    if c = invalid then return
    zs = { under_mid: 6, over_mid: 16 }
    for each L in c.layers
        z = L.z
        if z = invalid then z = zs[L.slot]
        if z = invalid then z = 16
        ph = L.phase
        if ph = invalid then ph = 0.0
        ctx.caus.push({ day: L.file, tw: L.file_tw, vx: L.vx * 1.0, ph: ph * 1.0, tile: c.tile_w, y: c.y, z: z, light: -1, bm: invalid, reg: invalid, sprites: [], bytes: 0 })
    end for
    for each L in ctx.caus
        causticApply(ctx, L, ctx.lightBucket)
    end for
end sub

sub causticApply(ctx as object, L as object, bucket as integer)
    L.light = bucket
    if bucket >= 2 then
        for each sp in L.sprites
            sp.Remove()
        end for
        L.sprites = []
        L.reg = invalid
        L.bm = invalid
        L.bytes = 0
        return
    end if
    file = L.day
    if bucket = 1 and L.tw <> invalid then file = L.tw
    bm = sceneBitmap(file)
    if bm = invalid then
        print "[aquarium] caustics: FAILED to load "; file
        return
    end if
    reg = CreateObject("roRegion", bm, 0, 0, bm.GetWidth(), bm.GetHeight())
    if L.sprites.count() = 0 then
        n = int((ctx.W + L.tile - 1) / L.tile) + 1
        for k = 0 to n - 1
            L.sprites.push(ctx.compositor.NewSprite(k * L.tile, L.y, reg, L.z))
        end for
    else
        for each sp in L.sprites
            sp.SetRegion(reg)
        end for
    end if
    L.reg = reg
    L.bm = bm
    L.bytes = bitmapBytes(bm)
end sub

' One caustic layer per call when the light bucket changed; true if it worked.
function causticMaintenance(ctx as object) as boolean
    if ctx.caus = invalid then return false
    for each L in ctx.caus
        if L.light <> ctx.lightBucket then
            causticApply(ctx, L, ctx.lightBucket)
            return true
        end if
    end for
    return false
end function

sub updateCaustics(ctx as object, nowS as float)
    if ctx.caus = invalid then return
    for each L in ctx.caus
        if L.sprites.count() > 0 then
            o = nowS * L.vx + L.ph
            o = o - Int(o / L.tile) * L.tile
            x0 = int(o) - L.tile
            k = 0
            for each sp in L.sprites
                sp.MoveTo(x0 + k * L.tile, L.y)
                k = k + 1
            end for
        end if
    end for
end sub

' ---------- background ----------

' ---------- day / night cycle (v0.6.0) ----------
'
' Local time (roDateTime.ToLocalTime) picks a blend between keyframed
' phases. Every dayInterval seconds the target look is recomputed; if it
' changed, the back background bitmap is re-rendered one horizontal band
' per frame and then swapped with the front (two full-size bitmaps max).
' Light/glow buckets re-skin fish, scenery and particles one unit of
' work per frame, always into NEW bitmaps (Roku OS 16 rule).

' DEBUG override (default off). forceHour >= 0 pins the local hour
' (phases follow today's real sunrise/sunset, see sunKeyframes; 12 = day, 23 = night). hoursPerSecond > 0 runs an
' accelerated day starting at forceHour (or the real hour if forceHour < 0).
function dayCycleDebug() as object
    return { forceHour: -1.0, hoursPerSecond: 0.0 }
end function

' ---- real sunrise / sunset (v0.16.0) ----
' Site for the sun times. Override in the manifest with aquarium_lat /
' aquarium_lon (degrees, north / east positive); default Phoenix, AZ.
function siteLocation() as object
    loc = { lat: 33.45, lon: -112.07 }
    ai = CreateObject("roAppInfo")
    if ai <> invalid then
        v = ai.GetValue("aquarium_lat")
        if v <> invalid and v <> "" then loc.lat = Val(v)
        v = ai.GetValue("aquarium_lon")
        if v <> invalid and v <> "" then loc.lon = Val(v)
    end if
    return loc
end function

function dayOfYear(y as integer, m as integer, d as integer) as integer
    cum = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    n = cum[m - 1] + d
    leap = (y mod 4 = 0 and y mod 100 <> 0) or y mod 400 = 0
    if leap and m > 2 then n = n + 1
    return n
end function

function acosDeg(x as float) as float
    if x >= 1.0 then return 0.0
    if x <= -1.0 then return 180.0
    return (1.5707963 - Atn(x / Sqr(1.0 - x * x))) * 57.29578
end function

' NOAA general solar position approximation. Returns local clock hours
' { rise, set } for day-of-year doy at lat/lon with UTC offset tz (hours).
function sunTimes(doy as integer, lat as float, lon as float, tz as float) as object
    g = 6.2831853 / 365.0 * (doy - 1)
    eqt = 229.18 * (0.000075 + 0.001868 * Cos(g) - 0.032077 * Sin(g) - 0.014615 * Cos(2 * g) - 0.040849 * Sin(2 * g))
    decl = 0.006918 - 0.399912 * Cos(g) + 0.070257 * Sin(g) - 0.006758 * Cos(2 * g) + 0.000907 * Sin(2 * g) - 0.002697 * Cos(3 * g) + 0.00148 * Sin(3 * g)
    la = lat * 0.01745329
    x = Cos(90.833 * 0.01745329) / (Cos(la) * Cos(decl)) - Tan(la) * Tan(decl)
    ha = acosDeg(x)
    rise = (720.0 - 4.0 * (lon + ha) - eqt) / 60.0 + tz
    sset = (720.0 - 4.0 * (lon - ha) - eqt) / 60.0 + tz
    while rise < 0
        rise = rise + 24.0
    end while
    while sset > 24
        sset = sset - 24.0
    end while
    return { rise: rise, set: sset }
end function

' Today's sun times from the Roku clock (local offset = local - UTC).
function todaySun(ctx as object) as object
    dtm = CreateObject("roDateTime")
    dtm.Mark()
    u = dtm.AsSeconds()
    dtm.ToLocalTime()
    tz = (dtm.AsSeconds() - u) / 3600.0
    doy = dayOfYear(dtm.GetYear(), dtm.GetMonth(), dtm.GetDayOfMonth())
    loc = siteLocation()
    st = sunTimes(doy, loc.lat, loc.lon, tz)
    st.doy = doy
    st.tz = tz
    return st
end function

' Keyframes placed around the real sun times: dawn peak 30 min before to
' 15 min after sunrise (night until 1 h 15 before), sunset peak 15 min before
' to 30 min after sunset, dusk at +50 min, full night 1 h 15 after.
function sunKeyframes(ctx as object) as object
    st = todaySun(ctx)
    ctx.sunDoy = st.doy
    r = st.rise
    sS = st.set
    if r < 2.0 or r > 11.0 or sS < 13.0 or sS > 22.0 or sS - r < 6.0 then
        ' polar / bad clock: fall back to the fixed v0.15 hours
        r = 7.0
        sS = 18.75
    end if
    print "[aquarium] sun: sunrise="; fmtHour(r); " sunset="; fmtHour(sS); " doy="; st.doy; " utcOffset="; st.tz
    return dayKeyframes(r, sS)
end function

function fmtHour(h as float) as string
    hh = int(h)
    mm = int((h - hh) * 60.0 + 0.5)
    if mm >= 60 then
        hh = hh + 1
        mm = mm - 60
    end if
    m = mm.ToStr()
    if mm < 10 then m = "0" + m
    return hh.ToStr() + ":" + m
end function

function dayKeyframes(rise as float, sset as float) as object
    ' v0.16.0 palette: deeper, cooler blues and indigo/violet (v0.15.0 values in ROADMAP)
    night = { name: "night", top: &H15185AFF, mid: &H0B0B38FF, bot: &H04031CFF, sand: 0.32, light: 0.6, glow: 1.0, sun: 0.0, sunCol: &HFFFFFFFF, moon: 0.12 }
    dawn = { name: "dawn", top: &HB4A4E2FF, mid: &H4C8CCCFF, bot: &H13286AFF, sand: 0.8, light: 0.85, glow: 0.45, sun: 0.08, sunCol: &HEEDCF6FF, moon: 0.0 }
    noon = { name: "day", top: &H1FA6D8FF, mid: &H0B5FB0FF, bot: &H05205AFF, sand: 1.0, light: 1.0, glow: 0.0, sun: 0.11, sunCol: &HFFFFFFFF, moon: 0.0 }
    sunset = { name: "sunset", top: &HFF8A3DFF, mid: &HC4348CFF, bot: &H1A1258FF, sand: 0.68, light: 0.8, glow: 0.5, sun: 0.10, sunCol: &HFFB26EFF, moon: 0.0 }
    ' dusk: the step from sunset into night, indigo/violet instead of magenta>black
    dusk = { name: "dusk", top: &H40307EFF, mid: &H241F6EFF, bot: &H0B0A34FF, sand: 0.45, light: 0.68, glow: 0.8, sun: 0.03, sunCol: &HB8A8F0FF, moon: 0.05 }
    return [
        { h: 0.0, p: night }, { h: rise - 1.25, p: night }, { h: rise - 0.5, p: dawn }, { h: rise + 0.25, p: dawn },
        { h: rise + 1.5, p: noon }, { h: sset - 1.5, p: noon }, { h: sset - 0.25, p: sunset }, { h: sset + 0.5, p: sunset },
        { h: sset + 0.85, p: dusk }, { h: sset + 1.25, p: night }, { h: 24.0, p: night }
    ]
end function

function dayParams(keys as object, hour as float) as object
    i = 0
    while i < keys.count() - 2 and hour > keys[i + 1].h
        i = i + 1
    end while
    k0 = keys[i]
    k1 = keys[i + 1]
    span = k1.h - k0.h
    f = 0.0
    if span > 0 then f = (hour - k0.h) / span
    if f < 0 then f = 0.0
    if f > 1 then f = 1.0
    f = f * f * (3.0 - 2.0 * f)
    pa = k0.p
    pb = k1.p
    name = pa.name
    if pa.name <> pb.name then name = pa.name + ">" + pb.name
    return {
        name: name, hour: hour,
        top: lerpColor(pa.top, pb.top, f), mid: lerpColor(pa.mid, pb.mid, f), bot: lerpColor(pa.bot, pb.bot, f),
        sunCol: lerpColor(pa.sunCol, pb.sunCol, f),
        sand: pa.sand + (pb.sand - pa.sand) * f, light: pa.light + (pb.light - pa.light) * f,
        glow: pa.glow + (pb.glow - pa.glow) * f, sun: pa.sun + (pb.sun - pa.sun) * f,
        moon: pa.moon + (pb.moon - pa.moon) * f
    }
end function

function realLocalHour(ctx as object) as float
    dtm = ctx.dayDT
    dtm.Mark()
    dtm.ToLocalTime()
    return dtm.GetHours() + dtm.GetMinutes() / 60.0 + dtm.GetSeconds() / 3600.0
end function

function localHour(ctx as object, nowS as float) as float
    dbg = ctx.dayDbg
    if dbg.hoursPerSecond > 0 then
        hr = ctx.dayStartHour + nowS * dbg.hoursPerSecond
        while hr >= 24.0
            hr = hr - 24.0
        end while
        return hr
    end if
    if dbg.forceHour >= 0 then return dbg.forceHour
    return realLocalHour(ctx)
end function

function lightBucketFor(light as float) as integer
    if light >= 0.93 then return 0
    if light >= 0.72 then return 1
    return 2
end function

function lightFactor(bucket as integer) as float
    return [1.0, 0.8, 0.6][bucket]
end function

function glowLevelFor(g as float) as integer
    if g < 0.25 then return 0
    if g < 0.75 then return 1
    return 2
end function

function bgParamsDiffer(pa as object, pb as object) as boolean
    if pa.top <> pb.top or pa.mid <> pb.mid or pa.bot <> pb.bot or pa.sunCol <> pb.sunCol then return true
    if Abs(pa.sun - pb.sun) > 0.002 or Abs(pa.moon - pb.moon) > 0.002 then return true
    ' the baked reef/sand tint follows the light bucket
    if lightBucketFor(pa.light) <> lightBucketFor(pb.light) then return true
    return false
end function

function waterAt(pp as object, y as integer, bgH as integer) as integer
    t = y / (bgH * 1.0)
    if t < 0.5 then return lerpColor(pp.top, pp.mid, t * 2.0)
    return lerpColor(pp.mid, pp.bot, (t - 0.5) * 2.0)
end function

' Fixed scene layout shared by every re-render (rays don't jump between
' renders). The sand floor and reef come from the scenery layers (v0.8.0).
sub initBackgroundLayout(ctx as object)
    bgW = ctx.W
    bgH = ctx.H
    sc = ctx.scale
    ctx.bgBandH = 48
    ctx.bgBands = int((bgH + ctx.bgBandH - 1) / ctx.bgBandH)
    ctx.rays = []
    for i = 1 to 4
        ctx.rays.push({ bx: Rnd(bgW) * 1.0, bw: (30 + Rnd(70)) * sc, lean: (Rnd(0) - 0.5) * bgW * 0.15, k: 0.6 + Rnd(0) * 0.6 })
    end for
    ctx.moonRay = { bx: bgW * 0.62, bw: 150 * sc, lean: -bgW * 0.12, k: 1.0 }
end sub

sub drawRayBand(bm as object, ray as object, pp as object, strength as float, col as integer, y0 as integer, y1 as integer, depth as float, bgW as integer, bgH as integer)
    maxY = int(bgH * depth)
    yy = y0
    if yy mod 2 = 1 then yy = yy + 1
    while yy < y1 and yy <= maxY
        t = yy / (bgH * 1.0)
        rx0 = int(ray.bx + ray.lean * t)
        rx1 = int(ray.bx + ray.bw + (ray.lean - ray.bw * 0.4) * t)
        if rx0 < 0 then rx0 = 0
        if rx1 > bgW then rx1 = bgW
        if rx1 > rx0 then
            fade = 1.0 - yy / (maxY * 1.0)
            bm.DrawRect(rx0, yy, rx1 - rx0, 2, lerpColor(waterAt(pp, yy, bgH), col, strength * ray.k * fade))
        end if
        yy = yy + 2
    end while
end sub

' Render one horizontal band of the background for look pp.
sub renderBgBand(ctx as object, bm as object, pp as object, band as integer)
    bgW = ctx.W
    bgH = ctx.H
    y0 = band * ctx.bgBandH
    y1 = y0 + ctx.bgBandH
    if y1 > bgH then y1 = bgH
    y = y0
    while y < y1
        sh = 4
        if y + sh > y1 then sh = y1 - y
        bm.DrawRect(0, y, bgW, sh, waterAt(pp, y, bgH))
        y = y + sh
    end while
    if pp.sun > 0.004 then
        for each ray in ctx.rays
            drawRayBand(bm, ray, pp, pp.sun, pp.sunCol, y0, y1, 0.8, bgW, bgH)
        end for
    end if
    if pp.moon > 0.004 then drawRayBand(bm, ctx.moonRay, pp, pp.moon, &HD0D4FFFF, y0, y1, 0.86, bgW, bgH)
    ' reef + sand floor (pre-rendered), tinted for the light bucket
    drawBakedScenery(ctx, bm, pp, y0, y1)
end sub

' Recompute the target look (every dayInterval seconds) and queue work.
sub dayTick(ctx as object, nowS as float)
    ' new local day: move the keyframes to today's sun times
    if ctx.dayDbg.hoursPerSecond <= 0 then
        dtm = ctx.dayDT
        dtm.Mark()
        dtm.ToLocalTime()
        if dayOfYear(dtm.GetYear(), dtm.GetMonth(), dtm.GetDayOfMonth()) <> ctx.sunDoy then ctx.dayKeys = sunKeyframes(ctx)
    end if
    pp = dayParams(ctx.dayKeys, localHour(ctx, nowS))
    ctx.dayNow = pp
    if ctx.bgJob = invalid and bgParamsDiffer(pp, ctx.bgParams) then ctx.bgJob = { pp: pp, band: 0 }
    lb = lightBucketFor(pp.light)
    if lb <> ctx.lightBucket then
        ctx.lightBucket = lb
        ctx.sceneJob = 0
        ' fish art sets are rebuilt (dimmed) one step per frame by artMaintenance
        print "[aquarium] day: light bucket ->"; lb; " ("; pp.name; ")"
    end if
    gl = glowLevelFor(pp.glow)
    if gl <> ctx.glowLevel then
        ctx.glowLevel = gl
        ctx.glowJob = 0
        print "[aquarium] day: glow level ->"; gl; " ("; pp.name; ")"
    end if
end sub

' At most one unit of day/night work per frame, so no frame hitches.
sub dayMaintenance(ctx as object)
    if ctx.bgJob <> invalid then
        job = ctx.bgJob
        renderBgBand(ctx, ctx.bgBack, job.pp, job.band)
        job.band = job.band + 1
        if job.band >= ctx.bgBands then
            tmp = ctx.bgFront
            ctx.bgFront = ctx.bgBack
            ctx.bgBack = tmp
            if ctx.bgSprite <> invalid then
                tmpR = ctx.bgRegFront
                ctx.bgRegFront = ctx.bgRegBack
                ctx.bgRegBack = tmpR
                ctx.bgSprite.SetRegion(ctx.bgRegFront)
            end if
            ctx.bgParams = job.pp
            ctx.bgJob = invalid
            ctx.bgRenders = ctx.bgRenders + 1
        end if
        return
    end if
    if sceneMaintenance(ctx) then return
    if causticMaintenance(ctx) then return
    if ctx.glowJob >= 0 then
        buildParticleKit(ctx)
        reskinParticles(ctx)
        ctx.glowJob = -1
        return
    end if
    artMaintenance(ctx)
end sub

' ---------- cleaning station and feeding (v0.15.0) ----------
' Cleaning station: a Hawaiian cleaner wrasse (Labroides phthirophagus, an
' endemic) bobs on the plate coral (mid reef). Every 25-50 s a calm client
' (size >= 2, mid/near depth) heading its way swims over and hovers; the
' cleaner darts over and around its body (alternating in front / behind it)
' for a few seconds, then the client swims on. Clients are calm (no flee)
' while hovering and predators don't dash while being cleaned. At night the
' cleaner tucks in under the plate (drawn behind the mid reef).
' Feeding (driven by the catalog diet):
'   herbivores: dip to a rock / limu spot and peck for a few seconds;
'               the parrotfish leaves a small sand puff after a scrape
'   planktivores: quick picks at nearby marine-snow particles, and they chase
'               the occasional drifting food cloud (a few cheap specks)
' Fish keep coming and going freely: a task ends when the fish leaves.

function stationSpot() as object
    ' cleaner home on top of the plate coral (720p); top surface y ~594
    return { x: 785.0, y: 582.0, top: 594.0 }
end function

' Resident cleaner behavior tuning (v0.25.20 candidate). The wrasse is not a
' pet on a pedestal: after an idle interval on the plate it takes a stroll
' over the reef (a few hovering stops with a figure-eight dance), then comes
' home. Clients are only ever picked while it is at the station, so a client
' always finds its cleaner on the plate (taskSteer's "clean" targets the fixed
' station). All times in seconds. A sim variant may patch these numbers
' exactly like mk*.sh patches dayCycleDebug(); production uses these.
' Excursion tuning table. Built ONCE at init into ctx.cleanerTn (see
' initFeeding): the update loops only ever read the cached reference, so a
' 60 fps frame allocates no AA here. Do not call this from update code.
function cleanerTuning() as object
    return {
        idleMin: 26.0, idleRand: 42.0,    ' station time before an excursion
        legsMin: 2, legsMax: 4,           ' reef stops per excursion
        figMin: 3.2, figRand: 3.6,        ' dance time at each stop
        legMaxT: 9.0,                     ' transit timeout per leg (arrive-or-go)
        roamChance: 0.55, roamTry: 16.0,  ' roaming second cleaner: enter odds
        roamGapMin: 70.0, roamGapRand: 120.0 ' ... and the gap between visits
    }
end function

' Hover points in front of the mid reef (720p design coords): above the
' coral/limu surfaces listed in grazeSpots(), well inside the tank so no leg
' of the trip reads as wall-pacing.
function cleanerWaypoints() as object
    return [
        { x: 230.0, y: 542.0 },   ' above the left sand shelf and limu
        { x: 324.0, y: 548.0 },   ' above the left boulder shoulder
        { x: 392.0, y: 516.0 },   ' above the left limu rocks
        { x: 620.0, y: 556.0 },   ' above the mid boulder
        { x: 706.0, y: 540.0 },   ' above the mid-right rock
        { x: 840.0, y: 500.0 },   ' open shoulder east of the plate
        { x: 896.0, y: 476.0 }    ' above the right shelf
    ]
end function

' DEBUG override (default off, same convention as dayCycleDebug): telemetry
' prints one [cleandbg] state line every 0.5 s for the behavior test rig.
function cleanerDebug() as object
    return { telemetry: false }
end function

' Reef / limu surfaces herbivores can graze (720p, from the mid_reef alpha:
' exposed tops, not covered by the foreground or the sea grass).
function grazeSpots() as object
    ' v0.16: "side" spots are open vertical rock faces (mid_reef alpha, open
    ' water on the approach side) so the grazer sits beside the rock and only
    ' its mouth touches it; face = the heading needed to reach it. "top" spots
    ' are grazed from above with a nose-down dip so the body stays off the rock.
    return [
        { x: 351.0, y: 575.0, mode: 1, face: 1, busy: false },
        { x: 414.0, y: 581.0, mode: 1, face: -1, busy: false },
        { x: 700.0, y: 620.0, mode: 1, face: 1, busy: false },
        { x: 628.0, y: 632.0, mode: 0, face: 0, busy: false },
        { x: 902.0, y: 550.0, mode: 0, face: 0, busy: false },
        { x: 282.0, y: 607.0, mode: 0, face: 0, busy: false }
    ]
end function

function cleanerTint(bucket as integer) as integer
    ' same look as a mid-depth fish at this light
    return coolDim(&HDCEAF2FF, lightFactor(bucket))
end function

sub cleanerSkin(ctx as object)
    c = ctx.cleaner
    col = cleanerTint(ctx.lightBucket)
    bR = modulatedCopy(c.rawR, col)
    bL = modulatedCopy(c.rawL, col)
    c.right = frameRegions(bR, c.nf, c.fw, c.fh)
    c.left = frameRegions(bL, c.nf, c.fw, c.fh)
    c.bytes = bitmapBytes(c.rawR) + bitmapBytes(c.rawL) + bitmapBytes(bR) + bitmapBytes(bL)
    c.light = ctx.lightBucket
    c.frame = -99
end sub

sub initFeeding(ctx as object)
    sc = ctx.scale
    ctx.cleaner = invalid
    ctx.spots = grazeSpots()
    for each s in ctx.spots
        s.x = s.x * sc
        s.y = s.y * sc
    end for
    ctx.food = []
    ctx.puffs = []
    ctx.foodT = 30.0 + Rnd(0) * 30.0
    ctx.cleans = 0
    ctx.grazes = 0
    ctx.picks = 0
    ctx.foodClouds = 0
    ctx.excursions = 0
    ctx.roamVisits = 0
    ctx.roamExits = 0
    ' one shared, read-only excursion tuning table (never rebuilt per frame)
    ctx.cleanerTn = cleanerTuning()
    ctx.cdbg = cleanerDebug().telemetry
    ' tiny particle looks: food specks (pale tan) and sand puff (sandy white)
    fsz = int(5 * sc)
    if fsz < 4 then fsz = 4
    fb = makeGlowBitmap(fsz, fsz, &HE8D6B0FF, 210, 3, 0.2, false)
    ctx.foodReg = CreateObject("roRegion", fb, 0, 0, fsz, fsz)
    psz = int(12 * sc)
    pb = makeGlowBitmap(psz, psz, &HEFE8D8FF, 150, 5, 0.0, true)
    ctx.puffReg = CreateObject("roRegion", pb, 0, 0, psz, psz)
    ctx.feedBytes = bitmapBytes(fb) + bitmapBytes(pb)
    nf = fishFrames()
    rawR = CreateObject("roBitmap", "pkg:/images/fish/cleaner_wrasse_r.png")
    rawL = CreateObject("roBitmap", "pkg:/images/fish/cleaner_wrasse_l.png")
    if rawR = invalid or rawL = invalid then
        print "[aquarium] cleaner: art missing, no cleaning station"
        return
    end if
    st = stationSpot()
    c = {
        rawR: rawR, rawL: rawL, nf: nf, fw: int(rawR.GetWidth() / nf), fh: rawR.GetHeight(),
        right: [], left: [], light: -1, bytes: 0,
        hx: st.x * sc, hy: st.y * sc, top: st.top * sc,
        x: st.x * sc, y: st.y * sc, vx: 0.0, vy: 0.0, face: 1, flipT: 0.0, animPh: 0.0, frame: -99,
        tx: st.x * sc, ty: st.y * sc, pickT: 0.0, front: true, t: Rnd(0) * 10.0,
        client: invalid, cd: 12.0 + Rnd(0) * 10.0, cleanT: 0.0, sleeping: false, z: 19, sprite: invalid,
        ' excursion state (v0.25.20): station | out | back, see updateCleaner
        mode: "station", st: "leg", wpI: -1, wp: invalid, legs: 0, wpT: 0.0, legT: 0.0,
        excT: 0.0, eT: 0.0, wpList: [], dbgT: 0.0, dbg: 0.0
    }
    for each w in cleanerWaypoints()
        c.wpList.push({ x: w.x * sc, y: w.y * sc })
    end for
    c.eT = 14.0 + Rnd(0) * 30.0   ' first stroll sooner than a steady-state one
    ctx.cleaner = c
    cleanerSkin(ctx)
    c.sprite = ctx.compositor.NewSprite(int(c.x), int(c.y), c.right[0], c.z)
    initRoam(ctx)
    print "[aquarium] cleaner: station at"; int(c.hx); ","; int(c.hy); " cleanerKiB="; int(c.bytes / 1024)
end sub

function feedingBytes(ctx as object) as integer
    t = 0
    if ctx.feedBytes <> invalid then t = ctx.feedBytes
    if ctx.cleaner <> invalid then t = t + ctx.cleaner.bytes
    return t
end function

function catTerr(cat as object) as float
    if cat.DoesExist("terr") then return cat.terr
    return 0.0
end function

' 0 none, 1 grazer (diet "herbivore..."), 2 plankton picker ("planktivore")
function feedKind(cat as object) as integer
    if Left(cat.diet, 9) = "herbivore" then return 1
    if Left(cat.diet, 11) = "planktivore" then return 2
    return 0
end function

' End a fish's task and release whatever it held.
sub endTask(ctx as object, f as object)
    t = f.task
    if t = invalid then return
    if t.kind = "clean" then
        c = ctx.cleaner
        if c <> invalid then
            if c.client <> invalid then
                if c.client.id = f.id then
                    c.client = invalid
                    c.cd = 25.0 + Rnd(0) * 25.0
                end if
            end if
        end if
        f.cleanCD = 60.0 + Rnd(0) * 60.0
    else if t.kind = "graze" then
        t.spot.busy = false
        f.grazeCD = 25.0 + Rnd(0) * 35.0
    else if t.kind = "pick" then
        f.pickCD = 1.5 + Rnd(0) * 3.0
    else if t.kind = "guard" then
        t.zone.guard = invalid
        t.chase = invalid
        f.terrCD = 40.0 + Rnd(0) * 40.0
    else if t.kind = "hide" then
        if f.sprite <> invalid then f.sprite.SetZ(t.z0)
    end if
    f.calm = false
    f.task = invalid
    f.dir = f.face
end sub

' Per-fish feeding decisions (called once per fish per frame from the main
' loop, before steering). Cheap: random gates first, searches only on a hit.
sub feedingThink(ctx as object, f as object, dt as float)
    if f.cleanCD > 0 then f.cleanCD = f.cleanCD - dt
    if f.grazeCD > 0 then f.grazeCD = f.grazeCD - dt
    if f.pickCD > 0 then f.pickCD = f.pickCD - dt
    if f.task <> invalid then
        f.task.t = f.task.t + dt
        k = f.task.kind
        if f.leaving or (f.fear > 0.3 and not f.calm and k <> "hide" and k <> "guard") then endTask(ctx, f)
        return
    end if
    if f.terr > 0 and not f.leaving and f.seen and f.bucket <= 1 and f.fear < 0.1 and f.dashT <= 0 and ctx.lightBucket < 2 then
        territoryThink(ctx, f, dt)
        if f.task <> invalid then return
    end if
    if f.feed = 0 or f.leaving or not f.seen or f.fear > 0.05 or f.bucket = 2 or ctx.lightBucket = 2 then return
    sc = ctx.scale
    if f.feed = 1 then
        if f.grazeCD <= 0 and Rnd(0) < dt * 0.05 then
            best = invalid
            bd = 420.0 * sc
            mx = f.cx + f.face * f.w * 0.45
            for each s in ctx.spots
                dx = s.x - mx
                if not s.busy and dx * f.face > 30 * sc and Abs(dx) < bd and (s.face = 0 or s.face = f.face) then
                    bd = Abs(dx)
                    best = s
                end if
            end for
            if best <> invalid then
                best.busy = true
                f.task = { kind: "graze", phase: 0, t: 0.0, spot: best, pecks: 0.0 }
                print "[aquarium] feeding: "; f.art.cat.name; " dips to graze at"; int(best.x)
            else
                f.grazeCD = 4.0
            end if
        end if
    else if f.feed = 2 then
        if f.pickCD <= 0 and Rnd(0) < dt * 0.25 then
            ' nearest food speck, else a marine-snow particle just ahead
            mx = f.cx + f.face * f.w * 0.45
            tgt = invalid
            bd2 = (220 * sc) * (220 * sc)
            for each fd in ctx.food
                dx = fd.x - mx
                dy = fd.y - f.cy
                d2 = dx * dx + dy * dy
                if d2 < bd2 then
                    bd2 = d2
                    tgt = fd
                end if
            end for
            isFood = tgt <> invalid
            if not isFood then
                bd2 = (90 * sc) * (90 * sc)
                for each p in ctx.plankton
                    dx = p.x - mx
                    if dx * f.face > 0 then
                        dy = p.baseY - f.cy
                        d2 = dx * dx + dy * dy
                        if d2 < bd2 then
                            bd2 = d2
                            tgt = p
                        end if
                    end if
                end for
            end if
            if tgt <> invalid then
                f.task = { kind: "pick", t: 0.0, tgt: tgt, food: isFood }
            else
                f.pickCD = 1.0 + Rnd(0) * 2.0
            end if
        end if
    end if
end sub

' Steering override for a fish with a task. Sets f.ttx/f.tty (target
' velocity) and f.tkr (relaxation rate). Returns false if no task.
function taskSteer(ctx as object, f as object, dt as float) as boolean
    t = f.task
    if t = invalid then return false
    sc = ctx.scale
    if t.kind = "guard" then
        guardSteer(ctx, f, t, dt)
        return true
    else if t.kind = "hide" then
        hideSteer(ctx, f, t, dt)
        return true
    end if
    if t.kind = "clean" then
        c = ctx.cleaner
        px = c.hx - f.w * 0.5 + f.face * f.w * 0.06
        py = c.top - f.h * 0.98
        dx = px - f.x
        dy = py - f.y
        if t.phase = 0 then
            d = Sqr(dx * dx + dy * dy) + 1.0
            sp = f.cruise * 0.9
            if d < 80 * sc then sp = sp * (0.25 + 0.75 * d / (80 * sc))
            f.ttx = dx / d * sp
            f.tty = dy / d * sp
            f.tkr = 1.6
            if d < 10 * sc then
                t.phase = 1
                t.t = 0.0
                f.calm = true
                f.fear = 0.0
                print "[aquarium] cleaning: "; f.art.cat.name; " at the station"
            else if t.t > 16.0 then
                endTask(ctx, f)
            end if
        else
            ' hover, nose a touch down, holding station (fins flick: the swim
            ' cycle runs slowly at low speed)
            f.ttx = dx * 1.2
            f.tty = dy * 1.2 + Sin(t.t * 1.3) * 3 * sc
            f.tkr = 2.0
            if t.t > t.dur then
                ctx.cleans = ctx.cleans + 1
                endTask(ctx, f)
            end if
        end if
        return true
    else if t.kind = "graze" then
        s = t.spot
        ' mouth (front of the head, mid height) onto the spot
        if f.face = 1 then
            px = s.x - f.w * 0.93
        else
            px = s.x - f.w * 0.07
        end if
        if s.mode = 1 then
            py = s.y - f.h * 0.52
        else
            ' from above: hover with the mouth a little over the surface
            py = s.y - f.h * 0.68
        end if
        dx = px - f.x
        dy = py - f.y
        if t.phase = 0 then
            d = Sqr(dx * dx + dy * dy) + 1.0
            sp = f.cruise * 0.85
            if d < 70 * sc then sp = sp * (0.2 + 0.8 * d / (70 * sc))
            f.ttx = dx / d * sp
            f.tty = dy / d * sp
            f.tkr = 1.5
            if d < 8 * sc then
                t.phase = 1
                t.t = 0.0
                t.dur = 2.4 + Rnd(0) * 2.2
            else if t.t > 14.0 then
                endTask(ctx, f)
            end if
        else
            ' peck: a quick nose-first dip (forward + down, a tail flick from the
            ' burst of speed), then ease back; the dip is what reads as a tilt
            ph = t.t * 1.15
            ph = ph - int(ph)
            k = 0.0
            if ph < 0.28 then k = Sin(ph / 0.28 * 3.14159)
            if s.mode = 1 then
                f.ttx = dx * 2.5 + f.face * k * 34 * sc
                f.tty = dy * 2.5 + k * 14 * sc
            else
                f.ttx = dx * 2.5 + f.face * k * 16 * sc
                f.tty = dy * 2.5 + k * f.h * 0.9
            end if
            f.tkr = 4.0
            if t.t > t.dur then
                ctx.grazes = ctx.grazes + 1
                if f.art.cat.file = "parrotfish" then spawnPuff(ctx, s.x, s.y, f.sprite.GetZ() + 1)
                endTask(ctx, f)
            end if
        end if
        return true
    else if t.kind = "pick" then
        g = t.tgt
        if t.food then
            gx = g.x
            gy = g.y
            if g.sprite = invalid then
                endTask(ctx, f)
                return false
            end if
        else
            gx = g.x
            gy = g.baseY
        end if
        mx = f.x + f.w * 0.5 + f.face * f.w * 0.45
        my = f.y + f.h * 0.5
        dx = gx - mx
        dy = gy - my
        d = Sqr(dx * dx + dy * dy) + 1.0
        sp = f.cruise * 1.9
        f.ttx = dx / d * sp
        f.tty = dy / d * sp
        f.tkr = 4.0
        if d < 9 * sc then
            ctx.picks = ctx.picks + 1
            if t.food then
                g.sprite.Remove()
                g.sprite = invalid
            else
                ' the particle is eaten: it reappears high up somewhere else
                g.x = Rnd(ctx.W) * 1.0
                g.baseY = ctx.H * 0.03
            end if
            endTask(ctx, f)
        else if t.t > 1.4 then
            endTask(ctx, f)
        end if
        return true
    end if
    return false
end function

' The station picks a client now and then; the cleaner bobs or cleans.
sub updateCleaner(ctx as object, dt as float)
    c = ctx.cleaner
    if c = invalid then return
    sc = ctx.scale
    c.t = c.t + dt
    if c.light <> ctx.lightBucket and ctx.bgJob = invalid then cleanerSkin(ctx)
    night = ctx.lightBucket = 2
    if night and c.client <> invalid then
        if c.client.task <> invalid then endTask(ctx, c.client)
        c.client = invalid
    end if
    cl = c.client
    if cl <> invalid then
        if cl.sprite = invalid or cl.task = invalid then
            c.client = invalid
            cl = invalid
        end if
    end if
    if cl = invalid and not night then
        c.cd = c.cd - dt
        ' away on an excursion: hold the call near-ready but don't invite a
        ' client to an empty plate (it picks the moment the cleaner is home)
        if c.mode <> "station" and c.cd < -2.0 then c.cd = -2.0
        if c.cd <= 0 and c.mode = "station" then
            best = invalid
            bd = 520.0 * sc
            for each f in ctx.fish
                if f.size >= 2 and f.bucket <= 1 and f.task = invalid and f.seen and not f.leaving and f.fear < 0.1 and f.cleanCD <= 0 and f.dashT <= 0 then
                    dx = c.hx - f.cx
                    if Abs(dx) < bd and (dx * f.dir > 0 or Abs(dx) < 120 * sc) and Abs(c.hy - f.cy) < 260 * sc then
                        bd = Abs(dx)
                        best = f
                    end if
                end if
            end for
            if best <> invalid then
                best.task = { kind: "clean", phase: 0, t: 0.0, dur: 4.5 + Rnd(0) * 4.0 }
                c.client = best
                c.pickT = 0.0
                print "[aquarium] cleaning: "; best.art.cat.name; " heads for the station"
            else
                c.cd = 3.0 + Rnd(0) * 3.0
            end if
        end if
    end if
    ' cleaner target
    working = false
    if cl <> invalid then
        if cl.task.phase = 1 then working = true
    end if
    ' ---- resident excursion state machine (v0.25.20) ----
    ' station (dance on the plate) -> out: N reef stops, each a curved transit
    ' plus a figure-eight hover -> back to the plate. Runs only while no client
    ' is engaged; night aborts it and the tuck target below steers home.
    tn = ctx.cleanerTn
    if night then
        if c.mode <> "station" then
            c.mode = "station"
            c.legs = 0
            c.wp = invalid
            c.eT = tn.idleMin + Rnd(0) * tn.idleRand
        end if
    else if cl = invalid and not working then
        if c.mode = "station" then
            c.eT = c.eT - dt
            ' picks only ever fire at the station, so leaving with the client
            ' call pending is safe: it fires the moment the wrasse is home
            if c.eT <= 0 then
                c.mode = "out"
                c.st = "leg"
                c.legs = tn.legsMin + int(Rnd(0) * (tn.legsMax - tn.legsMin + 1))
                c.wp = pickWp(c)
                c.legT = 0.0
                c.excT = 0.0
                ctx.excursions = ctx.excursions + 1
                print "[aquarium] cleaner: off station, reef walk ("; c.legs; " stops)"
            end if
        else if c.mode = "out" then
            c.excT = c.excT + dt
            if c.st = "fig" then
                c.wpT = c.wpT - dt
                ' figure-eight over the stop: a closed 2:1 Lissajous, reads as
                ' a display swim rather than a line paced back and forth
                q = c.t * 1.9
                c.tx = c.wp.x + Sin(q) * 26 * sc
                c.ty = c.wp.y + Sin(q * 2 + 1.5708) * 11 * sc
                if c.wpT <= 0 then
                    c.legs = c.legs - 1
                    if c.legs <= 0 then
                        c.mode = "back"
                        c.excT = 0.0
                    else
                        c.wp = pickWp(c)
                        c.st = "leg"
                        c.legT = 0.0
                    end if
                end if
            else
                ' transit: aim a hand-breadth past the stop with a slow lateral
                ' bob so the path arcs instead of ruling a straight line
                c.legT = c.legT + dt
                dx = c.wp.x - c.x
                dy = c.wp.y - c.y
                c.tx = c.wp.x - dy * 0.10 + Sin(c.t * 2.2) * 8 * sc
                c.ty = c.wp.y + 8 * sc + Sin(c.t * 1.3) * 10 * sc
                if dx * dx + dy * dy < (18 * sc) * (18 * sc) or c.legT > tn.legMaxT then
                    c.st = "fig"
                    c.wpT = tn.figMin + Rnd(0) * tn.figRand
                end if
            end if
        else
            ' back: head for the plate (gentle bob on the home target)
            c.excT = c.excT + dt
            dx = c.hx - c.fw * 0.5 - c.x
            dy = c.hy - c.fh * 0.5 - c.y
            c.tx = c.hx - c.fw * 0.5 + Sin(c.t * 1.8) * 6 * sc
            c.ty = c.hy - c.fh * 0.5 + Sin(c.t * 1.1) * 5 * sc
            if dx * dx + dy * dy < (12 * sc) * (12 * sc) or c.excT > 20.0 then
                c.mode = "station"
                c.eT = tn.idleMin + Rnd(0) * tn.idleRand
                print "[aquarium] cleaner: back at the station"
            end if
        end if
    end if
    z = 19
    if night then
        ' tucked under the plate coral for the night (behind the mid reef)
        c.tx = c.hx + 6 * sc
        c.ty = c.top + 10 * sc
        z = 14
    else if working then
        c.pickT = c.pickT - dt
        if c.pickT <= 0 then
            ' next spot on the client's body: gills, flank, fins, tail
            c.tx = cl.x + cl.w * (0.12 + Rnd(0) * 0.76) - c.fw * 0.5
            c.ty = cl.y + cl.h * (0.22 + Rnd(0) * 0.56) - c.fh * 0.5
            c.front = not c.front
            c.pickT = 0.35 + Rnd(0) * 0.5
        else
            ' follow the hovering client
            c.tx = c.tx + cl.vx * dt
            c.ty = c.ty + cl.vy * dt
        end if
        cz = cl.sprite.GetZ()
        if c.front then
            z = cz + 1
        else
            z = cz - 1
        end if
    else if c.mode = "station" then
        ' bobbing "dance" over the station
        c.tx = c.hx - c.fw * 0.5 + Sin(c.t * 0.7) * 16 * sc
        c.ty = c.hy - c.fh * 0.5 - 4 * sc + Sin(c.t * 4.2) * 3.5 * sc
    end if
    if z <> c.z then
        c.z = z
        c.sprite.SetZ(z)
    end if
    k = 7.0
    if working then k = 10.0
    tvx = (c.tx - c.x) * k
    tvy = (c.ty - c.y) * k
    vmax = 170 * sc
    v2 = tvx * tvx + tvy * tvy
    if v2 > vmax * vmax then
        v = Sqr(v2)
        tvx = tvx / v * vmax
        tvy = tvy / v * vmax
    end if
    kr = 6.0 * dt
    if kr > 1 then kr = 1
    c.vx = c.vx + (tvx - c.vx) * kr
    c.vy = c.vy + (tvy - c.vy) * kr
    c.x = c.x + c.vx * dt
    c.y = c.y + c.vy * dt
    want = c.face
    if c.vx > 18 * sc then want = 1
    if c.vx < -18 * sc then want = -1
    if want <> c.face then
        c.flipT = c.flipT + dt
        if c.flipT > 0.18 then
            c.face = want
            c.flipT = 0.0
        end if
    else
        c.flipT = 0.0
    end if
    spd = Sqr(c.vx * c.vx + c.vy * c.vy)
    c.animPh = c.animPh + dt * c.nf * (1.2 + spd / (40.0 * sc))
    while c.animPh >= c.nf
        c.animPh = c.animPh - c.nf
    end while
    fi = int(c.animPh)
    fk = (fi + 1) * c.face
    if fk <> c.frame then
        c.frame = fk
        if c.face = 1 then
            c.sprite.SetRegion(c.right[fi])
        else
            c.sprite.SetRegion(c.left[fi])
        end if
    end if
    c.sprite.MoveTo(int(c.x), int(c.y))
    ' optional state trace for the behavior rig (cleanerDebug, default off)
    c.dbgT = c.dbgT + dt
    if ctx.cdbg then
        c.dbg = c.dbg + dt
        if c.dbg >= 0.5 then
            c.dbg = 0.0
            rs = 0
            rxs = -9999.0
            rys = -9999.0
            r = ctx.roam
            if r <> invalid and r.on then
                rs = 1
                rxs = r.x
                rys = r.y
            end if
            print "[cleandbg] t"; c.dbgT; "mode"; c.mode; "x"; int(c.x); "y"; int(c.y); "z"; c.z; "roam"; rs; int(rxs); int(rys); "cleans"; ctx.cleans; "bkt"; ctx.lightBucket
        end if
    end if
end sub

' Next excursion stop: any waypoint but the last one visited.
function pickWp(c as object) as object
    n = c.wpList.count()
    i = int(Rnd(0) * n)
    if i >= n then i = n - 1
    if n > 1 then
        tries = 0
        while i = c.wpI and tries < 8
            i = int(Rnd(0) * n)
            if i >= n then i = n - 1
            tries = tries + 1
        end while
    end if
    c.wpI = i
    return c.wpList[i]
end function

' ---- roaming cleaner (v0.25.20) -------------------------------------
' Occasionally a second cleaner wrasse crosses the open water. It is a
' dedicated behavior instance, NOT a fishCatalog species: the catalog drives
' spawning, the fleet legend and the diet/feed pipeline, and this actor needs
' none of that - it only needs the art. It therefore shares the resident's
' decoded + tinted bitmaps: the region tables are read LIVE from the resident
' each frame (so per-light re-skins apply automatically), and the pixel
' memory delta is exactly zero - one extra roSprite plus a few small region
' views. If the resident art is missing there is no roam instance at all.
sub initRoam(ctx as object)
    if ctx.cleaner = invalid then return
    ctx.roam = {
        on: false, cd: 25.0 + Rnd(0) * 45.0, t: 0.0,
        x: 0.0, y: 0.0, y0: 0.0, dir: 1, vx: 0.0, ph: 0.0,
        animPh: 0.0, frame: -99, sk: -1, sprite: invalid
    }
end sub

sub updateRoam(ctx as object, dt as float)
    r = ctx.roam
    if r = invalid then return
    c = ctx.cleaner
    if c = invalid then return
    sc = ctx.scale
    tn = ctx.cleanerTn
    if not r.on then
        if ctx.lightBucket = 2 then return   ' no entries at night
        r.cd = r.cd - dt
        if r.cd > 0 then return
        if Rnd(0) > tn.roamChance then
            r.cd = tn.roamTry
            return
        end if
        ' enter just off-screen, upper-mid water well above the reef crest
        r.on = true
        ctx.roamVisits = ctx.roamVisits + 1
        r.dir = 1
        if Rnd(0) < 0.5 then r.dir = -1
        if r.dir = 1 then
            r.x = -c.fw - 20 * sc
        else
            r.x = ctx.W + c.fw + 20 * sc
        end if
        r.y0 = ctx.H * (0.26 + Rnd(0) * 0.20)
        r.y = r.y0
        r.vx = r.dir * (36.0 + Rnd(0) * 26.0) * sc
        r.ph = Rnd(0) * 6.2832
        r.t = 0.0
        r.animPh = Rnd(0) * c.nf
        r.frame = -99
        r.sk = c.light
        if r.dir = 1 then
            r.sprite = ctx.compositor.NewSprite(int(r.x), int(r.y), c.right[0], 19)
        else
            r.sprite = ctx.compositor.NewSprite(int(r.x), int(r.y), c.left[0], 19)
        end if
        side = "right"
        if r.dir = 1 then side = "left"
        print "[aquarium] cleaner: roaming wrasse enters from " + side
    else
        ' steady crossing swim with a slow vertical sway
        r.t = r.t + dt
        r.x = r.x + r.vx * dt
        r.y = r.y0 + Sin(r.t * 0.7 + r.ph) * 22 * sc
        if r.sk <> c.light then
            ' resident re-skinned for a new light bucket: pick up the new
            ' region tables on the next frame set
            r.sk = c.light
            r.frame = -99
        end if
        spd = Abs(r.vx)
        r.animPh = r.animPh + dt * c.nf * (1.2 + spd / (40.0 * sc))
        while r.animPh >= c.nf
            r.animPh = r.animPh - c.nf
        end while
        fi = int(r.animPh)
        fk = (fi + 1) * r.dir
        if fk <> r.frame then
            r.frame = fk
            if r.dir = 1 then
                r.sprite.SetRegion(c.right[fi])
            else
                r.sprite.SetRegion(c.left[fi])
            end if
        end if
        r.sprite.MoveTo(int(r.x), int(r.y))
        m = c.fw + 40 * sc
        if r.x < -m or r.x > ctx.W + m then
            r.sprite.Remove()
            r.sprite = invalid
            r.on = false
            ctx.roamExits = ctx.roamExits + 1
            r.cd = tn.roamGapMin + Rnd(0) * tn.roamGapRand
            print "[aquarium] cleaner: roaming wrasse left the tank"
        end if
    end if
end sub

sub spawnPuff(ctx as object, x as float, y as float, z as integer)
    sc = ctx.scale
    if ctx.puffs.count() > 12 then return
    for i = 1 to 8
        a = Rnd(0) * 3.14159
        sp = (14 + Rnd(0) * 20) * sc
        ctx.puffs.push({
            x: x - 4 * sc, y: y - 4 * sc, vx: Cos(a) * sp, vy: -Sin(a) * sp * 0.8 - 4 * sc, life: 1.4 + Rnd(0) * 1.2,
            sprite: ctx.compositor.NewSprite(int(x), int(y), ctx.puffReg, z)
        })
    end for
end sub

' Food clouds drift in now and then by day; puffs spread, slow and vanish.
sub updateFood(ctx as object, dt as float)
    sc = ctx.scale
    if ctx.lightBucket < 2 then ctx.foodT = ctx.foodT - dt
    if ctx.foodT <= 0 then
        ctx.foodT = 55.0 + Rnd(0) * 50.0
        if ctx.food.count() = 0 then
            ' a drifting clump in the upper/mid water, entering from one side
            dir = 1
            if Rnd(2) = 1 then dir = -1
            if dir = 1 then
                x0 = -20.0 * sc
            else
                x0 = ctx.W + 20.0 * sc
            end if
            y0 = (140 + Rnd(200)) * sc
            for i = 1 to 9
                fx = x0 - dir * Rnd(80) * sc
                fy = y0 + (Rnd(0) - 0.5) * 70 * sc
                ctx.food.push({
                    x: fx, y: fy, vx: dir * (16 + Rnd(0) * 8) * sc, vy: (1.5 + Rnd(0) * 3) * sc, ph: Rnd(0) * 6.28, life: 70.0,
                    sprite: ctx.compositor.NewSprite(int(fx), int(fy), ctx.foodReg, 20)
                })
            end for
            ctx.foodClouds = ctx.foodClouds + 1
            print "[aquarium] feeding: food cloud drifting in"
        end if
    end if
    for i = ctx.food.count() - 1 to 0 step -1
        fd = ctx.food[i]
        if fd.sprite = invalid then
            ctx.food.delete(i)
        else
            fd.life = fd.life - dt
            fd.ph = fd.ph + dt
            fd.x = fd.x + fd.vx * dt
            fd.y = fd.y + fd.vy * dt
            if fd.life <= 0 or fd.x < -40 * sc or fd.x > ctx.W + 40 * sc then
                fd.sprite.Remove()
                fd.sprite = invalid
                ctx.food.delete(i)
            else
                fd.sprite.MoveTo(int(fd.x), int(fd.y + Sin(fd.ph * 1.7) * 3 * sc))
            end if
        end if
    end for
    for i = ctx.puffs.count() - 1 to 0 step -1
        p = ctx.puffs[i]
        p.life = p.life - dt
        if p.life <= 0 then
            p.sprite.Remove()
            ctx.puffs.delete(i)
        else
            p.x = p.x + p.vx * dt
            p.y = p.y + p.vy * dt
            p.vx = p.vx * (1.0 - 1.6 * dt)
            p.vy = p.vy * (1.0 - 1.6 * dt) + 5 * sc * dt
            p.sprite.MoveTo(int(p.x), int(p.y))
        end if
    end for
end sub

' ---------- territory and hiding (v0.16.0) ----------
' Territorial fish (catalog "terr": humuhumu, achilles tang) sometimes claim
' a small reef zone, patrol it for 25-45 s and make short chase-offs at fish
' of other species that swim in at their depth; the intruder veers away
' (fear push). Small prey (size 1) duck behind the coral when a predator
' dashes or a guard chases near them: they dive to a
' reef top, slip behind the mid reef (sprite z 13 < mid_reef 15) once
' clear of its edge, wait, then rise and pop back in front (no new art).

function territoryZones() as object
    ' zone centres (720p) just above reef heads: patrol box +-70 x +-35 px
    return [
        { x: 365.0, y: 480.0, guard: invalid }, { x: 628.0, y: 520.0, guard: invalid },
        { x: 175.0, y: 500.0, guard: invalid }, { x: 880.0, y: 470.0, guard: invalid }
    ]
end function

' Hide spots: reef tops with >= 50 px of opaque mid reef below (720p).
function hideSpots() as object
    return [
        { x: 124.0, y: 598.0 }, { x: 772.0, y: 594.0 }, { x: 880.0, y: 551.0 }, { x: 628.0, y: 632.0 }
    ]
end function

sub initTerritory(ctx as object)
    sc = ctx.scale
    ctx.zones = territoryZones()
    for each z in ctx.zones
        z.x = z.x * sc
        z.y = z.y * sc
    end for
    ctx.hides = hideSpots()
    for each h in ctx.hides
        h.x = h.x * sc
        h.y = h.y * sc
    end for
    ctx.guards = 0
    ctx.chaseOffs = 0
    ctx.hidings = 0
end sub

' A territorial fish may claim the nearest free zone ahead of it.
sub territoryThink(ctx as object, f as object, dt as float)
    if f.terrCD > 0 then
        f.terrCD = f.terrCD - dt
        return
    end if
    if Rnd(0) > dt * 0.12 * f.terr then return
    sc = ctx.scale
    best = invalid
    bd = 380.0 * sc
    for each z in ctx.zones
        if z.guard = invalid then
            dx = z.x - f.cx
            if Abs(dx) < bd and (dx * f.dir > 0 or Abs(dx) < 120 * sc) and Abs(z.y - f.cy) < 240 * sc then
                bd = Abs(dx)
                best = z
            end if
        end if
    end for
    if best = invalid then
        f.terrCD = 4.0
        return
    end if
    best.guard = f
    f.task = { kind: "guard", t: 0.0, dur: 25.0 + Rnd(0) * 20.0, zone: best, px: best.x, py: best.y, ptT: 0.0, chase: invalid, chaseT: 0.0, scanT: 0.0, cd: 1.5 }
    ctx.guards = ctx.guards + 1
    print "[aquarium] territory: "; f.art.cat.name; " claims the reef at"; int(best.x)
end sub

' Steering for a guarding fish (called from taskSteer).
sub guardSteer(ctx as object, f as object, t as object, dt as float)
    sc = ctx.scale
    z = t.zone
    if t.chase <> invalid then
        q = t.chase
        t.chaseT = t.chaseT - dt
        gone = q.sprite = invalid
        if not gone then
            dx = q.cx - f.cx
            dy = q.cy - f.cy
            if Abs(q.cx - z.x) > 260 * sc then gone = true
        end if
        if gone or t.chaseT <= 0 then
            t.chase = invalid
            t.cd = 2.5 + Rnd(0) * 2.0
        else
            d = Sqr(dx * dx + dy * dy) + 1.0
            sp = f.cruise * 2.3
            f.ttx = dx / d * sp
            f.tty = dy / d * sp
            f.tkr = 3.5
            return
        end if
    end if
    ' patrol: wander between points in the zone, slowly
    t.ptT = t.ptT - dt
    if t.ptT <= 0 then
        t.px = z.x + (Rnd(0) - 0.5) * 140 * sc - f.w * 0.5
        t.py = z.y + (Rnd(0) - 0.5) * 70 * sc - f.h * 0.5
        t.ptT = 2.0 + Rnd(0) * 2.5
    end if
    dx = t.px - f.x
    dy = t.py - f.y
    d = Sqr(dx * dx + dy * dy) + 1.0
    sp = f.cruise * 0.55
    if d < 40 * sc then sp = sp * (0.3 + 0.7 * d / (40 * sc))
    f.ttx = dx / d * sp
    f.tty = dy / d * sp
    f.tkr = 1.2
    ' look for intruders a few times a second
    if t.cd > 0 then t.cd = t.cd - dt
    t.scanT = t.scanT - dt
    if t.scanT <= 0 and t.cd <= 0 then
        t.scanT = 0.25
        R = 190 * sc
        for each q in ctx.fish
            if q.id <> f.id and q.artKey <> f.artKey and q.bucket = f.bucket and q.seen and not q.calm and q.size <= f.size + 1 then
                ok = q.task = invalid
                if not ok then ok = q.task.kind <> "guard" and q.task.kind <> "hide"
                if ok and Abs(q.cx - z.x) < R and Abs(q.cy - z.y) < R * 0.75 then
                    t.chase = q
                    t.chaseT = 1.0 + Rnd(0) * 0.7
                    ctx.chaseOffs = ctx.chaseOffs + 1
                    print "[aquarium] territory: "; f.art.cat.name; " chases off a "; q.art.cat.name
                    hideNear(ctx, q.cx, q.cy, 160 * sc)
                    exit for
                end if
            end if
        end for
    end if
    if t.t > t.dur then endTask(ctx, f)
end sub

' Push the fish being chased off (from behaviorPass, after the fear reset).
sub territoryPass(ctx as object)
    sc = ctx.scale
    for each f in ctx.fish
        t = f.task
        if t <> invalid then
            if t.kind = "guard" then
                q = t.chase
                if q <> invalid then
                    if q.sprite <> invalid then
                        dx = q.cx - f.cx
                        dy = q.cy - f.cy
                        d = Sqr(dx * dx + dy * dy) + 1.0
                        R = 220 * sc
                        if d < R then
                            k = 1.0 - d / R * 0.6
                            if k > q.fear then q.fear = k
                            acc = 560 * sc * k
                            q.fearX = q.fearX + (dx / d) * acc
                            q.fearY = q.fearY + (dy / d) * acc * 0.7
                        end if
                    end if
                end if
            end if
        end if
    end for
end sub

' Small prey near (x, y) duck behind the nearest reef head.
sub hideNear(ctx as object, x as float, y as float, R as float)
    sc = ctx.scale
    for each q in ctx.fish
        if q.size = 1 and q.prey and q.bucket <= 1 and q.seen and not q.calm and not q.leaving then
            ok = q.task = invalid
            if not ok then ok = q.task.kind = "pick"
            if ok and Abs(q.cx - x) < R and Abs(q.cy - y) < R then
                best = invalid
                bd = 400.0 * sc
                for each h in ctx.hides
                    dd = Abs(h.x - q.cx) + Abs(h.y - q.cy) * 0.5
                    if dd < bd then
                        bd = dd
                        best = h
                    end if
                end for
                if best <> invalid and Rnd(0) < 0.85 then
                    if q.task <> invalid then endTask(ctx, q)
                    ' each fish its own slot along the reef head
                    q.task = { kind: "hide", phase: 0, t: 0.0, spot: best, ox: (Rnd(0) - 0.5) * 40 * sc, hold: 2.5 + Rnd(0) * 2.5, z0: q.sprite.GetZ() }
                    ctx.hidings = ctx.hidings + 1
                end if
            end if
        end if
    end for
end sub

' Dive to the reef top, slip behind it, wait, come back up.
sub hideSteer(ctx as object, f as object, t as object, dt as float)
    sc = ctx.scale
    h = t.spot
    cx = h.x + t.ox
    edge = h.y - f.h * 0.5 - 2 * sc
    if t.phase = 0 then
        tx = cx - f.w * 0.5
        ty = edge - f.h * 0.5
        dx = tx - f.x
        dy = ty - f.y
        d = Sqr(dx * dx + dy * dy) + 1.0
        sp = f.cruise * 1.8
        f.ttx = dx / d * sp
        f.tty = dy / d * sp
        f.tkr = 3.5
        if d < 14 * sc then
            ' clear of the reef edge: from here on it is behind the coral
            f.sprite.SetZ(13)
            t.phase = 1
            t.t = 0.0
        else if t.t > 6.0 then
            endTask(ctx, f)
        end if
    else if t.phase = 1 then
        ' down behind the reef head, hold there
        ty = h.y + f.h * 0.15
        f.ttx = ((cx - f.w * 0.5) - f.x) * 2.0 + Sin(t.t * 2.0) * 6 * sc
        f.tty = (ty - f.y) * 2.5
        f.tkr = 3.0
        if t.t > t.hold then
            t.phase = 2
            t.t = 0.0
        end if
    else
        ' rise out; pop back in front once fully above the edge
        f.ttx = f.face * f.cruise * 0.4
        f.tty = -f.cruise * 0.9
        f.tkr = 2.5
        if f.y + f.h < h.y - 2 * sc or t.t > 4.0 then
            f.sprite.SetZ(t.z0)
            endTask(ctx, f)
        end if
    end if
end sub

' ---------- rare visitors (v0.17.0, shark removed in v0.18.0) ----------
' ROTATED OUT 2026-11-13: both large visitors (green sea turtle, spotted
' eagle ray) are out of the catalog - the turtle's stroke read as "derpy"
' on the device and neither pass was at the fish line yet, so the big-visitor
' rotation is off until the art is redone. The machinery below stays: sheets
' are pre-flipped 6-frame pairs loaded only for the pass (art kept in
' images/visitors/), scaled/tinted per depth, released when the visitor has
' left, and the live species cap still drops to make room. Re-adding a
' creature is one catalog row (once its art passes review).

' Seconds until the next visit (the demo variant patches this).
function visitDelay(first as boolean) as float
    if first then return 240.0 + Rnd(0) * 240.0
    return 480.0 + Rnd(0) * 240.0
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
        { name: "garden eel", file: "garden_eel", frames: 4, fw: 110, fh: 66,
          speed: 0.0, threat: 0.0, bottom: true, night: false,
          peeking: true, retractWhenScared: true, colony: true,
          weight: 8, z: 20, swayAmp: 6, swayFreq: 0.9,
          emergeT: 3.0, hideT: 8.0, peekT: 2.0 },
    ]
end function

sub initVisitors(ctx as object)
    ctx.visitCat = visitorCatalog()
    ctx.visit = invalid
    ctx.visitT = visitDelay(true)
    ctx.visits = 0
    ctx.visitPeak = 0
    ctx.totalPeak = 0
end sub

' Fewer fish while a visitor is on screen: room to pass, and the frame
' budget stays where it was (one big sprite in, three small ones out).
function fishCap(ctx as object) as integer
    n = maxFish()
    ' v0.22.0: the tank thins out at night as fish bed down, so no new
    ' crowd spawns even while the current residents stay on screen.
    if ctx.lightBucket = 2 then n = n - 4
    if ctx.visit <> invalid then n = n - 3
    if n < 6 then n = 6
    return n
end function

function liveCap(ctx as object) as integer
    if ctx.visit <> invalid then return maxLiveSpecies() - 1
    return maxLiveSpecies()
end function

function visitorBytes(ctx as object) as integer
    v = ctx.visit
    if v = invalid then return 0
    n = 0
    if v.raw <> invalid then n = n + bitmapBytes(v.raw)
    if v.bm <> invalid and not v.bmIsRaw then n = n + bitmapBytes(v.bm)
    if v.bm <> invalid and v.bmIsRaw and v.raw = invalid then n = n + bitmapBytes(v.bm)
    return n
end function

' Everything the tank holds in art right now (for the peak).
function artTotalBytes(ctx as object) as integer
    return sceneBytes(ctx) + fishArtBytes(ctx) + artJobBytes(ctx) + octoBytes(ctx) + feedingBytes(ctx) + visitorBytes(ctx) + creatureBytes(ctx) + ctx.shadowBytes + ctx.shaftBytes
end function

sub notePeak(ctx as object)
    t = artTotalBytes(ctx)
    if t > ctx.totalPeak then ctx.totalPeak = t
    vb = visitorBytes(ctx)
    if vb > ctx.visitPeak then ctx.visitPeak = vb
end sub

' Start a visit: choose who, and make room (cap 5 -> 4).
sub startVisit(ctx as object, kind as integer)
    ' No catalog entries (current production law): keep ticking the schedule
    ' and go back to sleep - never index visitCat when it is empty.
    if ctx.visitCat.count() = 0 then
        ctx.visitT = visitDelay(false)
        return
    end if
    night = ctx.lightBucket = 2
    if kind < 0 then
        tw = 0.0
        for each c in ctx.visitCat
            if night then tw = tw + c.nightW else tw = tw + c.dayW
        end for
        r = Rnd(0) * tw
        kind = 0
        for i = 0 to ctx.visitCat.count() - 1
            c = ctx.visitCat[i]
            if night then r = r - c.nightW else r = r - c.dayW
            if r <= 0 then
                kind = i
                exit for
            end if
        end for
    end if
    cat = ctx.visitCat[kind]
    dir = 1
    if Rnd(2) = 1 then dir = -1
    ctx.visit = { cat: cat, state: "prep", t: 0.0, dir: dir, raw: invalid, bm: invalid, bmIsRaw: false, regs: [], sprite: invalid, x: 0.0, y: 0.0, w: 0, h: 0, frame: 0, animPh: 0.0, hideT: 0.0 }
    ' make room: retire the live species with the biggest art set (its fish
    ' swim off, the set is freed when the last one has gone)
    while ctx.liveOrder.count() > liveCap(ctx)
        bi = 0
        bb = -1
        for i = 0 to ctx.liveOrder.count() - 1
            st = ctx.artSets[ctx.liveOrder[i]]
            if st <> invalid and st.bytes > bb then
                bb = st.bytes
                bi = i
            end if
        end for
        key = ctx.liveOrder[bi]
        ctx.liveOrder.delete(bi)
        st = ctx.artSets[key]
        if st <> invalid then
            st.live = false
            if st.refs = 0 then dropArtSet(ctx, key)
        end if
        for each f in ctx.fish
            if f.art <> invalid and f.art.key = key then f.leaving = true
        end for
        print "[aquarium] visitor: making room, retiring "; key; " ("; int(bb / 1024); " KiB)"
    end while
    print "[aquarium] visitor: "; cat.name; " coming (live cap"; liveCap(ctx); ")"
end sub

' One unit of work per frame; returns when there is nothing to do.
sub updateVisitor(ctx as object, dt as float, nowS as float)
    v = ctx.visit
    if v = invalid then
        ctx.visitT = ctx.visitT - dt
        if ctx.visitT <= 0 then startVisit(ctx, -1)
        return
    end if
    v.t = v.t + dt
    cat = v.cat
    sc = ctx.scale
    if v.state = "prep" then
        ' wait for the retired species' art to be freed (or 75 s at most)
        if (ctx.artSets.count() <= liveCap(ctx) and ctx.artJob = invalid and ctx.artQueue.count() = 0) or v.t > 75 then
            suf = "_r.png"
            if v.dir = -1 then suf = "_l.png"
            v.raw = CreateObject("roBitmap", "pkg:/images/visitors/" + cat.file + suf)
            if v.raw = invalid then
                print "[aquarium] visitor: FAILED to load "; cat.file
                endVisit(ctx)
                return
            end if
            v.state = "skin"
            notePeak(ctx)
        end if
        return
    end if
    if v.state = "skin" then
        ' depth: near or mid; mid is scaled and hazed like mid fish
        b = 0
        if Rnd(0) < 0.3 then b = 1
        v.bucket = b
        bk = ctx.buckets[b]
        lf = lightFactor(ctx.lightBucket)
        col = coolDim(bk.tint, lf)
        if b = 0 and col = &HFFFFFFFF then
            v.bm = v.raw
            v.bmIsRaw = true
            v.w = cat.fw
            v.h = cat.fh
        else
            v.w = int(cat.fw * bk.scale + 0.5)
            v.h = int(cat.fh * bk.scale + 0.5)
            v.bm = scaledSheet(v.raw, 6, cat.fw, cat.fh, v.w, v.h, col)
            notePeak(ctx)
        end if
        v.raw = invalid
        v.regs = frameRegions(v.bm, 6, v.w, v.h)
        ' enter off-screen; y band by depth
        ' open water above the reef (top-left y; the reef top is ~0.58 H)
        if b = 0 then
            v.y = ctx.H * (0.10 + Rnd(0) * 0.22)
            z = 35
        else
            v.y = ctx.H * (0.10 + Rnd(0) * 0.24)
            z = 21
        end if
        v.y0 = v.y
        if v.dir = 1 then v.x = -v.w - 20.0 else v.x = ctx.W + 20.0
        v.speed = cat.speed * sc * bk.speed * (0.9 + Rnd(0) * 0.2)
        v.sprite = ctx.compositor.NewSprite(int(v.x), int(v.y), v.regs[0], z)
        v.state = "pass"
        ctx.visits = ctx.visits + 1
        notePeak(ctx)
        dName = "near"
        if b = 1 then dName = "mid"
        print "[aquarium] visitor: "; cat.name; " passes ("; dName; ", dir"; v.dir; ") visitorKiB="; int(visitorBytes(ctx) / 1024); " totalKiB="; int(artTotalBytes(ctx) / 1024)
        return
    end if
    ' ---- the pass ----
    vx = v.dir * v.speed
    animRate = cat.fps
    ty = v.y0 + Sin(v.t * 0.35) * 18 * sc
    v.y = v.y + (ty - v.y) * dt * 0.8
    v.x = v.x + vx * dt
    v.animPh = v.animPh + dt * animRate
    while v.animPh >= 6
        v.animPh = v.animPh - 6
    end while
    fi = int(v.animPh)
    if fi <> v.frame then
        v.frame = fi
        v.sprite.SetRegion(v.regs[fi])
    end if
    v.sprite.MoveTo(int(v.x), int(v.y))
    ' small prey hide when the shark is about
    if cat.threat >= 1.0 then
        v.hideT = v.hideT - dt
        if v.hideT <= 0 and v.x > -v.w and v.x < ctx.W then
            v.hideT = 1.5
            hideNear(ctx, v.x + v.w * 0.5, v.y + v.h * 0.5, 340 * sc)
        end if
    end if
    if (v.dir = 1 and v.x > ctx.W + 20) or (v.dir = -1 and v.x < -v.w - 20) or v.t > 150 then endVisit(ctx)
end sub

sub endVisit(ctx as object)
    v = ctx.visit
    if v = invalid then return
    if v.sprite <> invalid then v.sprite.Remove()
    print "[aquarium] visitor: "; v.cat.name; " gone, art dropped (visitPeakKiB="; int(ctx.visitPeak / 1024); ")"
    v.sprite = invalid
    v.regs = []
    v.bm = invalid
    v.raw = invalid
    ctx.visit = invalid
    ctx.visitT = visitDelay(false)
end sub

' ---------- Phase 8: creature engine ----------

sub initCreatures(ctx as object)
    ctx.creatureCat = creatureCatalog()
    ctx.creatures = []
    ctx.creatureT = 0.0
    ctx.creaturePeak = 0
    ' sand-hole x positions (720p), clear of foreground rocks
    ctx.creatureHoles = [180, 420, 660, 900, 1140]
    ' spawn a first colony after a short delay
    ctx.creatureT = 6.0 + Rnd(0) * 6.0
    print "[aquarium] creatures: catalog="; ctx.creatureCat.count()
end sub

function creatureBytes(ctx as object) as integer
    t = 0
    for each c in ctx.creatures
        if c.sprite <> invalid then
            ' sprite regions are shared from the art set; count sheet bytes once
            t = t + c.w * c.h * 4
        end if
    end for
    return t
end function

' Creatures are gated off until their art meets the fleet standard. The
' Phase-8 garden eel sheets (e136245) are procedural placeholders: every frame's
' silhouette is 110 px - the whole cell - of flat rgb(205,165,97) with a hard
' top edge, so the colony paints its own sand plate that cannot match the real
' floor (human verdict 2026-11-09: "absolutely awful"). The behaviour below is
' untouched; flip this to true once the creature art is re-baked with the film
' pipeline and carries no ground plate.
function creaturesEnabled() as boolean
    return false
end function

sub spawnCreature(ctx as object)
    if not creaturesEnabled() then return
    if ctx.creatures.count() >= 6 then return
    cat = ctx.creatureCat[0]   ' garden eel for now
    holes = ctx.creatureHoles
    hx = holes[Rnd(holes.count()) - 1]
    ' don't double up on the same hole
    for each c in ctx.creatures
        if Abs(c.hx - hx) < 60 * ctx.scale then hx = hx + 40 * ctx.scale
    end for
    sc = ctx.scale
    fw = cat.fw * sc
    fh = cat.fh * sc
    ' y: near the sand floor, eel body curves up from the hole
    hy = ctx.H * 0.80 - fh * 0.5
    c = {
        cat: cat, hx: hx * 1.0, x: hx * 1.0 - fw * 0.5, y: hy * 1.0,
        w: fw, h: fh, dir: 1, state: "peeking", stateT: 0.0,
        frame: 0, animPh: 0.0, sprite: invalid, scared: false,
        scareT: 0.0, emergeT: cat.emergeT, hideT: cat.hideT, peekT: cat.peekT,
        swayAmp: cat.swayAmp * sc, swayFreq: cat.swayFreq,
        phase: Rnd(0) * 6.2832,
    }
    ' load the art sheet (shared across all eels)
    suf = "_r.png"
    raw = CreateObject("roBitmap", "pkg:/images/creatures/" + cat.file + suf)
    if raw = invalid then
        print "[aquarium] creature: FAILED to load "; cat.file; suf
        return
    end if
    nf = cat.frames
    fw0 = int(raw.GetWidth() / nf)
    fh0 = raw.GetHeight()
    col = &HFFFFFFFF
    bm = raw
    bk = ctx.buckets[0]   ' near bucket
    if bk.scale <> 1 then
        bw = int(fw0 * bk.scale + 0.5)
        bh = int(fh0 * bk.scale + 0.5)
        bm = scaledSheet(raw, nf, fw0, fh0, bw, bh, col)
        fw0 = bw : fh0 = bh
    end if
    regs = frameRegions(bm, nf, fw0, fh0)
    c.regs = regs
    c.fw = fw0 : c.fh = fh0
    c.w = fw0 : c.h = fh0
    c.x = hx * 1.0 - fw0 * 0.5
    c.sprite = ctx.compositor.NewSprite(int(c.x), int(c.y), regs[0], cat.z)
    ctx.creatures.push(c)
    ctx.creatureT = 8.0 + Rnd(0) * 10.0
    print "[aquarium] creature: "; cat.name; " at hole"; int(hx); " frames="; nf
end sub

function artSetForCreature(ctx as object, cat as object) as object
    ' creatures share one art set; build it lazily on first spawn
    key = cat.file
    if ctx.artSets.DoesExist(key) then
        s = ctx.artSets[key]
        if s <> invalid then return s
    end if
    return invalid
end function

sub updateCreature(ctx as object, c as object, dt as float, nowS as float)
    cat = c.cat
    sc = ctx.scale
    c.stateT = c.stateT + dt
    c.phase = c.phase + dt * c.swayFreq
    if c.phase > 6.2832 then c.phase = c.phase - 6.2832

    ' fear from nearby predators/threats
    cx = c.x + c.w * 0.5
    cy = c.y + c.h * 0.5
    c.scared = false
    if cat.retractWhenScared then
        R = 220 * sc
        for each f in ctx.fish
            if f.threat > 0.3 and not f.calm then
                dx = f.cx - cx : dy = f.cy - cy
                d = Sqr(dx * dx + dy * dy) + 1.0
                if d < R then
                    k = (1.0 - d / R) * f.threat
                    if k > 0.25 then c.scared = true
                end if
            end if
        end for
    end if

    ' state machine
    if c.scared and c.state <> "retracting" and c.state <> "hidden" then
        c.state = "retracting" : c.stateT = 0.0
    end if

    if c.state = "peeking" then
        ' small head visible, gentle sway
        if c.stateT > c.peekT and not c.scared then
            c.state = "extended" : c.stateT = 0.0
        end if
        c.animPh = c.animPh + dt * 2.0
        if c.animPh >= 1 then c.animPh = c.animPh - 1
        fi = 0
    else if c.state = "extended" then
        ' full body out, more sway
        if c.stateT > c.emergeT and not c.scared then
            c.state = "retracting" : c.stateT = 0.0
        end if
        c.animPh = c.animPh + dt * 3.0
        if c.animPh >= 2 then c.animPh = c.animPh - 2
        fi = 1 + int(c.animPh)   ' frames 1-2
    else if c.state = "retracting" then
        ' curling back into hole
        c.animPh = c.animPh + dt * 4.0
        if c.animPh >= 3 then
            c.state = "hidden" : c.stateT = 0.0 : c.animPh = 0
        end if
        fi = 3
    else if c.state = "hidden" then
        ' fully in hole, waiting to re-emerge
        if c.stateT > c.hideT then
            c.state = "peeking" : c.stateT = 0.0
            c.animPh = 0
        end if
        fi = 3
    end if

    if fi <> c.frame then
        c.frame = fi
        if c.sprite <> invalid then c.sprite.SetRegion(c.regs[fi])
    end if

    ' sway position (body curves gently)
    sway = Sin(c.phase) * c.swayAmp * 0.5
    c.sprite.MoveTo(int(c.x + sway), int(c.y + Sin(c.phase * 0.7) * c.swayAmp * 0.25))

    ' when fully hidden the sprite shows frame 3 (sand only, eel retracted)
end sub

sub drawCreatures(ctx as object)
    ' creatures draw via their sprites (already positioned by updateCreature)
    ' nothing to do here - sprites are drawn by compositor.DrawAll()
end sub

' Fish make room for the visitor (from behaviorPass, after the fear reset).
sub visitorPass(ctx as object)
    v = ctx.visit
    if v = invalid then return
    if v.sprite = invalid then return
    sc = ctx.scale
    cx = v.x + v.w * 0.5
    cy = v.y + v.h * 0.5
    th = v.cat.threat
    R = (v.w * 0.55 + 60 * sc)
    if th >= 1.0 then R = R + 150 * sc
    for each f in ctx.fish
        if not f.calm and f.bucket <= 1 then
            dx = f.cx - cx
            dy = f.cy - cy
            if Abs(dx) < R and Abs(dy) < R then
                d = Sqr(dx * dx + dy * dy) + 1.0
                if d < R then
                    k = (1.0 - d / R) * th
                    if f.prey and th >= 1.0 then k = k * 1.4
                    if k > 1.0 then k = 1.0
                    if k > f.fear then f.fear = k
                    acc = 420 * sc * k
                    f.fearX = f.fearX + (dx / d) * acc
                    f.fearY = f.fearY + (dy / d) * acc * 0.8
                end if
            end if
        end if
    end for
end sub

' ---------- camouflage octopus (v0.14.0) ----------
' A he'e (day octopus) lives on the front rock face (fg_right). Most of the
' time it is camouflaged: a rock-coloured copy of its silhouette baked from
' the pixels under its home (camo_A / camo_B, always resident, ~47 KiB).
' Every few minutes it reveals: the reddish-brown display art is cross-faded
' over the camo image with DrawObject alpha (no bitmap is ever modified),
' holds, then either peeks and hides again or moves to the other home by
' crawling (6-frame arm-curl) or jetting (4 frames), and fades back to camo.
' The display bitmaps are loaded lazily (one PNG per frame) and dropped after.
' Drawn straight to the screen after compositor.DrawAll(): it sits on the
' front-most rock, below the depth fish never reach, so nothing overlaps it.

' Scale for the reveal interval (the demo variant patches this).
function octoWaitScale() as float
    return 1.0
end function

function octoBitmap(file as string) as dynamic
    return CreateObject("roBitmap", "pkg:/images/octopus/" + file)
end function

' Mean seconds between reveals: rarer by day, more active at night.
function octoWait(ctx as object) as float
    m = [150.0, 115.0, 85.0][ctx.lightBucket]
    return m * (0.5 + Rnd(0)) * octoWaitScale()
end function

sub initOctopus(ctx as object)
    ctx.octo = invalid
    js = ReadAsciiFile("pkg:/images/octopus/manifest.json")
    man = invalid
    if js <> invalid and js <> "" then man = ParseJson(js)
    if man = invalid then
        print "[aquarium] octopus: manifest missing, no octopus"
        return
    end if
    sc = ctx.scale
    o = {
        man: man, cw: man.cell_w, ch: man.cell_h, nCrawl: man.crawl, nJet: man.jet,
        homes: [], home: 0, face: 1, x: 0.0, y: 0.0,
        state: "camo", t: 0.0, dur: 0.0, wait: octoWait(ctx) * 0.4,
        bms: {}, regs: {}, queue: [], plan: invalid, draws: [],
        threat: 0.0, reveals: 0, peeks: 0, crawls: 0, jets: 0, loads: 0, peak: 0, fgItem: invalid
    }
    for each key in ["A", "B"]
        hm = man.homes[key]
        bm = octoBitmap(man.files["camo_" + key])
        if bm = invalid then
            print "[aquarium] octopus: FAILED to load camo_"; key
            return
        end if
        o.homes.push({ name: key, x: hm.x * sc, y: hm.y * sc, face: hm.face, bm: bm, reg: CreateObject("roRegion", bm, 0, 0, o.cw, o.ch) })
    end for
    o.home = 0
    o.face = o.homes[0].face
    o.x = o.homes[0].x
    o.y = o.homes[0].y
    for each item in ctx.sceneItems
        if item.name = man.tint_key then o.fgItem = item
    end for
    ctx.octo = o
    o.peak = octoBytes(ctx)
    print "[aquarium] octopus: ready homes=2 octoKiB="; int(o.peak / 1024)
end sub

function octoBytes(ctx as object) as integer
    o = ctx.octo
    if o = invalid then return 0
    t = 0
    for each hm in o.homes
        t = t + bitmapBytes(hm.bm)
    end for
    for each k in o.bms
        t = t + bitmapBytes(o.bms[k])
    end for
    return t
end function

function octoRestName(face as integer) as string
    if face = 1 then return "rest_R"
    return "rest_L"
end function

function octoMoveName(face as integer) as string
    if face = 1 then return "move_R"
    return "move_L"
end function

' region for display art: rest_X, or frame i of move_X
function octoReg(o as object, name as string, i as integer) as dynamic
    rs = o.regs[name]
    if rs = invalid then return invalid
    if i >= rs.count() then i = rs.count() - 1
    return rs[i]
end function

sub octoDraw(o as object, reg as dynamic, x as float, y as float, a as float)
    if reg = invalid or a <= 0.004 then return
    if a > 1.0 then a = 1.0
    o.draws.push({ reg: reg, x: int(x), y: int(y), a: int(a * 255.0 + 0.5), sx: 1.0 })
end sub

sub octoDrawScaled(o as object, reg as dynamic, x as float, y as float, sx as float)
    if reg = invalid then return
    if sx < 0.05 then sx = 0.05
    o.draws.push({ reg: reg, x: int(x), y: int(y), a: 255, sx: sx })
end sub

function octoSmooth(t as float) as float
    if t <= 0 then return 0.0
    if t >= 1 then return 1.0
    return t * t * (3.0 - 2.0 * t)
end function

sub octoStart(o as object, nm as string, dur as float)
    o.state = nm
    o.t = 0.0
    o.dur = dur
end sub

' Advance the state machine and build this frame's draw list.
sub updateOctopus(ctx as object, dt as float)
    o = ctx.octo
    if o = invalid then return
    o.draws = []
    o.t = o.t + dt
    hm = o.homes[o.home]
    st = o.state
    k = 0.0
    if o.dur > 0 then k = o.t / o.dur
    if k > 1.0 then k = 1.0
    threat = 0.0
    if st = "camo" then
        octoDraw(o, hm.reg, o.x, o.y, 1.0)
        o.wait = o.wait - dt
        ' don't stack PNG decodes on top of a background re-render or re-tint
        if o.wait <= 0 and ctx.bgJob = invalid and ctx.sceneJob < 0 then
            move = Rnd(0) < 0.72
            jet = move and Rnd(0) < 0.32
            dest = 1 - o.home
            tface = 1
            if o.homes[dest].x < o.x then tface = -1
            o.plan = { move: move, jet: jet, dest: dest, tface: tface }
            o.queue = [octoRestName(o.face)]
            if move then
                if tface <> o.face then o.queue.push(octoRestName(tface))
                o.queue.push(octoMoveName(tface))
            end if
            octoStart(o, "load", 0.0)
        end if
    else if st = "load" then
        octoDraw(o, hm.reg, o.x, o.y, 1.0)
        if o.queue.count() = 0 then
            kind = "peek"
            if o.plan.move then
                kind = "crawl"
                if o.plan.jet then kind = "jet"
            end if
            o.reveals = o.reveals + 1
            print "[aquarium] octopus: reveal #"; o.reveals; " "; kind; " from "; hm.name; " octoKiB="; int(octoBytes(ctx) / 1024)
            hideNear(ctx, o.x + o.cw * 0.5, o.y, 480 * ctx.scale)
            octoStart(o, "reveal", 2.2)
        else
            nm = o.queue.shift()
            bm = octoBitmap(o.man.files[nm])
            o.loads = o.loads + 1
            if bm = invalid then
                print "[aquarium] octopus: FAILED to load "; nm
                o.bms = {}
                o.regs = {}
                o.wait = octoWait(ctx)
                octoStart(o, "camo", 0.0)
            else
                o.bms[nm] = bm
                n = int(bm.GetWidth() / o.cw)
                rs = []
                for i = 0 to n - 1
                    rg = CreateObject("roRegion", bm, i * o.cw, 0, o.cw, o.ch)
                    rg.SetScaleMode(1)
                    rs.push(rg)
                end for
                o.regs[nm] = rs
                b = octoBytes(ctx)
                if b > o.peak then o.peak = b
            end if
        end if
    else if st = "reveal" then
        a = octoSmooth(k)
        if a < 1.0 then octoDraw(o, hm.reg, o.x, o.y, 1.0)
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, a)
        threat = a
        if k >= 1.0 then octoStart(o, "hold", 1.4 + Rnd(0) * 2.0)
    else if st = "hold" then
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then
            if not o.plan.move then
                o.peeks = o.peeks + 1
                octoStart(o, "hide", 3.0)
            else if o.plan.tface <> o.face then
                octoStart(o, "turn", 0.8)
            else
                octoStart(o, "go", 0.0)
            end if
        end if
    else if st = "turn" then
        ' turn around: squash the old facing to a sliver about its centre,
        ' then grow the pre-flipped other facing back out (no mirroring)
        e = octoSmooth(k)
        if e < 0.5 then
            sx = 1.0 - 1.7 * e
            octoDrawScaled(o, octoReg(o, octoRestName(o.face), 0), o.x + o.cw * (1.0 - sx) * 0.5, o.y, sx)
        else
            sx = 1.0 - 1.7 * (1.0 - e)
            octoDrawScaled(o, octoReg(o, octoRestName(o.plan.tface), 0), o.x + o.cw * (1.0 - sx) * 0.5, o.y, sx)
        end if
        threat = 1.0
        if k >= 1.0 then
            o.face = o.plan.tface
            octoStart(o, "go", 0.0)
        end if
    else if st = "go" then
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 1.0)
        threat = 1.0
        o.x0 = o.x
        o.y0 = o.y
        if o.plan.jet then
            o.jets = o.jets + 1
            octoStart(o, "jetIn", 0.22)
        else
            o.crawls = o.crawls + 1
            dx = o.homes[o.plan.dest].x - o.x
            dy = o.homes[o.plan.dest].y - o.y
            o.dist = Sqr(dx * dx + dy * dy)
            octoStart(o, "crawl", o.dist / (15.0 * ctx.scale) + 0.8)
        end if
    else if st = "jetIn" then
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 2.0 * (1.0 - k))
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.nCrawl), o.x, o.y, 2.0 * k)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "jet", 1.1)
    else if st = "jet" then
        ' mantle first, arms trailing; quick push then glide (ease-out), small arc
        u = 1.0 - k
        s = 1.0 - u * u * u
        d = o.homes[o.plan.dest]
        o.x = o.x0 + (d.x - o.x0) * s
        o.y = o.y0 + (d.y - o.y0) * s - 16.0 * ctx.scale * Sin(3.14159 * s)
        fi = int(o.t * 9.0) mod o.nJet
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.nCrawl + fi), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then
            o.jetFrame = fi
            octoStart(o, "jetOut", 0.35)
        end if
    else if st = "jetOut" then
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.nCrawl + o.jetFrame), o.x, o.y, 2.0 * (1.0 - k))
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 2.0 * k)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "settle", 1.5 + Rnd(0) * 1.5)
    else if st = "crawl" then
        ' eased along the rock; the arm wave advances with distance covered
        s = octoSmooth(k)
        d = o.homes[o.plan.dest]
        o.x = o.x0 + (d.x - o.x0) * s
        o.y = o.y0 + (d.y - o.y0) * s - 3.0 * ctx.scale * Sin(3.14159 * s)
        fi = int(o.dist * s / (11.0 * ctx.scale) * o.nCrawl) mod o.nCrawl
        octoDraw(o, octoReg(o, octoMoveName(o.face), fi), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then
            o.jetFrame = fi
            octoStart(o, "crawlOut", 0.3)
        end if
    else if st = "crawlOut" then
        octoDraw(o, octoReg(o, octoMoveName(o.face), o.jetFrame), o.x, o.y, 2.0 * (1.0 - k))
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 2.0 * k)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "settle", 1.5 + Rnd(0) * 1.5)
    else if st = "settle" then
        d = o.homes[o.plan.dest]
        o.home = o.plan.dest
        o.x = d.x
        o.y = d.y
        ' the display art can go now (the move sheet is not needed to hide)
        nm = octoMoveName(o.face)
        if o.bms[nm] <> invalid then
            o.bms.Delete(nm)
            o.regs.Delete(nm)
        end if
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, 1.0)
        threat = 1.0
        if k >= 1.0 then octoStart(o, "hide", 3.2)
    else if st = "hide" then
        a = 1.0 - octoSmooth(k)
        octoDraw(o, hm.reg, o.x, o.y, 1.0)
        octoDraw(o, octoReg(o, octoRestName(o.face), 0), o.x, o.y, a)
        threat = a
        if k >= 1.0 then
            o.bms = {}
            o.regs = {}
            o.draws = []
            octoDraw(o, hm.reg, o.x, o.y, 1.0)
            o.wait = octoWait(ctx)
            print "[aquarium] octopus: hidden at "; hm.name; " next in ~"; int(o.wait); "s"
            octoStart(o, "camo", 0.0)
        end if
    end if
    o.threat = threat
end sub

' Prey fish near a revealed octopus veer away (like a mid-size predator).
sub octoScare(ctx as object)
    o = ctx.octo
    if o = invalid then return
    if o.threat < 0.05 then return
    sc = ctx.scale
    ox = o.x + o.cw * 0.5 * sc
    oy = o.y + o.ch * 0.55 * sc
    for each q in ctx.fish
        if q.prey and not q.calm then
            dx = q.cx - ox
            dy = q.cy - oy
            R = 210 * sc * (1.35 - 0.7 * q.bold)
            if Abs(dx) < R and Abs(dy) < R then
                d2 = dx * dx + dy * dy
                if d2 < R * R then
                    d = Sqr(d2) + 1.0
                    kk = (1.0 - d / R) * 0.8 * o.threat
                    if kk > q.fear then q.fear = kk
                    acc = 520 * sc * kk
                    q.fearX = q.fearX + (dx / d) * acc + q.face * acc * 0.35
                    q.fearY = q.fearY + (dy / d) * acc * 0.8
                end if
            end if
        end if
    end for
end sub

' Blit this frame's octopus draws (screen alpha is on), dimmed with the
' same night tint as the rock it sits on.
sub drawOctopus(ctx as object)
    o = ctx.octo
    if o = invalid then return
    if o.draws.count() = 0 then return
    lb = ctx.lightBucket
    if o.fgItem <> invalid then
        if o.fgItem.light >= 0 then lb = o.fgItem.light
    end if
    tint = sceneTint(ctx, o.man.tint_key, lb) and &HFFFFFF00
    for each dr in o.draws
        if dr.sx < 1.0 then
            ctx.screen.DrawScaledObject(dr.x, dr.y, dr.sx, 1.0, dr.reg, tint or dr.a)
        else
            ctx.screen.DrawObject(dr.x, dr.y, dr.reg, tint or dr.a)
        end if
    end for
end sub

' ---------- diagnostics (debug console, telnet <roku-ip> 8085) ----------

sub logDiagnostics(ctx as object, nowS as float, reason as string)
    bubbleCount = ctx.bubbles.count()
    line = "[aquarium] " + reason + " t=" + stri(int(nowS)).trim() + "s"
    line = line + " fps=" + fmt1(ctx.fps)
    if ctx.dayNow <> invalid then
        line = line + " phase=" + ctx.dayNow.name + " hour=" + fmt1(ctx.dayNow.hour)
        line = line + " light=" + stri(ctx.lightBucket).trim() + " glow=" + stri(ctx.glowLevel).trim()
        line = line + " bgRenders=" + stri(ctx.bgRenders).trim()
    end if
    line = line + " fish=" + stri(ctx.fish.count()).trim()
    line = line + " bubbles=" + stri(bubbleCount).trim()
    nScared = 0
    nDash = 0
    nRest = 0
    nNoct = 0
    for each f in ctx.fish
        if f.fear > 0.1 then nScared = nScared + 1
        if f.dashT > 0 then nDash = nDash + 1
        if f.resting then nRest = nRest + 1
        if f.nocturnal then nNoct = nNoct + 1
    end for
    line = line + " dashes=" + stri(ctx.dashes).trim() + " dashing=" + stri(nDash).trim() + " scared=" + stri(nScared).trim() + " calm=" + stri(nRest).trim() + " nightfish=" + stri(nNoct).trim() + " flips=" + stri(ctx.flips).trim()
    ' draws/frame: compositor sprites (fish + their shadows + bubbles +
    ' particles + scenery + clock) plus the opaque background blit
    nShadow = 0
    for each f in ctx.fish
        if f.shadow <> invalid then nShadow = nShadow + 1
    end for
    spriteN = ctx.fish.count() + nShadow + bubbleCount + ctx.plankton.count() + sceneSpriteCount(ctx) + 1
    if not ctx.bgDirect then spriteN = spriteN + 1
    line = line + " sprites=" + stri(spriteN).trim()
    draws = spriteN
    if ctx.bgDirect then draws = draws + 1
    line = line + " draws=" + stri(draws).trim()
    line = line + " glowBitmaps=" + stri(ctx.glowBitmaps).trim()
    tot = fishArtBytes(ctx)
    jb = artJobBytes(ctx)
    if tot + jb > ctx.artPeakBytes then ctx.artPeakBytes = tot + jb
    line = line + " live=" + stri(ctx.liveOrder.count()).trim()
    line = line + " artSets=" + stri(ctx.artSets.count()).trim()
    line = line + " fishArtKiB=" + stri(int(tot / 1024)).trim()
    line = line + " peakKiB=" + stri(int(ctx.artPeakBytes / 1024)).trim()
    line = line + " artBuilds=" + stri(ctx.artBuilds).trim()
    line = line + " artDrops=" + stri(ctx.artDrops).trim()
    line = line + " fishBitmapsCreated=" + stri(ctx.artBitmaps).trim()
    line = line + " mirror=" + mirrorMode()
    sk = sceneBytes(ctx)
    line = line + " sceneKiB=" + stri(int(sk / 1024)).trim()
    line = line + " sceneBuilds=" + stri(ctx.sceneBuilds).trim()
    fb = feedingBytes(ctx)
    ob = octoBytes(ctx)
    line = line + " guards=" + stri(ctx.guards).trim() + " chaseOffs=" + stri(ctx.chaseOffs).trim() + " hidings=" + stri(ctx.hidings).trim()
    line = line + " cleans=" + stri(ctx.cleans).trim() + " grazes=" + stri(ctx.grazes).trim() + " picks=" + stri(ctx.picks).trim() + " foodClouds=" + stri(ctx.foodClouds).trim() + " food=" + stri(ctx.food.count()).trim() + " exc=" + stri(ctx.excursions).trim() + " roam=" + stri(ctx.roamVisits).trim()
    if ctx.cleaner <> invalid then line = line + " cleanerKiB=" + stri(int(ctx.cleaner.bytes / 1024)).trim()
    if ctx.octo <> invalid then
        o = ctx.octo
        line = line + " octo=" + o.state + " octoKiB=" + stri(int(ob / 1024)).trim() + " octoPeakKiB=" + stri(int(o.peak / 1024)).trim()
        line = line + " reveals=" + stri(o.reveals).trim() + " peeks=" + stri(o.peeks).trim() + " crawls=" + stri(o.crawls).trim() + " jets=" + stri(o.jets).trim()
    end if
    vb = visitorBytes(ctx)
    notePeak(ctx)
    vs = "none"
    if ctx.visit <> invalid then vs = ctx.visit.cat.file + ":" + ctx.visit.state
    line = line + " visit=" + vs + " visits=" + stri(ctx.visits).trim() + " visitorKiB=" + stri(int(vb / 1024)).trim() + " visitPeakKiB=" + stri(int(ctx.visitPeak / 1024)).trim() + " liveCap=" + stri(liveCap(ctx)).trim() + " turn2KiB=" + stri(ctx.turn2KiB).trim()
    line = line + " artTotalKiB=" + stri(int((sk + tot + jb + ob + fb + vb) / 1024)).trim() + " totalPeakKiB=" + stri(int(ctx.totalPeak / 1024)).trim()
    line = line + " spawns=" + stri(ctx.nextId).trim()
    line = line + memoryInfo(ctx)
    print line
end sub

' Every call is guarded: these APIs vary by firmware and a missing member
' function is a runtime error, not invalid.
function memoryInfo(ctx as object) as string
    out = ""
    try
        out = out + " memLevel=" + ctx.devInfo.GetGeneralMemoryLevel()
    catch e1
    end try
    if ctx.memMon <> invalid then
        try
            out = out + " memLimitPct=" + stri(ctx.memMon.GetMemoryLimitPercent()).trim()
        catch e2
        end try
        try
            out = out + " availKiB=" + stri(ctx.memMon.GetChannelAvailableMemory()).trim()
        catch e3
        end try
    end if
    try
        gc = RunGarbageCollector()
        if gc <> invalid then out = out + " gcCount=" + stri(gc.COUNT).trim() + " gcOrphaned=" + stri(gc.ORPHANED).trim()
    catch e4
    end try
    return out
end function

function useDirectBackground() as boolean
    return true
end function

function fmt1(v as float) as string
    t = int(v * 10 + 0.5)
    return stri(int(t / 10)).trim() + "." + stri(t mod 10).trim()
end function

sub logStartup(sw as integer, sh as integer)
    ' The version comes from the manifest, never a literal: a hardcoded string
    ' printed "v0.25.1" while 0.25.2 was running, and this line is how builds are
    ' told apart on the device (a lying version line looks exactly like a stale
    ' install - see the note in tools/package.py).
    ver = "v?"
    try
        ver = "v" + CreateObject("roAppInfo").GetVersion()
    catch e
    end try
    line = "[aquarium] " + ver + " start screen=" + stri(sw).trim() + "x" + stri(sh).trim()
    try
        di = CreateObject("roDeviceInfo")
        line = line + " ui=" + di.GetUIResolution().name
        ds = di.GetDisplaySize()
        line = line + " display=" + stri(ds.w).trim() + "x" + stri(ds.h).trim()
        line = line + " model=" + di.GetModel()
    catch e
    end try
    print line
end sub

' ---------- main ----------

sub runAquarium()
    ' Speed pass (v0.4.2): render at 1280x720 and let the Roku scale to the
    ' output (2.25x fewer pixels than FHD per blit, smaller textures).
    screen = CreateObject("roScreen", true, 1280, 720)
    if screen = invalid then screen = CreateObject("roScreen", true)
    port = CreateObject("roMessagePort")
    screen.SetMessagePort(port)
    screen.SetAlphaEnable(true)

    W = screen.GetWidth()
    H = screen.GetHeight()
    scale = H / 720.0
    logStartup(W, H)

    ' The opaque background is blitted directly with screen alpha disabled
    ' each frame (cheap copy), then alpha is re-enabled for the sprites. The
    ' compositor background is transparent (0) so it doesn't paint over it.
    ' Set useDirectBackground() to false to fall back to the v0.4.1 path.
    compositor = CreateObject("roCompositor")
    bgDirect = useDirectBackground()
    if bgDirect then
        compositor.SetDrawTo(screen, 0)
    else
        compositor.SetDrawTo(screen, &H000000FF)
    end if

    ' ---- shared tank state ----
    ctx = {
        screen: screen, compositor: compositor, W: W, H: H, scale: scale,
        fish: [], bubbles: [], bubRegions: [], nextId: 0, schools: {}, dashes: 0, flips: 0,
        turnArt: {}, turn2Art: {}, turn2KiB: 0, catalog: fishCatalog(), buckets: depthBuckets(), artSets: {}, liveOrder: [],
        artQueue: [], artJob: invalid, lastSpawnKey: "", artBuilds: 0, artDrops: 0, artBitmaps: 0, artPeakBytes: 0,
        bgDirect: bgDirect, fps: 0.0,
        speckDim: [], speckBright: [], particleOn: 0.0, particleOff: 0.0, plankton: [], glowBitmaps: 0,
        devInfo: CreateObject("roDeviceInfo"), memMon: CreateObject("roAppMemoryMonitor"),
        dayDbg: dayCycleDebug(), dayKeys: invalid, sunDoy: -1, dayDT: CreateObject("roDateTime"),
        dayNow: invalid, bgParams: invalid, bgJob: invalid, bgRenders: 0, bgSprite: invalid,
        lightBucket: 0, glowLevel: 0, weedJob: -1, weedNew: invalid, glowJob: -1,
        sceneBaked: [], sceneItems: [], sceneJob: -1, sceneRaw: invalid, sceneBuilds: 0, swayPP: [], swayFps: 3.5, octo: invalid,
        shadowRegs: [], shadowRegsBig: [], shadowCellW: 130, shadowCellH: 48, shadowBigW: 196, shadowBigH: 66, shadowLevels: 5, shadowBytes: 0,
        shaftRegs: [], shaftCellW: 260, shaftCellH: 760, shaftBytes: 0, shafts: [],
        visit: invalid, visitCat: [], visitT: 0.0, visits: 0, visitPeak: 0, totalPeak: 0,
        cleaner: invalid, roam: invalid, spots: [], food: [], puffs: [], zones: [], hides: [], guards: 0, chaseOffs: 0, hidings: 0, foodT: 60.0, cleans: 0, grazes: 0, picks: 0, foodClouds: 0, excursions: 0, roamVisits: 0, roamExits: 0, cdbg: false, feedBytes: 0,
        creatures: [], creatureCat: [], creatureT: 0.0, creaturePeak: 0,
    }
    ' ---- day/night: initial look, then two full-size background buffers ----
    ctx.dayKeys = sunKeyframes(ctx)
    if ctx.dayDbg.forceHour >= 0 then
        ctx.dayStartHour = ctx.dayDbg.forceHour
    else
        ctx.dayStartHour = realLocalHour(ctx)
    end if
    dayInterval = 45.0
    if ctx.dayDbg.hoursPerSecond > 0 then dayInterval = 1.0
    pp0 = dayParams(ctx.dayKeys, localHour(ctx, 0.0))
    ctx.dayNow = pp0
    ctx.bgParams = pp0
    ctx.lightBucket = lightBucketFor(pp0.light)
    ctx.glowLevel = glowLevelFor(pp0.glow)
    initBackgroundLayout(ctx)
    ' scenery first: the baked reef/sand layers go into the background
    initScenery(ctx)
    ctx.bgFront = CreateObject("roBitmap", { width: W, height: H, AlphaEnable: false })
    ctx.bgBack = CreateObject("roBitmap", { width: W, height: H, AlphaEnable: false })
    for band = 0 to ctx.bgBands - 1
        renderBgBand(ctx, ctx.bgFront, pp0, band)
    end for
    if not bgDirect then
        ctx.bgRegFront = CreateObject("roRegion", ctx.bgFront, 0, 0, W, H)
        ctx.bgRegBack = CreateObject("roRegion", ctx.bgBack, 0, 0, W, H)
        ctx.bgSprite = compositor.NewSprite(0, 0, ctx.bgRegFront, 0)
    end if
    print "[aquarium] day: start phase="; pp0.name; " hour="; fmt1(pp0.hour); " light="; ctx.lightBucket; " glow="; ctx.glowLevel
    ' Low-memory warnings (roAppMemoryNotificationEvent) arrive on the same
    ' port; on a warning we flush unused fish art. Guarded for old firmware.
    if ctx.memMon <> invalid then
        try
            ctx.memMon.SetMessagePort(port)
            ctx.memMon.EnableMemoryWarningEvent(true)
        catch e
            print "[aquarium] memory warning events unavailable"
        end try
    end if

    ' bubble sprite templates (3 sizes)
    for i = 0 to 2
        r = int((2 + i * 2) * scale)
        if r < 2 then r = 2
        bm = CreateObject("roBitmap", { width: r * 2 + 2, height: r * 2 + 2, AlphaEnable: true })
        fillEllipse(bm, r + 1, r + 1, r, r, &HCFE8FF55)
        fillEllipse(bm, r, r, int(r * 0.5), int(r * 0.5), &HFFFFFF88)
        ctx.bubRegions.push({ reg: CreateObject("roRegion", bm, 0, 0, r * 2 + 2, r * 2 + 2) })
    end for

    buildParticleKit(ctx)
    ' fish art: 4 species built up front (later ones are staged per frame)
    for i = 1 to 4
        addSpecies(ctx)
        runArtQueue(ctx)
    end for
    print "[aquarium] fish art: startup live="; ctx.liveOrder.count(); " sets="; ctx.artSets.count(); " fishArtKiB="; int(fishArtBytes(ctx) / 1024); " mirror="; mirrorMode()
    for i = 1 to 8
        if ctx.fish.count() < 11 then spawnFish(ctx, false)
    end for
    for i = 1 to 8
        spawnBubble(ctx, Rnd(W) * 1.0, Rnd(H) * 1.0, Rnd(3) - 1)
    end for
    initPlankton(ctx, 26)
    initFeeding(ctx)
    initTerritory(ctx)
    initVisitors(ctx)
    initCreatures(ctx)
    spawnTimer = 4.0
    speciesTimer = speciesDelay()
    creatureTimer = 10.0 + Rnd(0) * 10.0
    diagTimer = 0.0
    dayTimer = dayInterval

    ' ---- clock (anti-burn-in: wanders every minute) ----
    font = CreateObject("roFontRegistry").GetDefaultFont(int(15 * scale), false, false)
    now0 = CreateObject("roDateTime")
    clockX = int(W * 0.05)
    clockY = int(H * 0.05)
    lastClockMove = -60.0
    clockStr = ""
    ' Clock text is rendered into a small bitmap once a minute and shown as
    ' a sprite instead of DrawText every frame.
    clockBmW = font.GetOneLineWidth("88:88", 1000) + 8
    clockBmH = font.GetOneLineHeight() + 4
    clockBm = CreateObject("roBitmap", { width: clockBmW, height: clockBmH, AlphaEnable: true })
    clockBm.Clear(&HFFFFFF00)
    clockSprite = compositor.NewSprite(clockX, clockY, CreateObject("roRegion", clockBm, 0, 0, clockBmW, clockBmH), 60)
    fpsFrames = 0
    fpsMarkS = 0.0
    lastClockMin = -1
    lastClockHour = -1

    nFrames = fishFrames()
    ' bubble vents among the reef rocks (720p coordinates)
    bubbleVents = [{ x: 215, y: 560 }, { x: 470, y: 600 }, { x: 760, y: 615 }, { x: 1010, y: 545 }, { x: 1170, y: 590 }]
    timer = CreateObject("roTimespan")
    timer.Mark()
    lastMs = 0

    while true
        msg = port.GetMessage()
        if msg <> invalid then
            mt = type(msg)
            if mt = "roUniversalControlEvent" then exit while
            if mt = "roAppMemoryNotificationEvent" then
                ' shed species until 3 are live; their sets free as fish leave
                while ctx.liveOrder.count() > 3
                    retireOldestSpecies(ctx)
                end while
                logDiagnostics(ctx, timer.TotalMilliseconds() / 1000.0, "LOW-MEMORY WARNING (retired species)")
            end if
        end if

        nowMs = timer.TotalMilliseconds()
        dt = (nowMs - lastMs) / 1000.0
        if dt > 0.05 then dt = 0.05
        lastMs = nowMs
        nowS = nowMs / 1000.0

        ' population management
        spawnTimer = spawnTimer - dt
        if spawnTimer <= 0 and ctx.fish.count() < fishCap(ctx) then
            spawnFish(ctx, true)
            spawnTimer = spawnDelay()
            ' fish swim across and exit freely, so keep the tank lively by
            ' respawning fast when it thins out (spawns only point sprites at
            ' the shared art sets; no bitmaps are created)
            n = ctx.fish.count()
            if n < 9 then
                spawnTimer = 0.8 + Rnd(0) * 1.0
            else if n < 12 then
                spawnTimer = 2.0 + Rnd(0) * 2.0
            end if
        end if
        speciesTimer = speciesTimer - dt
        if speciesTimer <= 0 then
            if ctx.visit = invalid then addSpecies(ctx)
            speciesTimer = speciesDelay()
        end if
        ' Phase 8: spawn creatures at sand holes (resident, not edge-passing)
        creatureTimer = creatureTimer - dt
        if creatureTimer <= 0 and ctx.creatures.count() < 6 then
            spawnCreature(ctx)
            creatureTimer = 10.0 + Rnd(0) * 10.0
        end if
        dayTimer = dayTimer - dt
        if dayTimer <= 0 then
            dayTick(ctx, nowS)
            dayTimer = dayInterval
        end if
        dayMaintenance(ctx)

        diagTimer = diagTimer - dt
        if diagTimer <= 0 then
            if nowS - fpsMarkS > 0.5 then ctx.fps = fpsFrames / (nowS - fpsMarkS)
            fpsFrames = 0
            fpsMarkS = nowS
            pruneSchools(ctx)
            logDiagnostics(ctx, nowS, "stats")
            diagTimer = 60.0
        end if

        schools = computeSchools(ctx)
        behaviorPass(ctx, dt)

        for i = ctx.fish.count() - 1 to 0 step -1
            f = ctx.fish[i]
            f.age = f.age + dt
            if f.age > f.maxAge then f.leaving = true

            feedingThink(ctx, f, dt)
            steerFish(ctx, f, schools, nowS, dt)
            ' a v2 arc owns the velocity this frame (curved, art-synced law)
            if f.turn2 <> invalid then stepTurn2(ctx, f, dt)
            f.x = f.x + f.vx * dt
            f.y = f.y + f.vy * dt
            if not f.seen and f.x > 0 and f.x + f.w < W then f.seen = true
            spd = Sqr(f.vx * f.vx + f.vy * f.vy)
            fy = f.y + Sin(nowS * f.wobFreq + f.phase) * f.wobAmp * 0.4

            ' swim cycle: frame rate follows swim speed; SetRegion only when
            ' the frame or heading changes (regions are prebuilt, no allocs)
            ' unless a turn-through is playing (the yaw poses take over)
            if f.turn2 <> invalid then
                ' v2 arc: cell from the achieved angle (the very angle the
                ' velocity was rotated by). Swim cycle keeps advancing -
                ' v2 never resets to frame zero at the turn's end.
                a2 = f.turn2
                f.animPh = f.animPh + dt * nFrames * (0.6 + spd * f.animK)
                while f.animPh >= nFrames
                    f.animPh = f.animPh - nFrames
                end while
                if a2.deg <= 90.0 then
                    tc = Int(a2.deg / 22.5 + 0.5)
                    tr = a2.oldRight
                else
                    tc = Int((180.0 - a2.deg) / 22.5 + 0.5)
                    tr = not a2.oldRight
                end if
                tk = tc
                if tr then tk = tk + 8
                if tk <> a2.dkey then
                    if tr <> a2.lastSide then
                        a2.cells = a2.cells + "|"
                        a2.lastSide = tr
                    end if
                    a2.cells = a2.cells + Stri(tc).trim()
                    a2.dkey = tk
                    if tr then
                        f.sprite.SetRegion(a2.art.right[tc])
                    else
                        f.sprite.SetRegion(a2.art.left[tc])
                    end if
                end if
                if a2.done then
                    ' final broadside painted this frame: hand the sprite back
                    print "[turn2] "; f.artKey; " arc end cells="; a2.cells; " dur="; a2.t
                    f.turn2 = invalid
                    f.frame = -99
                end if
            else if f.turnT > 0 then
                f.turnT = f.turnT - dt
                ta = f.turnArt
                if ta <> invalid then
                    k = 1.0 - f.turnT / 0.21
                    tfi = int(k * 3)
                    if tfi > 2 then tfi = 2
                    if f.face = -1 then
                        ' was facing right: play the right-facing poses
                        ' rotating away, then the swim cycle takes over
                        f.sprite.SetRegion(ta.right[tfi])
                    else
                        ' was facing left: the mirrored poses, rotating away
                        f.sprite.SetRegion(ta.left[tfi])
                    end if
                else
                    f.turnT = 0.0
                end if
                if f.turnT <= 0.0 then
                    ' restart the swim cycle cleanly on the new heading
                    f.animPh = 0.0
                    bkArt = f.art.buckets[f.bucket]
                    fi = 0
                    if f.face = 1 then
                        f.sprite.SetRegion(bkArt.right[0])
                    else
                        f.sprite.SetRegion(bkArt.left[0])
                    end if
                end if
            else
            if f.resting then
                ' a fish on its bunk beats its tail slowly, like breathing
                f.animPh = f.animPh + dt * nFrames * (0.6 + spd * f.animK) * 0.35
            else
                f.animPh = f.animPh + dt * nFrames * (0.6 + spd * f.animK)
            end if
            while f.animPh >= nFrames
                f.animPh = f.animPh - nFrames
            end while
            fi = int(f.animPh)
            fk = (fi + 1) * f.face
            if fk <> f.frame then
                f.frame = fk
                bkArt = f.art.buckets[f.bucket]
                if f.face = 1 then
                    f.sprite.SetRegion(bkArt.right[fi])
                else
                    f.sprite.SetRegion(bkArt.left[fi])
                end if
            end if
            end if ' turn-through else

            ' occasionally blow a bubble from the mouth
            if Rnd(0) < dt * 0.04 then
                if f.face = 1 then
                    mx = f.x + f.w * 0.95
                else
                    mx = f.x + f.w * 0.05
                end if
                spawnBubble(ctx, mx, fy + f.h * 0.45, Rnd(3) - 1)
            end if

            ' off either edge, moving outward (fish come and go freely); a fish
            ' that has not entered yet is only dropped once it is far out
            gone = false
            if f.x > W + 10 and f.vx > 0 and (f.seen or f.x > W + f.w * 3) then gone = true
            if f.x < -f.w - 10 and f.vx < 0 and (f.seen or f.x < -f.w * 4) then gone = true
            if f.age > f.maxAge + 90 and (f.x > W + 10 or f.x < -f.w - 10) then gone = true
            if gone then
                endTask(ctx, f)
                f.sprite.Remove()
                f.sprite = invalid
                if f.shadow <> invalid then
                    f.shadow.Remove()
                    f.shadow = invalid
                end if
                releaseArt(ctx, f.art)
                f.art = invalid
                ctx.fish.delete(i)
            else
                f.sprite.MoveTo(int(f.x), int(fy))
                ' keep the shadow under the fish and fade it with height
                if f.shadow <> invalid then
                    sy = ctx.H * 0.82
                    ' the shadow scales with the fish: big fish get the
                    ' big row of cells
                    big = f.w > 118 * scale
                    if big and ctx.shadowRegsBig.count() > 0 then
                        sw = ctx.shadowBigW
                        sh = ctx.shadowBigH
                        regs = ctx.shadowRegsBig
                    else
                        sw = ctx.shadowCellW
                        sh = ctx.shadowCellH
                        regs = ctx.shadowRegs
                    end if
                    f.shadow.MoveTo(int(f.x + f.w * 0.5 - sw * 0.5), int(sy - sh * 0.5))
                    lvl = 4
                    if ctx.lightBucket < 2 then
                        hAbove = sy - f.cy
                        if hAbove < 90 * scale then
                            lvl = 0
                        else if hAbove < 190 * scale then
                            lvl = 1
                        else if hAbove < 300 * scale then
                            lvl = 2
                        else
                            lvl = 3
                        end if
                    end if
                    if lvl <> f.shadowLvl or big <> f.shadowBig then
                        f.shadowLvl = lvl
                        f.shadowBig = big
                        f.shadow.SetRegion(regs[lvl])
                    end if
                end if
            end if
        end for

        for each b in ctx.bubbles
            b.y = b.y - b.rise * dt
            b.wob = b.wob + dt * 3
            if b.y < -10 then
                ' most bubbles rise from vents in the reef
                if Rnd(3) > 1 then
                    v = bubbleVents[Rnd(bubbleVents.count()) - 1]
                    b.x = (v.x + Rnd(30) - 15) * scale
                    b.y = v.y * scale
                else
                    b.y = H + 10
                    b.x = Rnd(W) * 1.0
                end if
            end if
            b.sprite.MoveTo(int(b.x + Sin(b.wob) * 6 * scale), int(b.y))
        end for

        updateScenery(ctx, nowS)
        updateCaustics(ctx, nowS)
        updateShafts(ctx, dt)
        updatePlankton(ctx, nowS, dt)
        updateCleaner(ctx, dt)
        updateRoam(ctx, dt)
        updateFood(ctx, dt)
        updateVisitor(ctx, dt, nowS)
        for each c in ctx.creatures
            updateCreature(ctx, c, dt, nowS)
        end for

        ' clock: move every minute (anti-burn-in); re-render text only when
        ' the minute changes, and always before this frame's draws
        if nowS - lastClockMove > 60 then
            clockX = int((Rnd(70) + 5) / 100.0 * W)
            clockY = int((Rnd(60) + 5) / 100.0 * H)
            clockSprite.MoveTo(clockX, clockY)
            lastClockMove = nowS
        end if
        now0.Mark()
        now0.ToLocalTime()
        mm = now0.GetMinutes()
        hr = now0.GetHours()
        if mm <> lastClockMin or hr <> lastClockHour then
            mmStr = stri(mm).trim()
            if mm < 10 then mmStr = "0" + mmStr
            clockStr = stri(hr).trim() + ":" + mmStr
            lastClockMin = mm
            lastClockHour = hr
            clockBm.Clear(&HFFFFFF00)
            clockBm.DrawText(clockStr, 4, 2, &H50B8D0E0, font)
        end if

        if bgDirect then
            screen.SetAlphaEnable(false)
            screen.DrawObject(0, 0, ctx.bgFront)
            screen.SetAlphaEnable(true)
        end if
        compositor.DrawAll()
        screen.SwapBuffers()
        fpsFrames = fpsFrames + 1
        frameMs = timer.TotalMilliseconds() - nowMs
        floorMs = frameFloorMs()
        if frameMs < floorMs then sleep(floorMs - frameMs)
    end while
end sub
