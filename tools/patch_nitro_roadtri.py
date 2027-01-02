#!/usr/bin/env python3
"""ROADTRI: patch_nitro_roadtri.py in.exe out.exe : a road piece always folds along the same line.

A road is a strip of 4-cornered pieces (drawn at 0x494560..0x494a56, one list entry each, corners v0 v1 v2 v3).
Each entry is cut to the view first and then fanned from its first remaining corner. For a flat piece that makes no
difference; a bent piece (Ruins has one with 1.5 units of bend near 1525, 49770) folds along another line as soon as
a corner leaves the view, so the road changes shape while you drive slowly past. Same fault as DIAG part 2 for the ground.
Now each piece goes into the list as two triangles, v0 v1 v2 and v0 v2 v3: the fold it has when wholly in view.
Code in a new section; hooks the call at 0x494a29 (add entry to list, 0x498dc0)."""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
HOOK, ADD, NEW = 0x494A29, 0x498DC0, 0x499540
SRC = """
    cmp dword ptr [edi], 4
    jne 0x498dc0
    pushad                            # depth is at esp+36
    sub esp, 100                      # header, v0, v2, v3; depth at esp+136
    mov esi, edi
    mov ebx, edi
    mov edi, esp
    mov ecx, 13                       # header and v0
    cld
    rep movs dword ptr es:[edi], dword ptr [esi]
    lea esi, [ebx+0x4c]               # v2 and v3
    mov ecx, 12
    rep movs dword ptr es:[edi], dword ptr [esi]
    mov dword ptr [ebx], 3
    push dword ptr [esp+136]
    call 0x498dc0
    add esp, 4
    call 0x499540
    mov edi, eax
    mov esi, esp
    mov ecx, 25
    rep movs dword ptr es:[edi], dword ptr [esi]
    mov dword ptr [eax], 3
    push dword ptr [esp+136]
    call 0x498dc0
    add esp, 104
    popad
    ret
"""
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], "rb").read())
    pe = struct.unpack_from("<I", data, 0x3C)[0]; n = struct.unpack_from("<H", data, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    base, sal, fal = (struct.unpack_from("<I", data, pe + 24 + o)[0] for o in (28, 32, 36)); last = sec + 40 * (n - 1)
    vs, va = struct.unpack_from("<2I", data, last + 8); S = base + (va + vs + sal - 1) // sal * sal
    first = min(struct.unpack_from("<I", data, sec + 40 * i + 20)[0] or 1 << 30 for i in range(n))
    if sec + 40 * n + 40 > first or data[sec + 40 * n:sec + 40 * n + 40].strip(b"\0"): sys.exit("no room for another section header")
    src = "\n".join(l.split("#")[0] for l in SRC.split("\n")); raw = bytes(Ks(KS_ARCH_X86, KS_MODE_32).asm(src, S)[0]); size = len(raw)
    o = HOOK - 0x400C00; old = b"\xE8" + struct.pack("<i", ADD - HOOK - 5)
    if data[o:o + 5] != old: sys.exit("0x%X: expected %s, found %s" % (HOOK, old.hex(), data[o:o + 5].hex()))
    raw += bytes(-len(raw) % fal); data += bytes(-len(data) % fal)
    struct.pack_into("<8s6I2HI", data, sec + 40 * n, b".roadtri", size, S - base, len(raw), len(data), 0, 0, 0, 0, 0x60000020)
    struct.pack_into("<H", data, pe + 6, n + 1); struct.pack_into("<I", data, pe + 24 + 56, (S + size + sal - 1) // sal * sal - base); data += raw
    data[o:o + 5] = b"\xE8" + struct.pack("<i", S - HOOK - 5)
    open(sys.argv[2], "wb").write(data); print("section at 0x%x, %d bytes; wrote %s  sha256 %s" % (S, size, sys.argv[2], hashlib.sha256(data).hexdigest()))
if __name__ == "__main__": main()
