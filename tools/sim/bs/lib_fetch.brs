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

' ---- one fetch: size guard first, then checksum -----------------------------

function libFetchFile(entry as object, tr as object) as object
    ba = tr.getBytes(entry.url)
    count = 0
    if Type(ba) = "roByteArray" then
        count = ba.Count()
    end if
    if Type(ba) <> "roByteArray" or count <> entry.sizeBytes then
        return { ok: false, reason: "transport", got: count }
    end if
    hex = sha256BytesHex(ba)
    if hex <> entry.sha256 then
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
