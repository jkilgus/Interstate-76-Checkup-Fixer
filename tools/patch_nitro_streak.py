#!/usr/bin/env python3
"""STREAK: bullet and cannon streaks are as long as at the original 20 fps.

A flying bullet is drawn as a line between its places in the last two frames (record: list at 0x523430, 2 places; the line covers the newer 65 %).
At 20 fps that is 1/20 s of flight, at 90 fps less than a quarter of it: short, dim streaks. After each move (call at 0x4a45f7) the older place is now
put back along the path to where the bullet was 1/20 s ago, but never behind the place it was fired from. Only the picture: flight, hits and damage
are untouched, so it is safe in multiplayer. Frames of 1/20 s or longer are unchanged. Test switch: a 1 at 0x673f08 gives the old streaks back.
usage: patch_nitro_streak.py in.exe out.exe      (code goes into the free end of the last code section)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SITE, MOVE, LIST, DT, SWITCH = 0x4A45F7, 0x42DE60, 0x523430, 0x503FD0, 0x673F08
def src(k): return f"""
    push dword ptr [esp+8]
    push dword ptr [esp+8]
    call {MOVE}
    add esp, 8
    cmp dword ptr [{SWITCH}], 0
    jnz out
    mov eax, dword ptr [{DT}]
    cmp eax, 0x3D4CCCCD           # frame of 1/20 s or longer (or nonsense)
    jae out
    cmp eax, 0x3A83126F           # under 1/1000 s
    jb out
    mov edx, dword ptr [esp+4]    # the bullet
    mov ecx, dword ptr [{LIST}]
    test ecx, ecx
    jz out
    push esi
    push edi
    xor esi, esi
    mov eax, ecx
find:
    cmp dword ptr [eax+4], edx
    jnz next
    mov esi, eax                  # the last match, like the game
next:
    mov eax, dword ptr [eax]
    cmp eax, ecx
    jnz find
    test esi, esi
    jz done
    mov eax, dword ptr [esi+0xc]
    mov ecx, dword ptr [esi+0x10]
    cmp eax, ecx
    jz done
    lea eax, [eax+eax*8]
    lea ecx, [ecx+ecx*8]
    lea edi, [esi+eax*4+0x1c]     # older place, 3 corners of 12 bytes
    lea ecx, [esi+ecx*4+0x1c]     # newer place
    sub esp, 12
    fld dword ptr [ecx]
    fsub dword ptr [edi]
    fst dword ptr [esp]
    fmul st(0), st(0)
    fld dword ptr [ecx+4]
    fsub dword ptr [edi+4]
    fst dword ptr [esp+4]
    fmul st(0), st(0)
    faddp st(1)
    fld dword ptr [ecx+8]
    fsub dword ptr [edi+8]
    fst dword ptr [esp+8]
    fmul st(0), st(0)
    faddp st(1)
    fsqrt                         # length of this step
    fcom dword ptr [{k}+4]
    fnstsw ax
    test ah, 0x45
    jnz drop                      # did not move
    mov eax, dword ptr [edx+0x70]
    fdivr dword ptr [eax+0x40]    # way flown since the shot, in steps
    fld dword ptr [{k}]
    fdiv dword ptr [{DT}]         # frames in 1/20 s
    fcom st(1)
    fnstsw ax
    test ah, 1
    jz smaller                    # st0 >= st1: use st1
    fxch st(1)
smaller:
    fstp st(0)                    # the smaller one is left
    fld1
    fcomp st(1)
    fnstsw ax
    test ah, 1
    jz drop                       # one step or less: as it is
    mov edx, 3
    cmp dword ptr [esi+0x14], 2
    jnz corner
    mov edx, 1                    # bullets have one corner only
corner:
    fld dword ptr [esp]
    fmul st(0), st(1)
    fsubr dword ptr [ecx]
    fstp dword ptr [edi]
    fld dword ptr [esp+4]
    fmul st(0), st(1)
    fsubr dword ptr [ecx+4]
    fstp dword ptr [edi+4]
    fld dword ptr [esp+8]
    fmul st(0), st(1)
    fsubr dword ptr [ecx+8]
    fstp dword ptr [edi+8]
    add ecx, 12
    add edi, 12
    dec edx
    jnz corner
drop:
    fstp st(0)
    add esp, 12
done:
    pop edi
    pop esi
out:
    ret
"""
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    at = (vs + 15) // 16 * 16; K = base + va + at
    c = struct.pack("<2f", 0.05, 1e-3) + bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm("\n".join(l.split("#")[0] for l in src(K).split("\n")), K + 8)[0])
    while at + len(c) > rs and ra + rs == len(d) and rs < 0x1000: d += bytes(0x200); rs += 0x200
    if not fl & 0x20000000 or at + len(c) > rs or any(d[ra + vs:ra + rs]): sys.exit("no room at the end of the last section")
    if bytes(d[off(SITE):off(SITE) + 5]) != b"\xE8" + struct.pack("<i", MOVE - SITE - 5): sys.exit("0x%X: not the expected code" % SITE)
    if struct.pack("<I", SWITCH) in d: sys.exit("switch address already used")
    d[off(SITE):off(SITE) + 5] = b"\xE8" + struct.pack("<i", K + 8 - SITE - 5); d[ra + at:ra + at + len(c)] = c
    struct.pack_into("<I", d, h + 8, at + len(c)); struct.pack_into("<I", d, h + 16, rs); open(sys.argv[2], "wb").write(d)
    print("%d bytes at 0x%x; wrote %s  sha256 %s" % (len(c), K, sys.argv[2], hashlib.sha256(d).hexdigest()))
if __name__ == "__main__": main()
