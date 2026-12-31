#!/usr/bin/env python3
"""Make a copy of zdx5draw.dll (the Direct3D renderer) that clips to WIDTH x HEIGHT.

EXPERIMENTAL. Goes with patch_nitro_res.py + patch_nitro_res_d3d.py.

zdx5draw.dll takes the screen size from the game, with one exception: its two
polygon clippers (Render at 0x10001600, RenderNoClip's twin at 0x10001fa0) start
from a hard-coded rectangle {left 0, bottom 480, right 640, top 0}. With the game
at 1600x1200 that leaves the picture as a 640x480 crop in the top left corner.

Never edit the installed zdx5draw.dll; write a copy and let the launcher swap it in.

usage: patch_zdx5draw_screen.py in.dll out.dll WIDTH HEIGHT
"""
import struct
import sys


def main():
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    src, dst, w, h = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    data = bytearray(open(src, "rb").read())
    f32 = lambda v: struct.pack("<f", float(v))
    edits = [
        (0xA25, f32(480), f32(h), "clip rectangle bottom (Render)"),
        (0xA2C, f32(640), f32(w), "clip rectangle right (Render)"),
        (0x13C5, f32(480), f32(h), "clip rectangle bottom (second clipper)"),
        (0x13CC, f32(640), f32(w), "clip rectangle right (second clipper)"),
    ]
    for off, old, new, what in edits:
        # the constant sits in "mov dword [eax+4 or 8], imm32"
        if bytes(data[off - 3:off - 1]) != b"\xc7\x40" or bytes(data[off:off + 4]) != old:
            sys.exit("0x%X: expected %s, found %s (%s)" % (off, old.hex(), bytes(data[off:off + 4]).hex(), what))
        data[off:off + 4] = new
        print("0x%04X  %s -> %s  %s" % (off, old.hex(), new.hex(), what))
    open(dst, "wb").write(data)


if __name__ == "__main__":
    main()
