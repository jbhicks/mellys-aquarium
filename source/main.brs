' Aquarium screensaver - procedural 2D reef tank using roScreen/roCompositor.
' Hawaiian reef edition (v0.7.0): realistic pre-rendered reef fish sprites
' (tools/fish-render), schooling, scatter response, and bubble blowing. Runs as both
' the screensaver entry point and the channel UI for preview.

sub RunScreenSaver()
    runAquarium()
end sub

sub RunUserInterface()
    runAquarium()
end sub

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
    return 4
end function

' Depth buckets: scale of the native sprite, multiplicative tint toward the
' water color (modulate), speed factor (parallax), base z, spawn weight %.
function depthBuckets() as object
    return [
        { name: "near", scale: 1.0, tint: &HFFFFFFFF, speed: 1.0, z: 30, weight: 40 },
        { name: "mid", scale: 0.76, tint: &HDCEAF2FF, speed: 0.85, z: 22, weight: 35 },
        { name: "far", scale: 0.54, tint: &HA9C9DDFF, speed: 0.7, z: 14, weight: 25 }
    ]
end function

' Species catalog. Old archetypes map as: schoolers = anthias (tight) and
' yellow/convict tangs (loose); the "big fish" that scatters schools is the
' parrotfish; slow pickers = butterflies, humuhumu, puffer, moorish idol;
' active cruiser = saddle wrasse. Sprite sizes are baked into the sheets
' (tools/fish-render/make_sheets.py TARGET_W: 75-150 px wide at 720p, i.e.
' ~6-12% of the screen). speed is px/s at 720p (near bucket);
' group = fish per spawn [min, max] (butterflies travel in pairs).
function fishCatalog() as object
    return [
        { name: "yellow tang", file: "yellow_tang", school: "loose", group: [2, 3], big: false, speed: [38, 58], weight: 11 },
        { name: "anthias", file: "anthias", school: "tight", group: [4, 6], big: false, speed: [55, 85], weight: 14 },
        { name: "convict tang", file: "convict_tang", school: "loose", group: [2, 3], big: false, speed: [40, 60], weight: 10 },
        { name: "achilles tang", file: "achilles_tang", school: "", group: [1, 1], big: false, speed: [45, 65], weight: 8 },
        { name: "moorish idol", file: "moorish_idol", school: "", group: [1, 2], big: false, speed: [30, 45], weight: 9 },
        { name: "humuhumu", file: "humuhumu", school: "", group: [1, 1], big: false, speed: [28, 42], weight: 9 },
        { name: "raccoon butterfly", file: "raccoon_butterfly", school: "", group: [1, 2], big: false, speed: [30, 45], weight: 8 },
        { name: "ornate butterfly", file: "ornate_butterfly", school: "", group: [1, 2], big: false, speed: [30, 45], weight: 8 },
        { name: "saddle wrasse", file: "saddle_wrasse", school: "", group: [1, 1], big: false, speed: [70, 100], weight: 9 },
        { name: "parrotfish", file: "parrotfish", school: "", group: [1, 1], big: true, speed: [36, 52], weight: 7 },
        { name: "puffer", file: "stripebelly_puffer", school: "", group: [1, 1], big: false, speed: [20, 32], weight: 5 }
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
    dimCol = scaleColor(&HFFFFFFFF, lf)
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
            col = lerpColor(bk.tint, &H000000FF, 1.0 - lf)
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
        if not isLive and (ctx.liveOrder.count() > 0 or c.school <> "") then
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
    ctx.liveOrder.push(key)
    set = ctx.artSets[key]
    if set <> invalid then set.live = true
    while ctx.liveOrder.count() > maxLiveSpecies()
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
    room = maxFish() - ctx.fish.count()
    if n > room then n = room
    if n < 1 then return
    dir = 1
    if Rnd(2) = 1 then dir = -1
    ' a group shares heading, depth and roughly a cruise speed
    sc = ctx.scale
    cruise0 = (cat.speed[0] + Rnd(0) * (cat.speed[1] - cat.speed[0])) * sc * bk.speed
    yMin = ctx.H * 0.06
    yMax = ctx.H * 0.84 - h
    if yMax < yMin then yMax = yMin
    y0 = yMin + Rnd(0) * (yMax - yMin)
    if atEdge then
        if dir = 1 then
            x0 = (-w - 10) * 1.0
        else
            x0 = (ctx.W + 10) * 1.0
        end if
    else
        x0 = Rnd(ctx.W - w) * 1.0
    end if
    cohesion = 0.0
    if cat.school = "tight" then cohesion = 1.0
    if cat.school = "loose" then cohesion = 0.35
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
            big: cat.big,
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
            sprite: invalid
        }
        if dir = 1 then
            reg = art.right[0]
        else
            reg = art.left[0]
        end if
        f.sprite = ctx.compositor.NewSprite(int(f.x), int(f.y), reg, bk.z + Rnd(6) - 1)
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

