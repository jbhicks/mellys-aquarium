' ============================================================================
' lib_fetch.brs -- LIB-02-S2 fetcher CORE (sim-testable, NOT shipped in source/).
'
' Transport is INJECTED: this file never names roUrlTransfer.  The caller
' supplies `tr` with a `getBytes(url as string) as object` member returning an
' roByteArray (or Invalid/empty on failure).  sha256BytesHex() comes from
' sha256.brs in the same zip namespace.
'
' brs-node 2.7.3 facts obeyed here (measured): no AddHeader, no CStr, no
' ReadFromFile, no GetToByteArray.  `;` print pads positive integers, so the
' integer fields below are stringified with Mid(Str(n), 2) to keep the exact
' `bytes=<n>` / `fetched=<n>` literal format.
'
' S3b-facing note: the device verifier is SIZE + ADLER-32.  Pure-BS SHA-256
' measures ~10.7 KB/s, so adler32Hex() is the cheap primary check and the full
' sha256BytesHex() pass is deliberately limited to entries <= 65536 bytes.
' ============================================================================

' ---- plan: only entries whose cached sha differs from the manifest sha ----

function libPlanFetch(manifest as object, cacheIndex as object) as object
    plan = []
    files = manifest.files
    for i = 0 to files.Count() - 1
        entry = files[i]
        need = true
        have = cacheIndex.paths[entry.path]
        if Type(have) = "String" or Type(have) = "roString" then
            if have = entry.sha256 then
                need = false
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
    ' Build 8 lowercase hex digits by repeated division/modulo 16: no shifts,
    ' no CStr (neither exists safely in this engine).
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

' ---- one fetch: size guard, adler32, then small-file sha256 -----------------

function libFetchFile(entry as object, tr as object) as object
    ba = tr.getBytes(entry.url)
    count = 0
    if Type(ba) = "roByteArray" then
        count = ba.Count()
    end if
    if Type(ba) <> "roByteArray" or count <> entry.sizeBytes then
        return { ok: false, reason: "transport", got: count }
    end if
    ' S3b device law: size + adler32 is the primary verifier.  Only run it when
    ' the manifest actually carries an adler32 (absent/Invalid -> skip).
    if entry.adler32 <> invalid and adler32Hex(ba) <> entry.adler32 then
        return { ok: false, reason: "checksum", got: ba.Count() }
    end if
    ' Measured-SHA-cost law: full SHA-256 ONLY for small files (<= 65536 bytes).
    ' Large files are accepted on size + adler32 alone.
    if entry.sizeBytes <= 65536 and sha256BytesHex(ba) <> entry.sha256 then
        return { ok: false, reason: "checksum", got: ba.Count() }
    end if
    return { ok: true, reason: "", got: ba.Count() }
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
    skipped = manifest.files.Count() - plan.Count()
    return { fetched: fetched, skipped: skipped, failed: failedPaths.Count() }
end function
