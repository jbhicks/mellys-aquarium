' Aquarium screensaver - procedural 2D reef tank using roScreen/roCompositor.
' Hawaiian reef edition (v0.18.0): pre-rendered reef fish, reef scenery,
' a cleaning station and feeding, territory and hiding, a rare-visitor
' system (currently idling - see visitorCatalog), schooling, scatter, and
' bubble blowing. Runs as both the screensaver entry point and the channel
' UI for preview.

sub RunScreenSaver()
    if libBaseUrl() <> "" then libSpikeRun(libDevTransport())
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
            if x1 >= x0 then target.DrawRect(x0, yy, x1 - x0 + 1, 1, color)
        end if
    end for
end sub

' REEF-04 bubble art, studio law (docs/stories/reef-and-water.md, "Bubbles and
' particles"): clear centre, thin rim ring, asymmetric off-centre highlight.
' Painted into a fresh (all-alpha-zero) bitmap once per size per light bucket -
' the interior is never filled, so water reads through the bubble. Day keeps
' the exact bright rim/glint constants; twilight warms/softens; night dims
' softly into moonlit blue-silver so bubbles never read as stark white rings.
sub paintBubbleBm(bm as object, r as integer, lightBucket = 0 as integer, warm = false as boolean)
    cx = r + 1
    cy = r + 1
    ' thin rim band: 1px at small radii, 2px at the largest (r \ 8)
    t = 1 + (r \ 8)
    rim = &HCFE8FF9E
    glint = &HFFFFFFCC
    if lightBucket = 1 then
        if warm then
            rim = &HEED4BA84
            glint = &HFFF2E0AE
        else
            rim = &HA8C2DC7A
            glint = &HD8E8F4A4
        end if
    else if lightBucket >= 2 then
        rim = &H4C6A9854
        glint = &H7492C272
    end if
    inR = r - t
    for dy = -r to r
        tt = dy / (r * 1.0)
        outW = int(r * Sqr(1.0 - tt * tt))
        inW = -1
        if dy * dy <= inR * inR then
            t2 = dy / (inR * 1.0)
            inW = int(inR * Sqr(1.0 - t2 * t2))
        end if
        yy = cy + dy
        if inW < 0 then
            bm.DrawRect(cx - outW, yy, outW * 2 + 1, 1, rim)
        else
            if outW > inW then
                lw = outW - inW
                bm.DrawRect(cx - outW, yy, lw, 1, rim)
                bm.DrawRect(cx + inW + 1, yy, lw, 1, rim)
            end if
        end if
    end for
    ' specular glint sitting on the upper-left of the rim (asymmetric, and
    ' far enough off-centre that the geometric centre stays clear)
    hcx = cx - int((r - t / 2.0) * 0.7071)
    hcy = cy - int((r - t / 2.0) * 0.7071)
    hlR = 1 + (t \ 2)
    fillEllipse(bm, hcx, hcy, hlR, hlR, glint)
end sub

' Build fresh 3-size bubble bitmaps (<2 KiB total) for the active light bucket
' and repoint all live bubble sprites (Roku OS 16 new-bitmap rule).
sub buildBubbleKit(ctx as object)
    lb = 0
    if ctx.DoesExist("lightBucket") and ctx.lightBucket <> invalid then lb = ctx.lightBucket
    wt = isWarmTwilight(ctx)
    regs = []
    for i = 0 to 2
        r = int((2 + i * 2) * ctx.scale)
        if r < 2 then r = 2
        bm = CreateObject("roBitmap", { width: r * 2 + 2, height: r * 2 + 2, AlphaEnable: true })
        bm.Clear(0)
        paintBubbleBm(bm, r, lb, wt)
        regs.push({ reg: CreateObject("roRegion", bm, 0, 0, r * 2 + 2, r * 2 + 2) })
    end for
    ctx.bubRegions = regs
    ctx.bubLight = lb
    ctx.bubWarm = wt
    if ctx.bubbles <> invalid then
        for each b in ctx.bubbles
            if b.sprite <> invalid then
                sz = b.size
                if sz = invalid or sz < 0 then sz = 0
                if sz > 2 then sz = 2
                b.sprite.SetRegion(ctx.bubRegions[sz].reg)
            end if
        end for
    end if
end sub

function bubbleMaintenance(ctx as object) as boolean
    if not ctx.DoesExist("bubLight") then return false
    wt = isWarmTwilight(ctx)
    if ctx.bubLight <> ctx.lightBucket or ctx.bubWarm <> wt then
        buildBubbleKit(ctx)
        return true
    end if
    return false
end function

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

' ---------- art sets ----------

function bitmapBytes(bm as object) as integer
    return bm.GetWidth() * bm.GetHeight() * 4
end function

' Copy src into a new bitmap with a modulate color (dimming / tint).
' Disable AlphaEnable during the copy so Roku OS 16 writes modulated straight-alpha
' pixels directly instead of premultiplying semi-transparent edges against black
' (which roCompositor would then multiply by alpha a second time -> dark seam/halo).
function modulatedCopy(src as object, color as integer) as object
    bm = CreateObject("roBitmap", { width: src.GetWidth(), height: src.GetHeight(), AlphaEnable: true })
    ' alloc fails when bitmap memory is exhausted (3830R dusk art rebuild,
    ' v0.25.27 froze at the debugger for exactly this) - report, never crash
    if bm = invalid then return invalid
    bm.Clear(0)
    bm.SetAlphaEnable(false)
    bm.DrawObject(0, 0, src, color)
    bm.SetAlphaEnable(true)
    return bm
end function

' mirrorMode "load": mirror every frame of a right-facing sheet in place.
function mirrorSheet(src as object, frames as integer) as object
    sw = src.GetWidth()
    sh = src.GetHeight()
    fw = int(sw / frames)
    bm = CreateObject("roBitmap", { width: sw, height: sh, AlphaEnable: true })
    if bm = invalid then return invalid
    bm.Clear(0)
    bm.SetAlphaEnable(false)
    for x = 0 to fw * frames - 1
        col = CreateObject("roRegion", src, x, 0, 1, sh)
        fi = int(x / fw)
        bm.DrawObject(fi * fw + fw - 1 - (x - fi * fw), 0, col)
    end for
    bm.SetAlphaEnable(true)
    return bm
end function

' Scaled, tinted copy of a sheet; each frame is scaled into its own slot.
function scaledSheet(src as object, frames as integer, fw as integer, fh as integer, bw as integer, bh as integer, color as integer) as object
    bm = CreateObject("roBitmap", { width: bw * frames, height: bh, AlphaEnable: true })
    if bm = invalid then return invalid
    bm.Clear(0)
    bm.SetAlphaEnable(false)
    sx = bw / (fw * 1.0)
    sy = bh / (fh * 1.0)
    for i = 0 to frames - 1
        reg = CreateObject("roRegion", src, i * fw, 0, fw, fh)
        ' FISH-MOVE-07: default ScaleMode 0 (nearest-neighbour) stair-steps the
        ' 0.76x/0.54x mid/far bucket downscales at load. Bilinear keeps the
        ' silhouettes smooth; output size/format unchanged.
        reg.SetScaleMode(1)
        bm.DrawScaledObject(i * bw, 0, sx, sy, reg, color)
    end for
    bm.SetAlphaEnable(true)
    return bm
end function

' Extract selected cell indices from src into a scaled, tinted horizontal sheet.
function extractScaledCells(src as object, cells as object, fw as integer, fh as integer, bw as integer, bh as integer, color as integer) as object
    nc = cells.count()
    bm = CreateObject("roBitmap", { width: bw * nc, height: bh, AlphaEnable: true })
    if bm = invalid then return invalid
    bm.Clear(0)
    bm.SetAlphaEnable(false)
    sx = bw / (fw * 1.0)
    sy = bh / (fh * 1.0)
    for i = 0 to nc - 1
        ci = cells[i]
        reg = CreateObject("roRegion", src, ci * fw, 0, fw, fh)
        reg.SetScaleMode(1)
        bm.DrawScaledObject(i * bw, 0, sx, sy, reg, color)
    end for
    bm.SetAlphaEnable(true)
    return bm
end function

function frameRegions(bm as object, frames as integer, bw as integer, bh as integer) as object
    regs = []
    for i = 0 to frames - 1
        regs.push(CreateObject("roRegion", bm, i * bw, 0, bw, bh))
    end for
    return regs
end function

' Table lookup for the generated fish_art_table.brs: a data-only AA literal;
' DoesExist + index works on real Roku and brs-node alike (2-arg lookup does
' not). Returns the row {fw,fh} or invalid for a missing stem (held out LOUD).
function fishArtRow(file as string) as dynamic
    t = fishArtTable()
    if t.DoesExist(file) then return t[file]
    return invalid
end function

' Start building an art set for catalog entry cat at the current light.
function newArtJob(ctx as object, cat as object, replaces as dynamic) as object
    return {
        cat: cat, light: ctx.lightBucket, warm: isWarmTwilight(ctx), step: 0, failed: false, replaces: replaces,
        rawR: invalid, rawL: invalid, fw: 0, fh: 0, sheets: [], bytes: 0
    }
end function