' Tight schools (anthias) hold together; loose ones (tangs) only drift
' together (cohesion 0.35).
sub schoolSteer(ctx as object, f as object, schools as object, dt as float)
    s = schools[f.schoolKey]
    scale = ctx.scale
    if s <> invalid and s.n > 1 then
        ' cohesion + alignment
        c = f.cohesion
        f.vx = f.vx + ((s.cx - f.x) * 0.4 * c + (s.vx - f.vx) * 0.8 * c) * dt
        f.vy = f.vy + ((s.cy - f.y) * 0.4 * c + (s.vy - f.vy) * 0.8 * c) * dt
    end if
    ' separation
    minD = f.w * 0.7
    for each o in ctx.fish
        if o.id <> f.id and o.school and o.schoolKey = f.schoolKey then
            dx = f.x - o.x
            dy = f.y - o.y
            d2 = dx * dx + dy * dy
            if d2 > 1.0 and d2 < minD * minD then
                d = Sqr(d2)
                f.vx = f.vx + (dx / d) * 110 * scale * dt
                f.vy = f.vy + (dy / d) * 110 * scale * dt
            end if
        end if
    end for
    ' wander
    f.vx = f.vx + (Rnd(0) - 0.5) * 110 * scale * dt
    f.vy = f.vy + (Rnd(0) - 0.5) * 60 * scale * dt
    ' keep the cruise heading so the school keeps moving
    f.vx = f.vx + (f.dir * f.cruise - f.vx) * 0.3 * dt
    ' soft wall steering (vertical always; horizontal until leaving)
    margin = ctx.W * 0.06
    if not f.leaving then
        if f.x < margin and f.vx < 0 then f.vx = f.vx + 220 * scale * dt
        if f.x + f.w > ctx.W - margin and f.vx > 0 then f.vx = f.vx - 220 * scale * dt
    else
        f.vx = f.vx + f.dir * 260 * scale * dt
    end if
    if f.y < ctx.H * 0.05 and f.vy < 0 then f.vy = f.vy + 200 * scale * dt
    if f.y + f.h > ctx.H * 0.88 and f.vy > 0 then f.vy = f.vy - 200 * scale * dt
    ' clamp top speed
    maxV = f.cruise * 2.2
    v = Sqr(f.vx * f.vx + f.vy * f.vy)
    if v > maxV then
        f.vx = f.vx / v * maxV
        f.vy = f.vy / v * maxV
    end if
end sub

' Big fish (parrotfish) scatter nearby schooling fish at a similar depth.
sub scatterCheck(ctx as object)
    sc = ctx.scale
    for each big in ctx.fish
        if big.big and big.bucket <= 1 then
            bx = big.x + big.w * 0.5
            by = big.y + big.h * 0.5
            for each prey in ctx.fish
                if prey.school and Abs(prey.bucket - big.bucket) <= 1 then
                    dx = prey.x + prey.w * 0.5 - bx
                    dy = prey.y + prey.h * 0.5 - by
                    if Abs(dx) < 140 * sc and Abs(dy) < 95 * sc then
                        d = Sqr(dx * dx + dy * dy) + 1.0
                        prey.fleeX = prey.fleeX + (dx / d) * 200 * sc
                        prey.fleeY = prey.fleeY + (dy / d) * 150 * sc
                    end if
                end if
            end for
        end if
    end for
