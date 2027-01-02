#!/usr/bin/env python3
"""HUDTEX: the dashboard is drawn as textures instead of through a lock of the screen memory (3dfx Glide renderer).

The game draws its dashboard into its own 1200 x 1200 copy and used to copy that into the locked back buffer every
frame. The lock has to wait until the graphics card has finished everything drawn so far, so card and processor took
turns. Now the copy is cut into 256 x 256 tiles; tiles that changed are sent as 565 textures, tiles with something in
them are drawn 1:1 with the empty colour (0xF81F) keyed out. The scaled Escape menu (flag 0x673E2C), and any case where
the Glide functions are not found, still lock the screen memory as before, but only at that moment.

Textures live in the memory of the second texture unit, behind the DETAIL grit. Glide state is saved and put back.
usage: patch_nitro_hudtex.py in.exe out.exe
"""
import hashlib, re, struct, sys
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

GL = ["_grGlideGetState@4", "_grGlideSetState@4", "_grTexMinAddress@4", "_grTexDownloadMipMap@16", "_grTexSource@16", "_grTexCombine@28",
      "_grTexFilterMode@12", "_grTexClampMode@12", "_grTexMipMapMode@12", "_grTexLodBiasValue@8", "_grColorCombine@20", "_grAlphaCombine@20",
      "_grAlphaBlendFunction@16", "_grFogMode@4", "_grChromakeyMode@4", "_grChromakeyValue@4", "_grDepthMask@4", "_grDepthBufferMode@4",
      "_grAlphaTestFunction@4", "_grCullMode@4", "_grColorMask@8", "_grClipWindow@16", "_grDrawTriangle@12"]
OLDEND = 0x4C0790


def layout(S):
    d = dict(S=S, V=S + 0x1000, STATE=S + 0x1800, ROWF=S + 0x2000, STAGE=S + 0x4000, END=S + 0x4000 + 25 * 0x20000)
    for i, n in enumerate("HMOD TICK ADDR READY TX TY TILE WC WPX HPX CHG NZ OPEN T0 INFO_SMALL INFO_LARGE INFO_ASP INFO_FMT INFO_DATA LPTR LSTR".split()): d[n] = d["V"] + 4 * i
    d["INFO"] = d["INFO_SMALL"]; d["FP"] = d["V"] + 0x80; d["SENT"] = d["V"] + 0x100; d["VX"] = d["V"] + 0x140; d["KEY"] = d["V"] + 0x240; d["SNAP"] = d["V"] + 0x250
    d["DLL"], d["DLLK"], d["NTICK"], d["GETTICK"] = (d["V"] + 0x260 + 0x10 * i for i in range(4)); d["NAMES"] = d["V"] + 0x300
    for i, n in enumerate(GL): d[n.strip("_").split("@")[0]] = d["FP"] + 4 * i
    return d


def call(fn, *args):
    return "".join("push %d\n" % (a & 0xFFFFFFFF) if isinstance(a, int) else "push %s\n" % a for a in reversed(args)) + "call dword ptr [{%s}]\n" % fn


def corner(i, right, low):      # vertex i of the quad: position and texture coordinates from the tile's place and size
    v = "{VX}+%d" % (60 * i)
    return ("fild dword ptr [{TX}]\n" + ("fiadd dword ptr [{WPX}]\n" if right else "") + "fadd dword ptr [{SNAP}]\nfstp dword ptr [%s]\n" % v
            + "fild dword ptr [{TY}]\n" + ("fiadd dword ptr [{HPX}]\n" if low else "") + "fadd dword ptr [{SNAP}+4]\nfstp dword ptr [%s+4]\n" % v
            + ("fild dword ptr [{WPX}]\n" if right else "fldz\n") + "fst dword ptr [%s+0x24]\nfstp dword ptr [%s+0x30]\n" % (v, v)
            + ("fild dword ptr [{HPX}]\n" if low else "fldz\n") + "fst dword ptr [%s+0x28]\nfstp dword ptr [%s+0x34]\n" % (v, v))


