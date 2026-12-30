#!/usr/bin/env python3
"""Push out object (vehicle, scenery) detail switching and vehicle shadows in nitro.exe.

    python3 patch_nitro_objlod.py nitro.exe out.exe FACTOR

Works on the original exe or on one already patched by patch_nitro_lod.py.
See docs/object-popin.md for what the two numbers do.
"""
import hashlib
import struct
import sys

# file offset, original float, what it is
SCALE_OFF = 0xC3004   # VA 0x4c4804: 1.0, numerator of the detail-picker scale
SHADOW_OFF = 0xC3010  # VA 0x4c4810: 50.0, shadows are only queued nearer than this


def main():
    src, dst, factor = sys.argv[1], sys.argv[2], float(sys.argv[3])
    data = bytearray(open(src, "rb").read())
    if struct.unpack_from("<f", data, SCALE_OFF)[0] != 1.0:
        sys.exit("unexpected bytes at 0x%X, is this the right nitro.exe?" % SCALE_OFF)
    if struct.unpack_from("<f", data, SHADOW_OFF)[0] != 50.0:
        sys.exit("unexpected bytes at 0x%X, is this the right nitro.exe?" % SHADOW_OFF)
    struct.pack_into("<f", data, SCALE_OFF, 1.0 / factor)
    struct.pack_into("<f", data, SHADOW_OFF, 50.0 * factor)
    print("0x%X detail scale 1 -> %g (%s)" % (SCALE_OFF, 1.0 / factor, data[SCALE_OFF:SCALE_OFF + 4].hex()))
    print("0x%X shadow range 50 -> %g (%s)" % (SHADOW_OFF, 50.0 * factor, data[SHADOW_OFF:SHADOW_OFF + 4].hex()))
    open(dst, "wb").write(data)
    print("sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
