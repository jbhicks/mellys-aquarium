' LIB-02-S3b/S4 boot, atomic cachefs promotion & art resolver:
'   - libResolveArtPath(relPath): prefers verified cachefs:/aquarium/lib/<relPath>
'     when present on disk, else falls back transparently to pkg:/<relPath> when
'     bundled, else returns "" so offline Store starter packages hold out
'     non-starter species cleanly without load errors.
'   - libManifestCompatible(man, wantFrames): enforces schema ("lib-01"),
'     major version "1.", and matching swim_frames contract so incompatible
'     manifests fall back cleanly without mixing frame counts.
'   - libSyncFromManifest(man, base, tr, opts): RAM-tier-ordered (low->med->high)
'     resumable sync with eviction pruning, atomic .part -> Rename promotion,
'     and cache index persistence (cachefs:/aquarium/lib/index.json).
'   - libSpikeRun(tr): dormant while libBaseUrl() = "".

function libCacheRoot() as string
    return "cachefs:/aquarium/lib/"
end function

function libIndexFilePath() as string
    return "cachefs:/aquarium/lib/index.json"
end function

function libSafeRelPath(relPath as string) as boolean
    if relPath = "" then return false
    if Left(relPath, 1) = "/" then return false
    if Instr(1, relPath, "..") > 0 then return false
    if Instr(1, relPath, "\") > 0 then return false
    if Instr(1, relPath, ":") > 0 then return false
    return true
end function

sub libEnsureParentDirs(relPath as string)
    fs = CreateObject("roFileSystem")
    if fs = invalid then return
    fs.CreateDirectory("cachefs:/aquarium")
    fs.CreateDirectory("cachefs:/aquarium/lib")
    cur = "cachefs:/aquarium/lib"
    startIdx = 1
    while true
        slash = Instr(startIdx, relPath, "/")
        if slash = 0 then exit while
        seg = Mid(relPath, startIdx, slash - startIdx)
        if seg <> "" then
            cur = cur + "/" + seg
            fs.CreateDirectory(cur)
        end if
        startIdx = slash + 1
    end while
end sub

function libWriteCacheFile(relPath as string, ba as object) as boolean
    if not libSafeRelPath(relPath) or ba = invalid then return false
    fs = CreateObject("roFileSystem")
    if fs = invalid then return false
    libEnsureParentDirs(relPath)
    finalPath = libCacheRoot() + relPath
    partPath = finalPath + ".part"
    if fs.Exists(partPath) then fs.Delete(partPath)
    wrote = false
    try
        wrote = ba.WriteFile(partPath)
    catch e
        wrote = false
        if e <> invalid then wrote = false
    end try
    if not wrote or not fs.Exists(partPath) then
        if fs.Exists(partPath) then fs.Delete(partPath)
        return false
    end if
    if fs.Exists(finalPath) then fs.Delete(finalPath)
    renamed = false
    try
        renamed = fs.Rename(partPath, finalPath)
    catch e
        renamed = false
        if e <> invalid then renamed = false
    end try
    if not renamed or not fs.Exists(finalPath) then
        if fs.Exists(partPath) then fs.Delete(partPath)
        return false
    end if
    return true
end function

function libLoadCacheIndex() as object
    g = GetGlobalAA()
    if g.libCacheIdx <> invalid then return g.libCacheIdx
    idx = { paths: {} }
    if libBaseUrl() <> "" then
        fs = CreateObject("roFileSystem")
        p = libIndexFilePath()
        if fs <> invalid and fs.Exists(p) then
            raw = ReadAsciiFile(p)
            if raw <> "" then
                parsed = ParseJSON(raw)
                if parsed <> invalid and parsed.paths <> invalid then
                    idx = parsed
                end if
            end if
        end if
    end if
    g.libCacheIdx = idx
    return idx
end function

sub libResetCacheIndexMemo()
    g = GetGlobalAA()
    g.Delete("libCacheIdx")
end sub

function libPruneEvictedIndex(idx as object) as object
    if idx = invalid or idx.paths = invalid then return { paths: {} }
    fs = CreateObject("roFileSystem")
    if fs = invalid then return idx
    kept = {}
    for each relPath in idx.paths.keys()
        if fs.Exists(libCacheRoot() + relPath) then
            kept[relPath] = idx.paths[relPath]
        end if
    end for
    idx.paths = kept
    return idx
end function

sub libSaveCacheIndex(idx as object)
    g = GetGlobalAA()
    g.libCacheIdx = idx
    fs = CreateObject("roFileSystem")
    if fs <> invalid then
        fs.CreateDirectory("cachefs:/aquarium")
        fs.CreateDirectory("cachefs:/aquarium/lib")
    end if
    WriteAsciiFile(libIndexFilePath(), FormatJSON(idx))
end sub

function libResolveArtPath(relPath as string) as string
    if not libSafeRelPath(relPath) then return ""
    fs = CreateObject("roFileSystem")
    idx = libLoadCacheIndex()
    if idx <> invalid and idx.paths <> invalid and idx.paths.DoesExist(relPath) then
        cpath = libCacheRoot() + relPath
        if fs <> invalid and fs.Exists(cpath) then
            return cpath
        end if
    end if
    ppath = "pkg:/" + relPath
    if fs = invalid or fs.Exists(ppath) then
        return ppath
    end if
    return ""
end function

function libBytesToAscii(ba as object) as string
    ' manifest JSON is printable ASCII; sim payloads are ASCII-safe by law
    out = ""
    for i = 0 to ba.Count() - 1
        out = out + Chr(ba[i])
    end for
    return out
end function

function libManifestCompatible(man as dynamic, wantFrames as integer) as boolean
    if Type(man) <> "roAssociativeArray" then return false
    if Type(man.schema) <> "String" and Type(man.schema) <> "roString" then return false
    if man.schema <> "lib-01" then return false
    if man.fish = invalid or Type(man.fish) <> "roAssociativeArray" then return false
    if man.DoesExist("version") and man.version <> invalid then
        v = man.version
        if (Type(v) <> "String" and Type(v) <> "roString") or Left(v, 2) <> "1." then
            return false
        end if
    end if
    if wantFrames > 0 and man.DoesExist("engine_laws") and Type(man.engine_laws) = "roAssociativeArray" then
        if man.engine_laws.DoesExist("swim_frames") and man.engine_laws.swim_frames <> invalid then
            sf = man.engine_laws.swim_frames
            st = Type(sf)
            if st <> "Integer" and st <> "roInt" and st <> "roInteger" and st <> "Float" and st <> "roFloat" and st <> "Double" and st <> "roDouble" and st <> "LongInteger" and st <> "roLongInteger" then
                return false
            end if
            if Int(sf) <> wantFrames then return false
        end if
    end if
    return true
end function

function libTierRank(tier as dynamic) as integer
    if Type(tier) <> "String" and Type(tier) <> "roString" then return 3
    t = LCase(tier)
    if t = "low" then return 0
    if t = "medium" then return 1
    if t = "high" then return 2
    return 3
end function

function libCollectManifestEntries(man as object, base as string, maxFiles as integer, skipBundled as boolean, tierOrder as boolean) as object
    entries = []
    if man = invalid or man.fish = invalid then return entries
    fs = invalid
    if skipBundled then fs = CreateObject("roFileSystem")
    stems = man.fish.keys()
    tiers = [0]
    if tierOrder then tiers = [0, 1, 2, 3]
    for each targetRank in tiers
        for each stem in stems
            if maxFiles > 0 and entries.Count() >= maxFiles then exit for
            sp = man.fish[stem]
            if sp = invalid or Type(sp) <> "roAssociativeArray" or sp.sheets = invalid or Type(sp.sheets) <> "roAssociativeArray" then continue for
            if tierOrder then
                if libTierRank(sp.tier) <> targetRank then continue for
            end if
            sheets = sp.sheets
            for each sk in sheets.keys()
                if maxFiles > 0 and entries.Count() >= maxFiles then exit for
                s = sheets[sk]
                if s = invalid or Type(s) <> "roAssociativeArray" or s.file = invalid then continue for
                if (Type(s.file) <> "String" and Type(s.file) <> "roString") or not libSafeRelPath(s.file) then continue for
                if skipBundled and fs <> invalid and fs.Exists("pkg:/" + s.file) then
                    continue for
                end if
                entries.Push({
                    path: s.file,
                    url: base + s.file,
                    sha256: s.sha256,
                    adler32: s.adler32,
                    sizeBytes: s.disk_bytes,
                    tier: sp.tier
                })
            end for
        end for
        if maxFiles > 0 and entries.Count() >= maxFiles then exit for
    end for
    return entries
end function

function libSyncFromManifest(man as object, base as string, tr as object, opts as dynamic) as object
    wantFrames = 0
    maxFiles = 0
    skipBundled = false
    tierOrder = true
    if Type(opts) = "roAssociativeArray" then
        if opts.DoesExist("wantFrames") then wantFrames = opts.wantFrames
        if opts.DoesExist("maxFiles") then maxFiles = opts.maxFiles
        if opts.DoesExist("skipBundled") then skipBundled = opts.skipBundled
        if opts.DoesExist("tierOrder") then tierOrder = opts.tierOrder
    end if
    if not libManifestCompatible(man, wantFrames) then
        return { ok: false, reason: "incompatible-manifest", fetched: 0, skipped: 0, failed: 0, total: 0 }
    end if
    entries = libCollectManifestEntries(man, base, maxFiles, skipBundled, tierOrder)
    idx = libPruneEvictedIndex(libLoadCacheIndex())
    plan = libPlanFetch({ files: entries }, idx)
    skipped = entries.Count() - plan.Count()
    fetched = 0
    failed = 0
    dirty = false
    for each e in plan
        r = libFetchFile(e, tr)
        if not r.ok then r = libFetchFile(e, tr)
        if r.ok then
            promoted = true
            if r.DoesExist("bytes") and r.bytes <> invalid then
                promoted = libWriteCacheFile(e.path, r.bytes)
            end if
            if promoted then
                idx.paths[e.path] = e.sha256
                fetched = fetched + 1
                dirty = true
            else
                failed = failed + 1
                print "[lib] fallback "; e.path; " cache-write"
            end if
        else
            failed = failed + 1
            print "[lib] fallback "; e.path; " "; r.reason
        end if
    end for
    if dirty then libSaveCacheIndex(idx)
    return {
        ok: true,
        reason: "",
        fetched: fetched,
        skipped: skipped,
        failed: failed,
        total: entries.Count()
    }
end function

sub libSpikeRun(tr as object)
    base = libBaseUrl()
    if base = "" then return
    print "[lib] spike start "; base
    ba = tr.getBytes(base + "library.json")
    if ba = invalid or ba.Count() = 0 then : print "[lib] manifest fail" : return : end if
    man = ParseJSON(libBytesToAscii(ba))
    if not libManifestCompatible(man, 0) then : print "[lib] manifest parse fail" : return : end if

    ' manifest order: fish.keys(), then sheets.keys() -- builder writes sorted.
    entries = libCollectManifestEntries(man, base, 3, false, false)

    idx = libLoadCacheIndex()
    okN = 0
    for each e in entries
        r = libFetchFile(e, tr)
        if not r.ok then r = libFetchFile(e, tr)
        if r.ok then
            promoted = true
            if r.DoesExist("bytes") and r.bytes <> invalid then
                promoted = libWriteCacheFile(e.path, r.bytes)
            end if
            if promoted then
                idx.paths[e.path] = e.sha256
                okN = okN + 1
            else
                print "[lib] fallback "; e.path; " cache-write"
            end if
        else
            print "[lib] fallback "; e.path; " "; r.reason
        end if
    end for
    if okN > 0 then libSaveCacheIndex(idx)
    print "[lib] pass1 ok="; Mid(Str(okN), 2); " of "; Mid(Str(entries.count()), 2)
    plan2 = libPlanFetch({ files: entries }, idx)
    print "[lib] pass2 plan="; Mid(Str(plan2.count()), 2)
end sub
