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

Second part: a square can be flat and still change brightness when it is split, because only its
corners carry light. The game only always splits a square when the camera is over it
(2 * d^2 < S^2). That becomes d < RADIUS for every size, so the change happens RADIUS cells away
(5 units each) and not beside the car. Code and constant at VA 0x4c0eb0, called from 0x49632e.

Third part: limits on a merged square's corners. Every small square beside a merged one adds its
corners to it, and the view cutting code (0x46bae0) has a stack buffer for 68 with no check. Full
detail beside a flat 32-cell square made 70 and crashed on Ruins. Squares of 32 cells and up are now
always split (the game did that from 64), so 64 corners is the most there can be, and a square with
more than MAXC corners is drawn as triangles by the game's own fallback (0x49706c). Code at VA
0x4c0ec8, called from 0x496de3.

usage: patch_nitro_edges.py in.exe out.exe [RADIUS in cells, default 40]
"""
import hashlib
import struct
import sys

BASE = 0x400C00                    # VA - file offset in .text
LOOP, TAIL, END = 0x4C0F88, 0x4C0F00, 0x4C1000
NEAR_VA, NEAR_HOOK, NEAR_OLD = 0x4C0EB0, 0x49632E, "d9442414" "dcc0"    # fld [esp+0x14] (d^2) / fadd st,st
BIG, MAXC = 0x4962A3, 24                                   # cmp ebx,0x20 (half the size in cells)
CAP_VA, CAP_HOOK, CAP_OLD, FAN = 0x4C0EC8, 0x496DE3, "3bd9" "0f8581020000", 0x49706C    # cmp ebx,ecx / jne FAN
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


def near(r):
    c = bytes.fromhex("d9442414" "d8c9" "d80d") + struct.pack("<I", NEAR_VA + 20)      # d^2 * S^2 / RADIUS^2, the game compares it with S^2
    c += b"\xE9" + rel(NEAR_VA + len(c), 5, NEAR_HOOK + 6)
    return c.ljust(20, b"\x90") + struct.pack("<f", 1 / (r * r))


def cap():
    c = bytes.fromhex("3bd9" "0f85") + rel(CAP_VA + 2, 6, FAN)
    c += bytes([0x83, 0xFF, MAXC]) + b"\x0F\x8F" + rel(CAP_VA + 11, 6, FAN)      # cmp edi (corners),MAXC / jg
    return c + b"\xE9" + rel(CAP_VA + len(c), 5, CAP_HOOK + 8)


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read())
    movx = bytes(d[0x4961C5 - BASE:0x4961C7 - BASE]).hex()          # 0fbf signed, 0fb7 after VTX2
    if movx not in ("0fbf", "0fb7"):
        sys.exit("unknown code at 0x4961c5: " + movx)
    k = float(sys.argv[3]) if len(sys.argv) > 3 else 40.0
    a, t = build(movx[2:])
    n, m = near(k), cap()
    if LOOP + len(a) > END:
        sys.exit("code too long by %d" % (LOOP + len(a) - END))
    for va, old, new in ((LOOP, bytes(len(a)), a), (TAIL, bytes(len(t)), t), (NEAR_VA, bytes(len(n)), n),
                         (NEAR_HOOK, bytes.fromhex(NEAR_OLD), b"\xE9" + rel(NEAR_HOOK, 5, NEAR_VA) + b"\x90"),
                         (BIG, bytes.fromhex("83fb20"), bytes.fromhex("83fb10")), (CAP_VA, bytes(len(m)), m),
                         (CAP_HOOK, bytes.fromhex(CAP_OLD), b"\xE9" + rel(CAP_HOOK, 5, CAP_VA) + b"\x90" * 3),
                         (HOOK, bytes.fromhex(HOOK_OLD), b"\xE9" + rel(HOOK, 5, LOOP) + b"\x90" * 5)):
        if bytes(d[va - BASE:va - BASE + len(old)]) != old:
            sys.exit("0x%x is not what this patch expects" % va)
        d[va - BASE:va - BASE + len(new)] = new
        print("0x%x  %d bytes" % (va, len(new)))
    open(sys.argv[2], "wb").write(d)
    print("wrote %s  sha256 %s" % (sys.argv[2], hashlib.sha256(d).hexdigest()))


if __name__ == "__main__":
    main()
