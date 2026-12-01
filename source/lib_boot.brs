' LIB-02-S3b/S4 boot & cachefs art resolver:
'   - libResolveArtPath(relPath): prefers verified cachefs:/aquarium/lib/<relPath>
'     when present on disk, else falls back transparently to pkg:/<relPath> when
'     bundled, else returns "" so offline Store starter packages hold out
'     non-starter species cleanly without load errors.
'   - libSpikeRun(tr): transport-injected downloader + cache index persistence
'     (cachefs:/aquarium/lib/index.json). Entirely dormant while libBaseUrl() = "".

function libIndexFilePath() as string
    return "cachefs:/aquarium/lib/index.json"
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
    fs = CreateObject("roFileSystem")
    idx = libLoadCacheIndex()
    if idx <> invalid and idx.paths <> invalid and idx.paths.DoesExist(relPath) then
        cpath = "cachefs:/aquarium/lib/" + relPath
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

sub libSpikeRun(tr as object)
    base = libBaseUrl()
    if base = "" then return
    print "[lib] spike start "; base
    ba = tr.getBytes(base + "library.json")
    if ba = invalid or ba.Count() = 0 then : print "[lib] manifest fail" : return : end if
    man = ParseJSON(libBytesToAscii(ba))
    if man = invalid or man.schema <> "lib-01" then : print "[lib] manifest parse fail" : return : end if

    ' manifest order: fish.keys(), then sheets.keys() -- builder writes sorted.
    entries = []
    for each stem in man.fish.keys()
        if entries.count() >= 3 then exit for
        sheets = man.fish[stem].sheets
        for each sk in sheets.keys()
            if entries.count() >= 3 then exit for
            s = sheets[sk]
            entries.Push({ path: s.file, url: base + s.file, sha256: s.sha256, adler32: s.adler32, sizeBytes: s.disk_bytes })
        end for
    end for

    idx = libLoadCacheIndex()
    okN = 0
    for each e in entries
        r = libFetchFile(e, tr)
        if not r.ok then r = libFetchFile(e, tr)
        if r.ok then
            idx.paths[e.path] = e.sha256
            okN = okN + 1
        else
            print "[lib] fallback "; e.path; " "; r.reason
        end if
    end for
    if okN > 0 then libSaveCacheIndex(idx)
    print "[lib] pass1 ok="; Mid(Str(okN), 2); " of "; Mid(Str(entries.count()), 2)
    plan2 = libPlanFetch({ files: entries }, idx)
    print "[lib] pass2 plan="; Mid(Str(plan2.count()), 2)
end sub
