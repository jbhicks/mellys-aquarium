' ============================================================================
' sha256.brs -- pure BrightScript SHA-256 (LIB-02-S1 proof slice, NOT shipped).
'
' 32-BIT REPRESENTATION (pinned by experiment under brs-node, 2026-11-29):
'   Every word is a SIGNED 32-bit BrightScript integer.  The unsigned value u
'   is stored as u itself when u < 2^31, else as (u - 4294967296).  Measured
'   engine facts this relies on:
'     * `+` on two int32 WRAPS mod 2^32 (2000000000+2000000000 -> -294967296)
'       rather than throwing, so add32() is a thin wrapper over native `+`.
'     * `and`, `or`, `not` are native bitwise int32 operators.  `xor` is NOT an
'       infix operator in brs-node, so xor32() synthesises it from and/or/not.
'     * `<<` and `>>` exist and wrap to 32 bits.  brs-node's `>>` is logical,
'       but shr32() masks off the high bits anyway so real Roku (arithmetic
'       `>>`) produces the identical bit pattern.
'     * A double >= 2^31 saturates when assigned to an int32 (2147483648# ->
'       2147483647), hence NO word is stored as a double.  Only the message
'       bit-length is computed as a double, then split into signed int32 words.
'   All 32-bit operations go through add32 / xor32 / shr32 / rotr32; there is
'   no bare word arithmetic outside those helpers (and32 is a direct `and`).
'   The first representation considered was unsigned doubles + mod 2^32, but
'   that needs int32 casts for bitwise work and the cast saturates, so the
'   signed-int32 path above was chosen before any hash attempt.
' ============================================================================

' ---- primitive 32-bit helpers ---------------------------------------------

function add32(a as integer, b as integer) as integer
    ' native int32 addition wraps modulo 2^32 (verified, no overflow throw)
    return a + b
end function

function xor32(a as integer, b as integer) as integer
    ' brs-node has no infix `xor`; build it from bitwise and/or/not
    return (a and (not b)) or ((not a) and b)
end function

function shr32(x as integer, n as integer) as integer
    ' logical right shift by n (0..31), independent of >> sign-extension.
    ' brs-node's `x >> 0` wrongly saturates negative x to 2147483647, so n=0
    ' is handled without a shift at all.
    if n = 0 then
        return x
    end if
    keep = (1 << (32 - n)) - 1
    return (x >> n) and keep
end function

function rotr32(x as integer, n as integer) as integer
    ' rotate right by n (1..31): high (32-n) bits down, low n bits up
    hi = shr32(x, n)
    lo = x << (32 - n)
    return hi or lo
end function

' ---- constants ------------------------------------------------------------

function shaIVTable() as object
    return [1779033703, -1150833019, 1013904242, -1521486534, 1359893119, -1694144372, 528734635, 1541459225]
end function

function shaKTable() as object
    return [1116352408, 1899447441, -1245643825, -373957723, 961987163, 1508970993, -1841331548, -1424204075, -670586216, 310598401, 607225278, 1426881987, 1925078388, -2132889090, -1680079193, -1046744716, -459576895, -272742522, 264347078, 604807628, 770255983, 1249150122, 1555081692, 1996064986, -1740746414, -1473132947, -1341970488, -1084653625, -958395405, -710438585, 113926993, 338241895, 666307205, 773529912, 1294757372, 1396182291, 1695183700, 1986661051, -2117940946, -1838011259, -1564481375, -1474664885, -1035236496, -949202525, -778901479, -694614492, -200395387, 275423344, 430227734, 506948616, 659060556, 883997877, 958139571, 1322822218, 1537002063, 1747873779, 1955562222, 2024104815, -2067236844, -1933114872, -1866530822, -1538233109, -1090935817, -965641998]
end function

' ---- message schedule -----------------------------------------------------

