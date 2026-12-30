#!/usr/bin/env python3
"""Push out nitro.exe's ground texture detail bands and the scrub brush ring.

--tex N    The textured terrain path (0x4973d0) picks one of 7 ground texture
           levels per 8x8 block: level = 0x88 - exponent(width * 40 * scale),
           clamped to 0..6, where width is the 640 the game thinks it renders
           at. That is the visible "shade rings" on the ground and road. N
           lowers the 0x88 by N, so every band sits 2^N times further out.
           At 2160 lines instead of 480, N = 2 gives about the texel density
           the game was tuned for.

--scrub    Ground clutter (0x45f150) is a fixed pattern in a 100 unit tile,
           repeated over a 3x3 block of tiles around the camera and culled
           at depth 120. This repeats it over 5x5 tiles (table moved to the
           unused end of .text at 0x4c0308) and culls at 240, so scrub shows
           twice as far out.

usage: patch_nitro_ground.py nitro.exe out.exe [--tex N] [--scrub]
"""
import struct
import sys

TEXT_DELTA = 0x400C00          # VA - file offset inside .text
TABLE_VA = 0x4C0308            # 25 x (dx, dz) floats, in .text slack
TABLE_OFF = TABLE_VA - TEXT_DELTA


def put(data, off, old, new, what):
    got = bytes(data[off:off + len(old)])
    if got != old:
        sys.exit("0x%X: expected %s, found %s (%s)" % (off, old.hex(), got.hex(), what))
    data[off:off + len(new)] = new
    print("0x%05X  %s -> %s  %s" % (off, old.hex(), new.hex() if len(new) < 12 else "(%d bytes)" % len(new), what))


def main():
    args = sys.argv[1:]
    tex = 0
    scrub = False
    files = []
    i = 0
    while i < len(args):
        if args[i] == "--tex":
            tex = int(args[i + 1]); i += 2
        elif args[i] == "--scrub":
            scrub = True; i += 1
        else:
            files.append(args[i]); i += 1
    if len(files) != 2 or not (tex or scrub) or not 0 <= tex <= 6:
        sys.exit(__doc__)
    data = bytearray(open(files[0], "rb").read())

    if tex:
        put(data, 0x96842, bytes.fromhex("b888000000"),
            bytes([0xB8, 0x88 - tex, 0, 0, 0]), "terrain texture level bias, %d levels finer" % tex)

    if scrub:
        table = b"".join(struct.pack("<ff", dx * 100.0, dz * 100.0)
                         for dz in range(-2, 3) for dx in range(-2, 3))
        put(data, TABLE_OFF, bytes(len(table)), table, "5x5 clutter tile table at 0x%x" % TABLE_VA)
        first = struct.pack("<I", TABLE_VA + 4)
        end = struct.pack("<I", TABLE_VA + 4 + len(table))
        put(data, 0x5E6CA, bytes.fromhex("b8eca24f00"), b"\xb8" + first, "tile loop start")
        put(data, 0x5E6D7, bytes.fromhex("b8eca24f00"), b"\xb8" + first, "tile loop restart")
        put(data, 0x5E9F5, bytes.fromhex("3d34a34f00"), b"\x3d" + end, "tile loop end")
        put(data, 0xC3258, bytes.fromhex("0100f042"), struct.pack("<f", 240.0), "clutter cull depth 120 -> 240")

    open(files[1], "wb").write(data)


if __name__ == "__main__":
    main()
