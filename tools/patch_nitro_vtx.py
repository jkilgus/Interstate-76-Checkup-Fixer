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

With --wide it goes further, for 4x view distance on top of long rings:
the vertex indices are read unsigned (movsx -> movzx at 21 places; the one at
0x496846 reads a signed coordinate and is left alone), so each
array holds 65,536 vertices (block 0x180000, texture coordinates at +0xC0000),
and the terrain arena and polygon queue get 4 MB each, the depth nodes 1 MB.

usage: patch_nitro_vtx.py nitro.exe out.exe [--wide]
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


MOVSX_SITES = [
    0x4961c5, 0x4961ce, 0x496289, 0x4962a6, 0x4967ec, 0x496831,
    0x4968d3, 0x4968e5, 0x496afd, 0x496b39, 0x496b70, 0x496bab, 0x496bfb,
    0x496c0d, 0x496c2d, 0x496c40, 0x496c6b, 0x496c6f, 0x49722a, 0x497269,
    0x4972ac,
]

WIDE_EDITS = [
    (0x30FF5, "6800000400", "6800001800", "vertex block reserve 0x40000 -> 0x180000"),
    (0x30FFA, "68e0a50100", "6800001800", "vertex block commit 0x1A5E0 -> 0x180000"),
    (0x31022, "05f0d20000", "0500000c00", "texcoord array offset 0xD2F0 -> 0xC0000"),
    (0x3102C, "6800000800", "6800004000", "terrain arena reserve 0x80000 -> 0x400000"),
    (0x31031, "6800000800", "6800004000", "terrain arena commit 0x80000 -> 0x400000"),
    (0x97D60, "6800000400", "6800004000", "polygon queue reserve -> 0x400000"),
    (0x97D65, "6850a50500", "6800004000", "polygon queue commit 0x5A550 -> 0x400000"),
    (0x97D81, "6800000400", "6800001000", "depth nodes reserve 0x40000 -> 0x100000"),
    (0x97D86, "6800f40100", "6800001000", "depth nodes commit 0x1F400 -> 0x100000"),
] + [
    # movsx r32, word [..] (0F BF) -> movzx (0F B7): vertex indices 0..65535
    (va - 0x400C00, "0fbf", "0fb7", "vertex index read unsigned at 0x%x" % va)
    for va in MOVSX_SITES
]


def main():
    args = [a for a in sys.argv[1:] if a != "--wide"]
    wide = "--wide" in sys.argv[1:]
    if len(args) != 2:
        sys.exit(__doc__)
    sys.argv[1:] = args
    data = bytearray(open(sys.argv[1], "rb").read())
    for off, old, new, what in (WIDE_EDITS if wide else EDITS):
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        got = bytes(data[off:off + len(old)])
        if got != old:
            sys.exit("0x%X: expected %s, found %s (%s)" % (off, old.hex(), got.hex(), what))
        data[off:off + len(new)] = new
        print("0x%05X  %s -> %s  %s" % (off, old.hex(), new.hex(), what))
    open(sys.argv[2], "wb").write(data)


if __name__ == "__main__":
    main()
