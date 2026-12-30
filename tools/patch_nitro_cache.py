#!/usr/bin/env python3
"""Enlarge the game's private texture and geometry caches in nitro.exe.

    python3 patch_nitro_cache.py nitro.exe out.exe

The 1998 sizes (6 MB of textures, 2 MB of models on a 64 MB PC) are too small once the view
distance and detail patches put far more of the map on screen. Stacks on the other patches.
See docs/view-distance.md.
"""
import hashlib
import sys

EDITS = [
    # file offset, original bytes, new bytes, what
    (0x3ACD5, "81c100006000", "81c100000004", "texture heap 6 MB -> 64 MB (VA 0x43b8d5)"),
    (0x39B2A, "0580841e00", "0500000002", "geometry heap 2 MB -> 32 MB (VA 0x43a72a)"),
]


def main():
    src, dst = sys.argv[1], sys.argv[2]
    data = bytearray(open(src, "rb").read())
    for off, old, new, what in EDITS:
        old, new = bytes.fromhex(old), bytes.fromhex(new)
        if bytes(data[off:off + len(old)]) != old:
            sys.exit("unexpected bytes at 0x%X, is this the right nitro.exe?" % off)
        data[off:off + len(new)] = new
        print("0x%X %s" % (off, what))
    open(dst, "wb").write(data)
    print("sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