end sub

' ---------- seaweed (baked sway frames) ----------
'
' Each seaweed variant is pre-rendered once into a horizontal strip of
' seaweedFrames() sway poses; strands are sprites that step through the
' strip with SetRegion. Same sway math as the old per-frame DrawLine
' version: offset(k) = Sin(theta + k*0.45) * k * 2.2 * scale, with the
' strand's phase/speed folded into theta at runtime. Nothing is drawn into
' these bitmaps after startup (Roku OS 16: don't modify a bitmap that was
' drawn earlier in the same frame).

function seaweedFrames() as integer
    return 20
end function

' New (empty) seaweed variant: strip bitmap sized for its shape. Frames are
' filled by bakeSeaweedFrames so a rebake can be spread over several frames.
function newSeaweedVariant(segs as integer, segLen as float, baseColor as integer, scale as float, light as float) as object
    nf = seaweedFrames()
    rad = int(3 * scale)
    if rad < 1 then rad = 1
    amp = segs * 2.2 * scale
    fw = int(amp * 2) + rad * 2 + 6
    fh = int(segs * segLen) + rad + 4
    strip = CreateObject("roBitmap", { width: fw * nf, height: fh, AlphaEnable: true })
    strip.Clear(&H00000000)
    return {
        strip: strip, regions: [], fw: fw, fh: fh, rad: rad, scale: scale,
        segs: segs, segLen: segLen, baseColor: baseColor,
        color: scaleColor(baseColor, light), nextFrame: 0
    }
end function

' Bake up to count sway frames into v's strip. Returns true when complete.
function bakeSeaweedFrames(v as object, count as integer) as boolean
    nf = seaweedFrames()
    baseY = v.fh - 1.0
    fi = v.nextFrame
    last = fi + count - 1
    if last > nf - 1 then last = nf - 1
    while fi <= last
        theta = fi * 6.2832 / nf
        ox = fi * v.fw + v.fw / 2.0
        px = ox
        py = baseY
        for k = 1 to v.segs
            sway = Sin(theta + k * 0.45) * k * 2.2 * v.scale
            nx = ox + sway
            ny = baseY - k * v.segLen
            v.strip.DrawLine(int(px), int(py), int(nx), int(ny), v.color)
            v.strip.DrawLine(int(px) + 1, int(py), int(nx) + 1, int(ny), v.color)
            fillEllipse(v.strip, int(nx), int(ny), v.rad, v.rad, v.color)
            px = nx
            py = ny
        end for
        v.regions.push(CreateObject("roRegion", v.strip, fi * v.fw, 0, v.fw, v.fh))
        fi = fi + 1
    end while
    v.nextFrame = fi
    return fi >= nf
end function

function bakeSeaweedVariant(segs as integer, segLen as float, baseColor as integer, scale as float, light as float) as object
    v = newSeaweedVariant(segs, segLen, baseColor, scale, light)
    bakeSeaweedFrames(v, seaweedFrames())
    return v
end function

' Pick the sway frame for a strand at time nowS; only touches the sprite
' when the frame actually changes.
sub updateSeaweed(strands as object, variants as object, nowS as float)
    nf = seaweedFrames()
    for each st in strands
        v = (nowS * st.speed + st.phase) * nf / 6.2832
        idx = int(v) mod nf
        if idx < 0 then idx = idx + nf
        if idx <> st.frame then
            st.frame = idx
            st.sprite.SetRegion(variants[st.variant].regions[idx])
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
' Light/glow buckets re-skin fish, seaweed and particles one unit of
' work per frame, always into NEW bitmaps (Roku OS 16 rule).

' DEBUG override (default off). forceHour >= 0 pins the local hour
' (7 = dawn, 12 = day, 18.5 = sunset, 23 = night). hoursPerSecond > 0 runs an
' accelerated day starting at forceHour (or the real hour if forceHour < 0).
function dayCycleDebug() as object
    return { forceHour: -1.0, hoursPerSecond: 0.0 }
