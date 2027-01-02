#!/usr/bin/env python3
"""ARROWS: the outside camera turns evenly when an arrow key is held.

The arrow keys drive a turn speed of -10..10 that the game cuts down to a whole number. Cutting always goes downwards, so "left"
moved at once (-1) and "right" only after about 180 ms, and left was faster than right. The CLOCK timing fix also lowered the top
speed from 6/-7 (20 fps original) to 4/-5. Now the speed rises evenly to 6.67 both ways within 0.35 s, keeps its fraction,
and is the same at any frame rate. Where the game sets the speed itself (the spin after a death) its own number is used. Only the two outside-camera controls (track pitch and yaw) change.
usage: patch_nitro_arrows.py in.exe out.exe     (needs CLOCK; new code at VA 0x4c0670, variables at 0x673ee0)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
CAVE, END, OWN, SHOW = 0x4C0670, 0x4C0740, 0x673EE0, 0x673EE4      # +0 pitch, +8 yaw for both variables
PITCH, YAW, OLDRAMP = 0x5348C4, 0x5348CC, 0x4C0518
K = CAVE + 0xC4                                                    # constants: position per second, 1/65536, 1.01
RAMP = f"""
    mov ecx, dword ptr [esi]
    sub ecx, {PITCH}
    jz mine
    cmp ecx, 8
    jz mine
    jmp {OLDRAMP}
mine:
    mov eax, dword ptr [eax]             # what the game made of it: tiny = the key has just been pressed
    cdq
    push edx                             # sign
    xor eax, edx
    sub eax, edx
    cmp eax, 0x400
    jge held
    mov dword ptr [ecx+{OWN}], 0
held:
    push eax
    fld dword ptr [0x503fd0]
    fmul dword ptr [{K}]
    fistp dword ptr [esp]
    pop eax
    add eax, dword ptr [ecx+{OWN}]
    cmp eax, 0x400
    jge above
    mov eax, 0x400
above:
    cmp eax, 0xAAAA
    jle below
    mov eax, 0xAAAA
below:
    mov dword ptr [ecx+{OWN}], eax
    pop edx
    xor eax, edx
    sub eax, edx
    mov edx, eax
    ret
"""
STORE = f"""
    cmp edx, {PITCH}
    jz keep
    cmp edx, {YAW}
    jnz plain
keep:
    push eax
    fild dword ptr [esp]
    fmul dword ptr [{K + 4}]
    fstp dword ptr [edx+{SHOW - PITCH}]
    pop eax
plain:
    sar eax, cl
    mov dword ptr [edx], eax
    mov eax, dword ptr [0x534950]
    ret
"""
USE = f"""
    push eax
    xor eax, eax
    jmp both
    push eax                             # second entry, 5 bytes in: yaw
    push 8
    pop eax
both:
    fild dword ptr [eax+{PITCH}]
    fld dword ptr [eax+{SHOW}]
    fld st(0)
    fsub st(0), st(2)
    fabs
    fcomp dword ptr [{K + 8}]
    fnstsw ax
    test ah, 1
    jnz fine                             # the whole number is just the fraction cut off: use the fraction
    fxch
fine:
    fstp st(1)
    pop eax
    ret
"""

def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00
    ks = Ks(KS_ARCH_X86, KS_MODE_32); asm = lambda s, a: bytes(ks.asm("\n".join(l.split("#")[0] for l in s.split("\n")), a)[0])
    a = asm(RAMP, CAVE); sa = CAVE + len(a); b = asm(STORE, sa); su = sa + len(b); u = asm(USE, su); c = a + b + u; room = K - CAVE
    assert len(c) <= room and u[5] == 0x50, (len(c), u.hex())
    c = c.ljust(room, b"\x90") + struct.pack("<3f", 0xAAAA / 0.35, 1 / 65536, 1.01); assert CAVE + len(c) <= END
    def put(va, old, new):
        if bytes(d[off(va):off(va) + len(old)]) != old or len(old) != len(new): sys.exit("0x%X: not the expected code" % va)
        d[off(va):off(va) + len(new)] = new
    call = lambda va, to: b"\xE8" + struct.pack("<i", to - va - 5)
    if any(d[off(CAVE):off(END)]): sys.exit("the space at 0x%x is taken" % CAVE)
    d[off(CAVE):off(CAVE) + len(c)] = c
    for va in (0x441225, 0x44129A): put(va, call(va, OLDRAMP), call(va, CAVE))
    put(0x4415E9, bytes.fromhex("d3f88902a150495300"), call(0x4415E9, sa) + b"\x90" * 4)
    for va, v in ((0x434D44, PITCH), (0x434D96, YAW), (0x43535B, PITCH), (0x4353AD, YAW)):
        put(va, b"\xDB\x05" + struct.pack("<I", v), call(va, su + (5 if v == YAW else 0)) + b"\x90")
    open(sys.argv[2], "wb").write(d); print("code %d bytes; wrote %s  sha256 %s" % (len(c), sys.argv[2], hashlib.sha256(d).hexdigest()))

if __name__ == "__main__": main()
