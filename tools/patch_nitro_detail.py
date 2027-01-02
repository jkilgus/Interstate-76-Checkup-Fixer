#!/usr/bin/env python3
"""DETAIL: a fine grit layer over the red Ruins dirt near the camera (3dfx Glide renderer).

The original ground texture stays as it is. While the world is painted, near ground polygons are
also remembered; before anything see-through or flat (roads, shadows, smoke) is painted, and at the
end, they are drawn once more with a small neutral grey grit texture, blended as 2 x grit x ground,
so mid grey changes nothing. The depth buffer of ZBUF makes sure only ground that is still visible
gets it. The layer fades with distance (smaller mip levels are flatter, plus a fade from 60 to 120
units) and on steep slopes, where the straight-down ground mapping would smear it into streaks.

The grit texture lives in the memory of the second texture unit, which the patched zglide never uses.
All Glide state is saved and put back around the layer. Needs a ZBUF build. Code, texture and
buffers go in a new section at the end of the exe, so no old code space is used.
Each polygon goes through the driver's own screen-edge cutter first (zglide 0x10003520), so grit and ground are the same triangles.

usage: patch_nitro_detail.py in.exe out.exe grit.bin [tiles per 40 units, default 8]
"""
import hashlib, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

ON, TYP, ZFP = 0x673E84, 0x673EB0, 0x673E90
L0TEX, L0NAME = 0x5AE8BC, 0x5AE8F8          # ground texture for the nearest level, and its name
ZPOLY, ZEND = 0x4C0C61, 0x4C0C0D            # ZBUF code: per polygon, world end
GL = ["_grGlideGetState@4", "_grGlideSetState@4", "_grTexMinAddress@4", "_grTexDownloadMipMap@16", "_grTexSource@16", "_grTexCombine@28",
      "_grTexFilterMode@12", "_grTexClampMode@12", "_grTexMipMapMode@12", "_grTexLodBiasValue@8", "_grColorCombine@20", "_grAlphaCombine@20",
      "_grConstantColorValue@4", "_grAlphaBlendFunction@16", "_grFogMode@4", "_grChromakeyMode@4", "_grDepthMask@4", "_grDepthBiasLevel@4",
      "_grAlphaTestFunction@4", "_grDrawTriangle@12"]
MAXV, MAXP = 6000, 1500
f2i = lambda f: struct.unpack("<I", struct.pack("<f", f))[0]


def layout(S):
    d = dict(S=S, V=S + 0x1000, TEX=S + 0x2000, CUTIN=S + 0x17560, CUTOUT=S + 0x179E0, STATE=S + 0x18000, CNTS=S + 0x19000, VERT=S + 0x1B000, SLOPE=S + 0x73000, END=S + 0x93000)
    for i, n in enumerate("HMOD ZG TICK NV NP ADDR INFO_SMALL INFO_LARGE INFO_ASP INFO_FMT INFO_DATA T0 T1 T2 X0 H0 Z0 X1 H1 Z1 X2 H2 Z2 KMIN OFFX OFFY KCUR".split()):
        d[n] = d["V"] + 4 * i
    d["INFO"] = d["INFO_SMALL"]; d["FP"] = d["V"] + 0x100
    for i, n in enumerate("C2048 CZ0 CZS C255 C8 CH CS0 CSS CONE CBYTE".split()): d[n] = d["V"] + 0x200 + 4 * i
    d["DLL"], d["DLLZ"], d["DLLK"], d["NTICK"], d["CLASSES"] = (d["V"] + 0x240 + 0x10 * i for i in range(5))
    d["GETTICK"] = d["V"] + 0x2A0; d["NAMES"] = d["V"] + 0x300
    for i, n in enumerate(GL): d[n.strip("_").split("@")[0]] = d["FP"] + 4 * i
    return d


