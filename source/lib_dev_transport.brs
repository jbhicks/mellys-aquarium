' device-witness pending — S3b-dev
' LIB-02-S3b DEVICE-API lane. NEVER executed under brs-node: ReadFromFile and
' GetToFile-to-cachefs are device APIs absent from the sim. Every call below is
' standard Roku OS 16 API; the sim lane uses its own injected roUrlTransfer
' transport and printable-ASCII payloads instead.
libDevN = 0

function libDevGetBytes(url as string) as object
    libDevN = libDevN + 1
    part = "cachefs:/aquarium/dl_" + Mid(Str(libDevN), 2) + ".bin"
    tf = CreateObject("roUrlTransfer")
    tf.SetUrl(url)
    status = tf.GetToFile(part)
    if status <> 200 then return invalid
    ba = CreateObject("roByteArray")
    if not ba.ReadFromFile(part) then return invalid
    return ba
end function

function libDevTransport() as object
    return { getBytes: libDevGetBytes }
end function
