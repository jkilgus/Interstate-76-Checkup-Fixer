#!/usr/bin/env python3
"""EDGES: ground squares are only merged when their edges are flat too.

The ground is drawn as a quadtree (0x4961b0). Before a square is drawn as one piece the game
checks how far the real ground is from it: for a 2x2 square only the centre point, for bigger ones
also four points halfway to the corners. The centre is compared with ONE diagonal and the middles
of the four edges are never looked at. Where a road cuts into a hill the fold can run so that the
centre passes exactly, and then the square stays merged however close you get, until the camera is
over it (about 7 units for a 2x2 square). At that moment it snaps into its real shape: a triangle
pops in beside the car. See docs/terrain-popin.md.

This adds the four edge midpoints to the check, with the game's own tolerance. Needs a build with
the CLOCK code space. New code at VA 0x4c0f88 and 0x4c0f00, called from 0x496511.

usage: patch_nitro_edges.py in.exe out.exe
"""
import hashlib
import struct
import sys

BASE = 0x400C00                    # VA - file offset in .text
LOOP, TAIL, END = 0x4C0F88, 0x4C0F00, 0x4C1000
HOOK, HOOK_OLD = 0x496511, "d9442410" "d81db04f4c00"      # fld [esp+0x10] / fcomp [0x4c4fb0]
SPLIT, HEIGHT, VERTS, HALF = 0x496643, 0x494FE0, 0x653FA0, 0x4C5014


def rel(at, size, to):
    return struct.pack("<i", to - (at + size))


def loop(movx):
    c = bytes.fromhex("53" "55" "8d6c244c" "6a04" "5b")    # push ebx (half the size) / push ebp / lea ebp,[esp+0x4c] (the 4 edges) / ebx = 4
    top = len(c)
    c += bytes.fromhex("8b4500" "0f%s08" "0f%s5002" % (movx, movx))     # the edge's two corner numbers
    c += b"\xA1" + struct.pack("<I", VERTS)
    c += bytes.fromhex("8d0c49" "8d1452" "8d0c88" "8d1490"     # ecx, edx = the two corners (x, y, z floats)
                       "d94104" "d84204" "83ec08"              # y0+y1 stays on the FPU / sub esp,8
                       "d94108" "d84208" "db5c2404" "d17c2404"     # z in the middle
                       "d901" "d802" "db1c24" "d13c24")            # x in the middle
    c += b"\xE8" + rel(LOOP + len(c), 5, HEIGHT)
    c += bytes.fromhex("890424" "db0424" "dcc0" "dee9" "d9e1"      # |y0+y1 - 2*height|
                       "da4c240c" "83c408"                         # * half the size = error * size, as the game does it
                       "d85c2420" "dfe0" "f6c441")                 # against the game's tolerance
    c += b"\x0F\x84" + rel(LOOP + len(c), 6, TAIL)                 # bigger: split
    c += bytes.fromhex("83c504" "4b")
    c += bytes([0x75, (top - (len(c) + 2)) & 0xFF])
    return c


def build(movx):
    a = loop(movx)
    split = bytes.fromhex("5d" "5b")
    split += b"\xE9" + rel(TAIL + len(split), 5, SPLIT)
    done_at = TAIL + len(split)
    a += b"\xE9" + rel(LOOP + len(a), 5, done_at)
    done = bytes.fromhex("5d" "5b" + HOOK_OLD)
    done += b"\xE9" + rel(done_at + len(done), 5, HOOK + 10)
    return a, split + done


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read())
    movx = bytes(d[0x4961C5 - BASE:0x4961C7 - BASE]).hex()          # 0fbf signed, 0fb7 after VTX2
    if movx not in ("0fbf", "0fb7"):
        sys.exit("unknown code at 0x4961c5: " + movx)
    a, t = build(movx[2:])
    if LOOP + len(a) > END:
        sys.exit("code too long by %d" % (LOOP + len(a) - END))
    for va, old, new in ((LOOP, bytes(len(a)), a), (TAIL, bytes(len(t)), t),
                         (HOOK, bytes.fromhex(HOOK_OLD), b"\xE9" + rel(HOOK, 5, LOOP) + b"\x90" * 5)):
        if bytes(d[va - BASE:va - BASE + len(old)]) != old:
            sys.exit("0x%x is not what this patch expects" % va)
        d[va - BASE:va - BASE + len(new)] = new
        print("0x%x  %d bytes" % (va, len(new)))
    open(sys.argv[2], "wb").write(d)
    print("wrote %s  sha256 %s" % (sys.argv[2], hashlib.sha256(d).hexdigest()))


if __name__ == "__main__":
    main()
