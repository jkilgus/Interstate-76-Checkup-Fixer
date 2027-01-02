#!/usr/bin/env python3
"""AIDRIVE: computer drivers steer as strongly as at 20 fps, at any frame rate.

Their steering (0x405c80, and 0x405b20 for the other vehicle class) is "heading error / frame time": gentle at the 20 fps the game was made for,
3 times as strong at 60 and 4.5 times at 90. Both places now see a frame time of at least 1/20 s. Motion itself keeps the real one.
The throttle (0x4057c0) has the same fault but the CLOCK patch already holds it at 20 per second.
Test switch: a 1 at 0x673ef4 gives the old behaviour back.
usage: patch_nitro_aidrive.py in.exe out.exe     (code goes into the free end of the last code section)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SWITCH, DT, FDT = 0x673EF4, 0x503FC8, 0x4A2BC0
SRC = f"""
    fld dword ptr [{DT}]
    cmp dword ptr [{SWITCH}], 0
    jne real
    cmp dword ptr [{DT}], 0x3A83126F     # under 1 ms: the game stands still, keep the real value
    jb real
    cmp dword ptr [{DT}], 0x3D4CCCCD     # slower than 20 fps: keep the real value
    jae real
    fstp st(0)
    push 0x3D4CCCCD                      # 1/20 s
    fld dword ptr [esp]
    add esp, 4
real:
    ret
"""
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    at = (vs + 15) // 16 * 16; S = base + va + at
    c = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm("\n".join(l.split("#")[0] for l in SRC.split("\n")), S)[0])
    if not fl & 0x20000000 or at + len(c) > rs or any(d[ra + vs:ra + rs]): sys.exit("no room at the end of the last section")
    for a in (0x405B25, 0x405CD9):
        if bytes(d[off(a):off(a) + 5]) != b"\xE8" + struct.pack("<i", FDT - a - 5): sys.exit("0x%X: not the expected code" % a)
        d[off(a):off(a) + 5] = b"\xE8" + struct.pack("<i", S - a - 5)
    d[ra + at:ra + at + len(c)] = c; struct.pack_into("<I", d, h + 8, at + len(c)); open(sys.argv[2], "wb").write(d)
    print("code %d bytes at 0x%x; wrote %s  sha256 %s" % (len(c), S, sys.argv[2], hashlib.sha256(d).hexdigest()))

if __name__ == "__main__": main()
