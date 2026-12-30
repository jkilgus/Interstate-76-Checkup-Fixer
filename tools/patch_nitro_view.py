#!/usr/bin/env python3
"""Multiply every map's view distance (far clip) in nitro.exe.

    python3 patch_nitro_view.py nitro.exe out.exe FACTOR

Stacks on top of patch_nitro_lod.py and patch_nitro_objlod.py. See docs/view-distance.md.
"""
import hashlib
import struct
import sys

LOAD_OFF = 0xB3C0A   # VA 0x4b480a, tail of the level loader that stores the map's view distance
ORIG = bytes.fromhex("db833f010000" "5b" "d91db4364f00" "c3" "9090909090909090")
# fild [ebx+0x13f]; fmul dword [0x4c0300]; pop ebx; fstp [0x4f36b4]; ret; nop; nop
NEW = bytes.fromhex("db833f010000" "d80d00034c00" "5b" "d91db4364f00" "c3" "9090")
K_OFF = 0xBF700      # VA 0x4c0300, unused slack at the end of .text, holds the multiplier


def main():
    src, dst, factor = sys.argv[1], sys.argv[2], float(sys.argv[3])
    data = bytearray(open(src, "rb").read())
    if bytes(data[LOAD_OFF:LOAD_OFF + len(ORIG)]) != ORIG:
        sys.exit("unexpected bytes at 0x%X, is this the right nitro.exe?" % LOAD_OFF)
    if bytes(data[K_OFF:K_OFF + 4]) != b"\0\0\0\0":
        sys.exit("slack at 0x%X is not empty" % K_OFF)
    data[LOAD_OFF:LOAD_OFF + len(NEW)] = NEW
    struct.pack_into("<f", data, K_OFF, factor)
    print("0x%X loader: %s" % (LOAD_OFF, NEW.hex()))
    print("0x%X multiplier %g (%s)" % (K_OFF, factor, data[K_OFF:K_OFF + 4].hex()))
    open(dst, "wb").write(data)
    print("sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
