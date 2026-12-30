#!/usr/bin/env python3
"""Make nitro.exe start its Glide device at a real internal resolution instead of 640x480.

EXPERIMENTAL. The game's Glide start-up hard-codes 640x480 in four routines and
enables only the 640x480 entry of its screen mode table (0x4fc39c, 9 modes up to
1600x1200). This rewrites those constants. The Glide layer (zglide.dll) must ask
for the matching Glide resolution too: byte at zglide file offset 0x119B
(push 7 = GR_RESOLUTION_640x480 before grSstWinOpen) becomes 0x08 for 800x600,
0x0C for 1024x768, 0x0D for 1280x1024, 0x0E for 1600x1200.

Only .text is touched, so this can be applied before or after patch_nitro_clock.py.

usage: patch_nitro_res.py in.exe out.exe WIDTH HEIGHT
"""
import struct
import sys

TEXT_DELTA = 0x400C00
MODES = {(800, 600): 0x08, (1024, 768): 0x0C, (1280, 1024): 0x0D, (1600, 1200): 0x0E}


def main():
    src, dst, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    if (w, h) not in MODES:
        sys.exit("pick one of %s (the game's mode table and Glide both need to know it)" % sorted(MODES))
    data = bytearray(open(src, "rb").read())
    d32 = lambda v: struct.pack("<I", v)
    W, H = d32(640), d32(480)
    mask_old, mask_new = d32(0xE00001E0), d32(0xE0000000)
    edits = [
        # device request filled at 0x4928f0 (start-up type 0)
        (0x4929A9, W, d32(w), "device request width"),
        (0x4929B1, H, d32(h), "device request height"),
        # window + mode table, start-up type 0 (0x492a10)
        (0x492A17, H, d32(h), "type 0 height"),
        (0x492A1F, W, d32(w), "type 0 width"),
        (0x492A25, mask_old, mask_new, "type 0 height bitfield mask"),
        (0x492BA1, W, d32(w), "type 0 mode table match (screen)"),
        (0x492BA9, W, d32(w), "type 0 mode table match (view)"),
        # window + mode table, start-up type 1 (0x493440)
        (0x49345F, H, d32(h), "type 1 height"),
        (0x493467, W, d32(w), "type 1 width"),
        (0x49346D, mask_old, mask_new, "type 1 height bitfield mask"),
        (0x4935EA, W, d32(w), "type 1 mode table match (screen)"),
        (0x4935F2, W, d32(w), "type 1 mode table match (view)"),
        # device request filled at 0x493750 (start-up type 1)
        (0x49375B, H, d32(h), "type 1 request height"),
        (0x49376F, W, d32(w), "type 1 request width"),
        (0x4937CC, d32(1280), d32(w * 2), "frame pitch in bytes (16 bit)"),
        (0x4937DC, d32(639), d32(w - 1), "clip right"),
        (0x4937E7, d32(479), d32(h - 1), "clip bottom"),
        # per-frame LockDisplay wrapper 0x493990: frame surface height and clip rectangle
        (0x4939D2, H, d32(h), "frame surface height"),
        (0x4939F0, d32(479), d32(h - 1), "frame surface clip bottom"),
        (0x4939F5, d32(639), d32(w - 1), "frame surface clip right"),
    ]
    # screen border lines drawn by 0x491e70 (float vertices)
    f32 = lambda v: struct.pack("<f", float(v))
    for va in (0x491EDF, 0x491F28, 0x492045, 0x49209E):
        edits.append((va, f32(640), f32(w), "border line x = width"))
    for va in (0x491F30, 0x491F94, 0x4920A6, 0x49210A):
        edits.append((va, f32(480), f32(h), "border line y = height"))
    for va in (0x491FFC, 0x4920FF):
        edits.append((va, f32(639), f32(w - 1), "border line x = width - 1"))
    for va in (0x491E9E, 0x491EE7):
        edits.append((va, f32(479), f32(h - 1), "border line y = height - 1"))
    for va, old, new, what in edits:
        off = va - TEXT_DELTA
        got = bytes(data[off:off + len(old)])
        if got != old:
            sys.exit("0x%X (VA 0x%X): expected %s, found %s (%s)" % (off, va, old.hex(), got.hex(), what))
        data[off:off + len(new)] = new
        print("0x%05X  %s -> %s  %s" % (off, old.hex(), new.hex(), what))
    open(dst, "wb").write(data)
    print("zglide.dll: set byte at file offset 0x119B to 0x%02X" % MODES[(w, h)])


if __name__ == "__main__":
    main()
