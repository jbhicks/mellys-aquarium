' device-witness pending — S3b-dev
' LIB-02-S3b DEVICE-API lane. NEVER executed under brs-node: GetToFile-to-cachefs
' with TLS client certs is a device path absent from the sim. Every call below is
' standard Roku OS 16 API (roByteArray.ReadFile per ifByteArray); the sim lane
' uses its own injected roUrlTransfer transport instead.
' DEVICE COMPILE LAW (incident 2026-11-29, v0.25.44 install refusal): the OS
' 16.0.4 screensaver compiler rejects top-level executable statements in
' .brs files (cascading "Void return" syntax errors at the next function line,
' reported 2 lines off) even though brs-node parses them. All module state
' hangs off GetGlobalAA() inside functions instead.

function libDevGetBytes(url as string) as object
    g = GetGlobalAA()
    if g.libDevN = invalid then g.libDevN = 0
    g.libDevN = g.libDevN + 1
    fs = CreateObject("roFileSystem")
    if fs <> invalid then fs.CreateDirectory("cachefs:/aquarium")
    part = "cachefs:/aquarium/dl_" + Mid(Str(g.libDevN), 2) + ".bin"
    tf = CreateObject("roUrlTransfer")
    if tf = invalid then return invalid
    tf.SetCertificatesFile("common:/certs/ca-bundle.crt")
    tf.InitClientCertificates()
    tf.SetUrl(url)
    status = tf.GetToFile(part)
    if status <> 200 then
        if fs <> invalid and fs.Exists(part) then fs.Delete(part)
        return invalid
    end if
    ba = CreateObject("roByteArray")
    if ba = invalid then
        if fs <> invalid and fs.Exists(part) then fs.Delete(part)
        return invalid
    end if
    ok = ba.ReadFile(part)
    if fs <> invalid and fs.Exists(part) then fs.Delete(part)
    if not ok then return invalid
    return ba
end function

function libDevTransport() as object
    return { getBytes: libDevGetBytes }
end function
