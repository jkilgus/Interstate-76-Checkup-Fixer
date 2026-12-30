#!/usr/bin/env python3
"""Push out the two distance limits in nitro.exe's road drawing (0x494590 loop).

Each frame the game walks every road segment and, per road quad, takes the
view depth of the quad's midpoint:

  depth > 450.0  (float at VA 0x4c4f68)  the quad is not drawn at all. Past
                 that you only see the blurry road painted into the terrain
                 texture.
  depth < 60.0   (float at VA 0x4c4f6c)  the quad uses the 10 "near" road
                 textures of its road type; otherwise the 10 "far" ones
                 (table 0x5006a0, 20 entries per road type). The far set is a
                 different shade, which is the visible band across the road.

Both floats have exactly one user each.

usage: patch_nitro_road.py nitro.exe out.exe [--near 480] [--far 1800]

Apply before patch_nitro_clock.py (that one moves .rdata).
"""
import struct, sys

FAR_OFF, NEAR_OFF = 0xC3768, 0xC376C      # unexpanded exe (.rdata at file 0xBF800)


def main():
    args = sys.argv[1:]
    near, far = 480.0, 1800.0
    if "--near" in args:
        i = args.index("--near"); near = float(args[i + 1]); del args[i:i + 2]
    if "--far" in args:
        i = args.index("--far"); far = float(args[i + 1]); del args[i:i + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    data = bytearray(open(args[0], "rb").read())
    if len(data) != 1071104:
        sys.exit("expected the unexpanded nitro.exe (1,071,104 bytes); apply this before the clock patch")
    if struct.unpack_from("<f", data, FAR_OFF)[0] != 450.0 or struct.unpack_from("<f", data, NEAR_OFF)[0] != 60.0:
        sys.exit("road distance floats are not the stock 450.0 / 60.0; already patched or wrong exe")
    struct.pack_into("<f", data, FAR_OFF, far)
    struct.pack_into("<f", data, NEAR_OFF, near)
    open(args[1], "wb").write(data)
    print("road drawn out to %g (was 450), near road textures out to %g (was 60)" % (far, near))


if __name__ == "__main__":
    main()
