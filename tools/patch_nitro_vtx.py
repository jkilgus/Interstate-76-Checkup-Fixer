#!/usr/bin/env python3
"""Lift nitro.exe's 4,500 terrain vertex ceiling.

The game keeps terrain vertex positions and their texture coordinates in ONE
block: positions at [0x653fa0], texture coordinates 54,000 bytes (4,500 x 12)
further in at [0x653f6c]. Nothing checks the count, so vertex 4,500 and up
overwrite the texture coordinates of vertex 0 and up. Stock settings never get
there; longer terrain rings / view distance do, and the ground goes flat and
smeared while the sky picks up ground texture.

This patch makes the block 0xC0000 bytes, committed up front, and moves the
texture coordinates to +0x60000, so each array holds 32,768 vertices (the most
the game's signed 16-bit vertex indices can address anyway). It also doubles
the two per-frame buffers that were next in line: the terrain work arena
(0x80000 -> 0x100000) and the polygon queue (370,000 -> 0x100000 bytes).

usage: patch_nitro_vtx.py nitro.exe out.exe
"""
import sys

EDITS = [
    # file offset, original, replacement, what
    (0x30FF5, "6800000400", "6800000c00", "vertex block reserve 0x40000 -> 0xC0000"),
    (0x30FFA, "68e0a50100", "6800000c00", "vertex block commit 0x1A5E0 -> 0xC0000"),
    (0x31022, "05f0d20000", "0500000600", "texcoord array offset 0xD2F0 -> 0x60000"),
    (0x3102C, "6800000800", "6800001000", "terrain arena reserve 0x80000 -> 0x100000"),
    (0x31031, "6800000800", "6800001000", "terrain arena commit 0x80000 -> 0x100000"),
    (0x97D60, "6800000400", "6800001000", "polygon queue reserve -> 0x100000"),
    (0x97D65, "6850a50500", "6800001000", "polygon queue commit 0x5A550 -> 0x100000"),
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], "rb").read())
    for off, old, new, what in EDITS:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        got = bytes(data[off:off + len(old)])
        if got != old:
            sys.exit("0x%X: expected %s, found %s (%s)" % (off, old.hex(), got.hex(), what))
        data[off:off + len(new)] = new
        print("0x%05X  %s -> %s  %s" % (off, old.hex(), new.hex(), what))
    open(sys.argv[2], "wb").write(data)


if __name__ == "__main__":
    main()
