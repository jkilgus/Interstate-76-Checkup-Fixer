#!/usr/bin/env python3
"""CALTROPS: dropped caltrops, oil slicks and fire patches no longer flicker against the ground (ZBUF builds only).

Each of them is one flat 4 x 4 m square lying exactly level with the ground (MCALTROP, MFIRESPL, MOILSPIL in munitiog.pak). The
original game simply painted it over the ground; with ZBUF's depth test the square and the ground fight for the same pixels. Now a
square of that shape is tested NEAR times nearer and leaves the depth buffer alone, like the road paint. All else is unchanged.
How: 0x438e10 picks an object's detail level just before it is drawn; afterwards its shape (object+0x5c) is looked at and the
polygon type ZBUF keeps (0x673eb0) is 14 while such a square is drawn. 14 counts as "lies on the road" in ZBUF's table.
usage: patch_nitro_caltrops.py in.exe out.exe     (needs ZBUF; code goes into the free end of the last code section)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
NEAR, PICK, TYP, SCL, KEEP, STORE, TABLE = 1.4, 0x438E10, 0x673EB0, 0x673EB4, 0x673EF0, 0x4C0C9C, 0x4C0DE0
hexf = lambda v: "0x%x" % struct.unpack("<I", struct.pack("<f", v))[0]
WRAP = f"""
    push dword ptr [esp+8]
    push dword ptr [esp+8]
    call pick
    add esp, 8
    push eax
    mov eax, dword ptr [{TYP}]
    cmp eax, 14
    je judge
    mov dword ptr [{KEEP}], eax          # the real type, for the next object
judge:
    mov eax, dword ptr [esp+8]           # object
    mov eax, dword ptr [eax+0x5c]        # its shape
    test eax, eax
    jz other
    cmp dword ptr [eax+4], 4             # corners
    jne other
    mov eax, dword ptr [eax+0xc]
    cmp dword ptr [eax], 0x40000000      # first corner 2.0, 0, 2.0
    jne other
    cmp dword ptr [eax+8], 0x40000000
    jne other
    mov eax, dword ptr [eax+4]
    add eax, eax
    cmp eax, 0x6C000000                  # height under 0.000002
    jae other
    push 14
    pop eax
    jmp set
other:
    mov eax, dword ptr [{KEEP}]
set:
    mov dword ptr [{TYP}], eax
    pop eax
    ret
pick:
    sub esp, 0x10
    xor edx, edx
    jmp {PICK + 5}
"""
SCALE = f"""
    mov eax, {hexf(2.5)}
    cmp dword ptr [{TYP}], 14
    jne put
    mov eax, {hexf(NEAR)}
put:
    mov dword ptr [{SCL}], eax
    ret
"""

def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    at = (vs + 15) // 16 * 16; S = base + va + at; ks = Ks(KS_ARCH_X86, KS_MODE_32); asm = lambda s, a: bytes(ks.asm("\n".join(l.split("#")[0] for l in s.split("\n")), a)[0])
    w = asm(WRAP, S); c = w + asm(SCALE, S + len(w))
    if not fl & 0x20000000 or at + len(c) > rs or any(d[ra + vs:ra + rs]): sys.exit("no room at the end of the last section")
    def put(a, old, new):
        if bytes(d[off(a):off(a) + len(old)]) != old or len(old) != len(new): sys.exit("0x%X: not the expected code" % a)
        d[off(a):off(a) + len(new)] = new
    if d[off(TABLE) + 14] != 1: sys.exit("not a ZBUF build I know")
    put(PICK, bytes.fromhex("83ec1033d2"), b"\xE9" + struct.pack("<i", S - PICK - 5))
    put(STORE, b"\xC7\x05" + struct.pack("<If", SCL, 2.5), b"\xE8" + struct.pack("<i", S + len(w) - STORE - 5) + b"\x90" * 5)
    d[ra + at:ra + at + len(c)] = c; struct.pack_into("<I", d, h + 8, at + len(c)); open(sys.argv[2], "wb").write(d)
    print("code %d bytes at 0x%x; wrote %s  sha256 %s" % (len(c), S, sys.argv[2], hashlib.sha256(d).hexdigest()))

if __name__ == "__main__": main()
