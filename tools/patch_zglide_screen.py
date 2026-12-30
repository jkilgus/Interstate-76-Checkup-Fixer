#!/usr/bin/env python3
"""Screen-size edits for zglide.dll (the game's Glide layer), to go with
patch_nitro_res.py and patch_nitro_wide.py. Work on a COPY that the launcher
swaps in for the run; apply after the texture-cache fixes (patch-zglide.ps1),
which touch other bytes.

    patch_zglide_screen.py in.dll out.dll WIDTH HEIGHT [ASPECT_W ASPECT_H]

WIDTH HEIGHT   Glide resolution to open: 800 600, 1024 768, 1280 1024, 1600 1200
               (byte after "push" at file 0x119A, before grSstWinOpen).
ASPECT_W _H    widescreen, e.g. 16 9: the game is told its screen is only
               LW = WIDTH * (4/3) / aspect wide (see patch_nitro_wide.py), so
               - every X handed to Glide gets MARGIN = (WIDTH - LW) / 2 added: the 11
                 X sites that add the snap bias 786432.0 at 0x1001fd34 read a new
                 constant 786432 + MARGIN in the free tail of .rdata instead;
               - zglide's own polygon clipper ({xmin 0.5, xmax W-1, ymax H-1, ymin 0}
                 at 0x1001f740) starts MARGIN further left.
The relocation entries of the 11 operands stay valid: only the address changes.
"""
import struct
import sys

MODES = {(800, 600): 0x08, (1024, 768): 0x0C, (1280, 1024): 0x0D, (1600, 1200): 0x0E}
X_OPERANDS = [0x19B7, 0x1A4F, 0x1AE5, 0x1B93, 0x1C49, 0x1D13, 0x1DB1, 0x1E2E, 0x1F75, 0x2048, 0x2120]
CONST_FILE, CONST_VA = 0x189FC, 0x100199FC
BIAS_VA = 0x1001FD34


def put(data, off, old, new, what):
    if bytes(data[off:off + len(old)]) != old:
        sys.exit("%s: unexpected bytes at file 0x%x: %s" % (what, off, bytes(data[off:off + len(old)]).hex()))
    data[off:off + len(new)] = new
    print("  file 0x%X: %s -> %s   (%s)" % (off, old.hex(), new.hex(), what))


def main():
    a = sys.argv[1:]
    if len(a) not in (4, 6):
        sys.exit(__doc__)
    w, h = int(a[2]), int(a[3])
    if (w, h) not in MODES:
        sys.exit("pick one of %s" % sorted(MODES))
    data = bytearray(open(a[0], "rb").read())
    put(data, 0x119A, b"\x6a\x07", bytes([0x6A, MODES[(w, h)]]), "grSstWinOpen resolution")
    if len(a) == 6:
        aspect = float(a[4]) / float(a[5])
        lw = int(round(w * (4.0 / 3.0) / aspect / 4.0)) * 4
        margin = (w - lw) // 2
        put(data, CONST_FILE, b"\0\0\0\0", struct.pack("<f", 786432.0 + margin), "X bias + margin %d" % margin)
        for off in X_OPERANDS:
            put(data, off, struct.pack("<I", BIAS_VA), struct.pack("<I", CONST_VA), "X site")
        put(data, 0x1105, bytes.fromhex("c70540f70110") + struct.pack("<f", 0.5),
            bytes.fromhex("c70540f70110") + struct.pack("<f", 0.5 - margin), "clip left edge")
    open(a[1], "wb").write(data)


if __name__ == "__main__":
    main()
