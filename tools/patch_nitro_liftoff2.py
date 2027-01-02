#!/usr/bin/env python3
"""LIFTOFF2: cars leave the ground at edges and crests as they did at the original 20 fps. Replaces LIFTOFF, which made the car floaty.

A car on the ground counts as flying once it is more than 0.5 above the ground after ONE physics step (0x426546). At 20 fps a step is 1/40 s, at
90 fps 1/90 s: the gap per step is smaller and the car is held on the steep face of a cliff edge, turns over and blows up. LIFTOFF made the limit
smaller for shorter steps, but then every small bump counted as a take-off (in the air 14 % of the time instead of 2 %).
Now the original question is asked: where would the car be 1/40 s after the start of this step, and is it more than 0.5 above the ground THERE?
The game's own fall (0x423080) and ground height (0x423690) answer it, only for steps whose gap is suspicious. Landing is unchanged.
Test switch: a 1 at 0x673efc gives the old behaviour back.
usage: patch_nitro_liftoff2.py in.exe out.exe     (goes on top of FRAMEDICE, before ROADOVER)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SITE, SWITCH, HALF, OLD, FALL, GROUND = 0x426546, 0x673EFC, 0x4C1CF0, b"\xD8\x15\xF0\x1C\x4C\x00", 0x423080, 0x423690
def src(k): return f"""
    test al, 4                           # already flying: the original landing test
    jnz old
    cmp dword ptr [{SWITCH}], 0
    jnz old
    cmp dword ptr [esp+0x1b8], 0x3CCCCCCD  # step of 1/40 s or longer
    jae old
    fcom dword ptr [{HALF}]
    fnstsw ax
    test ah, 0x41
    jz old                               # already more than 0.5: flying anyway
    fld dword ptr [esp+0x1b8]
    fmul dword ptr [{k}]
    fcomp st(1)
    fnstsw ax
    test ah, 1
    jz old                               # gap no bigger than 20 units/s x step: on the ground
    sub esp, 0x24                        # +0 place, +0xc speed, +0x18 ground, +0x1c gap, +0x20 height of the tested point - ground - centre
    fstp dword ptr [esp+0x1c]
    mov eax, dword ptr [esp+0x50]
    mov ecx, dword ptr [esp+0x54]
    mov edx, dword ptr [esp+0x58]
    mov dword ptr [esp], eax
    mov dword ptr [esp+4], ecx
    mov dword ptr [esp+8], edx
    mov eax, dword ptr [esp+0x38]
    mov ecx, dword ptr [esp+0x3c]
    mov edx, dword ptr [esp+0x40]
    mov dword ptr [esp+0xc], eax
    mov dword ptr [esp+0x10], ecx
    mov dword ptr [esp+0x14], edx
    fld dword ptr [esp+0x1c]
    fadd dword ptr [esp+0x78]            # + ground height here = height of the tested point
    fsub dword ptr [esp+4]
    fstp dword ptr [esp+0x20]
    fld dword ptr [{k}+4]
    fsub dword ptr [esp+0x1dc]
    push ecx
    fstp dword ptr [esp]                 # rest of the 1/40 s
    push 0xc11ccccd
    lea eax, [esp+0x14]
    push eax
    lea eax, [esp+0xc]
    push eax
    call {FALL}
    add esp, 0x10
    push 0
    lea eax, [esp+0x1c]
    push eax
    push dword ptr [esp+0x10]
    push dword ptr [esp+0x10]
    push dword ptr [esp+0x10]
    call {GROUND}
    add esp, 0x14
    fld dword ptr [esp+0x1c]
    fld dword ptr [esp+4]
    fadd dword ptr [esp+0x20]
    fsub dword ptr [esp+0x18]
    add esp, 0x24
    fcomp dword ptr [{HALF}]             # the answer goes back in the flags, the gap in st0
    ret
old:
    fcom dword ptr [{HALF}]
    ret
"""
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    at = (vs + 15) // 16 * 16; K = base + va + at
    c = struct.pack("<2f", 20.0, 0.025) + bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm("\n".join(l.split("#")[0] for l in src(K).split("\n")), K + 8)[0])
    while at + len(c) > rs and ra + rs == len(d) and rs < 0x1000: d += bytes(0x200); rs += 0x200
    if not fl & 0x20000000 or at + len(c) > rs or any(d[ra + vs:ra + rs]): sys.exit("no room at the end of the last section")
    if bytes(d[off(SITE):off(SITE) + 6]) != OLD: sys.exit("0x%X: not the expected code (LIFTOFF already in?)" % SITE)
    if struct.pack("<I", SWITCH) in d: sys.exit("switch address already used")
    d[off(SITE):off(SITE) + 6] = b"\xE8" + struct.pack("<i", K + 8 - SITE - 5) + b"\x90"; d[ra + at:ra + at + len(c)] = c
    struct.pack_into("<I", d, h + 8, at + len(c)); struct.pack_into("<I", d, h + 16, rs); open(sys.argv[2], "wb").write(d)
    print("%d bytes at 0x%x; wrote %s  sha256 %s" % (len(c), K, sys.argv[2], hashlib.sha256(d).hexdigest()))
if __name__ == "__main__": main()
