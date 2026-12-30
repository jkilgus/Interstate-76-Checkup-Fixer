"""Push Nitro's terrain detail rings further out (less pop-in).

Usage: python3 patch_nitro_lod.py nitro.exe out.exe FACTOR
FACTOR 2 = rings twice as far, 4 = four times as far. Only the "High"
Terrain Resolution setting is changed. See docs/terrain-popin.md.
"""
import struct, sys, hashlib

ORIG_SHA = None  # filled in docs; script checks the bytes it replaces instead
SITES = [  # (file offset of the float immediate, original value) for Terrain Resolution = High
    (0x94BD8, 40.0, "ring"),            # fcn 0x4957b0: mov [0x5009a8], 40.0
    (0x94BE2, 0.0017343750223517418, "tol"),  # fcn 0x4957b0: mov [0x5009ac], 1/576.6
    (0x9748B, 40.0, "ring"),            # fcn 0x498060: same pair, set at level load
    (0x97495, 0.0017343750223517418, "tol"),
]

def main():
    src, dst, factor = sys.argv[1], sys.argv[2], float(sys.argv[3])
    d = bytearray(open(src, "rb").read())
    for off, orig, kind in SITES:
        cur = struct.unpack_from("<f", d, off)[0]
        want = struct.unpack("<f", struct.pack("<f", orig))[0]
        assert cur == want, "unexpected bytes at %#x: %r" % (off, cur)
        assert d[off-6:off-4] == b"\xC7\x05", "not a mov [mem], imm32 at %#x" % off
        # ring distance grows with sqrt(ring value); tolerance shrinks so far bumps pop less
        new = orig * factor * factor if kind == "ring" else orig / (factor * factor)
        struct.pack_into("<f", d, off, new)
        print("%#x %s %g -> %g (%s)" % (off, kind, orig, new, d[off:off+4].hex()))
    open(dst, "wb").write(d)
    print("sha256", hashlib.sha256(d).hexdigest())

main()
