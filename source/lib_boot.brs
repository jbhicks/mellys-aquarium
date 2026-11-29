' LIB-02-S3b boot spike: transport-injected, 3-file cap, flag-gated.
' Console output is ONLY [lib]/LIBFETCH lines; any failure prints and returns
' so the aquarium always boots. Nothing here is enabled while libBaseUrl() = "".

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

    idx = { paths: {} }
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
    print "[lib] pass1 ok="; Mid(Str(okN), 2); " of "; Mid(Str(entries.count()), 2)
    plan2 = libPlanFetch({ files: entries }, idx)
    print "[lib] pass2 plan="; Mid(Str(plan2.count()), 2)
end sub
