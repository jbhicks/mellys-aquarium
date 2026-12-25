' Aquarium diagnostics (P2 extraction, 2026-11-15).
' Moved verbatim (with their comments) from source/main.brs. BrightScript
' resolves functions globally across source/*.brs, so call sites are unchanged.


sub logStartup(sw as integer, sh as integer)
    ' The version comes from the manifest, never a literal: a hardcoded string
    ' printed "v0.25.1" while 0.25.2 was running, and this line is how builds are
    ' told apart on the device (a lying version line looks exactly like a stale
    ' install - see the note in tools/package.py).
    ver = "v?"
    try
        ver = "v" + CreateObject("roAppInfo").GetVersion()
    catch e
        if e <> invalid then ver = "v?"
    end try
    line = "[aquarium] " + ver + " start screen=" + stri(sw).trim() + "x" + stri(sh).trim()
    try
        di = CreateObject("roDeviceInfo")
        line = line + " ui=" + di.GetUIResolution().name
        ds = di.GetDisplaySize()
        line = line + " display=" + stri(ds.w).trim() + "x" + stri(ds.h).trim()
        line = line + " model=" + di.GetModel()
    catch e
        if e <> invalid then line = line
    end try
    ' SET-01 (2026-12-04): Roku exposes no API that names the selected screensaver (see
    ' the runbook's console notes), so the picker question can only be witnessed as an
    ' unassisted start: the OS begins the SELECTED screensaver after this idle wait, while
    ' a preview has to be launched by a hand on the remote. `sswait` is the user's own
    ' wait time in minutes, so a witness knows how long to watch for that start line.
    ' "?" when the call is unavailable - an absent field must never read as 0, because 0
    ' is a real answer here (BEH-01 and its cut console lines; see DEVLOG 18ay).
    line = line + " sswait=" + screensaverWaitMinutes()
    print line
end sub


function screensaverWaitMinutes() as string
    try
        return stri(CreateObject("roAppManager").GetScreensaverTimeout()).trim()
    catch e
        if e <> invalid then return "?"
        return "?"
    end try
end function


' ---------- diagnostics (debug console, telnet <roku-ip> 8085) ----------

sub logDiagnostics(ctx as object, nowS as float, reason as string)
    bubbleCount = ctx.bubbles.count()
    line = "[aquarium] " + reason + " t=" + stri(int(nowS)).trim() + "s"
    line = line + " fps=" + fmt1(ctx.fps)
    if ctx.dayNow <> invalid then
        line = line + " phase=" + ctx.dayNow.name + " hour=" + fmt1(ctx.dayNow.hour)
        line = line + " light=" + stri(ctx.lightBucket).trim() + " glow=" + stri(ctx.glowLevel).trim()
        line = line + " bgRenders=" + stri(ctx.bgRenders).trim()
    else if ctx.lightBucket <> invalid then
        line = line + " light=" + stri(ctx.lightBucket).trim()
    end if
    line = line + " fish=" + stri(ctx.fish.count()).trim()
    line = line + " bubbles=" + stri(bubbleCount).trim()
    nScared = 0
    nDash = 0
    nRest = 0
    nNoct = 0
    nPitched = 0
    nInsp = 0
    nGlide = 0
    for each f in ctx.fish
        if f.fear > 0.1 then nScared = nScared + 1
        if f.dashT > 0 then nDash = nDash + 1
        if f.resting then nRest = nRest + 1
        if f.nocturnal then nNoct = nNoct + 1
        isPitched = false
        if f.pitchState <> invalid then
            if f.pitchState <> 0 then isPitched = true
        end if
        if f.pitch <> invalid then isPitched = true
        if isPitched then nPitched = nPitched + 1
        if f.inspectT <> invalid then
            if f.inspectT > 0 then nInsp = nInsp + 1
        end if
        if f.glideT <> invalid then
            if f.glideT > 0 then nGlide = nGlide + 1
        end if
    end for
    nWeaves = 0
    if ctx.weaves <> invalid then nWeaves = ctx.weaves
    line = line + " dashes=" + stri(ctx.dashes).trim() + " dashing=" + stri(nDash).trim() + " scared=" + stri(nScared).trim() + " calm=" + stri(nRest).trim() + " nightfish=" + stri(nNoct).trim() + " flips=" + stri(ctx.flips).trim() + " weaves=" + stri(nWeaves).trim() + " pitched=" + stri(nPitched).trim() + " insp=" + stri(nInsp).trim() + " glid=" + stri(nGlide).trim()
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
    line = line + " visit=" + vs + " visits=" + stri(ctx.visits).trim() + " visitorKiB=" + stri(int(vb / 1024)).trim() + " visitPeakKiB=" + stri(int(ctx.visitPeak / 1024)).trim() + " liveCap=" + stri(liveCap(ctx)).trim() + " turn2KiB=" + stri(ctx.turn2KiB).trim() + " turnKiB=" + stri(ctx.turnKiB).trim()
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
        if e1 <> invalid then out = out
    end try
    try
        out = out + " memLimitKiB=" + stri(int(ctx.devInfo.GetChannelMemoryLimit() / 1024)).trim()
    catch e1b
        if e1b <> invalid then out = out
    end try
    out = out + " genMemLow=" + stri(ctx.genMemLow).trim()
    if ctx.memMon <> invalid then
        try
            out = out + " memLimitPct=" + stri(ctx.memMon.GetMemoryLimitPercent()).trim()
        catch e2
            if e2 <> invalid then out = out
        end try
        try
            out = out + " availKiB=" + stri(ctx.memMon.GetChannelAvailableMemory()).trim()
        catch e3
            if e3 <> invalid then out = out
        end try
    end if
    try
        gc = RunGarbageCollector()
        if gc <> invalid then out = out + " gcCount=" + stri(gc.COUNT).trim() + " gcOrphaned=" + stri(gc.ORPHANED).trim()
    catch e4
        if e4 <> invalid then out = out
    end try
    return out
end function


function fmt1(v as float) as string
    t = int(v * 10 + 0.5)
    return stri(int(t / 10)).trim() + "." + stri(t mod 10).trim()
end function


sub notePeak(ctx as object)
    t = artTotalBytes(ctx)
    if t > ctx.totalPeak then ctx.totalPeak = t
    vb = visitorBytes(ctx)
    if vb > ctx.visitPeak then ctx.visitPeak = vb
end sub