SRC = """
hudend:                                  # the dashboard of this frame is complete in the game's own copy
    cmp dword ptr [0x673e2c], 0
    jne old
    cmp dword ptr [0x673e20], 0
    je old
    call setup
    test eax, eax
    jz old
    pushfd
    pushad
    cld
    call tiles
    popad
    popfd
    ret
old:                                     # Escape menu: lock now, copy as before (the old code also unlocks)
    push {LSTR}
    call dword ptr [0x60b6e8]
    add esp, 4
    mov dword ptr [0x673e24], eax
    mov eax, dword ptr [{LSTR}]
    mov dword ptr [0x673e28], eax
    jmp {OLDEND}

tiles:
    call dword ptr [{GETTICK}]
    mov ecx, eax
    sub ecx, dword ptr [{TICK}]
    mov dword ptr [{TICK}], eax
    cmp ecx, 300
    jb fresh
    """ + call("grTexMinAddress", 1) + """
    add eax, 0x13ffff                    # behind the grit texture, on a 128 KB step
    and eax, 0xfffe0000
    mov dword ptr [{ADDR}], eax
    mov edi, {SENT}
    xor eax, eax
    mov ecx, 25
    rep stosb
fresh:
    mov dword ptr [{OPEN}], 0
    mov dword ptr [{TILE}], 0
    mov dword ptr [{TY}], 0
    movdqu xmm7, xmmword ptr [{KEY}]
tile_y:
    mov dword ptr [{TX}], 0
tile_x:
    mov eax, 1200
    sub eax, dword ptr [{TX}]
    cmp eax, 256
    jle w_ok
    mov eax, 256
w_ok:
    mov dword ptr [{WPX}], eax
    add eax, eax
    mov dword ptr [{WC}], eax
    mov eax, 1200
    sub eax, dword ptr [{TY}]
    cmp eax, 256
    jle h_ok
    mov eax, 256
h_ok:
    mov dword ptr [{HPX}], eax
    imul esi, dword ptr [{TY}], 2400
    mov eax, dword ptr [{TX}]
    lea esi, [esi+eax*2]
    add esi, dword ptr [0x673e20]
    mov ebx, dword ptr [{TILE}]
    mov edi, ebx
    shl edi, 17
    add edi, {STAGE}
    shl ebx, 8
    add ebx, {ROWF}
    mov dword ptr [{CHG}], 0
    mov dword ptr [{NZ}], 0
    mov ebp, dword ptr [{HPX}]
row:                                     # anything in this row of the tile?
    mov ecx, dword ptr [{WC}]
    pcmpeqw xmm0, xmm0
scan:
    movdqu xmm1, xmmword ptr [esi+ecx-16]
    pcmpeqw xmm1, xmm7
    pand xmm0, xmm1
    sub ecx, 16
    jnz scan
    pmovmskb edx, xmm0
    xor eax, eax
    cmp edx, 0xffff
    setne al
    or dword ptr [{NZ}], eax
    mov dl, byte ptr [ebx]
    mov byte ptr [ebx], al
    or al, dl
    jz row_next                          # empty now and before
    mov ecx, dword ptr [{WC}]
    pcmpeqw xmm0, xmm0
move:                                    # take it over, empty the game's copy, and see whether it changed
    movdqu xmm1, xmmword ptr [esi+ecx-16]
    movdqu xmmword ptr [esi+ecx-16], xmm7
    movdqu xmm2, xmmword ptr [edi+ecx-16]
    movdqu xmmword ptr [edi+ecx-16], xmm1
    pcmpeqw xmm2, xmm1
    pand xmm0, xmm2
    sub ecx, 16
    jnz move
    pmovmskb edx, xmm0
    cmp edx, 0xffff
    je row_next
    mov dword ptr [{CHG}], 1
row_next:
    add esi, 2400
    add edi, 512
    inc ebx
    dec ebp
    jnz row
    mov ebx, dword ptr [{TILE}]
    cmp dword ptr [{CHG}], 0
    je same
    mov byte ptr [ebx+{SENT}], 0
same:
    cmp dword ptr [{NZ}], 0
    je tile_next
    cmp dword ptr [{OPEN}], 0
    jne opened
    mov dword ptr [{OPEN}], 1
    """ + call("grGlideGetState", "{STATE}") + call("grTexCombine", 1, 1, 0, 1, 0, 0, 0) + call("grTexCombine", 0, 3, 8, 3, 8, 0, 0) \
    + call("grTexFilterMode", 1, 0, 0) + call("grTexClampMode", 1, 1, 1) + call("grTexMipMapMode", 1, 0, 0) + call("grTexLodBiasValue", 1, 0) \
    + call("grColorCombine", 3, 8, 1, 1, 0) + call("grAlphaCombine", 1, 0, 0, 0, 0) + call("grAlphaBlendFunction", 4, 0, 4, 0) + call("grFogMode", 0) \
    + call("grChromakeyValue", 0xFF00FF) + call("grChromakeyMode", 1) + call("grDepthMask", 0) + call("grDepthBufferMode", 0) + call("grAlphaTestFunction", 7) \
    + call("grCullMode", 0) + call("grColorMask", 1, 0) + call("grClipWindow", 0, 0, 1600, 1200) + """
    movdqu xmm7, xmmword ptr [{KEY}]
opened:
    mov ebp, ebx
    shl ebp, 17
    mov eax, ebp
    add eax, {STAGE}
    mov dword ptr [{INFO_DATA}], eax
    add ebp, dword ptr [{ADDR}]
    cmp byte ptr [ebx+{SENT}], 0
    jne sent
    mov byte ptr [ebx+{SENT}], 1
    """ + call("grTexDownloadMipMap", 1, "ebp", 3, "{INFO}") + """
sent:
    """ + call("grTexSource", 1, "ebp", 3, "{INFO}") + corner(0, 0, 0) + corner(1, 1, 0) + corner(2, 1, 1) + corner(3, 0, 1) + """
    push {VX}+120
    push {VX}+60
    push {VX}
    call dword ptr [{grDrawTriangle}]
    push {VX}+180
    push {VX}+120
    push {VX}
    call dword ptr [{grDrawTriangle}]
    movdqu xmm7, xmmword ptr [{KEY}]
tile_next:
    inc dword ptr [{TILE}]
    mov eax, dword ptr [{TX}]
    add eax, 256
    mov dword ptr [{TX}], eax
    cmp eax, 1200
    jl tile_x
    mov eax, dword ptr [{TY}]
    add eax, 256
    mov dword ptr [{TY}], eax
    cmp eax, 1200
    jl tile_y
    cmp dword ptr [{OPEN}], 0
    je tiles_out
    """ + call("grGlideSetState", "{STATE}") + """
tiles_out:
    ret

setup:                                   # eax = 1 when the Glide functions are known; registers other than eax kept
    pushad
    push {DLL}
    call dword ptr [0x4c1118]
    test eax, eax
    jz setup_no
    mov ebx, eax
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
    cld
    cmp dword ptr [{READY}], 0
    jne setup_kept
    mov dword ptr [{READY}], 1
    mov edi, {STAGE}                     # all tiles empty
    mov eax, 0xf81ff81f
    mov ecx, {STAGEDW}
    rep stosd
setup_kept:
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
"""


