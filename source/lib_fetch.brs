' ============================================================================
' lib_fetch.brs -- LIB-02 fetcher CORE (transport-injected, zero top-level code).
'
' Transport is INJECTED: this file never names roUrlTransfer. The caller
' supplies `tr` with a `getBytes(url as string) as object` member returning an
' roByteArray (or Invalid/empty on failure).
'
' Checksum law:
'   - Always checks exact byte count (sizeBytes).
'   - Checks Adler-32 when manifest carries `adler32`.
'   - Runs SHA-256 via native roEVPDigest ("sha256") when available (fast C
'     implementation on Roku OS 16 and brs-node 2.7.3), falling back to pure
'     BrightScript sha256BytesHex() from source/lib_sha256.brs for entries
'     <= 65536 bytes.
' ============================================================================

' ---- plan: only entries whose cached sha differs from the manifest sha ----

function libPlanFetch(manifest as object, cacheIndex as object) as object
    plan = []
    if manifest = invalid or manifest.files = invalid then return plan
    files = manifest.files
    for i = 0 to files.Count() - 1
        entry = files[i]
        need = true
        if cacheIndex <> invalid and cacheIndex.paths <> invalid then
            have = cacheIndex.paths[entry.path]
            if Type(have) = "String" or Type(have) = "roString" then
                if have = entry.sha256 then
                    need = false
                end if
            end if
        end if
        if need then
            plan.Push(entry)
        end if
    end for
    return plan
end function

' ---- Adler-32: cheap device verifier (RFC order: a += v, then b += a) ------

function adler32Hex(ba as object) as string
    a = 1
    b = 0
    n = ba.Count()
    for i = 0 to n - 1
        v = ba[i]
        a = (a + v) mod 65521
        b = (b + a) mod 65521
    end for
    ' b*65536+a can reach ~4.29e9, so it MUST be a double, not an int32.
    total = b * 65536# + a
    digits = "0123456789abcdef"
    out = ""
    for k = 1 to 8
        q = Int(total / 16#)
        r = Int(total - q * 16#)
        out = Mid(digits, r + 1, 1) + out
        total = q
    end for
    return out
end function

' ---- SHA-256: native roEVPDigest fast path + pure-BS fallback --------------

function libSha256BytesHex(ba as object) as string
    dig = invalid
    try
        dig = CreateObject("roEVPDigest")
    catch e
        dig = invalid
        if e <> invalid then dig = invalid
    end try
    if dig <> invalid then
        try
            if dig.Setup("sha256") = 0 then
                h = dig.Process(ba)
                if (Type(h) = "String" or Type(h) = "roString") and Len(h) = 64 then
                    return LCase(h)
                end if
            end if
        catch e
            ' fall through to pure-BrightScript SHA-256
            if e <> invalid then dig = invalid
        end try
    end if
    return sha256BytesHex(ba)
end function

' ---- one fetch: size guard, adler32, then sha256 ---------------------------

function libFetchFile(entry as object, tr as object) as object
    ba = tr.getBytes(entry.url)
    count = 0
    if Type(ba) = "roByteArray" then
        count = ba.Count()
    end if
    if Type(ba) <> "roByteArray" or count <> entry.sizeBytes then
        return { ok: false, reason: "transport", got: count }
    end if
    ' S3b device law: size + adler32 is always checked when present.
    if entry.adler32 <> invalid and entry.adler32 <> "" and adler32Hex(ba) <> entry.adler32 then
        return { ok: false, reason: "checksum", got: ba.Count() }
    end if
    ' Full SHA-256 check: fast via native roEVPDigest on all sizes when entry.sha256
    ' is present; if native roEVPDigest is absent, limit pure-BS SHA-256 to <= 65536 B.
    if entry.sha256 <> invalid and entry.sha256 <> "" then
        hasNative = false
        try
            probe = CreateObject("roEVPDigest")
            if probe <> invalid and probe.Setup("sha256") = 0 then hasNative = true
        catch e
            hasNative = false
            if e <> invalid then hasNative = false
        end try
        if hasNative or entry.sizeBytes <= 65536 then
            if libSha256BytesHex(ba) <> entry.sha256 then
                return { ok: false, reason: "checksum", got: ba.Count() }
            end if
        end if
    end if
    return { ok: true, reason: "", got: ba.Count(), bytes: ba }
end function

' ---- sync whole library: one retry per file, skip-verified resume ----------

function libSyncLibrary(manifest as object, cacheIndex as object, tr as object) as object
    plan = libPlanFetch(manifest, cacheIndex)
    fetched = 0
    failedPaths = []
    for i = 0 to plan.Count() - 1
        entry = plan[i]
        res = libFetchFile(entry, tr)
        result$ = "failed"
        if res.ok then
            result$ = "ok"
            fetched = fetched + 1
        else
            retry = libFetchFile(entry, tr)
            if retry.ok then
                result$ = "retry-ok"
                res = retry
                fetched = fetched + 1
            else
                res = retry
                failedPaths.Push(entry.path)
            end if
        end if
        print "LIBFETCH file="; entry.path; " result="; result$; " reason="; res.reason; " bytes="; Mid(Str(res.got), 2)
    end for
    totalFiles = 0
    if manifest <> invalid and manifest.files <> invalid then totalFiles = manifest.files.Count()
    skipped = totalFiles - plan.Count()
    return { fetched: fetched, skipped: skipped, failed: failedPaths.Count() }
end function
