#!/usr/bin/env python3
"""SHADOW: building shadows no longer come and go on roads and parking lots (gas station at the end of the Taurus mission).

A building's shadow (queue kind 11) lies exactly level with the ground. Two things could hide it on a road or parking lot:
1. Order (original game): shadows are sorted by their own distance only, not against the road pieces under them as objects and car shadows are, so
   moving a little could put a road piece after the shadow, which covers it. At 0x498f15 a shadow is now moved behind the road pieces it
   overlaps, with the same test ROADOVER gives objects. Switch: a 1 at 0x673f0c gives the old order back.
2. Depth (ZBUF): at exactly the same depth as the ground, rounding decides. Shadows are now tested 1.05x nearer (roads 2.5x) and write no depth.
usage: patch_nitro_shadow.py in.exe out.exe      (needs ZBUF, CALTROPS and ROADOVER)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SITE, BACK, REG, OLD, STORE, TABLE, TYP, SCL, SWITCH = 0x498F15, 0x498F44, 0x499420, bytes.fromhex("d94320d8432c"), 0x4C0C9C, 0x4C0DE0, 0x673EB0, 0x673EB4, 0x673F0C
NEARSLOT, NOTES, MARGIN = 0x5FB4D8, 0x5FB4B4, 1.05
def order(): return f"""
    sub esp, 12                   # left, right, key
    mov eax, dword ptr [esp+0x34]
    mov dword ptr [esp+8], eax
    fld dword ptr [ebx+0x20]
    fsub dword ptr [ebx+0x2c]
    fstp dword ptr [esp]
    fld dword ptr [ebx+0x20]
    fadd dword ptr [ebx+0x2c]
    fstp dword ptr [esp+4]
    cmp dword ptr [{SWITCH}], 0
    jnz enter
    lea ecx, [edi+edi*2]
    mov eax, dword ptr [{NOTES}]
    mov ecx, dword ptr [eax+ecx*4]
    mov edx, 0x80000000
look:
    test ecx, ecx
    jz found
    fld dword ptr [esp]
    fcomp dword ptr [ecx+4]
    fnstsw ax
    test ah, 0x41
    jz skip                       # starts after the road piece ends
    fld dword ptr [esp+4]
    fcomp dword ptr [ecx]
    fnstsw ax
    test ah, 1
    jnz skip                      # ends before it begins
    mov eax, dword ptr [ecx+8]
    cmp eax, edx
    jae skip
    mov edx, eax
skip:
    mov ecx, dword ptr [ecx+0xc]
    jmp look
found:
    test edx, edx
    jle enter
    cmp edx, edi
    jge enter
    mov edi, edx                  # nearest slot of the road pieces below it
    push edi
    fild dword ptr [esp]
    add esp, 4
    fadd dword ptr [{NEARSLOT}]
    fstp dword ptr [esp+8]
enter:
    mov eax, dword ptr [esp]
    mov ecx, dword ptr [esp+4]
    mov edx, dword ptr [esp+8]
    push ecx
    push eax
    fld dword ptr [ebx+0x28]
    fadd dword ptr [ebx+0x2c]
    fsub dword ptr [{NEARSLOT}]
    push ecx
    fstp dword ptr [esp]
    push edx
    push edi
    call {REG}
    mov ebx, dword ptr [0x5fb4ec]
    add esp, 0x20
    jmp 0x4990b7
"""
def scale(was): return f"""
    cmp dword ptr [{TYP}], 11
    jnz {was}
    mov dword ptr [{SCL}], {hex(struct.unpack('<I', struct.pack('<f', MARGIN))[0])}
    ret
"""
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00; asm = lambda t, a: bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm("\n".join(l.split("#")[0] for l in t.split("\n")), a)[0])
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    if bytes(d[off(SITE):off(SITE) + 6]) != OLD or d[off(STORE)] != 0xE8 or bytes(d[off(TABLE):off(TABLE) + 15]) != bytes.fromhex("000101010000000001000000000001"): sys.exit("not the expected code (needs ZBUF and CALTROPS, once)")
    if struct.pack("<I", SWITCH) in d: sys.exit("switch address already used")
    was = STORE + 5 + struct.unpack_from("<i", d, off(STORE) + 1)[0]; at = (vs + 15) // 16 * 16; K = base + va + at; a = asm(order(), K); B = (K + len(a) + 15) // 16 * 16; c = a.ljust(B - K, b"\x90") + asm(scale(was), B)
    while at + len(c) > rs and ra + rs == len(d) and rs < 0x1000: d += bytes(0x200); rs += 0x200
    if not fl & 0x20000000 or at + len(c) > rs or any(d[ra + vs:ra + rs]): sys.exit("no room at the end of the last section")
    d[ra + at:ra + at + len(c)] = c; struct.pack_into("<I", d, h + 8, at + len(c)); struct.pack_into("<I", d, h + 16, rs)
    d[off(SITE):off(SITE) + 6] = b"\xE9" + struct.pack("<i", K - SITE - 5) + b"\x90"; struct.pack_into("<i", d, off(STORE) + 1, B - STORE - 5); d[off(TABLE) + 11] = 1
    open(sys.argv[2], "wb").write(d); print("order 0x%x, margin 0x%x, %d bytes; wrote %s  sha256 %s" % (K, B, len(c), sys.argv[2], hashlib.sha256(d).hexdigest()))
if __name__ == "__main__": main()
