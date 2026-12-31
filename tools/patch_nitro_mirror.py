#!/usr/bin/env python3
"""Two rear-view mirror fixes for nitro.exe, ported from the community "Ultimate Patch" for the base game
(Andy, codingandy.com; the mirror distance idea is from i76-everywhere by James Valentine).

1. A car that has stopped behind you is missing from the mirror until it drives off. The render-record push
   (0x498dc0) looks every car record (type 5 = mirror view, type 6 = main view) up in the per-frame vehicle
   table the main view fills; if the car is there the record is merged into that entry instead of queued,
   so the mirror's copy is never drawn. Fix: mirror records skip the lookup (je 0x4990c4 -> je 0x499139).
2. The mirror camera (built at 0x42c5e8) has a far distance of 100, so a car following at about that
   distance flickers in and out. Fix: 1000.

Only .text is touched, so this works before or after the clock patch.

usage: patch_nitro_mirror.py in.exe out.exe [FAR]
"""
import struct
import sys

TEXT_DELTA = 0x400C00


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    src, dst = sys.argv[1], sys.argv[2]
    far = float(sys.argv[3]) if len(sys.argv) == 4 else 1000.0
    data = bytearray(open(src, "rb").read())
    f32 = lambda v: struct.pack("<f", v)
    edits = [
        # context: mov eax,[ebx+0xc] / cmp eax,5 / je +5 / cmp eax,6
        (0x4990B7, bytes.fromhex("8b430c83f805740583f806"), bytes.fromhex("8b430c83f805747a83f806"),
         "mirror car records are queued, not merged (stopped cars show in the mirror)"),
        # context: push 1.0 (near) / push 100.0 (far) / push 1.0 (aspect)
        (0x42C5C7, bytes.fromhex("680000803f68") + f32(100.0) + bytes.fromhex("680000803f"),
         bytes.fromhex("680000803f68") + f32(far) + bytes.fromhex("680000803f"),
         "mirror camera far distance 100 -> %g" % far),
    ]
    for va, old, new, what in edits:
        off = va - TEXT_DELTA
        got = bytes(data[off:off + len(old)])
        if got != old:
            sys.exit("0x%X (VA 0x%X): expected %s, found %s (%s)" % (off, va, old.hex(), got.hex(), what))
        data[off:off + len(new)] = new
        diff = [i for i in range(len(old)) if old[i] != new[i]]
        print("0x%05X  %s -> %s  %s" % (off + diff[0], old[diff[0]:diff[-1] + 1].hex(), new[diff[0]:diff[-1] + 1].hex(), what))
    open(dst, "wb").write(data)


if __name__ == "__main__":
    main()
