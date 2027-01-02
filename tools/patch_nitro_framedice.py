#!/usr/bin/env python3
"""FRAMEDICE: things the game decides or moves once per frame now happen as often per second as at the original 20 fps.

Three dice rolls made on every frame (4.5 times as often at 90 fps): a computer driver noticing dropped mines, caltrops and oil (0x404ae3),
a computer driver trying a random move (0x40c284), and a stand-alone gun's random try (0x44d75f). A roll now only counts on a share of the frames
equal to frame time x 20, otherwise it gives the "no" answer. The outside camera's zoom (0x437bbf) moved a fixed share per frame; now by time.
At 20 fps or slower nothing changes. Test switch: a 1 at 0x673ef8 gives the old behaviour back.
usage: patch_nitro_framedice.py in.exe out.exe     (needs AIDRIVE or CALTROPS in front; code goes into the free end of the last code section)
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32
SWITCH, DT, RAND, ZOOMK = 0x673EF8, 0x503FD0, 0x4C12A4, 0x4C211C
def src(k):      # k = address of the constants: 20.0, 655360 (= 20 x 32768)
    return f"""
no0:
    push 0
    jmp roll
no1:
    push 1
roll:
    call dword ptr [{RAND}]
    push eax                             # 0..32767
    cmp dword ptr [{SWITCH}], 0
    jne yes
    cmp dword ptr [{DT}], 0x3D4CCCCD     # 20 fps or slower: every roll counts
    jae yes
    fld dword ptr [{DT}]
    fmul dword ptr [{k}+4]
    fistp dword ptr [esp]                # share of frames, out of 32768
    cmp eax, dword ptr [esp]
    jge no
    call dword ptr [{RAND}]              # this frame counts: a fresh roll
    add esp, 8
    ret
yes:
    add esp, 8
    ret
no:
    pop eax
    pop eax
    ret
zoom:
    fmul dword ptr [{ZOOMK}]
    cmp dword ptr [{SWITCH}], 0
    jne old
    fmul dword ptr [{DT}]
    fmul dword ptr [{k}]
old:
    ret
"""
SITES = ((0x404AE3, 'no0', b"\xFF\x15" + struct.pack("<I", RAND)), (0x40C284, 'no1', b"\xFF\x15" + struct.pack("<I", RAND)), (0x44D75F, 'no1', b"\xFF\x15" + struct.pack("<I", RAND)), (0x437BBF, 'zoom', b"\xD8\x0D" + struct.pack("<I", ZOOMK)))
def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    d = bytearray(open(sys.argv[1], "rb").read()); off = lambda va: va - 0x400C00
    pe = struct.unpack_from("<I", d, 0x3C)[0]; n = struct.unpack_from("<H", d, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<I", d, pe + 24 + 28)[0]; h = sec + 40 * (n - 1); vs, va, rs, ra = struct.unpack_from("<4I", d, h + 8); fl = struct.unpack_from("<I", d, h + 36)[0]
    at = (vs + 15) // 16 * 16; K = base + va + at; S = K + 8; ks = Ks(KS_ARCH_X86, KS_MODE_32); text = [l.split("#")[0].strip() for l in src(K).split("\n")]
    c = bytes(ks.asm("\n".join(text), S)[0]); entry = {"no0": S, "no1": S + c.index(b"\x6A\x01"), "zoom": S + c.index(b"\xD8\x0D" + struct.pack("<I", ZOOMK))}
    c = struct.pack("<2f", 20.0, 655360.0) + c
    if not fl & 0x20000000 or at + len(c) > rs or any(d[ra + vs:ra + rs]): sys.exit("no room at the end of the last section (%d + %d > %d)" % (at, len(c), rs))
    for a, nm, old in SITES:
        if bytes(d[off(a):off(a) + 6]) != old: sys.exit("0x%X: not the expected code" % a)
        d[off(a):off(a) + 6] = b"\xE8" + struct.pack("<i", entry[nm] - a - 5) + b"\x90"
    d[ra + at:ra + at + len(c)] = c; struct.pack_into("<I", d, h + 8, at + len(c)); open(sys.argv[2], "wb").write(d)
    print("code %d bytes at 0x%x, entries %s; wrote %s  sha256 %s" % (len(c), K, {k: hex(v) for k, v in entry.items()}, sys.argv[2], hashlib.sha256(d).hexdigest()))

if __name__ == "__main__": main()
