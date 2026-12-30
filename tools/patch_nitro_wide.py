#!/usr/bin/env python3
"""Widescreen for the driving view: widen every camera so that a 4:3 Glide
picture stretched over a wide screen shows correct shapes and more to the sides.

EXPERIMENTAL. Glide only has 4:3 screen sizes, so the game keeps drawing a 4:3
frame (use it with patch_nitro_res.py at 1600x1200) and the Glide wrapper
stretches that frame over the whole screen (dgVoodoo: ScalingMode = stretched,
[Glide] Resolution = the screen's own size). To cancel the stretch, the camera
builder 0x469dd0(out, surface, fov, aspect, far, near) gets both tan(fov/2) and
the aspect number multiplied by K = (screen aspect) / (4/3). That keeps the
vertical field of view and widens the horizontal one (hor+), and the frustum
planes follow because they are derived from the same two numbers.

    focal_x = (W/2) * zoom / tan(fov/2)      focal_y = -aspect * focal_x

All 22 callers of 0x469dd0 (chase, cockpit, mirror, death and script cameras)
go through the one hook. 2D drawn straight into the frame buffer (HUD text,
radar) is NOT corrected and comes out K times too wide.

Needs the code cave made by patch_nitro_clock.py, so apply this AFTER it.

usage: patch_nitro_wide.py in.exe out.exe [ASPECT_W ASPECT_H]   (default 16 9)
"""
import struct
import sys

TEXT_DELTA = 0x400C00
HOOK = 0x469ED3          # fld [esp+0xc] ; fdiv [esp+0x10]  (sin/cos of fov/2)
HOOK_OLD = bytes.fromhex("d944240cd8742410")
CAVE = 0x4C0700          # free part of the clock patch's cave (it ends at 0x4c0602)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    aw, ah = (float(sys.argv[3]), float(sys.argv[4])) if len(sys.argv) > 4 else (16.0, 9.0)
    k = (aw / ah) / (4.0 / 3.0)
    if not 1.0 <= k <= 2.2:
        sys.exit("aspect out of range (the game clamps the field of view at 135 degrees)")
    data = bytearray(open(src, "rb").read())

    kaddr = CAVE + 0x30
    code = bytes.fromhex("d9842490000000")                 # fld  dword [esp+0x90]   aspect in the local camera
    code += b"\xd8\x0d" + struct.pack("<I", kaddr)          # fmul dword [K]
    code += bytes.fromhex("d99c2490000000")                 # fstp dword [esp+0x90]
    code += bytes.fromhex("d9442410")                       # fld  dword [esp+0x10]   sin(fov/2)
    code += bytes.fromhex("d8742414")                       # fdiv dword [esp+0x14]   cos(fov/2)
    code += b"\xd8\x0d" + struct.pack("<I", kaddr)          # fmul dword [K]
    code += b"\xc3"                                         # ret
    assert len(code) <= 0x30
    blob = code.ljust(0x30, b"\x90") + struct.pack("<f", k)

    co = CAVE - TEXT_DELTA
    if len(data) < co + len(blob) or any(data[co:co + len(blob)]):
        sys.exit("no free cave at 0x%x: apply patch_nitro_clock.py first" % CAVE)
    ho = HOOK - TEXT_DELTA
    if bytes(data[ho:ho + 8]) != HOOK_OLD:
        sys.exit("unexpected bytes at 0x%x: %s" % (HOOK, data[ho:ho + 8].hex()))
    data[co:co + len(blob)] = blob
    data[ho:ho + 8] = b"\xe8" + struct.pack("<i", CAVE - (HOOK + 5)) + b"\x90\x90\x90"
    open(dst, "wb").write(data)
    print("camera widened by %.4f for %g:%g" % (k, aw, ah))
    print("  file 0x%X: %s" % (ho, bytes(data[ho:ho + 8]).hex()))
    print("  file 0x%X: %s" % (co, blob.hex()))


if __name__ == "__main__":
    main()