def call(fn, *args):
    return "".join("push %d\n" % (a & 0xFFFFFFFF) if isinstance(a, int) else "push %s\n" % a for a in reversed(args)) + "call dword ptr [{%s}]\n" % fn


SRC = """
slope:                                   # a ground polygon is being built: esi = queue entry, edx = corner list, edi = corner count
    mov ecx, dword ptr [0x5a6878]
    mov dword ptr [esi+8], ecx
    pushfd
    pushad
    mov eax, dword ptr [0x5a6888]
    call isground
    jne slope_out
    cmp edi, 3
    jl slope_out
    mov eax, dword ptr [{CONE}]
    mov dword ptr [{KMIN}], eax
    mov ebp, edx
    mov ebx, {X0}
    mov eax, dword ptr [ebp]
    call corner
    mov ecx, 1
slope_tri:
    lea eax, [ecx+1]
    cmp eax, edi
    jge slope_done
    push ecx
    mov eax, dword ptr [ebp+ecx*4]
    mov ebx, {X1}
    call corner
    mov ecx, dword ptr [esp]
    mov eax, dword ptr [ebp+ecx*4+4]
    mov ebx, {X2}
    call corner
    pop ecx
    inc ecx
    fld dword ptr [{Z1}]
    fsub dword ptr [{Z0}]
    fld dword ptr [{X2}]
    fsub dword ptr [{X0}]
    fmulp st(1), st(0)
    fld dword ptr [{X1}]
    fsub dword ptr [{X0}]
    fld dword ptr [{Z2}]
    fsub dword ptr [{Z0}]
    fmulp st(1), st(0)
    fsubp st(1), st(0)
    fmul st(0), st(0)
    fst dword ptr [{T1}]
    fld dword ptr [{H1}]
    fsub dword ptr [{H0}]
    fld dword ptr [{Z2}]
    fsub dword ptr [{Z0}]
    fmulp st(1), st(0)
    fld dword ptr [{Z1}]
    fsub dword ptr [{Z0}]
    fld dword ptr [{H2}]
    fsub dword ptr [{H0}]
    fmulp st(1), st(0)
    fsubp st(1), st(0)
    fmul st(0), st(0)
    fld dword ptr [{X1}]
    fsub dword ptr [{X0}]
    fld dword ptr [{H2}]
    fsub dword ptr [{H0}]
    fmulp st(1), st(0)
    fld dword ptr [{H1}]
    fsub dword ptr [{H0}]
    fld dword ptr [{X2}]
    fsub dword ptr [{X0}]
    fmulp st(1), st(0)
    fsubp st(1), st(0)
    fmul st(0), st(0)
    faddp st(1), st(0)
    fadd st(0), st(1)
    cmp dword ptr [{T1}], 0x3e4ccccd     # under 0.2: an extra corner on a straight edge, not a surface
    jl slope_flat
    fdivp st(1), st(0)
    fst dword ptr [{T1}]
    mov eax, dword ptr [{T1}]
    cmp eax, dword ptr [{KMIN}]
    jge slope_keep
    mov dword ptr [{KMIN}], eax
slope_keep:
    fstp st(0)
    jmp slope_tri
slope_flat:
    fstp st(0)
    fstp st(0)
    jmp slope_tri
slope_done:
    fld dword ptr [{KMIN}]
    fsub dword ptr [{CS0}]
    fmul dword ptr [{CSS}]
    fistp dword ptr [{T0}]
    mov eax, dword ptr [{T0}]
    test eax, eax
    jge slope_a
    xor eax, eax
slope_a:
    cmp eax, 255
    jle slope_b
    mov eax, 255
slope_b:
    mov ecx, esi
    sub ecx, dword ptr [0x5fb4c4]
    shr ecx, 6
    cmp ecx, 0x20000
    jae slope_out
    mov byte ptr [ecx+{SLOPE}], al
slope_out:
    popad
    popfd
    jmp 0x4974bd

isground:                                # eax = texture: zero flag set when it is one of the ground texture's sizes (near ground is not always drawn with the largest)
    test eax, eax
    jz isground_no
    mov ecx, 5
isground_next:
    cmp eax, dword ptr [ecx*8+{L0TEX}-8]
    je isground_yes
    dec ecx
    jnz isground_next
isground_no:
    or ecx, 1
isground_yes:
    ret

corner:                                  # eax = corner number; x, height, z in cells to [ebx]
    lea eax, [eax+eax*2]
    shl eax, 2
    add eax, dword ptr [0x653f6c]
    fld dword ptr [eax]
    fmul dword ptr [{C8}]
    fst dword ptr [ebx]
    fistp dword ptr [{T0}]
    fld dword ptr [eax+4]
    fmul dword ptr [{C8}]
    fst dword ptr [ebx+8]
    fistp dword ptr [{T1}]
    push dword ptr [{T1}]
    push dword ptr [{T0}]
    call 0x494fe0
    add esp, 8
    mov dword ptr [{T2}], eax
    fild dword ptr [{T2}]
    fmul dword ptr [{CH}]
    fstp dword ptr [ebx+4]
    ret

poly:                                    # a polygon is about to be drawn: eax = flags, [esp+4] corners, [esp+8] count, [esp+12] texture
    cmp dword ptr [{ON}], 0
    je poly_go
    pushfd
    pushad
    test al, 4
    jz poly_out
    mov ecx, dword ptr [{TYP}]
    mov edx, 0x10e
    bt edx, ecx
    jc poly_flush
    shr eax, 5
    cmp byte ptr [eax+{CLASSES}], 0
    jne poly_flush
    test ecx, ecx
    jne poly_out
    mov eax, dword ptr [esp+48]
    call isground
    jne poly_out
    mov eax, dword ptr [{L0NAME}]
    or eax, 0x20202020
    cmp eax, 0x37307074
    jne poly_out
    mov eax, dword ptr [0x5fb4c8]
    sub eax, dword ptr [0x5fb4c4]
    shr eax, 6
    cmp eax, 0x20000
    jae poly_out
    movzx eax, byte ptr [eax+{SLOPE}]
    test eax, eax
    jz poly_out
    mov dword ptr [{T0}], eax
    mov esi, dword ptr [esp+40]
    mov ecx, dword ptr [esp+44]
    cmp ecx, 3
    jl poly_out
    cmp ecx, 32
    jg poly_out
    mov edx, esi
    mov ebx, dword ptr [{CZ0}]
near:
    cmp dword ptr [edx+8], ebx
    jg near_yes
    add edx, 24
    dec ecx
    jnz near
    jmp poly_out
near_yes:
    cmp dword ptr [{NV}], {MAXV_32}
    jg near_full
    cmp dword ptr [{NP}], {MAXP_1}
    jl near_room
near_full:
    call flush
near_room:
    call setup
    test eax, eax
    jz poly_out
    fild dword ptr [{T0}]
    fstp dword ptr [{KCUR}]
    mov ecx, dword ptr [esp+44]          # the driver cuts every polygon at its own screen limits (half a pixel inside the game's left edge) and
    mov edi, {CUTIN}                     # may start the fan at another corner: use its own cutter, so the grit lies on the same triangles
to_driver:
    mov eax, dword ptr [esi]
    mov dword ptr [edi], eax
    mov eax, dword ptr [esi+4]
    mov dword ptr [edi+4], eax
    mov eax, dword ptr [esi+8]
    mov dword ptr [edi+12], eax
    fld1
    fdiv dword ptr [esi+8]
    fst dword ptr [edi+8]
    fld st(0)
    fmul dword ptr [esi+12]
    fstp dword ptr [edi+0x1c]
    fmul dword ptr [esi+16]
    fstp dword ptr [edi+0x20]
    mov dword ptr [edi+0x10], 255
    mov dword ptr [edi+0x14], -1
    mov dword ptr [edi+0x18], 0xff000000
    add esi, 24
    add edi, 36
    dec ecx
    jnz to_driver
    mov ebx, dword ptr [{ZG}]
    push dword ptr [esp+44]
    push {CUTIN}
    push {CUTOUT}
    lea eax, [ebx+0x1f740]
    push eax
    lea eax, [ebx+0x3520]
    call eax
    add esp, 16
    mov ecx, eax
    cmp ecx, 3
    jl poly_out
    cmp ecx, 38
    jg poly_out
    mov esi, {CUTOUT}
    mov eax, dword ptr [{NP}]
    mov byte ptr [eax+{CNTS}], cl
    inc dword ptr [{NP}]
    imul edi, dword ptr [{NV}], 60
    add edi, {VERT}
    add dword ptr [{NV}], ecx
vert:
    fld dword ptr [esi]
    fadd dword ptr [{OFFX}]
    fstp dword ptr [edi]
    fld dword ptr [esi+4]
    fadd dword ptr [{OFFY}]
    fstp dword ptr [edi+4]
    mov eax, dword ptr [esi+12]
    mov dword ptr [edi+0x20], eax
    fld dword ptr [esi+0x1c]
    fmul dword ptr [esi+12]
    fmul dword ptr [{C2048}]
    fst dword ptr [edi+0x24]
    fstp dword ptr [edi+0x30]
    fld dword ptr [esi+0x20]
    fmul dword ptr [esi+12]
    fmul dword ptr [{C2048}]
    fst dword ptr [edi+0x28]
    fstp dword ptr [edi+0x34]
    mov dword ptr [edi+0x2c], eax
    mov dword ptr [edi+0x38], eax
    mov eax, dword ptr [{C255}]
    mov dword ptr [edi+0xc], eax
    mov dword ptr [edi+0x10], eax
    mov dword ptr [edi+0x14], eax
    mov dword ptr [edi+8], 0
    mov dword ptr [edi+0x18], 0
    fld dword ptr [esi+12]
    fsub dword ptr [{CZ0}]
    fmul dword ptr [{CZS}]
    fstp dword ptr [{T1}]
    mov eax, dword ptr [{T1}]
    test eax, eax
    jge vert_a
    xor eax, eax
vert_a:
    cmp eax, dword ptr [{CONE}]
    jle vert_b
    mov eax, dword ptr [{CONE}]
vert_b:
    mov dword ptr [{T1}], eax
    fld dword ptr [{T1}]
    fmul dword ptr [{KCUR}]
    fstp dword ptr [edi+0x1c]
    add esi, 36
    add edi, 60
    dec ecx
    jnz vert
    jmp poly_out
poly_flush:
    call flush
poly_out:
    popad
    popfd
poly_go:
    jmp {ZPOLY}

end:                                     # world painted
    pushfd
    pushad
    call flush
    popad
    popfd
    jmp {ZEND}

setup:                                   # eax = 1 when the Glide functions are known; registers other than eax kept
    pushad
    push {DLL}
    call dword ptr [0x4c1118]
    test eax, eax
    jz setup_no
    mov ebx, eax
    push {DLLZ}
    call dword ptr [0x4c1118]
    test eax, eax
    jz setup_no
    cmp dword ptr [eax+0x3520], 0xb8ec8b55   # the driver version this was written for
    jne setup_no
    mov dword ptr [{ZG}], eax
    mov ecx, dword ptr [eax+0x199fc]
    mov dword ptr [{OFFX}], ecx
    mov ecx, dword ptr [eax+0x1fd34]
    mov dword ptr [{OFFY}], ecx
    cmp ebx, dword ptr [{HMOD}]
    je setup_yes
    push {DLLK}
    call dword ptr [0x4c1118]
    push {NTICK}
    push eax
    call dword ptr [0x4c1138]
    test eax, eax
    jz setup_no
    mov dword ptr [{GETTICK}], eax
    mov esi, {NAMES}
    mov edi, {FP}
setup_next:
    push esi
    push ebx
    call dword ptr [0x4c1138]
    test eax, eax
    jz setup_no
    mov dword ptr [edi], eax
    add edi, 4
setup_skip:
    mov al, byte ptr [esi]
    inc esi
    test al, al
    jnz setup_skip
    cmp edi, {FPEND}
    jb setup_next
    mov dword ptr [{HMOD}], ebx
    mov dword ptr [{TICK}], 0
setup_yes:
    popad
    mov eax, 1
    ret
setup_no:
    popad
    xor eax, eax
    ret

flush:                                   # draw the layer over the remembered polygons
    cmp dword ptr [{NP}], 0
    jne flush_go
    ret
flush_go:
    pushad
    """ + call("grGlideGetState", "{STATE}") + """
    call dword ptr [{GETTICK}]
    mov ecx, eax
    sub ecx, dword ptr [{TICK}]
    mov dword ptr [{TICK}], eax
    cmp ecx, 300
    jb flush_have                        # a pause (menu, loading) may have emptied the card: send the texture again
    """ + call("grTexMinAddress", 1) + """
    mov dword ptr [{ADDR}], eax
    """ + call("grTexDownloadMipMap", 1, "dword ptr [{ADDR}]", 3, "{INFO}") + """
flush_have:
    """ + call("grTexSource", 1, "dword ptr [{ADDR}]", 3, "{INFO}") + call("grTexCombine", 1, 1, 0, 1, 0, 0, 0) + call("grTexCombine", 0, 3, 8, 3, 8, 0, 0) \
    + call("grTexFilterMode", 1, 1, 1) + call("grTexClampMode", 1, 0, 0) + call("grTexMipMapMode", 1, 1, 1) + call("grTexLodBiasValue", 1, 0) \
    + call("grColorCombine", 7, 3, 1, 1, 0) + call("grAlphaCombine", 1, 0, 0, 0, 0) + call("grConstantColorValue", 0x80808080) \
    + call("grAlphaBlendFunction", 2, 2, 0, 4) + call("grFogMode", 0) + call("grChromakeyMode", 0) + call("grDepthMask", 0) + call("grDepthBiasLevel", 0) \
    + call("grAlphaTestFunction", 7) + """
    xor ebp, ebp
    mov esi, {VERT}
flush_poly:
    movzx ebx, byte ptr [ebp+{CNTS}]
    lea edi, [esi+60]
    sub ebx, 2
flush_tri:
    lea eax, [edi+60]
    push eax
    push edi
    push esi
    call dword ptr [{grDrawTriangle}]
    add edi, 60
    dec ebx
    jnz flush_tri
    lea esi, [edi+60]
    inc ebp
    cmp ebp, dword ptr [{NP}]
    jb flush_poly
    """ + call("grGlideSetState", "{STATE}") + """
    mov dword ptr [{NP}], 0
    mov dword ptr [{NV}], 0
    popad
    ret
"""


