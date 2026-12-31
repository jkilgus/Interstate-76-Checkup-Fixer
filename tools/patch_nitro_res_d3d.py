#!/usr/bin/env python3
"""Let the Direct3D renderer (nitro.exe -d3d, zdx5draw.dll) use the real internal resolution too.

EXPERIMENTAL. Apply after patch_nitro_res.py with the same WIDTH HEIGHT.

patch_nitro_res.py alone is enough for Glide. In Direct3D the game sets the display
mode itself through DirectDraw (code taken from the DirectX 5 "D3DApp" sample), and
that code only knows 640x480:

  * the display mode list keeps only modes up to 1024x768 that are in a small table
    (16 bit: 640x480 and 800x600; 8 bit menus: 640x480),
  * the start-up mode is "640x480, 16 bit" from that list.

So with only the first patch the screen was opened at 640x480 while the renderer was
told to draw 1600x1200 into it, and the Direct3D layer crashed when a mission loaded
(access violation in D3DImm.dll).

This raises the size limit, puts WIDTH x HEIGHT 16 bit in the table in place of
800x600, and makes it the start-up mode. The 8 bit menu mode is left alone.
The DirectDraw layer has to offer WIDTH x HEIGHT in 16 bit; if it does not, the game
falls back to 640x480 and the mismatch (and crash) is back.

usage: patch_nitro_res_d3d.py in.exe out.exe WIDTH HEIGHT
"""
import struct
import sys

TEXT_DELTA = 0x400C00


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    src, dst, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    data = bytearray(open(src, "rb").read())
    d32 = lambda v: struct.pack("<I", v)
    edits = [
        # EnumDisplayModes callback 0x48ae50: skip modes wider than 1024 or taller than 768
        (0x48AE7E, d32(1024), d32(max(w, 1024)), "mode list: largest width kept"),
        (0x48AE8D, d32(768), d32(max(h, 768)), "mode list: largest height kept"),
        # default mode after the list is sorted (0x48adc6): 640x480, 16 bit
        (0x48ADC7, d32(640), d32(w), "start-up mode width"),
        (0x48ADD2, d32(480), d32(h), "start-up mode height"),
        # driver-compatible mode search (0x492430): 640x480, 16 bit
        (0x492475, d32(640), d32(w), "driver mode search width"),
        (0x492483, d32(480), d32(h), "driver mode search height"),
    ]
    for va, old, new, what in edits:
        off = va - TEXT_DELTA
        got = bytes(data[off:off + 4])
        if got != old:
            sys.exit("0x%X (VA 0x%X): expected %s, found %s (%s)" % (off, va, old.hex(), got.hex(), what))
        data[off:off + 4] = new
        print("0x%05X  %s -> %s  %s" % (off, old.hex(), new.hex(), what))
    # allowed-mode tables in .data (VA 0x4ffc28): {640,480,16} {800,600,16} then {640,480,8}.
    # Found by content because the clock patch moves .data in the file.
    table = b"".join(d32(v) for v in (640, 480, 16, 800, 600, 16, 640, 480, 8))
    at = data.find(table)
    if at < 0 or data.find(table, at + 1) >= 0:
        sys.exit("allowed-mode table not found exactly once")
    off = at + 12
    old, new = bytes(data[off:off + 8]), d32(w) + d32(h)
    data[off:off + 8] = new
    print("0x%05X  %s -> %s  allowed 16 bit modes: 800x600 -> %dx%d" % (off, old.hex(), new.hex(), w, h))
    open(dst, "wb").write(data)


if __name__ == "__main__":
    main()
