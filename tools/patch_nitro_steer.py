#!/usr/bin/env python3
"""STEER: the hand on the steering wheel (first person) follows the steering at any frame rate.

The wheel is a strip of 36 pictures (ZSWLS?01.TMT). The game moves the picture number by difference * 2 * frame time and
cuts the result to a whole number every frame (0x460F60). At 60 fps a step up is nearly always under 1, so the wheel never
turns that way; a step down always loses a whole picture. Now the fraction is kept between frames. Small steps go at
20 pictures a second, which is what the original does at 20 fps in the direction that worked.
usage: patch_nitro_steer.py in.exe out.exe
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
AT, FTOL = 0x461041, 0x4BFBC6

def code(S):                   # esi = {count, picture, wanted picture, centre}; [esp+0x24] = 2 * frame time
    P, MIN, HALF = S + 0x100, S + 0x104, S + 0x108
    src = f"""
    fstp st(0)
    push ecx
    fld dword ptr [{P}]
    fistp dword ptr [esp]
    mov eax, dword ptr [esp]
    cmp eax, dword ptr [esi+4]
    je known
    fild dword ptr [esi+4]               # somebody else set the picture (new car): start from there
    fstp dword ptr [{P}]
known:
    fld dword ptr [esp+0x28]
    fmul dword ptr [{MIN}]               # smallest step
    fild dword ptr [esi+8]
    fsub dword ptr [{P}]                 # d, smallest
    fld st(0)
    fmul dword ptr [esp+0x28]            # step, d, smallest
    fld st(0)
    fabs
    fcomp st(3)
    fnstsw ax
    test ah, 1
    jz big                               # |step| >= smallest
    fstp st(0)
    fld st(1)                            # smallest, d, smallest
    fld st(1)
    ftst
    fnstsw ax
    fstp st(0)
    test ah, 1
    jz big
    fchs
big:                                     # step, d, smallest: never past the wanted picture
    fld st(1)
    fabs
    fld st(1)
    fabs
    fcompp                               # |step| against |d|
    fnstsw ax
    test ah, 1
    jnz part
    fstp st(0)
    fld st(0)
part:
    fadd dword ptr [{P}]
    fst dword ptr [{P}]
    fistp dword ptr [esp]
    fstp st(0)
    fstp st(0)
    pop eax
    ret
    """
    b = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm("\n".join(l.split("#")[0] for l in src.split("\n")), S)[0]); assert len(b) <= 0x100
    return b + bytes(0x100 - len(b)) + struct.pack("<2f", 9.0, 10.0)

def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read())
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base, sal, fal = (struct.unpack_from("<I", d, pe + 24 + o)[0] for o in (28, 32, 36)); vs, va = struct.unpack_from("<2I", d, sec + 40 * (n - 1) + 8)
    S = base + (va + vs + sal - 1) // sal * sal; first = min(struct.unpack_from("<I", d, sec + 40 * i + 20)[0] or 1 << 30 for i in range(n))
    if sec + 40 * (n + 1) > first or any(d[sec + 40 * n:sec + 40 * n + 40]): sys.exit("no room for another section header")
    o = AT - 0x400C00; old = b"\xE8" + struct.pack("<i", FTOL - AT - 5)
    if d[o:o + 5] != old: sys.exit("0x%X: not the expected code" % AT)
    raw = code(S); raw += bytes(-len(raw) % fal); d += bytes(-len(d) % fal)
    struct.pack_into("<8s6I2HI", d, sec + 40 * n, b".steer", 0x1000, S - base, len(raw), len(d), 0, 0, 0, 0, 0xE0000060)
    struct.pack_into("<H", d, pe + 6, n + 1); struct.pack_into("<I", d, pe + 24 + 56, S - base + 0x1000); d += raw
    d[o:o + 5] = b"\xE8" + struct.pack("<i", S - AT - 5); open(sys.argv[2], "wb").write(d)
    print("section at 0x%x; wrote %s  sha256 %s" % (S, sys.argv[2], hashlib.sha256(d).hexdigest()))

if __name__ == "__main__": main()