def build(S, tex, tiles=8.0):
    d = layout(S); ks = Ks(KS_ARCH_X86, KS_MODE_32)
    sub = dict({k: "0x%x" % v for k, v in d.items()}, ON="0x%x" % ON, TYP="0x%x" % TYP, L0TEX="0x%x" % L0TEX, L0NAME="0x%x" % L0NAME, ZPOLY="0x%x" % ZPOLY,
               ZEND="0x%x" % ZEND, MAXV_32=MAXV - 40, MAXP_1=MAXP, FPEND="0x%x" % (d["FP"] + 4 * len(GL)))
    import re
    src = re.sub(r"\{(\w+)\}", lambda m: str(sub[m.group(1)]), "\n".join(l.split("#")[0] for l in SRC.split("\n")))
    table = "slope poly end flush setup".split()
    src = "\n".join("jmp %s\n.balign 16, 0x90" % t for t in table) + "\n" + src      # fixed entry points, 16 bytes apart
    code = bytes(ks.asm(src, S)[0]); assert len(code) <= 0x1000, len(code)
    raw = bytearray(0x2000 + len(tex)); raw[:len(code)] = code
    def w(k, b): raw[d[k] - S:d[k] - S + len(b)] = b
    for k, v in dict(INFO_SMALL=8, INFO_LARGE=0, INFO_ASP=3, INFO_FMT=3, INFO_DATA=d["TEX"]).items(): w(k, struct.pack("<I", v))
    z0, z1, s0, s1 = 1 / 120, 1 / 60, .35, .70
    for k, v in dict(C2048=256. * tiles, CZ0=z0, CZS=1 / (z1 - z0), C255=255., C8=8., CH=.02, CS0=s0, CSS=255 / (s1 - s0), CONE=1.).items(): w(k, struct.pack("<f", v))
    w("DLL", b"glide2x.dll\0"); w("DLLZ", b"zglide.dll\0"); w("DLLK", b"kernel32.dll\0"); w("NTICK", b"GetTickCount\0"); w("CLASSES", bytes([0, 0, 1, 0, 2, 2, 2, 0]))
    w("NAMES", b"".join(n.encode() + b"\0" for n in GL)); w("TEX", tex)
    return raw, {t: S + 16 * i for i, t in enumerate(table)}, d


