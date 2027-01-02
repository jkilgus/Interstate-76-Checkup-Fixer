#!/usr/bin/env python3
"""SMOKE: smoke, explosions and other flat pictures are drawn once again (fix for the ZBUF patch).

ZBUF tests camera-facing pictures 1.6 times nearer (things on roads 2.5 times) by multiplying 1/z, u/z and v/z
of every corner. 14 of the game's drawing modes, smoke's 0x8c among them, carry plain u and v there instead of
u/z and v/z, so the picture itself was repeated 1.6 times across and down: puffs cut off in straight lines, one
explosion looking like four. For those modes only 1/z is multiplied now; how near they are tested is unchanged.

usage: patch_nitro_smoke.py in.exe out.exe      (in.exe needs ZBUF; 1 jump + code in free space at VA 0x4c0610)
"""
import hashlib, struct, sys
SITE, BACK, CAVE, END = 0x4C0D37, 0x4C0D65, 0x4C0610, 0x4C0740
SCL = struct.pack("<I", 0x673EB4).hex()
OLD = bytes.fromhex("".join("d942%sd80d%sd95a%s" % (o, SCL, o) for o in ("08", "0c", "10")) + "83c2184e0f85d2ffffff")
PLAIN = (0x44, 0x46, 0x4C, 0x4E, 0x5C, 0x5E, 0x84, 0x85, 0x8C, 0x8D, 0x9C, 0x9D, 0xA4, 0xC4)   # groundtex/spritetest.py finds these

def code():
    mul = lambda o: "d942%sd80d%sd95a%s" % (o, SCL, o)
    bits = bytearray(32)
    for f in PLAIN: bits[f >> 3] |= 1 << (f & 7)
    def asm(table):
        c = bytes.fromhex("8b44240c" "0fa305") + struct.pack("<I", table) + bytes.fromhex("19c0")   # eax = drawing mode -> -1 if plain u, v
        body = bytes.fromhex(mul("08") + "85c0" "7518" + mul("0c") + mul("10") + "83c218" "4e")
        c += body + b"\x75" + struct.pack("<b", -(len(body) + 2))
        return c + b"\xE9" + struct.pack("<i", BACK - (CAVE + len(c) + 5))
    n = (len(asm(0)) + 3) & ~3
    return asm(CAVE + n).ljust(n, b"\x90") + bytes(bits)

def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00; c = code()
    if bytes(d[off(SITE):off(SITE) + len(OLD)]) != OLD: sys.exit("no ZBUF loop at 0x%x (already patched, or a build without ZBUF)" % SITE)
    if CAVE + len(c) > END or any(d[off(CAVE):off(END)]): sys.exit("the space at 0x%x is taken" % CAVE)
    d[off(CAVE):off(CAVE) + len(c)] = c; d[off(SITE):off(SITE) + 5] = b"\xE9" + struct.pack("<i", CAVE - SITE - 5)
    open(sys.argv[2], "wb").write(d); print("wrote %s  sha256 %s" % (sys.argv[2], hashlib.sha256(d).hexdigest()))

if __name__ == "__main__": main()