def build(S):
    d = layout(S); ks = Ks(KS_ARCH_X86, KS_MODE_32)
    sub = dict({k: "0x%x" % v for k, v in d.items()}, OLDEND="0x%x" % OLDEND, FPEND="0x%x" % (d["FP"] + 4 * len(GL)), STAGEDW=25 * 0x8000)
    src = re.sub(r"\{(\w+)\}", lambda m: str(sub[m.group(1)]), "\n".join(l.split("#")[0] for l in SRC.split("\n")))
    code = bytes(ks.asm("jmp hudend\n.balign 16, 0x90\n" + src, S)[0]); assert len(code) <= 0x1000, len(code)
    raw = bytearray(0x1800); raw[:len(code)] = code
    def w(a, b): raw[a - S:a - S + len(b)] = b
    for k, v in dict(INFO_SMALL=0, INFO_LARGE=0, INFO_ASP=3, INFO_FMT=10).items(): w(d[k], struct.pack("<I", v))
    w(d["KEY"], struct.pack("<8H", *[0xF81F] * 8)); w(d["SNAP"], struct.pack("<2f", 786432 + 200, 786432))
    for i in range(4): w(d["VX"] + 60 * i, struct.pack("<15f", 0, 0, 0, 255, 255, 255, 0, 255, 1, 0, 0, 1, 0, 0, 1))
    w(d["DLL"], b"glide2x.dll\0"); w(d["DLLK"], b"kernel32.dll\0"); w(d["NTICK"], b"GetTickCount\0"); names = b"".join(n.encode() + b"\0" for n in GL); assert len(names) < 0x500; w(d["NAMES"], names)
    return raw, d


def main():
    if len(sys.argv) != 3: sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], "rb").read())
    pe = struct.unpack_from("<I", data, 0x3C)[0]; n = struct.unpack_from("<H", data, pe + 6)[0]; sec = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    base, sal, fal = (struct.unpack_from("<I", data, pe + 24 + o)[0] for o in (28, 32, 36)); last = sec + 40 * (n - 1)
    vs, va = struct.unpack_from("<2I", data, last + 8); S = base + (va + vs + sal - 1) // sal * sal
    first = min(struct.unpack_from("<I", data, sec + 40 * i + 20)[0] or 1 << 30 for i in range(n))
    if sec + 40 * (n + 1) > first or data[sec + 40 * n:sec + 40 * n + 40].strip(b"\0"): sys.exit("no room for another section header")
    raw, d = build(S); raw += bytes(-len(raw) % fal); data += bytes(-len(data) % fal)
    struct.pack_into("<8s6I2HI", data, sec + 40 * n, b".hudtex", d["END"] - S, S - base, len(raw), len(data), 0, 0, 0, 0, 0xE0000060)
    struct.pack_into("<H", data, pe + 6, n + 1); struct.pack_into("<I", data, pe + 24 + 56, d["END"] - base); data += raw
    for a, old, new, what in ((0x4939BF, "ff15e8b66000", b"\x33\xC0" + b"\x90" * 4, "begin: no lock"),
                              (0x493A40, (b"\xE8" + struct.pack("<i", OLDEND - 0x493A45)).hex(), b"\xE8" + struct.pack("<i", S - 0x493A45), "end: draw the tiles")):
        o = a - 0x400C00; old = bytes.fromhex(old)
        if data[o:o + len(old)] != old: sys.exit("0x%X: expected %s, found %s (%s): not a RES1600 WIDE build?" % (a, old.hex(), data[o:o + len(old)].hex(), what))
        data[o:o + len(new)] = new; print("0x%x  %s" % (a, what))
    open(sys.argv[2], "wb").write(data); print("section at 0x%x; wrote %s  sha256 %s" % (S, sys.argv[2], hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