def main():
    if len(sys.argv) not in (4, 5): sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], "rb").read()); tex = open(sys.argv[3], "rb").read(); assert len(tex) == 87381
    pe = struct.unpack_from("<I", data, 0x3C)[0]; n = struct.unpack_from("<H", data, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    base, sal, fal = (struct.unpack_from("<I", data, pe + 24 + o)[0] for o in (28, 32, 36)); last = sec + 40 * (n - 1)
    vs, va = struct.unpack_from("<2I", data, last + 8); S = base + (va + vs + sal - 1) // sal * sal
    if data[sec + 40 * n:sec + 40 * n + 40].strip(b"\0"): sys.exit("no room for another section header")
    raw, lab, d = build(S, tex, float(sys.argv[4]) if len(sys.argv) > 4 else 8.0); raw += bytes(-len(raw) % fal); data += bytes(-len(data) % fal)
    struct.pack_into("<8s6I2HI", data, sec + 40 * n, b".detail", d["END"] - S, S - base, len(raw), len(data), 0, 0, 0, 0, 0xE0000060)
    struct.pack_into("<H", data, pe + 6, n + 1); struct.pack_into("<I", data, pe + 24 + 56, d["END"] - base); data += raw
    jmp = lambda a, to, n, op=b"\xE9": op + struct.pack("<i", to - a - 5) + b"\x90" * (n - 5)
    for a, old, new, what in ((0x4974B4, "8b0d78685a00894e08", jmp(0x4974B4, lab["slope"], 9), "ground polygon built"),
                              (0x488066, (b"\xE8" + struct.pack("<i", ZPOLY - 0x48806B)).hex() + "9090", jmp(0x488066, lab["poly"], 7, b"\xE8"), "per polygon"),
                              (0x498DA6, (b"\xE9" + struct.pack("<i", ZEND - 0x498DAB)).hex(), jmp(0x498DA6, lab["end"], 5), "world end")):
        o = a - 0x400C00; old = bytes.fromhex(old)
        if data[o:o + len(old)] != old: sys.exit("0x%X: expected %s, found %s (%s): not a ZBUF build?" % (a, old.hex(), data[o:o + len(old)].hex(), what))
        data[o:o + len(new)] = new; print("0x%x  %s" % (a, what))
    open(sys.argv[2], "wb").write(data); print("section at 0x%x; wrote %s  sha256 %s" % (S, sys.argv[2], hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