end function

function dayKeyframes() as object
    night = { name: "night", top: &H0C1236FF, mid: &H070B26FF, bot: &H020410FF, sand: 0.32, light: 0.6, glow: 1.0, sun: 0.0, sunCol: &HFFFFFFFF, moon: 0.12 }
    dawn = { name: "dawn", top: &HF4A28CFF, mid: &H5DB7C6FF, bot: &H0C3A63FF, sand: 0.8, light: 0.85, glow: 0.45, sun: 0.08, sunCol: &HFFD6B8FF, moon: 0.0 }
    noon = { name: "day", top: &H22B8DCFF, mid: &H0E72BCFF, bot: &H032A56FF, sand: 1.0, light: 1.0, glow: 0.0, sun: 0.11, sunCol: &HFFFFFFFF, moon: 0.0 }
    sunset = { name: "sunset", top: &HFF8A3DFF, mid: &HC4348CFF, bot: &H1C1250FF, sand: 0.68, light: 0.8, glow: 0.5, sun: 0.10, sunCol: &HFFB26EFF, moon: 0.0 }
    return [
        { h: 0.0, p: night }, { h: 5.25, p: night }, { h: 6.75, p: dawn }, { h: 7.25, p: dawn },
        { h: 8.5, p: noon }, { h: 16.75, p: noon }, { h: 18.25, p: sunset }, { h: 19.25, p: sunset },
        { h: 20.5, p: night }, { h: 24.0, p: night }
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
    if Abs(pa.sand - pb.sand) > 0.004 or Abs(pa.sun - pb.sun) > 0.002 or Abs(pa.moon - pb.moon) > 0.002 then return true
    return false
end function

function waterAt(pp as object, y as integer, bgH as integer) as integer
    t = y / (bgH * 1.0)
    if t < 0.5 then return lerpColor(pp.top, pp.mid, t * 2.0)
    return lerpColor(pp.mid, pp.bot, (t - 0.5) * 2.0)
end function

' Fixed scene layout shared by every re-render (rays and sand speckles don't
' jump between renders), sand speckles pre-sorted into render bands.
sub initBackgroundLayout(ctx as object)
    bgW = ctx.W
    bgH = ctx.H
    sc = ctx.scale
    ctx.bgBandH = 48
    ctx.bgBands = int((bgH + ctx.bgBandH - 1) / ctx.bgBandH)
    ctx.sandTop = int(bgH * 0.9)
    ctx.rays = []
    for i = 1 to 4
        ctx.rays.push({ bx: Rnd(bgW) * 1.0, bw: (30 + Rnd(70)) * sc, lean: (Rnd(0) - 0.5) * bgW * 0.15, k: 0.6 + Rnd(0) * 0.6 })
    end for
    ctx.moonRay = { bx: bgW * 0.62, bw: 150 * sc, lean: -bgW * 0.12, k: 1.0 }
    bands = []
    for i = 1 to ctx.bgBands
        bands.push([])
    end for
    for i = 1 to 500
        sx = Rnd(bgW) - 1
        sy = ctx.sandTop + Rnd(bgH - ctx.sandTop) - 3
        c = &HD9C49AFF
        if Rnd(2) = 1 then c = &H8A6F46FF
        bands[int(sy / ctx.bgBandH)].push({ x: sx, y: sy, c: c })
    end for
    ctx.sandSpecks = bands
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
    sandTop = ctx.sandTop
    y = y0
    while y < y1 and y < sandTop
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
    if pp.moon > 0.004 then drawRayBand(bm, ctx.moonRay, pp, pp.moon, &HD8E4FFFF, y0, y1, 0.86, bgW, bgH)
    ys = y0
    if ys < sandTop then ys = sandTop
    for yy = ys to y1 - 1
        t = (yy - sandTop) / ((bgH - sandTop) * 1.0)
        bm.DrawRect(0, yy, bgW, 1, scaleColor(rgb(int(168 - 40 * t), int(145 - 35 * t), int(100 - 25 * t)), pp.sand))
    end for
    for each sp in ctx.sandSpecks[band]
        bm.DrawRect(sp.x, sp.y, 2, 2, scaleColor(sp.c, pp.sand))
    end for
end sub

' Recompute the target look (every dayInterval seconds) and queue work.
sub dayTick(ctx as object, nowS as float)
    pp = dayParams(ctx.dayKeys, localHour(ctx, nowS))
    ctx.dayNow = pp
    if ctx.bgJob = invalid and bgParamsDiffer(pp, ctx.bgParams) then ctx.bgJob = { pp: pp, band: 0 }
    lb = lightBucketFor(pp.light)
    if lb <> ctx.lightBucket then
        ctx.lightBucket = lb
        ctx.weedJob = 0
        ctx.weedNew = invalid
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
    if ctx.weedJob >= 0 then
        vi = ctx.weedJob
        if ctx.weedNew = invalid then
            ov = ctx.weedVariants[vi]
            ctx.weedNew = newSeaweedVariant(ov.segs, ov.segLen, ov.baseColor, ov.scale, lightFactor(ctx.lightBucket))
        end if
        if bakeSeaweedFrames(ctx.weedNew, 5) then
            ctx.weedVariants[vi] = ctx.weedNew
            ctx.weedNew = invalid
            for each st in ctx.strands
                if st.variant = vi then st.frame = -1
            end for
            ctx.weedJob = vi + 1
            if ctx.weedJob >= ctx.weedVariants.count() then ctx.weedJob = -1
        end if
        return
    end if
    if ctx.glowJob >= 0 then
        buildParticleKit(ctx)
        reskinParticles(ctx)
        ctx.glowJob = -1
        return
    end if
    artMaintenance(ctx)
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
    ' sprites: fish + bubbles + particles + 7 seaweed + clock (+ bg)
    spriteN = ctx.fish.count() + bubbleCount + ctx.plankton.count() + 8
    if not ctx.bgDirect then spriteN = spriteN + 1
    line = line + " sprites=" + stri(spriteN).trim()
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
    line = "[aquarium] v0.7.0 start screen=" + stri(sw).trim() + "x" + stri(sh).trim()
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
        fish: [], bubbles: [], bubRegions: [], nextId: 0, schools: {},
        catalog: fishCatalog(), buckets: depthBuckets(), artSets: {}, liveOrder: [],
        artQueue: [], artJob: invalid, lastSpawnKey: "", artBuilds: 0, artDrops: 0, artBitmaps: 0, artPeakBytes: 0,
        bgDirect: bgDirect, fps: 0.0,
        speckDim: [], speckBright: [], particleOn: 0.0, particleOff: 0.0, plankton: [], glowBitmaps: 0,
        devInfo: CreateObject("roDeviceInfo"), memMon: CreateObject("roAppMemoryMonitor"),
        dayDbg: dayCycleDebug(), dayKeys: dayKeyframes(), dayDT: CreateObject("roDateTime"),
        dayNow: invalid, bgParams: invalid, bgJob: invalid, bgRenders: 0, bgSprite: invalid,
        lightBucket: 0, glowLevel: 0, weedJob: -1, weedNew: invalid, glowJob: -1,
        weedVariants: [], strands: []
    }
    ' ---- day/night: initial look, then two full-size background buffers ----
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
    spawnTimer = 4.0
    speciesTimer = speciesDelay()
    diagTimer = 0.0
    dayTimer = dayInterval

    ' ---- seaweed strands along the bottom ----
    ' 4 baked shape variants shared by 7 strands (each strand has its own
    ' position, phase and speed, so no two sway in sync).
    greens = [&H1F7A3DFF, &H27994BFF, &H1B6633FF]
    weedVariants = ctx.weedVariants
    for i = 1 to 4
        weedVariants.push(bakeSeaweedVariant(5 + Rnd(5), (14 + Rnd(12)) * scale, greens[Rnd(3) - 1], scale, lightFactor(ctx.lightBucket)))
    end for
    strands = ctx.strands
    for i = 0 to 6
        vi = i mod 4
        wv = weedVariants[vi]
        sx = (Rnd(int(W * 0.86)) + int(W * 0.07)) * 1.0
        strands.push({
            phase: Rnd(0) * 6.2832,
            speed: 0.5 + Rnd(0) * 0.5,
            variant: vi,
            frame: 0,
            sprite: compositor.NewSprite(int(sx - wv.fw / 2.0), H - wv.fh, wv.regions[0], 50)
        })
    end for

    ' ---- clock (anti-burn-in: wanders every minute) ----
    font = CreateObject("roFontRegistry").GetDefaultFont(int(26 * scale), false, false)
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
        if spawnTimer <= 0 and ctx.fish.count() < maxFish() then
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
            addSpecies(ctx)
            speciesTimer = speciesDelay()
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
        scatterCheck(ctx)

        for i = ctx.fish.count() - 1 to 0 step -1
            f = ctx.fish[i]
            f.age = f.age + dt
            if f.age > f.maxAge then f.leaving = true

            if f.school then
                schoolSteer(ctx, f, schools, dt)
                decay = 4 * dt
                if decay > 1 then decay = 1
                f.fleeX = f.fleeX * (1 - decay)
                f.fleeY = f.fleeY * (1 - decay)
                mvx = f.vx + f.fleeX
                f.x = f.x + mvx * dt
                f.y = f.y + (f.vy + f.fleeY) * dt
                if mvx < -5 then f.dir = -1
                if mvx > 5 then f.dir = 1
                spd = Abs(mvx)
                fy = f.y + Sin(nowS * f.wobFreq + f.phase) * f.wobAmp * 0.4
            else
                if not f.leaving and Rnd(0) < dt * 0.03 then f.dir = -f.dir
                f.x = f.x + f.dir * f.speed * dt
                spd = f.speed
                fy = f.baseY + Sin(nowS * f.wobFreq + f.phase) * f.wobAmp
            end if

            ' swim cycle: frame rate follows swim speed; SetRegion only when
            ' the frame or heading changes (regions are prebuilt, no allocs)
            f.animPh = f.animPh + dt * nFrames * (0.6 + spd * f.animK)
            while f.animPh >= nFrames
                f.animPh = f.animPh - nFrames
            end while
            fi = int(f.animPh)
            fk = (fi + 1) * f.dir
            if fk <> f.frame then
                f.frame = fk
                bkArt = f.art.buckets[f.bucket]
                if f.dir = 1 then
                    f.sprite.SetRegion(bkArt.right[fi])
                else
                    f.sprite.SetRegion(bkArt.left[fi])
                end if
            end if

            ' occasionally blow a bubble from the mouth
            if Rnd(0) < dt * 0.04 then
                if f.dir = 1 then
                    mx = f.x + f.w * 0.95
                else
                    mx = f.x + f.w * 0.05
                end if
                spawnBubble(ctx, mx, fy + f.h * 0.45, Rnd(3) - 1)
            end if

            gone = false
            if f.dir = 1 and f.x > W + 10 then gone = true
            if f.dir = -1 and f.x < -f.w - 10 then gone = true
            ' a schooler that drifted back the wrong way after leaving
            if f.leaving and (f.x > W + f.w * 2 or f.x < -f.w * 3) then gone = true
            if gone then
                f.sprite.Remove()
                f.sprite = invalid
                releaseArt(ctx, f.art)
                f.art = invalid
                ctx.fish.delete(i)
            else
                f.sprite.MoveTo(int(f.x), int(fy))
            end if
        end for

        for each b in ctx.bubbles
            b.y = b.y - b.rise * dt
            b.wob = b.wob + dt * 3
            if b.y < -10 then
                b.y = H + 10
                b.x = Rnd(W) * 1.0
            end if
            b.sprite.MoveTo(int(b.x + Sin(b.wob) * 6 * scale), int(b.y))
        end for

        updateSeaweed(ctx.strands, ctx.weedVariants, nowS)
        updatePlankton(ctx, nowS, dt)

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
            clockBm.DrawText(clockStr, 4, 2, &HFFFFFFB0, font)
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
        if frameMs < 30 then sleep(30 - frameMs)
    end while
end sub
