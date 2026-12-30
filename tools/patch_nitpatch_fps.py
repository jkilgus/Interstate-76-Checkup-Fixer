#!/usr/bin/env python3
"""Change the in-mission frame cap of the 2019 nitpatch.dll.

    python3 patch_nitpatch_fps.py nitpatch.dll out.dll FPS

nitpatch.dll (SHA-256 a9a1898e...1d51) holds the in-mission frame interval as a
float at file offset 0x1A54: 0.05 s, which is 20 FPS. This writes 1/FPS there.

Only raise the cap together with patch_nitro_clock.py in nitro.exe: without it
the game's clock steps every 15.6 ms and several things (clouds, camera keys,
death camera, flamethrower, mortar arc, computer drivers) run per frame, so they
speed up with the frame rate. See docs/frame-rate.md.
"""
import hashlib
import struct
import sys

OFF = 0x1A54


def main():
    if len(sys.argv) != 4:
        sys.exit(__doc__)
    src, dst, fps = sys.argv[1], sys.argv[2], float(sys.argv[3])
    if not 10 <= fps <= 240:
        sys.exit("pick a frame rate between 10 and 240")
    data = bytearray(open(src, "rb").read())
    if len(data) != 14336 or struct.unpack_from("<f", data, OFF)[0] != struct.unpack("<f", struct.pack("<f", 0.05))[0]:
        sys.exit("not the original 2019 nitpatch.dll (expected 0.05 at 0x%X)" % OFF)
    struct.pack_into("<f", data, OFF, 1.0 / fps)
    print("0x%X frame interval 0.05 s -> %g s (%s), cap %g FPS" % (OFF, 1.0 / fps, data[OFF:OFF + 4].hex(), fps))
    open(dst, "wb").write(data)
    print("sha256", hashlib.sha256(data).hexdigest())


if __name__ == "__main__":
    main()
