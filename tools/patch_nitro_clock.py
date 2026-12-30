#!/usr/bin/env python3
"""Give nitro.exe a precise frame clock and make the clouds drift per second.

Apply this LAST: it grows .text by 0xC00 bytes, so every file offset from
0xBF800 on (.rdata, .data, .rsrc) moves up by 0xC00 and the other patch_nitro_*
tools no longer line up afterwards.

1. .text raw size 0xBF400 -> 0xC0000 (3,072 new bytes at VA 0x4c0400..0x4c1000),
   later sections' file pointers +0xC00.
2. Code from tools/asm/nitro_clock.asm goes in at 0x4c0400:
   - tick: QueryPerformanceCounter in 1/8 ms units (looked up with
     GetProcAddress on first use; also calls timeBeginPeriod(1) so the frame
     limiter's Sleep(1) is really about 1 ms).
   - cloud: scales the per-frame cloud drift by frame time / 0.05 s.
3. The frame timer (0x4a2d40) and its reset (0x4a2c50) call tick instead of
   GetTickCount and multiply by 0.000125 instead of 0.001. GetTickCount only
   moves every 15.6 ms, so the game saw frame times of 47/62 ms at 20 FPS and
   0/15.6 ms above 64 FPS.
4. The sky code at 0x4345ed jumps through cloud.
5. Held keys ramp an axis (steering, throttle, camera pan, zoom) in 0x441110:
   a velocity builds up scaled by frame time, but the axis then moved by that
   velocity once per FRAME. Both adds (0x441225, 0x44129a) now go through
   keyramp, which scales the step by frame time / 0.05 s.
6. The tracking camera (0x434cd0 and its twin 0x435330) turned by
   track_pitch_delta / track_yaw_delta DEGREES PER FRAME. The death camera
   sets yaw delta 8 (0x4460e0), so it spun at 160 deg/s at 20 FPS and
   480 deg/s at 60. The four multiplies go through trackscale.
7. Flamethrower. Shots come on the weapon's reload timer (0x4b2000), and each
   shot adds one flame segment (0x42b260). The per-frame tick (0x42b460)
   takes two segments away on any frame without a shot. At 20 FPS a shot
   lands every frame; at 60 it lands every third, so the flame never forms.
   flamegate makes the retract wait for 0.075 s without a shot, then step
   once per 0.05 s.

usage: patch_nitro_clock.py nitro.exe out.exe
"""
import os
import struct
import sys

GROW = 0xC00
OLD_END = 0xBF800                      # file offset where .rdata starts
CAVE_VA = 0x4C0400
TEXT_DELTA = 0x400C00
TICK = 0x4C0400
CLOUD = 0x4C049F
K_UNIT = 0x4C04B8
KEYRAMP = 0x4C0518
TRACKSCALE = 0x4C0534
FLAMEGATE = 0x4C054C
FPS20 = 0x4C0590
MORTAIM = 0x4C0598

def rel32(src_va, dst_va):
    return struct.pack("<i", dst_va - (src_va + 5))


def put(data, off, old, new, what):
    got = bytes(data[off:off + len(old)])
    if got != old:
        sys.exit("0x%X: expected %s, found %s (%s)" % (off, old.hex(), got.hex(), what))
    data[off:off + len(new)] = new
    print("0x%05X  %s -> %s  %s" % (off, old.hex(), new.hex(), what))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    here = os.path.dirname(os.path.abspath(__file__))
    cave = open(os.path.join(here, "asm", "nitro_clock.bin"), "rb").read()
    data = bytearray(open(sys.argv[1], "rb").read())

    pe = struct.unpack_from("<I", data, 0x3C)[0]
    nsec = struct.unpack_from("<H", data, pe + 6)[0]
    opt = struct.unpack_from("<H", data, pe + 20)[0]
    sec = pe + 24 + opt
    names = [bytes(data[sec + i * 40:sec + i * 40 + 8]).rstrip(b"\0") for i in range(nsec)]
    if names[0] != b".text" or struct.unpack_from("<I", data, sec + 16)[0] != 0xBF400:
        sys.exit("not an unexpanded nitro.exe (.text raw size is not 0xBF400)")

    # 1. grow .text
    data[OLD_END:OLD_END] = bytes(GROW)
    struct.pack_into("<I", data, sec + 8, 0xC0000)      # VirtualSize
    struct.pack_into("<I", data, sec + 16, 0xC0000)     # SizeOfRawData
    for i in range(1, nsec):
        p = sec + i * 40 + 20
        struct.pack_into("<I", data, p, struct.unpack_from("<I", data, p)[0] + GROW)
    print(".text grown by 0x%X; %s moved up" % (GROW, ", ".join(n.decode() for n in names[1:])))

    # 2. cave
    put(data, CAVE_VA - TEXT_DELTA, bytes(len(cave)), cave, "clock + cloud code (%d bytes)" % len(cave))

    # 3. timer
    for va in (0x4A2D47, 0x4A2C7D):
        put(data, va - TEXT_DELTA, bytes.fromhex("ff151c114c00"),
            b"\xe8" + rel32(va, TICK) + b"\x90", "GetTickCount -> tick")
    for va in (0x4A2D5F, 0x4A2C96):
        put(data, va - TEXT_DELTA, bytes.fromhex("d80d74514c00"),
            b"\xd8\x0d" + struct.pack("<I", K_UNIT), "0.001 -> 0.000125 s per unit")

    # 4. clouds
    put(data, 0x4345ED - TEXT_DELTA, bytes.fromhex("d9cad95c2410"),
        b"\xe9" + rel32(0x4345ED, CLOUD) + b"\x90", "cloud drift through the cave")

    # 5. held-key axis ramp
    for va in (0x441225, 0x44129A):
        put(data, va - TEXT_DELTA, bytes.fromhex("8b561c8b0803d1"),
            b"\xe8" + rel32(va, KEYRAMP) + b"\x90\x90", "key ramp step through the cave")

    # 6. tracking / death camera turn rate
    for va in (0x434D50, 0x434D9C, 0x435367, 0x4353B3):
        put(data, va - TEXT_DELTA, bytes.fromhex("d80d98204c00"),
            b"\xe8" + rel32(va, TRACKSCALE) + b"\x90", "tracking camera rate through the cave")

    # 7. flamethrower retract by time since the last shot
    put(data, 0x42B47B - TEXT_DELTA, bytes.fromhex("397e100f85f1000000"),
        b"\xe8" + rel32(0x42B47B, FLAMEGATE) + b"\x90" * 4, "flamethrower retract through the cave")

    # 8. computer driver's speed controller: gain was (speed error * FPS)
    for va, old in ((0x405815, "e8b6d30900"), (0x40588D, "e83ed30900")):
        put(data, va - TEXT_DELTA, bytes.fromhex(old),
            b"\xe8" + rel32(va, FPS20), "AI throttle gain pinned to its 20 FPS value")

    # 9. mortar shell (ordnance type 22): turn toward the line of travel by dt / 0.05 of the angle
    put(data, 0x4A4FFB - TEXT_DELTA, bytes.fromhex("8d842400010000"),
        b"\xe8" + rel32(0x4A4FFB, MORTAIM) + b"\x90\x90", "mortar shell re-aim through the cave")

    open(sys.argv[2], "wb").write(data)


if __name__ == "__main__":
    main()
