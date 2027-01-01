#!/usr/bin/env python3
"""Make the ground you see and the ground you drive on the same surface.

Two independent pieces, see docs/terrain-mismatch.md:

--diag     DIAG. Every terrain cell is a quad with four different corner heights, so it
           has to be cut into two triangles along one diagonal. The terrain walker
           (0x496a00) cuts from corner (x, z) to corner (x+1, z+1) when it sends the two
           triangles one at a time, but when both triangles get the same shade it sends
           the quad as one 4-sided polygon, last corner first, and the 3D card then fans
           it from that corner, which is the OTHER diagonal. Which one you get flips with
           distance and viewing angle: hills change shape as you drive up to them, worst
           where a road cuts into a slope. One byte: start the 4-sided polygon one corner
           later so the fan always starts at (x, z).

--triphys  TRIPHYS. The height the physics uses (0x4953e0, 49 callers) blends the four
           corners smoothly (bilinear) instead of following the two drawn triangles, so
           wheels float over or sink into any cell that is not flat, by up to a quarter of
           the height step. This replaces the blend with the height of the drawn triangle
           under the point (same diagonal as DIAG and as the game's own ground-normal
           function 0x495040). Needs a build with the CLOCK code space (.text raw size
           0xC0000): the new code goes at file 0xBFE40 (VA 0x4c0a40).

usage: patch_nitro_terrain.py in.exe out.exe [--diag] [--triphys]
"""
import hashlib
import struct
import sys

DIAG = (0x96450, "8d8424a0000000", "8d8424a4000000",
        "terrain quad fan starts at corner (x, z): lea eax,[esp+0xa0] -> [esp+0xa4]")

CAVE_OFF = 0xBFE40
CAVE_VA = CAVE_OFF + 0x400C00
HOOK_OFF = 0x949F0            # VA 0x4955f0, the bilinear blend (37 bytes up to 0x495615)
HOOK_OLD = "db45f0dc6d08d9cad8e3d8cad8c3d95d0cdb45fcd8e1d8cad8c1d95dfcd9c9ddd8ddd8ddd8"
RESUME_VA = 0x495615


def cave():
    lower = bytes.fromhex(
        "db45fc"      # fild  dword [ebp-4]      h11
        "d865ec"      # fsub  dword [ebp-0x14]   - h10
        "dec9"        # fmulp st(1), st          fz*(h11-h10)
        "d9c9"        # fxch  st(1)
        "d945ec"      # fld   dword [ebp-0x14]   h10
        "d865f4"      # fsub  dword [ebp-0xc]    - h00
        "dec9")       # fmulp st(1), st          fx*(h10-h00)
    upper = bytes.fromhex(
        "d945e4"      # fld   dword [ebp-0x1c]   h01
        "d865f4"      # fsub  dword [ebp-0xc]    - h00
        "dec9"        # fmulp st(1), st          fz*(h01-h00)
        "d9c9"        # fxch  st(1)
        "db45fc"      # fild  dword [ebp-4]      h11
        "d865e4"      # fsub  dword [ebp-0x1c]   - h01
        "dec9")       # fmulp st(1), st          fx*(h11-h01)
    head = bytes.fromhex(
        "d95de4"      # fstp  dword [ebp-0x1c]   h01 (x, z+1)
        "d95dec"      # fstp  dword [ebp-0x14]   h10 (x+1, z)
        "d95df4"      # fstp  dword [ebp-0xc]    h00 (x, z)
        "db45f0"      # fild  dword [ebp-0x10]   ix
        "dc6d08"      # fsubr qword [ebp+8]      fx = x - ix
        "db45f8"      # fild  dword [ebp-8]      iz
        "dc6d10"      # fsubr qword [ebp+0x10]   fz = z - iz
        "d8d1"        # fcom  st(1)
        "dfe0"        # fnstsw ax
        "f6c441")     # test  ah, 0x41
    lower += bytes([0xEB, len(upper)])                 # jmp done
    head += bytes([0x74, len(lower)])                  # jz upper  (fz > fx)
    tail = bytes.fromhex(
        "dec1"        # faddp st(1), st
        "d845f4"      # fadd  dword [ebp-0xc]    + h00
        "d9550c"      # fst   dword [ebp+0xc]    both blend inputs = the answer, so the
        "d95dfc")     # fstp  dword [ebp-4]      original tail returns it times 0.1
    code = head + lower + upper + tail
    code += b"\xE9" + struct.pack("<i", RESUME_VA - (CAVE_VA + len(code) + 5))
    return code


def put(data, off, old, new, what):
    got = bytes(data[off:off + len(old)])
    if got != old:
        sys.exit("0x%X: expected %s, found %s (%s)" % (off, old.hex(), got.hex(), what))
    data[off:off + len(new)] = new
    print("0x%05X  %s" % (off, what))


def main():
    flags = [a for a in sys.argv[1:] if a.startswith("--")]
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2 or not flags or set(flags) - {"--diag", "--triphys"}:
        sys.exit(__doc__)
    data = bytearray(open(args[0], "rb").read())
    if "--diag" in flags:
        put(data, DIAG[0], bytes.fromhex(DIAG[1]), bytes.fromhex(DIAG[2]), DIAG[3])
    if "--triphys" in flags:
        code = cave()
        pe = struct.unpack_from("<I", data, 0x3C)[0]
        sec = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]      # .text header
        if data[sec:sec + 5] != b".text" or struct.unpack_from("<I", data, sec + 16)[0] < 0xC0000:
            sys.exit("this exe has no CLOCK code space; apply a CLOCK piece first")
        put(data, CAVE_OFF, bytes(len(code) + 8), code + bytes(8),
            "triangle height code, %d bytes at VA 0x%x" % (len(code), CAVE_VA))
        old = bytes.fromhex(HOOK_OLD)
        new = b"\xE9" + struct.pack("<i", CAVE_VA - (0x4955F0 + 5))
        new += b"\x90" * (len(old) - len(new))
        put(data, HOOK_OFF, old, new, "height blend at 0x4955f0 -> jmp 0x%x" % CAVE_VA)
    open(args[1], "wb").write(data)
    print("wrote %s  sha256 %s" % (args[1], hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
