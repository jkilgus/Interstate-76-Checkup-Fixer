#!/usr/bin/env python3
"""ROADOVER: the road behind a building no longer shows through it (gas station at the end of the Taurus mission). For builds with ZBUF.

1. Painting order (bug of the original game). The game paints far to near and a long road piece counts as being as near as its nearest corner,
   so it can be painted after a building that stands in front of most of it. The game knows this: an object that overlaps a road piece sideways
   is moved behind it in the painting order (0x499065). But it only looks whether the left or the right edge of the object lies within the road
   piece; an object wider than the piece on both sides is missed. The test is now complete.
2. Bullet streaks (hole in ZBUF). They are drawn as thin lines, by a routine of its own (call at 0x487f1e) that hands over the distance
   where 1/distance belongs, so the line counted as nearest of all; after a solid object it also wrote that into the depth buffer and showed
   through cars painted later. Lines now get their real depth (2.5x nearer, like everything of their kind) and never write depth.
Test switches: a 1 at 0x673f00 gives the old painting order, a 1 at 0x673f04 the old lines.
usage: patch_nitro_roadover.py in.exe out.exe        (on top of LIFTOFF; makes the last code section 512 bytes longer)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SITE, HIT, NEXT, LINE, DRAW = 0x499065, 0x49909B, 0x4990A4, 0x487F1E, 0x48D3C0
ON, CLS, TYP, DEPTHMASK, DECALS, NEAR, SW1, SW2 = 0x673E84, 0x673E8C, 0x673EB0, 0x673E94, 0x4C0DE0, 0x4F36C8 + 0x108, 0x673F00, 0x673F04
OLD = bytes.fromhex("d9442418d85904dfe0f6c401740dd9442418d819dfe0f6c401741bd9442414d85904dfe0f6c4017416d9442414d819dfe0f6c4017509")
def order(): return f"""
    cmp dword ptr [{SW1}], 0
    jnz old
    fld dword ptr [esp+0x18]      # object's left edge
    fcomp dword ptr [ecx+4]       # right edge of the road piece
    fnstsw ax
    test ah, 0x41
    jz {NEXT}                     # starts after the road ends
    fld dword ptr [esp+0x14]      # object's right edge
    fcomp dword ptr [ecx]         # left edge of the road piece
    fnstsw ax
    test ah, 1
    jnz {NEXT}                    # ends before the road begins
    jmp {HIT}
old:
    fld dword ptr [esp+0x18]
    fcomp dword ptr [ecx+4]
    fnstsw ax
    test ah, 1
    jz right
    fld dword ptr [esp+0x18]
    fcomp dword ptr [ecx]
    fnstsw ax
    test ah, 1
    jz {HIT}
right:
    jmp {SITE + 27}               # the untouched second half of the old test
"""
def line(k): return f"""
    cmp dword ptr [{ON}], 0
    jz out
    cmp dword ptr [{SW2}], 0
    jnz out
    mov eax, dword ptr [{TYP}]
    cmp eax, 12
    jae one
    cmp byte ptr [eax+{DECALS}], 0
    jz one
    fld dword ptr [{k}]           # lies on the road: 2.5
    jmp go
one:
    fld1
go:
    mov edx, dword ptr [esp+4]    # four corners
    mov ecx, 4
corner:
    mov eax, dword ptr [edx+8]    # distance, not cut off at the near plane yet
    cmp eax, dword ptr [{NEAR}]
    jge far
    mov eax, dword ptr [{NEAR}]
    mov dword ptr [edx+8], eax
far:
    fld st(0)
    fdiv dword ptr [edx+8]
    fstp dword ptr [edx+8]
    add edx, 0x18
    dec ecx
    jnz corner
    fstp st(0)
    push 0
    call dword ptr [{DEPTHMASK}]
    mov dword ptr [{CLS}], 0xff   # the next polygon sets its own state again
out:
    jmp {DRAW}
"""
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00; asm = lambda t, a: bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm("\n".join(l.split("#")[0] for l in t.split("\n")), a)[0])
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    if ra + rs != len(d) or not fl & 0x20000000 or rs + 0x200 > 0x1000: sys.exit("the last section cannot grow")
    call = b"\xE8" + struct.pack("<i", DRAW - LINE - 5)
    if bytes(d[off(SITE):off(SITE) + len(OLD)]) != OLD or bytes(d[off(LINE):off(LINE) + 5]) != call: sys.exit("not the expected code")
    if bytes(d[off(DECALS):off(DECALS) + 12]) != bytes.fromhex("000101010000000001000000"): sys.exit("no ZBUF table at 0x%x" % DECALS)
    if any(struct.pack("<I", s) in d for s in (SW1, SW2)): sys.exit("switch address already used")
    at = (vs + 15) // 16 * 16; K = base + va + at; A = K + 4; a = asm(order(), A); B = (A + len(a) + 15) // 16 * 16; c = struct.pack("<f", 2.5) + a; c = c.ljust(B - K, b"\x90") + asm(line(K), B)
    d += bytes(0x200); assert at + len(c) <= rs + 0x200
    d[ra + at:ra + at + len(c)] = c; struct.pack_into("<I", d, h + 8, at + len(c)); struct.pack_into("<I", d, h + 16, rs + 0x200)
    d[off(SITE):off(SITE) + 5] = b"\xE9" + struct.pack("<i", A - SITE - 5); d[off(LINE):off(LINE) + 5] = b"\xE8" + struct.pack("<i", B - LINE - 5)
    open(sys.argv[2], "wb").write(d); print("order 0x%x, lines 0x%x, %d bytes; wrote %s  sha256 %s" % (A, B, len(c), sys.argv[2], hashlib.sha256(d).hexdigest()))
if __name__ == "__main__": main()