function shaSchedule(msg as object, off as integer) as object
    w = [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    for i = 0 to 15
        p = off + i * 4
        w[i] = ((msg[p] << 24) or (msg[p + 1] << 16) or (msg[p + 2] << 8) or msg[p + 3])
    end for
    for i = 16 to 63
        x = w[i - 15]
        s0 = xor32(xor32(rotr32(x, 7), rotr32(x, 18)), shr32(x, 3))
        y = w[i - 2]
        s1 = xor32(xor32(rotr32(y, 17), rotr32(y, 19)), shr32(y, 10))
        w[i] = add32(add32(add32(w[i - 16], s0), w[i - 7]), s1)
    end for
    return w
end function

' ---- compression ----------------------------------------------------------

sub shaCompress(w as object, k as object, h as object)
    a = h[0]
    b = h[1]
    c = h[2]
    d = h[3]
    e = h[4]
    f = h[5]
    g = h[6]
    hh = h[7]
    for i = 0 to 63
        big1 = xor32(xor32(rotr32(e, 6), rotr32(e, 11)), rotr32(e, 25))
        ch = xor32((e and f), ((not e) and g))
        t1 = add32(add32(add32(add32(hh, big1), ch), k[i]), w[i])
        big0 = xor32(xor32(rotr32(a, 2), rotr32(a, 13)), rotr32(a, 22))
        maj = xor32(xor32((a and b), (a and c)), (b and c))
        t2 = add32(big0, maj)
        hh = g
        g = f
        f = e
        e = add32(d, t1)
        d = c
        c = b
        b = a
        a = add32(t1, t2)
    end for
    h[0] = add32(h[0], a)
    h[1] = add32(h[1], b)
    h[2] = add32(h[2], c)
    h[3] = add32(h[3], d)
    h[4] = add32(h[4], e)
    h[5] = add32(h[5], f)
    h[6] = add32(h[6], g)
    h[7] = add32(h[7], hh)
end sub

' ---- digest to lowercase hex ----------------------------------------------

function shaHexWords(h as object) as string
    digits = "0123456789abcdef"
    out = ""
    for i = 0 to 7
        for shift = 28 to 0 step -4
            if shift = 0 then
                nib = h[i] and 15          ' brs-node `>> 0` saturates negatives
            else
                nib = (h[i] >> shift) and 15
            end if
            out = out + Mid(digits, nib + 1, 1)
        end for
    end for
    return out
end function

' ---- public entry points --------------------------------------------------

function sha256BytesHex(ba as object) as string
    n = ba.Count()
    ' padding: 0x80, z zero bytes, 8 length bytes -> total multiple of 64
    padrem = n mod 64
    if padrem < 56 then
        z = 55 - padrem
    else
        z = 119 - padrem
    end if
    msg = CreateObject("roByteArray")
    for i = 0 to n - 1
        msg.Push(ba[i])
    end for
    msg.Push(128)
    for i = 1 to z
        msg.Push(0)
    end for
    ' 64-bit big-endian bit length (computed as a double, then split)
    bitlen = n * 8#
    hi = Int(bitlen / 4294967296#)
    lo = bitlen - hi * 4294967296#
    if lo >= 2147483648# then
        lo32 = lo - 4294967296#
    else
        lo32 = lo
    end if
    msg.Push(shr32(hi, 24) and 255)
    msg.Push(shr32(hi, 16) and 255)
    msg.Push(shr32(hi, 8) and 255)
    msg.Push(hi and 255)
    msg.Push(shr32(lo32, 24) and 255)
    msg.Push(shr32(lo32, 16) and 255)
    msg.Push(shr32(lo32, 8) and 255)
    msg.Push(lo32 and 255)

    k = shaKTable()
    h = shaIVTable()
    total = msg.Count()
    for off = 0 to total - 64 step 64
        w = shaSchedule(msg, off)
        shaCompress(w, k, h)
    end for
    return shaHexWords(h)
end function

function sha256Hex(s as string) as string
    ba = CreateObject("roByteArray")
    n = Len(s)
    for i = 1 to n
        cp = Asc(Mid(s, i, 1))
        if cp < 128 then
            ba.Push(cp)
        else if cp < 2048 then
            ba.Push(192 or (cp \ 64))
            ba.Push(128 or (cp and 63))
        else if cp < 65536 then
            ba.Push(224 or (cp \ 4096))
            ba.Push(128 or ((cp \ 64) and 63))
            ba.Push(128 or (cp and 63))
        else
            ba.Push(240 or (cp \ 262144))
            ba.Push(128 or ((cp \ 4096) and 63))
            ba.Push(128 or ((cp \ 64) and 63))
            ba.Push(128 or (cp and 63))
        end if
    end for
    return sha256BytesHex(ba)
end function