' Run one step of an art job. Returns true when the job is finished.
function artJobStep(ctx as object, job as object) as boolean
    nf = fishFrames()
    buckets = ctx.buckets
    lf = lightFactor(job.light)
    warm = (job.warm = true)
    dimCol = coolDim(&HFFFFFFFF, lf, warm)
    st = job.step
    job.step = st + 1
    if st = 0 then
        rPath = libResolveArtPath("images/fish/" + job.cat.file + "_r.png")
        if rPath <> "" then
            job.rawR = CreateObject("roBitmap", rPath)
        else
            job.rawR = invalid
        end if
        if job.rawR = invalid then
            print "[aquarium] fish art: FAILED to load "; job.cat.file; "_r.png"
            job.failed = true
            return true
        end if
        ' FISH-ART-01 slice 3 (GO 2026-11-20): cell facts come from the generated
        ' fish_art_table.brs, not from bitmap inference. The equality check keeps
        ' the table honest against the bytes actually loaded; a missing row holds
        ' the species out LOUD (one species short beats a mis-sized sprite).
        e = fishArtRow(job.cat.file)
        if e = invalid then
            print "[aquarium] fish art: NO TABLE ROW for "; job.cat.file; " - regenerating table? species held out"
            job.failed = true
            return true
        end if
        if e.fw * nf <> job.rawR.GetWidth() or e.fh <> job.rawR.GetHeight() then
            print "[aquarium] fish art: TABLE/BYTES CONFLICT "; job.cat.file; " table "; e.fw; "x"; e.fh; " bytes "; job.rawR.GetWidth(); "x"; job.rawR.GetHeight()
            job.failed = true
            return true
        end if
        job.fw = e.fw
        job.fh = e.fh
        ctx.artBitmaps = ctx.artBitmaps + 1
        return false
    else if st = 1 then
        if mirrorMode() = "load" then
            job.rawL = mirrorSheet(job.rawR, nf)
        else
            lPath = libResolveArtPath("images/fish/" + job.cat.file + "_l.png")
            if lPath <> "" then
                job.rawL = CreateObject("roBitmap", lPath)
            else
                job.rawL = invalid
            end if
            if job.rawL = invalid then
                print "[aquarium] fish art: no "; job.cat.file; "_l.png, mirroring at load"
                job.rawL = mirrorSheet(job.rawR, nf)
            end if
        end if
        if job.rawL = invalid then
            print "[aquarium] fish art: FAILED to mirror "; job.cat.file; " (no bitmap memory)"
            job.failed = true
            return true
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
                if bm = invalid then
                    print "[aquarium] fish art: FAILED to tint "; job.cat.file; " (no bitmap memory)"
                    job.failed = true
                    return true
                end if
                ctx.artBitmaps = ctx.artBitmaps + 1
            end if
            bw = job.fw
            bh = job.fh
        else
            bw = int(job.fw * bk.scale + 0.5)
            bh = int(job.fh * bk.scale + 0.5)
            col = coolDim(bk.tint, lf, warm)
            ' FA-LIFT-2: per-species fan lift, AFTER the depth-tint compose
            ' (liftedSheetColor is identity for every file but flame_angel).
            col = liftedSheetColor(col, job.cat.file)
            bm = scaledSheet(src, nf, job.fw, job.fh, bw, bh, col)
            if bm = invalid then
                print "[aquarium] fish art: FAILED to scale "; job.cat.file; " (no bitmap memory)"
                job.failed = true
                return true
            end if
            ctx.artBitmaps = ctx.artBitmaps + 1
        end if
        job.sheets.push({ bm: bm, w: bw, h: bh })
        job.bytes = job.bytes + bitmapBytes(bm)
        return false
    end if
    ' final step: regions, install
    set = {
        key: job.cat.file, cat: job.cat, light: job.light, warm: warm, refs: 0, live: true,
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

' Lazy turn tables (turn2 + legacy turn) counted in the fish-art budget;
' disjoint from artSets bytes (swim sheets only). KiB counters, bytes out.
function turnArtBytes(ctx as object) as integer
    return (ctx.turn2KiB + ctx.turnKiB) * 1024
end function

function fishArtBytes(ctx as object) as integer
    t = turnArtBytes(ctx) + ctx.bankKiB * 1024
    for each k in ctx.artSets
        t = t + ctx.artSets[k].bytes
    end for
    return t
end function

sub dropArtSet(ctx as object, key as string)
    if ctx.artSets.DoesExist(key) then
        ctx.artSets.Delete(key)
        ctx.artDrops = ctx.artDrops + 1
        ' artKey IS set.key IS cat.file (underscore form): the turn tables are
        ' keyed identically, so the same key evicts them here. Runs only once
        ' refs = 0 and the set is not live, so no fish holds turn regions.
        ' Invalid failure markers stay in place; only real tables are evicted.
        if ctx.turn2Art.DoesExist(key) and ctx.turn2Art[key] <> invalid then
            ta = ctx.turn2Art[key]
            ctx.turn2Art.Delete(key)
            ctx.turn2KiB = ctx.turn2KiB - ta.kib
            if ctx.turn2KiB < 0 then ctx.turn2KiB = 0
        end if
        if ctx.turnArt.DoesExist(key) and ctx.turnArt[key] <> invalid then
            ta = ctx.turnArt[key]
            ctx.turnArt.Delete(key)
            ctx.turnKiB = ctx.turnKiB - ta.kib
            if ctx.turnKiB < 0 then ctx.turnKiB = 0
        end if
        if ctx.bankArt.DoesExist(key) and ctx.bankArt[key] <> invalid then
            ta = ctx.bankArt[key]
            ctx.bankArt.Delete(key)
            ctx.bankKiB = ctx.bankKiB - ta.kib
            if ctx.bankKiB < 0 then ctx.bankKiB = 0
        end if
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
' At night, strongly weight nocturnal ("night: true") species and guarantee at
' least one nocturnal species in the opening roster when available so night
' startup never opens with nightfish=0.
sub addSpecies(ctx as object)
    cands = []
    noctCands = []
    totalW = 0
    noctW = 0
    isNight = (ctx.lightBucket = 2)
    hasLiveNoct = false
    if isNight then
        for each k in ctx.liveOrder
            s = ctx.artSets[k]
            if s <> invalid and s.cat <> invalid and s.cat.DoesExist("night") and s.cat.night = true then hasLiveNoct = true
        end for
        for each q in ctx.artQueue
            if q.cat <> invalid and q.cat.DoesExist("night") and q.cat.night = true then hasLiveNoct = true
        end for
    end if
    for each c in ctx.catalog
        isLive = false
        for each k in ctx.liveOrder
            if k = c.file then isLive = true
        end for
        for each q in ctx.artQueue
            if q.cat.file = c.file then isLive = true
        end for
        ' retired-but-still-draining species hold their set until the last fish
        ' leaves; waking them would rebuild a second copy while the old one is
        ' still counted against the art budget
        if not isLive and ctx.artSets.DoesExist(c.file) then isLive = true
        if speciesHeldOut(c.file) then isLive = true
        if not isLive and libResolveArtPath("images/fish/" + c.file + "_r.png") = "" then isLive = true
        if not isLive and (ctx.liveOrder.count() > 0 or c.school > 0) then
            w = c.weight
            isNoct = (c.DoesExist("night") and c.night = true)
            if isNight and isNoct then
                w = w * 6
                noctCands.push({ cat: c, w: w })
                noctW = noctW + w
            end if
            cands.push({ cat: c, w: w })
            totalW = totalW + w
        end if
    end for
    if cands.count() = 0 then return
    usePool = cands
    useTotal = totalW
    if isNight and not hasLiveNoct and noctCands.count() > 0 and (ctx.liveOrder.count() + ctx.artQueue.count() = 1) then
        usePool = noctCands
        useTotal = noctW
    end if
    r = Rnd(useTotal)
    pick = usePool[0].cat
    for each item in usePool
        r = r - item.w
        if r <= 0 then
            pick = item.cat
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
    ' Byte budget (artBudgetBytes): V-36 (human word 2026-11-29) - when over the
    ' trigger, retire the oldest species repeatedly until fish art is back at or
    ' below artRetireTargetBytes (floor of 4 live kept). The former "one gentle
    ' retirement per activation" let the soak witness fire at 41,564-54,793 KiB,
    ' peaking ABOVE the measured allocation-failure onset (51.0-52.3 MiB +
    ' transient, DECISION-LOG 2026-11-21). Retiring to target puts the worst
    ' peak plus <=6 MiB transients back under the wall with margin.
    enforceFishArtBudget(ctx)
end sub

' V-36 shared budget sweep: also run by light-rebuild job completion
' (job.replaces <> invalid) so replaced sets face the same trigger-to-target law.
sub enforceFishArtBudget(ctx as object)
    if fishArtBytes(ctx) > artBudgetBytes() then
        ' brs compilers reject the `do while` form (device OS 16.0.4 incident
        ' dc3c4ef; sim engine measured 2026-11-29) - plain loop-while idiom only.
        while true
            if fishArtBytes(ctx) <= artRetireTargetBytes() or ctx.liveOrder.count() <= 4 then exit while
            print "[aquarium] fish art: over budget "; int(fishArtBytes(ctx) / 1024); "KiB, retiring "; ctx.liveOrder[0]
            retireOldestSpecies(ctx)
        end while
    end if
end sub

' ROKU-05 lazy-sidecar budget coverage (human word 2026-12-24):
' turn2/turn/bank sheets load lazily outside art jobs and retired sets stay in
' ctx.artSets while their fish drain, so fishArtBytes can cross artBudgetBytes
' after all species are built with no job completion firing.
' Rate-limited to one pass per 1800 maintenance frames (~60 s at 30 fps) and runs
' only when idle (no artJob, empty artQueue). Drops idle non-live refs=0 cached
' sets first. If still over the trigger, retires at most one oldest species
' per pass (floor of 4 live). Art jobs stay untouched.
sub maintainFishArtBudget(ctx as object)
    if ctx.DoesExist("budgetFrameN") = false or ctx.budgetFrameN = invalid then ctx.budgetFrameN = 0
    ctx.budgetFrameN = ctx.budgetFrameN + 1
    if (ctx.budgetFrameN mod 1800) <> 0 then return
    if ctx.artJob <> invalid then return
    if ctx.artQueue <> invalid and ctx.artQueue.count() > 0 then return
    if fishArtBytes(ctx) <= artBudgetBytes() then return
    idleDrop = []
    for each k in ctx.artSets
        st = ctx.artSets[k]
        if st <> invalid and st.live = false and st.refs = 0 then idleDrop.push(k)
    end for
    for each dk in idleDrop
        dropArtSet(ctx, dk)
    end for
    if fishArtBytes(ctx) <= artBudgetBytes() then return
    if ctx.liveOrder.count() <= 4 then return
    oneKey = ctx.liveOrder[0]
    print "[aquarium] fish art: over budget "; int(fishArtBytes(ctx) / 1024); "KiB, retiring "; oneKey
    retireOldestSpecies(ctx)
end sub

' Synchronously run every queued job (startup only).
sub runArtQueue(ctx as object)
    while ctx.artQueue.count() > 0
        job = ctx.artQueue.shift()
        while not artJobStep(ctx, job)
        end while
        if not job.failed and job.replaces = invalid then activateSpecies(ctx, job.cat.file)
        if not job.failed and job.replaces <> invalid then enforceFishArtBudget(ctx)
    end while
end sub

' One art step per frame (called from dayMaintenance). Returns true if it
' did any work.
function artMaintenance(ctx as object) as boolean
    if ctx.artJob = invalid then
        if ctx.artQueue.count() > 0 then
            ctx.artJob = ctx.artQueue.shift()
        else
            wt = isWarmTwilight(ctx)
            for each k in ctx.artSets
                s = ctx.artSets[k]
                if s.light <> ctx.lightBucket or (s.DoesExist("warm") and s.warm <> wt) then
                    ctx.artJob = newArtJob(ctx, s.cat, k)
                    exit for
                end if
            end for
        end if
        if ctx.artJob = invalid then return false
        ' current light may have moved on since the job was queued
        ctx.artJob.light = ctx.lightBucket
        ctx.artJob.warm = isWarmTwilight(ctx)
    end if
    job = ctx.artJob
    if artJobStep(ctx, job) then
        ctx.artJob = invalid
        if not job.failed and job.replaces = invalid then activateSpecies(ctx, job.cat.file)
        if not job.failed and job.replaces <> invalid then enforceFishArtBudget(ctx)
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
        return { tints: [&H46F0C8FF, &H3CC8F0FF], size: 8, sizes: [3, 5, 8], dimA: 34, brightA: 175, core: 0.35, onRate: 0.10, offRate: 2.5 }
    else if level = 1 then
        return { tints: [&HEEF3F5FF, &HD8E2E8FF], size: 5, sizes: [2, 3, 5], dimA: 48, brightA: 70, core: 0.0, onRate: 0.0, offRate: 0.0 }
    end if
    return { tints: [&HF4F8FAFF, &HDCE6EBFF], size: 5, sizes: [2, 3, 5], dimA: 58, brightA: 80, core: 0.0, onRate: 0.0, offRate: 0.0 }
end function

' Bake the particle bitmaps (sizes x tints x dim/bright) for the current level.
sub buildParticleKit(ctx as object)
    look = particleLook(ctx.glowLevel)
    ctx.speckDim = []
    ctx.speckBright = []
    tints = look.tints.count()
    minSp = 2
    if ctx.glowLevel = 2 then minSp = 3
    fades = [0.6, 0.8, 1.0]
    for si = 0 to look.sizes.count() - 1
        spd = int(look.sizes[si] * ctx.scale)
        if spd < minSp then spd = minSp
        f = fades[si]
        da = int(look.dimA * f)
        if da < 8 then da = 8
        ba = int(look.brightA * f)
        for ti = 0 to tints - 1
            c = look.tints[ti]
            ' flat slot si * tints + ti: pushed sizes-major, tint-minor
            dimBm = makeGlowBitmap(spd, spd, c, da, 4, look.core * 0.5, false)
            ctx.speckDim.push(CreateObject("roRegion", dimBm, 0, 0, spd, spd))
            brt = makeGlowBitmap(spd, spd, c, ba, 4, look.core, false)
            ctx.speckBright.push(CreateObject("roRegion", brt, 0, 0, spd, spd))
        end for
    end for
    ctx.particleOn = look.onRate
    ctx.particleOff = look.offRate
    ctx.glowBitmaps = ctx.speckDim.count() + ctx.speckBright.count()
end sub

sub reskinParticles(ctx as object)
    for each pk in ctx.plankton
        pk.bright = false
        if ctx.particleOn <= 0 and pk.tint = 1 then pk.bright = true
        if pk.bright then
            pk.sprite.SetRegion(ctx.speckBright[pk.si * 2 + pk.tint])
        else
            pk.sprite.SetRegion(ctx.speckDim[pk.si * 2 + pk.tint])
        end if
    end for
end sub

' Fixed set of particles; sprites made once and re-skinned per level.
sub initPlankton(ctx as object, count as integer)
    ctx.plankton = []
    for i = 1 to count
        z = 4
        if Rnd(3) = 1 then z = 45
        si = Rnd(3) - 1
        ' layer law: far (z=4) keeps si 0..1, near (z=45) keeps si 1..2; roll again if wrong
        if z = 4 then
            while si > 1
                si = Rnd(3) - 1
            end while
        else
            while si < 1
                si = Rnd(3) - 1
            end while
        end if
        depthMul = 0.6
        if z = 45 then depthMul = 1.2
        vx = (2 + Rnd(0) * 6) * ctx.scale * depthMul
        if Rnd(2) = 1 then vx = -vx
        px = Rnd(ctx.W) * 1.0
        py = (Rnd(int(ctx.H * 0.8)) + int(ctx.H * 0.06)) * 1.0
        tint = Rnd(2) - 1
        ' particleLook() always has 2 tints: flat region index = si * 2 + tint
        ctx.plankton.push({
            x: px, baseY: py, vx: vx, vy: (2 + Rnd(0) * 5) * ctx.scale * depthMul,
            amp: (4 + Rnd(12)) * ctx.scale * depthMul,
            freq: 0.15 + Rnd(0) * 0.35, phase: Rnd(0) * 6.2832,
            tint: tint, si: si, bright: false,
            sprite: ctx.compositor.NewSprite(int(px), int(py), ctx.speckDim[si * 2 + tint], z)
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
                    p.sprite.SetRegion(ctx.speckDim[p.si * 2 + p.tint])
                end if
            else if Rnd(0) < onP then
                p.bright = true
                p.sprite.SetRegion(ctx.speckBright[p.si * 2 + p.tint])
            end if
        end if
        p.sprite.MoveTo(int(p.x), int(p.baseY + Sin(nowS * p.freq + p.phase) * p.amp))
    end for
end sub

' ---------- spawning & behavior ----------

' Pick a weighted random live art set (only sets whose species is live).
' When preferNoct is true, picks from live nocturnal species first if present.
function pickLiveSet(ctx as object, preferNoct = false as boolean) as dynamic
    totalW = 0
    isNight = (ctx.lightBucket = 2)
    if preferNoct then
        noctW = 0
        for each k in ctx.liveOrder
            s = ctx.artSets[k]
            if s <> invalid and s.cat <> invalid and s.cat.DoesExist("night") and s.cat.night = true then
                noctW = noctW + s.cat.weight
            end if
        end for
        if noctW > 0 then
            r = Rnd(noctW)
            for each k in ctx.liveOrder
                s = ctx.artSets[k]
                if s <> invalid and s.cat <> invalid and s.cat.DoesExist("night") and s.cat.night = true then
                    r = r - s.cat.weight
                    if r <= 0 then return s
                end if
            end for
        end if
    end if
    for each k in ctx.liveOrder
        s = ctx.artSets[k]
        if s <> invalid then
            w = s.cat.weight
            if isNight and s.cat.DoesExist("night") and s.cat.night = true then w = w * 2
            totalW = totalW + w
        end if
    end for
    if totalW = 0 then return invalid
    r = Rnd(totalW)
    for each k in ctx.liveOrder
        s = ctx.artSets[k]
        if s <> invalid then
            w = s.cat.weight
            if isNight and s.cat.DoesExist("night") and s.cat.night = true then w = w * 2
            r = r - w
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
    preferNoct = (not atEdge and ctx.lightBucket = 2 and ctx.fish.count() = 0)
    set = pickLiveSet(ctx, preferNoct)
    if set = invalid then return
    ' variety: reroll once if this is the same species as the last spawn
    if not preferNoct and set.key = ctx.lastSpawnKey then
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
    ' FISH-MOVE-08: the far band's +6% extension (above) can sink an idle far
    ' fish (z 8-13) below the top of the opaque mid_reef sprite (z 15), which
    ' swallows it mid-screen. Cap the far band's bottom just above the reef
    ' silhouette: the mid_reef scenery item's first-instance y (manifest space,
    ' same pixels as fish coords at 720p) minus the fish height, with a small
    ' margin so the belly still grazes the rock line. Read from the loaded
    ' scene, never hardcoded; no manifest means no cap. Hide tasks (z 13)
    ' steer below the reef on purpose and are untouched by the band.
    if b = 2 and ctx.sceneItems <> invalid then
        reefTop = invalid
        for each it in ctx.sceneItems
            if it.name = "mid_reef" then
                if it.insts.count() > 0 then reefTop = it.insts[0].y
                exit for
            end if
        end for
        if reefTop <> invalid then
            cap = reefTop - h + sc * 2
            if cap < bandB then
                bandB = cap
                ' keep the width invariant without letting it lift the cap back
                if bandB < bandT + 10 then bandT = bandB - 10
            end if
        end if
    end if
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
        spdVar = 0.92 + Rnd(0) * 0.16
        cruise = cruise0 * spdVar
        if atEdge then
            fx = x0 - dir * i * w * (1.05 + Rnd(0) * 0.55)
        else
            fx = x0 + (i - (n - 1) * 0.5) * w * 1.15 + (Rnd(0) - 0.5) * w * 0.70
        end if
        fy = y0 + ((i mod 3) - 1) * h * 0.92 + (Rnd(0) - 0.5) * h * 0.75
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
            spdVar: spdVar, spdFreq: 0.52 + Rnd(0) * 0.20,
            dashT: 0.0, dashCD: 6.0 + Rnd(0) * 14.0, target: invalid,
            feed: feedKind(cat), terr: catTerr(cat), terrCD: 5.0 + Rnd(0) * 10.0, task: invalid, calm: false, cleanCD: Rnd(0) * 20.0, grazeCD: 5.0 + Rnd(0) * 25.0, pickCD: Rnd(0) * 3.0, ttx: 0.0, tty: 0.0, tkr: 0.0,
            face: dir, flipT: 0.0, seen: false, cx: 0.0, cy: 0.0, turnT: 0.0, turnArt: invalid,
            turn2: invalid,
            pyaw: invalid,
            bank: invalid,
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
    sz = sizeIdx
    if sz < 0 then sz = 0
    if sz > 2 then sz = 2
    t = ctx.bubRegions[sz]
    ' Natural size-proportional buoyancy: larger bubbles rise faster
    rise = (15.0 + sz * 12.0 + Rnd(14)) * ctx.scale
    ' Sinusoidal lateral wobble: micro-bubbles flutter with wider/faster wobble
    wobFreq = 3.8 - sz * 0.7
    wobAmp = (6.0 - sz * 1.6) * ctx.scale
    ph = Rnd(0) * 6.2832
    b = {
        x: x,
        y: y,
        size: sz,
        rise: rise,
        ph: ph,
        wob: ph,
        wobFreq: wobFreq,
        wobAmp: wobAmp,
        sprite: ctx.compositor.NewSprite(int(x), int(y), t.reg, 40)
    }
    ctx.bubbles.push(b)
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
    ' 2026-11-19 turn2 fleet arc (DECISION-LOG [A]): arc feel by body class,
    ' yellow-class 0.8/0.35 as the reviewed default. Small schoolers whip
    ' faster; deep-bodied large fish swing slower and flatter. Missing art
    ' (e.g. milletseed, direct-2d species) still falls back to the v1 flip.
    ' One-line ifs (house law): brs-node rejects BOTH `then _` and `or _`
    ' continuations in if conditions (measured compile crash 2026-11-19).
    if key = "anthias" then return { dur: 0.7, dip: 0.35 }
    if key = "green_chromis" then return { dur: 0.7, dip: 0.35 }
    if key = "hawaiian_sergeant" then return { dur: 0.7, dip: 0.35 }
    if key = "garibaldi_damselfish" then return { dur: 0.7, dip: 0.35 }
    if key = "cleaner_wrasse" then return { dur: 0.7, dip: 0.35 }
    if key = "parrotfish" then return { dur: 1.0, dip: 0.28 }
    if key = "queen_angelfish" then return { dur: 1.0, dip: 0.28 }
    if key = "humuhumu" then return { dur: 0.9, dip: 0.3 }
    if key = "moorish_idol" then return { dur: 0.9, dip: 0.3 }
    if key = "mandarin_fish" then return { dur: 0.9, dip: 0.3 }
    return { dur: 0.8, dip: 0.35 }
end function

' FA07-R3 CANDIDATE (2026-11-22, route 1 of APPROVALS row 20): per-species
' nose-yaw presentation cap for the turn2 cell set. The queen's f3/f4 cells
' (yaw 67.5/90) project its shared-island eyes into one fused cyclops mass at
' device scale - measured GEOMETRIC by FA07-R2, art cannot fix it by skin.
' Until the route-2 eye re-anchor ships, the runtime must not PRESENT those
' cells. Art bytes are untouched; the smoothstep/180-deg turn law is untouched
' (the flip still completes and the velocity stays art-synced); only the cell
' index drawn near the seam is clamped, so the mirror-side swap crosses on the
' 45-deg cell - both sheets' f2 are the same yaw by the per-cell mirror bake
' law, so the seam stays a side transition, not a half-turn.
' Data-driven like turn2MetaFor: moorish idol / raccoon butterfly are
' DELIBERATELY absent - their nose-on is photo-faithful, they stay uncapped.
' Value = max yaw degrees presented (cell = floor(cap/22.5)); -1 = uncapped.
' Re-armed 2026-11-29 for the faceless-sheet class (eye probe E2f NO-FACE + flame_angel ruling; hub cards EYE10).
' RETIRED 2026-11-27 (VERIFY-25 approve): queen_angelfish_v4 keeps the raw
' sculpt's own 3D UV/texture - the fused cyclops band is gone (head-on probe:
' two separate eyes, 545 px clean forehead gap, canyon 0.000), so the queen's
' cap line is removed and every species is uncapped. Mechanism stays for any
' future species that needs it.
function faceYawCapDeg(key as string) as dynamic
    if key = "flame_angel" then return 67.5
    if key = "clown_wrasse" then return 45.0
    if key = "hawaiian_sergeant" then return 45.0
    if key = "milletseed_butterfly" then return 45.0
    if key = "pink_maomao" then return 45.0
    if key = "pyramid_butterfly" then return 45.0
    if key = "spotfin" then return 45.0
    return -1.0
end function

' Candidate flag (house debug-function convention, cf. dayCycleDebug): the cap
' is inert until enabled, so the sim A/Bs exact PRE vs CAPPED bytes. cellLog
' prints every turn2 cell the runtime actually presents (witness/debug only -
' default off, per the forceHour print-hygiene lesson).
' PROMOTED 2026-11-22 (FA07-R3): enabled=true after the full witness - 511
' capped flips with zero fused-cell presentations, flip completes on the
' 45-deg mirror seam, pacing PASS, zero engine errors (REPORT-R3.md; hub
' card fish-art07). Device deploy still needs the separate human word.
function yawCapCandidate() as object
    return { enabled: true, cellLog: false }
end function

' Highest turn2 cell index this fish may present (4 = the uncapped law).
' Called at arc/pose start only, never in the per-frame draw path.
function turnCapCell(ctx as object, key as string) as integer
    if not ctx.yawCap.enabled then return 4
    d = faceYawCapDeg(key)
    if d < 0 then return 4
    c = Int(d / 22.5 + 0.0001)
    if c > 4 then c = 4
    return c
end function

' Lazy 5-cell turn2 sheet pair, scaled & depth-tinted per bucket (so mid/far
' weaveTo arcs and the 0.72x cleaner wrasse never pop to untinted 1.0x near
' size). The _l sheet ships as the exact per-cell mirror; if missing we mirror
' at load. Pre-populated mock entries (without .lf) are returned untouched for
' deterministic sim laws. KiB accounting sums all built buckets per species so
' dropArtSet() refunds ctx.turn2KiB to exact zero.
function turn2ArtFor(ctx as object, key as string, bucket = 0 as integer, customScale = 0.0 as float) as dynamic
    if key = "" then return invalid
    lb = 0
    if ctx.DoesExist("lightBucket") then lb = ctx.lightBucket
    lf = lightFactor(lb)
    warm = isWarmTwilight(ctx)
    b = bucket
    if b < 0 then b = 0
    bKey = stri(b).trim()
    if customScale > 0.0 then bKey = bKey + "_" + stri(int(customScale * 100.0 + 0.5)).trim()
    entry = invalid
    if ctx.turn2Art.DoesExist(key) then
        cur = ctx.turn2Art[key]
        if cur = invalid then return invalid
        if not cur.DoesExist("lf") then return cur
        curWarm = false
        if cur.DoesExist("warm") then curWarm = (cur.warm = true)
        if cur.lf = lf and curWarm = warm then
            if cur.DoesExist("byBucket") then
                if cur.byBucket.DoesExist(bKey) then return cur.byBucket[bKey]
                entry = cur
            else if b = 0 and customScale <= 0.0 then
                return cur
            end if
        else
            if cur.DoesExist("kib") then
                ctx.turn2KiB = ctx.turn2KiB - cur.kib
                if ctx.turn2KiB < 0 then ctx.turn2KiB = 0
            end if
            ctx.turn2Art.Delete(key)
        end if
    end if
    rx = CreateObject("roRegex", " ", "_")
    fname = rx.ReplaceAll(key, "_")
    t2rPath = libResolveArtPath("images/fish/turn2_" + fname + "_r.png")
    rawR = invalid
    if t2rPath <> "" then rawR = CreateObject("roBitmap", t2rPath)
    if rawR = invalid then
        if entry = invalid then ctx.turn2Art[key] = invalid
        return invalid
    end if
    rawL = invalid
    if mirrorMode() <> "load" then
        t2lPath = libResolveArtPath("images/fish/turn2_" + fname + "_l.png")
        if t2lPath <> "" then rawL = CreateObject("roBitmap", t2lPath)
    end if
    if rawL = invalid then rawL = mirrorSheet(rawR, 5)
    if rawL = invalid then
        print "[turn2] art: no memory mirroring "; fname
        if entry = invalid then ctx.turn2Art[key] = invalid
        return invalid
    end if
    fw0 = int(rawR.GetWidth() / 5)
    fh0 = rawR.GetHeight()
    bkScale = 1.0
    bkTint = &HFFFFFFFF
    if customScale > 0.0 then
        bkScale = customScale
        if fname = "cleaner_wrasse" then
            bkTint = &HD0DEE8FF
        else if b > 0 and ctx.DoesExist("buckets") and ctx.buckets <> invalid and b < ctx.buckets.count() then
            bkTint = ctx.buckets[b].tint
        end if
    else if b > 0 and ctx.DoesExist("buckets") and ctx.buckets <> invalid and b < ctx.buckets.count() then
        bkScale = ctx.buckets[b].scale
        bkTint = ctx.buckets[b].tint
    end if
    col = coolDim(bkTint, lf, warm)
    if b > 0 then col = liftedSheetColor(col, fname)
    srcR = rawR
    srcL = rawL
    bw = fw0
    bh = fh0
    if Abs(bkScale - 1.0) > 0.005 then
        bw = int(fw0 * bkScale + 0.5)
        bh = int(fh0 * bkScale + 0.5)
        if bw < 1 then bw = 1
        if bh < 1 then bh = 1
        scR = scaledSheet(rawR, 5, fw0, fh0, bw, bh, col)
        scL = scaledSheet(rawL, 5, fw0, fh0, bw, bh, col)
        if scR <> invalid and scL <> invalid then
            srcR = scR
            srcL = scL
        else
            print "[turn2] art: scale alloc failed for "; fname; " b="; b
            return invalid
        end if
    else if col <> &HFFFFFFFF then
        dimR = modulatedCopy(rawR, col)
        dimL = modulatedCopy(rawL, col)
        if dimR <> invalid and dimL <> invalid then
            srcR = dimR
            srcL = dimL
        else
            print "[turn2] art: dim copy alloc failed for "; fname; " (using un-dimmed fallback)"
        end if
    end if
    tk = 2 * int(bitmapBytes(srcR) / 1024)
    ta = { fw: bw, fh: bh, lf: lf, warm: warm, right: frameRegions(srcR, 5, bw, bh), left: frameRegions(srcL, 5, bw, bh), bytes: 2 * bitmapBytes(srcR), kib: tk }
    if entry = invalid then
        entry = { lf: lf, warm: warm, kib: 0, byBucket: {} }
        ctx.turn2Art[key] = entry
    end if
    entry.byBucket[bKey] = ta
    entry.kib = entry.kib + tk
    ctx.turn2KiB = ctx.turn2KiB + tk
    if not releaseMode() then print "[turn2] art loaded "; fname; " b="; b; " cell "; bw; "x"; bh; " lf="; lf; " turn2KiB="; ctx.turn2KiB
    return ta
end function

' FM02-RT2 (S3): the bank's 2-cell pose sheet pair, LAZY PER SPECIES -
' the same pattern as turn2ArtFor (contract CONTRACT_GAP: a species with no
' bank sheet simply never engages, and the pyaw path below carries it).
' Cell law: /2 - the bank sheet ships as two native-size bank cells
' (cell 1 = climb-sign pose, cell 0 = dive-sign pose).
' The _l sheet ships as the exact per-cell mirror; if it is missing we mirror
' at load, which is the same byte law mirrorSheet implements.
function bankArtFor(ctx as object, key as string) as dynamic
    if key = "" then return invalid
    lb = 0
    if ctx.DoesExist("lightBucket") then lb = ctx.lightBucket
    lf = lightFactor(lb)
    warm = isWarmTwilight(ctx)
    if ctx.bankArt.DoesExist(key) then
        cur = ctx.bankArt[key]
        if cur = invalid then return invalid
        if not cur.DoesExist("lf") then return cur
        curWarm = false
        if cur.DoesExist("warm") then curWarm = (cur.warm = true)
        if cur.lf = lf and curWarm = warm then return cur
        if cur.DoesExist("kib") then
            ctx.bankKiB = ctx.bankKiB - cur.kib
            if ctx.bankKiB < 0 then ctx.bankKiB = 0
        end if
        ctx.bankArt.Delete(key)
    end if
    rx = CreateObject("roRegex", " ", "_")
    fname = rx.ReplaceAll(key, "_")
    bkrPath = libResolveArtPath("images/fish/bank_" + fname + "_r.png")
    rawR = invalid
    if bkrPath <> "" then rawR = CreateObject("roBitmap", bkrPath)
    ba = invalid
    if rawR <> invalid then
        rawL = invalid
        if mirrorMode() <> "load" then
            bklPath = libResolveArtPath("images/fish/bank_" + fname + "_l.png")
            if bklPath <> "" then rawL = CreateObject("roBitmap", bklPath)
        end if
        if rawL = invalid then rawL = mirrorSheet(rawR, 2)
        if rawL = invalid then
            print "[bank] art: no memory mirroring "; fname
            ctx.bankArt[key] = invalid
            return invalid
        end if
        srcR = rawR
        srcL = rawL
        if lf < 0.99 then
            dimCol = coolDim(&HFFFFFFFF, lf, warm)
            dimR = modulatedCopy(rawR, dimCol)
            dimL = modulatedCopy(rawL, dimCol)
            if dimR <> invalid and dimL <> invalid then
                srcR = dimR
                srcL = dimL
            else
                print "[bank] art: dim copy alloc failed for "; fname; " (using un-dimmed fallback)"
            end if
        end if
        fw = int(srcR.GetWidth() / 2)
        fh = srcR.GetHeight()
        ' Same charging law as turn2ArtFor: the mirrored LEFT sheet is
        ' generated from rawR after its bytes are charged, so 2*int(x/1024)
        ' is charged and ta.kib is refunded exactly in dropArtSet().
        tk = 2 * int(bitmapBytes(srcR) / 1024)
        ba = { fw: fw, fh: fh, lf: lf, warm: warm, right: frameRegions(srcR, 2, fw, fh), left: frameRegions(srcL, 2, fw, fh), bytes: 2 * bitmapBytes(srcR), kib: tk }
        ctx.bankKiB = ctx.bankKiB + tk
        if not releaseMode() then print "[bank] art loaded "; fname; " cell "; fw; "x"; fh; " lf="; lf; " bankKiB="; ctx.bankKiB
    end if
    ctx.bankArt[key] = ba
    return ba
end function

' Lazy per-species 3-cell turn sheet, scaled & depth-tinted per bucket so mid
' and far fish NEVER pop to native 1.0x near size or flash untinted during v1
' turns. Prefers exposure/size-matched turn2_<file>_{r,l}.png (cells 1,2,3
' clamped to turnCapCell) so stale legacy turn_*.png exposure/size mismatches
' are bypassed and Store builds get mid/far turns too; falls back to
' turn_<file>_r.png when turn2 is absent. Exact KiB tracking per species.
function turnArtFor(ctx as object, key as string, bucket = 0 as integer) as dynamic
    if key = "" then return invalid
    lb = 0
    if ctx.DoesExist("lightBucket") then lb = ctx.lightBucket
    lf = lightFactor(lb)
    warm = isWarmTwilight(ctx)
    b = bucket
    if b < 0 then b = 0
    bKey = stri(b).trim()
    entry = invalid
    if ctx.turnArt.DoesExist(key) then
        cur = ctx.turnArt[key]
        if cur = invalid then return invalid
        if not cur.DoesExist("lf") then return cur
        curWarm = false
        if cur.DoesExist("warm") then curWarm = (cur.warm = true)
        if cur.lf = lf and curWarm = warm then
            if cur.DoesExist("byBucket") then
                if cur.byBucket.DoesExist(bKey) then return cur.byBucket[bKey]
                entry = cur
            else if b = 0 then
                return cur
            end if
        else
            if cur.DoesExist("kib") then
                ctx.turnKiB = ctx.turnKiB - cur.kib
                if ctx.turnKiB < 0 then ctx.turnKiB = 0
            end if
            ctx.turnArt.Delete(key)
        end if
    end if
    rx = CreateObject("roRegex", " ", "_")
    fname = rx.ReplaceAll(key, "_")
    bkScale = 1.0
    bkTint = &HFFFFFFFF
    if b > 0 and ctx.DoesExist("buckets") and ctx.buckets <> invalid and b < ctx.buckets.count() then
        bkScale = ctx.buckets[b].scale
        bkTint = ctx.buckets[b].tint
    end if
    col = coolDim(bkTint, lf, warm)
    if b > 0 then col = liftedSheetColor(col, fname)
    rawR = invalid
    rawL = invalid
    srcFrames = 5
    cells = [1, 2, 3]
    t2rPath = libResolveArtPath("images/fish/turn2_" + fname + "_r.png")
    if t2rPath <> "" then rawR = CreateObject("roBitmap", t2rPath)
    if rawR <> invalid then
        cap = 4
        if ctx.DoesExist("yawCap") and ctx.yawCap <> invalid then cap = turnCapCell(ctx, key)
        c2 = 3
        if c2 > cap then c2 = cap
        c1 = 2
        if c1 > cap then c1 = cap
        cells = [1, c1, c2]
        if mirrorMode() <> "load" then
            t2lPath = libResolveArtPath("images/fish/turn2_" + fname + "_l.png")
            if t2lPath <> "" then rawL = CreateObject("roBitmap", t2lPath)
        end if
        if rawL = invalid then rawL = mirrorSheet(rawR, 5)
    else
        srcFrames = 3
        cells = [0, 1, 2]
        t1rPath = libResolveArtPath("images/fish/turn_" + fname + "_r.png")
        if t1rPath <> "" then rawR = CreateObject("roBitmap", t1rPath)
        if rawR <> invalid then rawL = mirrorSheet(rawR, 3)
    end if
    if rawR = invalid or rawL = invalid then
        if entry = invalid then ctx.turnArt[key] = invalid
        return invalid
    end if
    fw0 = int(rawR.GetWidth() / srcFrames)
    fh0 = rawR.GetHeight()
    bw = int(fw0 * bkScale + 0.5)
    bh = int(fh0 * bkScale + 0.5)
    if bw < 1 then bw = 1
    if bh < 1 then bh = 1
    bmR = extractScaledCells(rawR, cells, fw0, fh0, bw, bh, col)
    bmL = invalid
    if bmR <> invalid then bmL = extractScaledCells(rawL, cells, fw0, fh0, bw, bh, col)
    if bmR = invalid or bmL = invalid then return invalid
    right = frameRegions(bmR, 3, bw, bh)
    left = frameRegions(bmL, 3, bw, bh)
    tk = 2 * int(bitmapBytes(bmR) / 1024)
    ta = { fw: bw, fh: bh, lf: lf, warm: warm, right: right, left: left, bytes: 2 * bitmapBytes(bmR), kib: tk }
    if entry = invalid then
        entry = { lf: lf, warm: warm, kib: 0, byBucket: {} }
        ctx.turnArt[key] = entry
    end if
    entry.byBucket[bKey] = ta
    entry.kib = entry.kib + tk
    ctx.turnKiB = ctx.turnKiB + tk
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
    item.warm = isWarmTwilight(ctx)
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
                    fps: swayItemFps(sp, 0.0), pp: invalid, fpsScale: 1.0,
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
            if col <> &HFFFFFFFF then
                tinted = modulatedCopy(raw, col)
                if tinted <> invalid then bm = tinted
            end if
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
    ctx.swayPP = buildSwayPP(nf, loopMode)
    for each item in ctx.sceneItems
        if item.frames > 1 then
            item.pp = buildSwayPP(item.frames, loopMode)
            if item.fps = invalid or item.fps <= 0.0 then item.fps = ctx.swayFps
            if ctx.swayFps > 0.0 then item.fpsScale = item.fps / ctx.swayFps
        end if
    end for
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
sub buildShaftKit(ctx as object)
    raw = sceneBitmap("shafts.png")
    if raw = invalid then
        print "[aquarium] shafts: FAILED to load shafts.png"
        return
    end if
    lb = 0
    if ctx.DoesExist("lightBucket") and ctx.lightBucket <> invalid then lb = ctx.lightBucket
    wt = isWarmTwilight(ctx)
    bm = raw
    if lb = 1 and wt then
        tinted = modulatedCopy(raw, &HFFC48CFF)
        if tinted <> invalid then bm = tinted
    end if
    w = bm.GetWidth()
    n = int(w / ctx.shaftCellW)
    regs = []
    for i = 0 to n - 1
        regs.push(CreateObject("roRegion", bm, i * ctx.shaftCellW, 0, ctx.shaftCellW, ctx.shaftCellH))
    end for
    ctx.shaftRegs = regs
    ctx.shaftBytes = bitmapBytes(bm)
    ctx.shaftLight = lb
    ctx.shaftWarm = wt
    for each s in ctx.shafts
        if s.sprite <> invalid and s.lvl >= 0 and s.lvl < ctx.shaftRegs.count() then
            s.sprite.SetRegion(ctx.shaftRegs[s.lvl])
        end if
    end for
end sub

function shaftMaintenance(ctx as object) as boolean
    if not ctx.DoesExist("shaftLight") or ctx.shaftRegs = invalid or ctx.shaftRegs.count() = 0 then return false
    wt = isWarmTwilight(ctx)
    if ctx.shaftLight <> ctx.lightBucket or ctx.shaftWarm <> wt then
        buildShaftKit(ctx)
        return true
    end if
    return false
end function

sub initShafts(ctx as object)
    ctx.shaftRegs = []
    ctx.shaftBytes = 0
    ctx.shafts = []
    ctx.shaftLight = -1
    ctx.shaftWarm = false
    buildShaftKit(ctx)
    if ctx.shaftRegs.count() = 0 then return
    ctx.shaftT = 0.0
    ' Anchor-spaced lattice across the water column, each column with its own
    ' sway and breath rhythm: adjacent shafts stay separated (no 2x glare
    ' pileup) and fade in and out of step with one another.
    for i = 0 to 3
        x0 = ctx.W * (0.10 + i * 0.21) + (Rnd(0) - 0.5) * ctx.W * 0.05
        ctx.shafts.push({ x0: x0, x: x0, y: int(-ctx.H * 0.30), swayAmp: ctx.W * (0.042 + i * 0.004), freq: 0.08 + i * 0.019, ph: i * 1.6 + Rnd(0) * 1.2, bFreq: 0.16 + i * 0.025, bPh: i * 1.9 + Rnd(0) * 1.4, lvl: -1, sprite: invalid })
    end for
    print "[aquarium] shafts: "; ctx.shaftRegs.count(); " levels, "; ctx.shafts.count(); " drifting"
end sub

sub updateShafts(ctx as object, dt as float)
    if ctx.shaftRegs.count() = 0 then return
    ctx.shaftT = ctx.shaftT + dt
    ' bright in full sun, dim at twilight, gone at night
    baseLvl = 2
    if ctx.dayNow <> invalid then
        if ctx.dayNow.sun > 0.06 then
            baseLvl = 0
        else if ctx.dayNow.sun > 0.015 then
            baseLvl = 1
        end if
    end if
    nightLvl = ctx.shaftRegs.count() - 1
    for each s in ctx.shafts
        ' Gentle organic sway around the lattice anchor. y stays fixed so the
        ' sprite's top and bottom edges never cross into view.
        s.x = s.x0 + s.swayAmp * Sin(ctx.shaftT * s.freq + s.ph)
        breath = 0.5 + 0.5 * Sin(ctx.shaftT * s.bFreq + s.bPh)
        if baseLvl >= nightLvl then
            sLvl = nightLvl
        else if baseLvl = 0 then
            ' Day: 1-2 columns gently soften to dim while the rest stay
            ' bright, like the WebGL rig's living light.
            if breath < 0.34 and nightLvl >= 2 then sLvl = 1 else sLvl = 0
        else
            ' Twilight: breathing picks between the dim cell and off.
            if breath < 0.45 then sLvl = nightLvl else sLvl = 1
        end if
        if s.sprite = invalid then
            ' Sit at z=20: in front of midground reef/seagrass (z<=17), behind
            ' mid/near fish (z=22..35) so shafts never wash out foreground fish.
            s.sprite = ctx.compositor.NewSprite(int(s.x), int(s.y), ctx.shaftRegs[sLvl], 20)
        else
            s.sprite.MoveTo(int(s.x), int(s.y))
        end if
        if sLvl <> s.lvl then
            s.lvl = sLvl
            s.sprite.SetRegion(ctx.shaftRegs[sLvl])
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
    ctx.sandContour = [
        586, 586, 586, 624, 614, 586, 586, 586,
        578, 586, 586, 586, 586, 586, 586, 586,
        586, 586, 586, 586, 586, 586, 586, 586,
        586, 585, 582, 575, 572, 612, 610, 590
    ]
    print "[aquarium] shadows: "; ctx.shadowRegs.count(); " levels, big row="; ctx.shadowRegsBig.count()
end sub

' 32-entry contour profile of the sand floor and reef foot across 720p width (0..1280)
function sampleSandTop(ctx as object, x as float) as float
    contour = ctx.sandContour
    if contour = invalid or contour.count() < 32 then
        return ctx.H * 0.82
    end if
    sc = ctx.scale
    if sc <= 0.0 then sc = 1.0
    nx = x / sc
    if nx < 0.0 then
        nx = 0.0
    else if nx > 1280.0 then
        nx = 1280.0
    end if
    stepW = 41.29032258064516
    idx = int(nx / stepW)
    if idx < 0 then
        idx = 0
    else if idx > 30 then
        idx = 30
    end if
    frac = (nx - idx * stepW) / stepW
    y0 = contour[idx]
    y1 = contour[idx + 1]
    return (y0 + (y1 - y0) * frac) * sc
end function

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
    wt = isWarmTwilight(ctx)
    if item.light = ctx.lightBucket and (not item.DoesExist("warm") or item.warm = wt) and ctx.sceneRaw = invalid then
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
    if bm = invalid then
        print "[aquarium] scenery: FAILED to tint "; item.file; " (no bitmap memory)"
        ctx.sceneJob = ctx.sceneJob + 1
        return true
    end if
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
    ppDef = ctx.swayPP
    if ppDef = invalid then ppDef = []
    if ctx.swayLastS = invalid then ctx.swayLastS = nowS
    dt = nowS - ctx.swayLastS
    if dt < 0.0 or dt > 0.5 then dt = 0.016
    ctx.swayLastS = nowS
    if ctx.swayPhase = invalid then ctx.swayPhase = nowS * ctx.swayFps
    ' Organic reef swell: modulate sway playback with slow shared surge (forward-only)
    surge = 1.0 + 0.16 * Sin(nowS * 0.42)
    ctx.swayPhase = ctx.swayPhase + dt * ctx.swayFps * surge
    baseT = ctx.swayPhase
    for each item in ctx.sceneItems
        if item.frames > 1 and item.regs.count() > 0 then
            pp = item.pp
            if pp = invalid then pp = ppDef
            n = pp.count()
            if n > 0 then
                tt = baseT
                if item.fpsScale <> invalid and item.fpsScale <> 1.0 then tt = baseT * item.fpsScale
                for each inst in item.insts
                    idx = (int(tt * inst.rate + inst.ph) + inst.offset) mod n
                    fi = pp[idx]
                    if fi <> inst.frame then
                        inst.frame = fi
                        inst.sprite.SetRegion(item.regs[fi])
                    end if
                end for
            end if
        end if
    end for
end sub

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
    ' A saved zone overrides the manifest. An empty registry leaves zoneSet
    ' false, so Phoenix (or whatever aquarium_lat/lon say) still wins.
    s = loadAquariumSettings()
    if s <> invalid and s.zoneSet then
        loc.lat = s.lat
        loc.lon = s.lon
    end if
    return loc
end function

function acosDeg(x as float) as float
    if x >= 1.0 then return 0.0
    if x <= -1.0 then return 180.0
    return (1.5707963 - Atn(x / Sqr(1.0 - x * x))) * 57.29578
end function

function bgParamsDiffer(pa as object, pb as object) as boolean
    if pa.top <> pb.top or pa.mid <> pb.mid or pa.bot <> pb.bot or pa.sunCol <> pb.sunCol then return true
    if Abs(pa.sun - pb.sun) > 0.002 or Abs(pa.moon - pb.moon) > 0.002 then return true
    ' the baked reef/sand tint follows the light bucket
    if lightBucketFor(pa.light) <> lightBucketFor(pb.light) then return true
    return false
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
    ' Soft cosine-feathered underwater light shaft: 18 symmetric nested horizontal
    ' bands eliminate both hard polygon edges and Mach steps on daytime sun rays
    ' and the night moonlight beam (runs only during background band renders).
    maxY = int(bgH * depth)
    yy = y0
    if yy mod 2 = 1 then yy = yy + 1
    while yy < y1 and yy <= maxY
        t = yy / (bgH * 1.0)
        cx = ray.bx + ray.bw * 0.5 + (ray.lean - ray.bw * 0.2) * t
        halfW = (ray.bw * 0.5) * (1.0 - 0.35 * t) * 1.45
        if halfW > 2.0 then
            fade = 1.0 - yy / (maxY * 1.0)
            ' Smooth quadratic-ish vertical taper so shafts dissolve before the reef
            vFade = fade * Sqr(fade)
            baseK = strength * ray.k * vFade
            if baseK > 0.002 then
                wCol = waterAt(pp, yy, bgH)
                ' Outer to inner nested bands (smoothstep bell profile: zero edge -> core)
                for p = 0 to 17
                    frac = 1.0 - p / 18.0
                    bell = (p + 1) / 18.0
                    k = baseK * bell * bell * (3.0 - 2.0 * bell)
                    if k > 0.002 then
                        rx0 = int(cx - halfW * frac)
                        rx1 = int(cx + halfW * frac)
                        if rx0 < 0 then rx0 = 0
                        if rx1 > bgW then rx1 = bgW
                        if rx1 > rx0 then
                            bm.DrawRect(rx0, yy, rx1 - rx0, 2, lerpColor(wCol, col, k))
                        end if
                    end if
                end for
            end if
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
    ' Daytime sun light comes solely from the drifting shafts.png layer (z=20);
    ' static banded daytime pillars are retired. Night keeps its smooth
    ' cosine-feathered moonlight beam.
    if pp.moon > 0.004 then drawRayBand(bm, ctx.moonRay, pp, pp.moon, &HD0D4FFFF, y0, y1, 0.86, bgW, bgH)
    ' reef + sand floor (pre-rendered), tinted for the light bucket
    drawBakedScenery(ctx, bm, pp, y0, y1)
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
    ' REEF-05 item 6: the cleaner's home is derived from the built plate surface
    ' (source/reef_anchors.brs); the old hand value was 26 px stale.
    return reefAnchorStation()
end function

function cleanerTint(bucket as integer, warm = false as boolean) as integer
    ' same look as a mid-depth reef fish at this light (slightly toned down from raw neon)
    return coolDim(&HD0DEE8FF, lightFactor(bucket), warm)
end function

sub cleanerSkin(ctx as object)
    c = ctx.cleaner
    wt = isWarmTwilight(ctx)
    col = cleanerTint(ctx.lightBucket, wt)
    rawFw = c.rawFw
    if rawFw = invalid then rawFw = int(c.rawR.GetWidth() / c.nf)
    rawFh = c.rawFh
    if rawFh = invalid then rawFh = c.rawR.GetHeight()
    bR = scaledSheet(c.rawR, c.nf, rawFw, rawFh, c.fw, c.fh, col)
    bL = invalid
    if bR <> invalid then bL = scaledSheet(c.rawL, c.nf, rawFw, rawFh, c.fw, c.fh, col)
    if bR = invalid or bL = invalid then
        print "[aquarium] cleaner: FAILED to tint (no bitmap memory)"
        if c.right.count() = 0 then
            c.fw = rawFw
            c.fh = rawFh
            c.right = frameRegions(c.rawR, c.nf, rawFw, rawFh)
            c.left = frameRegions(c.rawL, c.nf, rawFw, rawFh)
            c.bytes = bitmapBytes(c.rawR) + bitmapBytes(c.rawL)
            c.frame = -99
        end if
        c.light = ctx.lightBucket
        c.warm = wt
        c.turnArt = invalid
        c.turnT = 0.0
        c.turnDkey = -1
        return
    end if
    c.right = frameRegions(bR, c.nf, c.fw, c.fh)
    c.left = frameRegions(bL, c.nf, c.fw, c.fh)
    c.bytes = bitmapBytes(c.rawR) + bitmapBytes(c.rawL) + bitmapBytes(bR) + bitmapBytes(bL)
    c.light = ctx.lightBucket
    c.warm = wt
    c.turnArt = invalid
    c.turnT = 0.0
    c.turnDkey = -1
    c.frame = -99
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

' Reusable visitor soft seabed shadow along the sand contour (zero per-frame allocations)
sub updateVisitorShadow(ctx as object)
    v = ctx.visit
    if v = invalid or v.state <> "pass" or ctx.lightBucket = 2 or ctx.shadowRegsBig = invalid or ctx.shadowRegsBig.count() = 0 then
        if ctx.visitShadow <> invalid then ctx.visitShadow.MoveTo(-999, -999)
        return
    end if

    sc = ctx.scale
    if sc <= 0.0 then sc = 1.0
    vxMid = v.x + v.w * 0.5
    vyMid = v.y + v.h * 0.5

    ' Gated: visitor must be on-screen horizontally and low enough to cast a readable shadow
    if vxMid < -50.0 or vxMid > ctx.W + 50.0 or vyMid <= 0.28 * ctx.H then
        if ctx.visitShadow <> invalid then ctx.visitShadow.MoveTo(-999, -999)
        return
    end if

    if ctx.visitShadow = invalid then
        ' Allocate at most one reusable compositor sprite reusing existing fish_shadow.png
        lvl = 3
        if ctx.shadowRegsBig.count() <= lvl then lvl = ctx.shadowRegsBig.count() - 1
        ctx.visitShadow = ctx.compositor.NewSprite(-999, -999, ctx.shadowRegsBig[lvl], 7)
    end if

    sy = sampleSandTop(ctx, vxMid)
    if v.bucket = 0 then
        sy = sy + 6.0 * sc
    else
        sy = sy - 6.0 * sc
    end if

    sw = ctx.shadowBigW
    sh = ctx.shadowBigH
    hAbove = sy - vyMid
    if hAbove < 0.0 then hAbove = 0.0

    ' Sun-hour skew direction matching fish shadows
    skew = 0.0
    if ctx.dayNow <> invalid then
        sd = (ctx.dayNow.hour - 12.0) / 6.0
        if sd > 1.0 then sd = 1.0
        if sd < -1.0 then sd = -1.0
        skew = 0.055 * hAbove * sd
        if skew > 0.18 * sw then skew = 0.18 * sw
        if skew < -0.18 * sw then skew = -0.18 * sw
    end if

    sx = int(vxMid - sw * 0.5 + skew)
    syPos = int(sy - sh * 0.5)
    ctx.visitShadow.MoveTo(sx, syPos)
end sub

' Everything the tank holds in art right now (for the peak).
function artTotalBytes(ctx as object) as integer
    return sceneBytes(ctx) + fishArtBytes(ctx) + artJobBytes(ctx) + octoBytes(ctx) + feedingBytes(ctx) + visitorBytes(ctx) + creatureBytes(ctx) + ctx.shadowBytes + ctx.shaftBytes
end function

' ---------- Phase 8: creature engine ----------

sub initCreatures(ctx as object)
    ctx.creatureCat = creatureCatalog()
    ctx.creatures = []
    ctx.creatureT = 0.0
    ctx.creaturePeak = 0
    ctx.creatureSites = loadCreatureSites(ctx)
    if ctx.creatureSites <> invalid then
        ' spawn a first colony after a short delay
        ctx.creatureT = 6.0 + Rnd(0) * 6.0
    end if
    print "[aquarium] creatures: catalog="; ctx.creatureCat.count()
end sub

' Generated burrow anchors (LIFE-RUNTIME-PARK ruling 6, 2026-11-23): the
' hand-listed hole table is DELETED, not kept as a fallback. It
' predates the current reef; measured against the shipped scenery bytes three
' of its five holes sat behind the foreground rock (x 180 hid 60.4% of the
' swaying body, x 1140 hid 99.8%). tools/fish-render/scenery/creature_anchors.py
' derives images/creatures/manifest.json from those same bytes and the
' check_all gate re-checks it after any scenery change. A missing manifest
' prints once here and leaves the fleet off (octopus-manifest precedent).
function loadCreatureSites(ctx as object) as object
    if not creaturesEnabled() then return invalid
    js = ReadAsciiFile("pkg:/images/creatures/manifest.json")
    man = invalid
    if js <> invalid and js <> "" then man = ParseJson(js)
    if man = invalid or not man.DoesExist("colonies") then
        print "[aquarium] creatures: no images/creatures/manifest.json - staying off"
        return invalid
    end if
    file = ctx.creatureCat[0].file
    out = []
    for each col in man.colonies
        if col.file = file then
            for each an in col.anchors
                out.Push({ x: an.x * 1.0, y: an.y * 1.0, facing: an.facing })
            end for
        end if
    end for
    if out.count() = 0 then
        print "[aquarium] creatures: manifest holds no anchors for "; file; " - staying off"
        return invalid
    end if
    return out
end function

function creatureBytes(ctx as object) as integer
    ' One shared art set per species (artSetForCreature), counted once: every
    ' sprite references its regions. The old per-creature count priced one sprite
    ' frame per animal, which both double-counted pixels held once and missed the
    ' rest of the sheet - 6 eels reported ~512 KiB against a 682 KiB shared set,
    ' while each spawn allocated a fresh ~569 KiB of raw+scaled bitmaps (the
    ' per-spawn load+rescale this replaces; worst case ~3.4 MiB of churn).
    t = 0
    for each k in ctx.creatureArt
        t = t + ctx.creatureArt[k].bytes
    end for
    return t
end function

' Creatures stay gated (LIFE-RUNTIME-PARK, 2026-11-23). The placeholder sheets
' that first closed this gate (e136245: every frame a flat rgb(205,165,97) sand
' plate; human verdict 2026-11-09 "absolutely awful") were replaced by the
' film-pipeline garden eel pair promoted in 655faf4, the runtime now spawns at
' generated anchors through a shared art set, and the sim witness flips this
' body to true ONLY in a staged /tmp copy. Flipping the shipped byte is a
' separate human decision; tools/check_all.py pins that it reads
' `return false`.
function creaturesEnabled() as boolean
    return false
end function

function artSetForCreature(ctx as object, cat as object) as object
    ' The shared-art-set law, built (LIFE-RUNTIME-PARK ruling: implement, do not
    ' delete): one scaled sheet per species AND per facing, built lazily on the
    ' first spawn, held for the session; every creature takes its regions from
    ' it. NOT stored in ctx.artSets - that container is walked by the fish art
    ' machinery (night rebuild jobs, liveCap, fishArtBytes) which would choke on
    ' a non-fish set - so creature sets live in ctx.creatureArt.
    key = cat.file
    if ctx.creatureArt.DoesExist(key) then
        s = ctx.creatureArt[key]
        if s <> invalid then return s
    end if
    nf = cat.frames
    ' creatures still live on the sand (near bucket depth); their art does not
    ' take the bucket's scale (see the 1:1 law in the loop below, LIFE-01).
    sheets = { r: invalid, l: invalid }
    dims = invalid
    for each k in ["r", "l"]
        raw = CreateObject("roBitmap", "pkg:/images/creatures/" + cat.file + "_" + k + ".png")
        if raw = invalid then
            print "[aquarium] creature: FAILED to load "; cat.file; "_"; k; ".png"
            return invalid
        end if
        fw0 = int(raw.GetWidth() / nf)
        fh0 = raw.GetHeight()
        ' LIFE-01: creature art is 1:1 with the shipped sheet. The near bucket's 1.22 is a
        ' FISH depth cue and even fish never get it as an upscale of authored art
        ' (see main.brs:239-241) - scaling a 71x206 sheet up 22% is blur, not size. It
        ' also cuts the shared creature set 682 KiB -> 457 KiB (468,032 B). Anchors were
        ' re-proven at 1.00 (4 hit / 0 MISS), so images/creatures/manifest.json is
        ' unchanged.
        bm = raw
        if dims = invalid then
            dims = { fw: fw0, fh: fh0 }
        else if fw0 <> dims.fw or fh0 <> dims.fh then
            print "[aquarium] creature: facing sheets disagree on size for "; cat.name
            return invalid
        end if
        sheets[k] = bm
    end for
    set = {
        cat: cat, nf: nf, fw: dims.fw, fh: dims.fh,
        sheetR: sheets["r"], sheetL: sheets["l"],
        right: frameRegions(sheets["r"], nf, dims.fw, dims.fh),
        left: frameRegions(sheets["l"], nf, dims.fw, dims.fh),
        bytes: dims.fw * dims.fh * nf * 4 * 2
    }
    ctx.creatureArt[key] = set
    print "[aquarium] creature art: built "; cat.name; " set="; int(set.bytes / 1024); "KiB"
    return set
end function

sub updateCreature(ctx as object, c as object, dt as float, nowS as float)
    if nowS < -1.0e9 then return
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

    ' Overhead startle duck: large near/mid fish (w >= 110*sc) or visitor passing overhead
    if not c.scared and cat.retractWhenScared then
        for each f in ctx.fish
            if f.bucket <> invalid and f.bucket <= 1 and f.w <> invalid and f.w >= 110.0 * sc then
                fxMid = f.x + f.w * 0.5
                fyMid = f.y + f.h * 0.5
                if f.cx <> invalid then fxMid = f.cx
                if f.cy <> invalid then fyMid = f.cy
                if Abs(fxMid - cx) <= 110.0 * sc and fyMid < cy then
                    c.scared = true
                    exit for
                end if
            end if
        end for
        if not c.scared and ctx.visit <> invalid then
            v = ctx.visit
            if v.state = "pass" and v.w <> invalid and v.h <> invalid then
                vxMid = v.x + v.w * 0.5
                vyMid = v.y + v.h * 0.5
                if Abs(vxMid - cx) <= 110.0 * sc and vyMid < cy then
                    c.scared = true
                end if
            end if
        end if
    end if

    ' Ruling 2a (LIFE-RUNTIME-PARK): garden eels are day animals - at night the
    ' colony retracts and stays down. No night inversion: the species that would
    ' own an empty burrow after dark (moray) is not in this catalog slice. The
    ' night law is the same one the fish behavior uses (ctx.lightBucket = 2).
    night = ctx.lightBucket = 2
    if night then
        if c.state <> "retracting" and c.state <> "hidden" then
            c.state = "retracting" : c.stateT = 0.0 : c.animPh = 0
        end if
    end if

    ' state machine
    if c.scared and c.state <> "retracting" and c.state <> "hidden" then
        c.state = "retracting" : c.stateT = 0.0
    end if

    if c.state = "peeking" then
        ' small head visible, gentle sway
        if c.stateT > c.peekT and not c.scared and not night then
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
        ' fully in hole, waiting to re-emerge (never into the dark)
        if c.stateT > c.hideT and not night then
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
    if ctx = invalid then return
    ' creatures draw via their sprites (already positioned by updateCreature)
    ' nothing to do here - sprites are drawn by compositor.DrawAll()
end sub

function octoBitmap(file as string) as dynamic
    return CreateObject("roBitmap", "pkg:/images/octopus/" + file)
end function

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

function useDirectBackground() as boolean
    return true
end function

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
        turnArt: {}, turn2Art: {}, turn2KiB: 0, turnKiB: 0, bankArt: {}, bankKiB: 0, yawCap: yawCapCandidate(), catalog: fishCatalog(), buckets: depthBuckets(), artSets: {}, liveOrder: [],
        artQueue: [], artJob: invalid, lastSpawnKey: "", artBuilds: 0, artDrops: 0, artBitmaps: 0, artPeakBytes: 0,
        bgDirect: bgDirect, fps: 0.0,
        speckDim: [], speckBright: [], particleOn: 0.0, particleOff: 0.0, plankton: [], glowBitmaps: 0,
        devInfo: CreateObject("roDeviceInfo"), memMon: CreateObject("roAppMemoryMonitor"), genMemLow: 0,
        dayDbg: dayCycleDebug(), dayKeys: invalid, sunDoy: -1, dayDT: CreateObject("roDateTime"),
        dayNow: invalid, bgParams: invalid, bgJob: invalid, bgRenders: 0, bgSprite: invalid,
        lightBucket: 0, warmTwilight: false, glowLevel: 0, weedJob: -1, weedNew: invalid, glowJob: -1,
        bubLight: -1, bubWarm: false, shaftLight: -1, shaftWarm: false,
        sceneBaked: [], sceneItems: [], sceneJob: -1, sceneRaw: invalid, sceneBuilds: 0, swayPP: [], swayFps: 3.5, octo: invalid,
        shadowRegs: [], shadowRegsBig: [], shadowCellW: 130, shadowCellH: 48, shadowBigW: 196, shadowBigH: 66, shadowLevels: 5, shadowBytes: 0, sandContour: [],
        shaftRegs: [], shaftCellW: 260, shaftCellH: 760, shaftBytes: 0, shafts: [],
        visit: invalid, visitShadow: invalid, visitCat: [], visitT: 0.0, visits: 0, visitPeak: 0, totalPeak: 0,
        cleaner: invalid, roam: invalid, spots: [], food: [], puffs: [], zones: [], hides: [], guards: 0, chaseOffs: 0, hidings: 0, foodT: 60.0, cleans: 0, grazes: 0, picks: 0, foodClouds: 0, excursions: 0, roamVisits: 0, roamExits: 0, cdbg: false, feedBytes: 0,
        creatures: [], creatureCat: [], creatureT: 0.0, creaturePeak: 0,
        creatureArt: {}, creatureSites: invalid,
    }
    ' Roku memory-monitoring cert advisories (Static Analysis 2026-12-09):
    ' subscribe to general-memory pressure and report the channel limit.
    try
        ctx.devInfo.EnableLowGeneralMemoryEvent(true)
    catch e
        if e <> invalid then ctx.genMemLow = ctx.genMemLow
    end try
    ' User lighting applies only when dayCycleDebug() is at its release pin.
    ' The debug function itself is not edited (preflight RELEASE_HOOKS).
    ctx.settings = loadAquariumSettings()
    ctx.dayDbg = applyUserLighting(ctx.dayDbg, ctx.settings)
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
    ctx.warmTwilight = isWarmTwilight(ctx)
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
            if e <> invalid then print "[aquarium] memory warning events unavailable"
        end try
    end if

    ' bubble sprite templates (3 sizes), painted to the studio bubble law
    buildBubbleKit(ctx)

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
    ' bubble vents among the reef rocks (720p coordinates) - studio law REEF-04
    ' keeps continuous bubbles in one or two plumes so they read as a leak,
    ' not confetti; defined before seeding so startup bubbles already sit in
    ' the plume columns
    bubbleVents = [{ x: 215, y: 560 }, { x: 1010, y: 545 }]
    for i = 1 to 8
        v = bubbleVents[Rnd(bubbleVents.count()) - 1]
        ' pre-heat each plume: seed along the water column above the vent
        spawnBubble(ctx, (v.x + Rnd(24) - 12) * scale, (80 + Rnd(int(v.y * scale) - 80)) * 1.0, Rnd(3) - 1)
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
    ' a sprite instead of DrawText every frame. Empty registry keeps the
    ' shipped 24-hour clock. "off" hides the sprite; "12" needs room for AM/PM.
    clockSample = "88:88"
    if ctx.settings.clock = "12" then clockSample = "88:88 PM"
    clockBmW = font.GetOneLineWidth(clockSample, 1000) + 8
    clockBmH = font.GetOneLineHeight() + 4
    clockBm = CreateObject("roBitmap", { width: clockBmW, height: clockBmH, AlphaEnable: true })
    clockBm.Clear(&HFFFFFF00)
    clockSprite = compositor.NewSprite(clockX, clockY, CreateObject("roRegion", clockBm, 0, 0, clockBmW, clockBmH), 60)
    if ctx.settings.clock = "off" then clockSprite.SetDrawableFlag(false)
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
            if mt = "roDeviceInfoEvent" then
                try
                    if msg.isGeneralMemoryLow() then
                        ctx.genMemLow = ctx.genMemLow + 1
                        logDiagnostics(ctx, timer.TotalMilliseconds() / 1000.0, "LOW-GENERAL-MEMORY")
                    end if
                catch e
                    if e <> invalid then ctx.genMemLow = ctx.genMemLow
                end try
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
            bankPose(ctx, f, spd, nowS)
            pyawPose(ctx, f, spd, nowS)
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
                ' FA07-R3 candidate: never present a fused-nose cell (no-op at cap 4)
                if tc > a2.capCell then tc = a2.capCell
                tk = tc
                if tr then tk = tk + 8
                if tk <> a2.dkey then
                    if ctx.yawCap.cellLog and not releaseMode() then print "[yawcap] arc "; f.artKey; " id"; f.id; " cell="; tc; " yaw="; tc * 22.5; " cap="; a2.capCell; " side="; a2.cells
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
                    if not releaseMode() then print "[turn2] "; f.artKey; " arc end cells="; a2.cells; " dur="; a2.t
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
            else if f.bank <> invalid then
                ' FM02-RT2: bank pose - a near fish mid heading-turn that
                ' is angled sharply off its facing shows one of two bank cells,
                ' chosen by the SIGN of its vertical velocity. Gait keeps
                ' running so the release frame cannot pop.
                b3 = f.bank
                f.animPh = f.animPh + dt * nFrames * (0.6 + spd * f.animK)
                while f.animPh >= nFrames
                    f.animPh = f.animPh - nFrames
                end while
                tk = b3.cell
                if f.face = 1 then tk = tk + 8
                if tk <> b3.dkey then
                    b3.dkey = tk
                    if f.face = 1 then
                        f.sprite.SetRegion(b3.art.right[b3.cell])
                    else
                        f.sprite.SetRegion(b3.art.left[b3.cell])
                    end if
                end if
            else if f.pyaw <> invalid then
                ' Partial-yaw pose (FISH-MOVE-02 clause 4): a near fish whose
                ' velocity heads sharply off its facing shows the yawed cell
                ' that angle maps to (the arc's own 22.5-degree law), instead
                ' of swimming broadside diagonally. Gait keeps running so the
                ' release frame cannot pop.
                p2 = f.pyaw
                f.animPh = f.animPh + dt * nFrames * (0.6 + spd * f.animK)
                while f.animPh >= nFrames
                    f.animPh = f.animPh - nFrames
                end while
                tk = p2.cell
                if f.face = 1 then tk = tk + 8
                if tk <> p2.dkey then
                    p2.dkey = tk
                    if f.face = 1 then
                        f.sprite.SetRegion(p2.art.right[p2.cell])
                    else
                        f.sprite.SetRegion(p2.art.left[p2.cell])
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
            if not updatePitchPose(ctx, f, spd, nowS, fi) then
                if fk <> f.frame then
                    f.frame = fk
                    bkArt = f.art.buckets[f.bucket]
                    if f.face = 1 then
                        f.sprite.SetRegion(bkArt.right[fi])
                    else
                        f.sprite.SetRegion(bkArt.left[fi])
                    end if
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
                f.pitchBmA = invalid
                f.pitchBmB = invalid
                f.pitchRegA = invalid
                f.pitchRegB = invalid
                f.pitch = invalid
                releaseArt(ctx, f.art)
                f.art = invalid
                ctx.fish.delete(i)
            else
                f.sprite.MoveTo(int(f.x), int(fy))
                ' keep the shadow under the fish and fade it with height
                if f.shadow = invalid and f.bucket < 2 and ctx.shadowRegs.count() > 0 then
                    f.shadow = ctx.compositor.NewSprite(-999, -999, ctx.shadowRegs[4], 7)
                end if
                if f.shadow <> invalid then
                    if f.bucket >= 2 then
                        lvl = 4
                        if lvl <> f.shadowLvl then
                            f.shadowLvl = lvl
                            f.shadow.SetRegion(ctx.shadowRegs[4])
                        end if
                        f.shadow.MoveTo(-999, -999)
                    else
                        sy = sampleSandTop(ctx, f.x + f.w * 0.5)
                        if f.bucket = 0 then
                            sy = sy + 8.0 * scale
                        else
                            sy = sy - 6.0 * scale
                        end if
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
                        hAbove = sy - f.cy
                        if hAbove < 0 then hAbove = 0
                        lvl = 4
                        if ctx.lightBucket < 2 then
                            if hAbove > 360 * scale then
                                lvl = 4
                            else if hAbove < 35 * scale then
                                lvl = 0
                            else
                                if hAbove < 90 * scale then
                                    lvl = 0
                                else if hAbove < 190 * scale then
                                    lvl = 1
                                else if hAbove < 300 * scale then
                                    lvl = 2
                                else
                                    lvl = 3
                                end if
                                ' overlapping shadow ellipses composite multiplicatively,
                                ' so a school stacks its shadows into a near-black pool on
                                ' the sand even when each fish alone looks right: cap the
                                ' level by how many live shadows cross this fish's path
                                ' (night keeps level 4 untouched above)
                                shN = 0
                                for shJ = 0 to ctx.fish.count() - 1
                                    shQ = ctx.fish[shJ]
                                    if shJ <> i and shQ.seen and shQ.bucket = f.bucket then
                                        if Abs(shQ.x - f.x) < f.w then shN = shN + 1
                                    end if
                                end for
                                shN = shN + 1 ' school size includes this fish
                                if shN >= 4 and lvl < 3 then
                                    lvl = 3
                                else if shN >= 2 and lvl < 1 then
                                    lvl = 1
                                end if
                                ' Mid-depth fish sit further back in the water, so their
                                ' shadow is one level fainter (before the overlap cap).
                                if f.bucket = 1 and lvl > 0 and lvl < 4 then lvl = lvl + 1
                            end if
                        end if
                        ' The sun leans the shadow away from its noon centre: morning
                        ' shadows fall left, afternoon shadows fall right, scaled by
                        ' height above the sand and capped to a small cell fraction.
                        skew = 0.0
                        if ctx.dayNow <> invalid then
                            sd = (ctx.dayNow.hour - 12.0) / 6.0
                            if sd > 1 then sd = 1
                            if sd < -1 then sd = -1
                            skew = 0.055 * hAbove * sd
                            if hAbove < 35 * scale then skew = skew * 0.5
                            if skew > 0.18 * sw then skew = 0.18 * sw
                            if skew < -0.18 * sw then skew = -0.18 * sw
                        end if
                        f.shadow.MoveTo(int(f.x + f.w * 0.5 - sw * 0.5 + skew), int(sy - sh * 0.5))
                        if lvl <> f.shadowLvl or big <> f.shadowBig then
                            f.shadowLvl = lvl
                            f.shadowBig = big
                            f.shadow.SetRegion(regs[lvl])
                        end if
                    end if
                end if
            end if
        end for

        for each b in ctx.bubbles
            b.y = b.y - b.rise * dt
            if b.ph = invalid then b.ph = b.wob
            if b.wobFreq = invalid then b.wobFreq = 3.0
            if b.wobAmp = invalid then b.wobAmp = 6.0 * scale
            b.ph = b.ph + dt * b.wobFreq
            b.wob = b.ph
            if b.y < -10 then
                ' studio law (REEF-04): bubbles rise from the vent plumes only -
                ' a bubble that leaves the top always re-enters at a plume base
                v = bubbleVents[Rnd(bubbleVents.count()) - 1]
                b.x = (v.x + Rnd(30) - 15) * scale
                b.y = v.y * scale
                sz = b.size
                if sz = invalid then sz = 1
                b.rise = (15.0 + sz * 12.0 + Rnd(14)) * scale
            end if
            b.sprite.MoveTo(int(b.x + Sin(b.ph) * b.wobAmp), int(b.y))
        end for

        updateScenery(ctx, nowS)
        updateCaustics(ctx, nowS)
        updateShafts(ctx, dt)
        updatePlankton(ctx, nowS, dt)
        updateCleaner(ctx, dt)
        updateRoam(ctx, dt)
        updateFood(ctx, dt)
        updateVisitor(ctx, dt, nowS)
        updateVisitorShadow(ctx)
        for each c in ctx.creatures
            updateCreature(ctx, c, dt, nowS)
        end for

        ' clock: move every minute (anti-burn-in); re-render text only when
        ' the minute changes, and always before this frame's draws.
        ' "off" leaves the sprite undrawn for the whole run.
        if ctx.settings.clock <> "off" then
            if nowS - lastClockMove > 60 then
                clockX = int((Rnd(80) + 5) / 100.0 * W)
                clockY = int((Rnd(16) + 4) / 100.0 * H)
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
                if ctx.settings.clock = "12" then
                    suf = " AM"
                    h12 = hr
                    if hr = 0 then
                        h12 = 12
                    else if hr >= 12 then
                        suf = " PM"
                        if hr > 12 then h12 = hr - 12
                    end if
                    clockStr = stri(h12).trim() + ":" + mmStr + suf
                else
                    clockStr = stri(hr).trim() + ":" + mmStr
                end if
                lastClockMin = mm
                lastClockHour = hr
                clockBm.Clear(&HFFFFFF00)
                clockBm.DrawText(clockStr, 4, 2, &H50B8D0E0, font)
            end if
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
