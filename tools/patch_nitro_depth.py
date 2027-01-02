#!/usr/bin/env python3
"""ZBUF: give the 3D world a real depth buffer (3dfx Glide renderer).

The game never uses a depth buffer. It sorts whole polygons and whole objects into 4096
distance slots and paints far to near, so a building on top of a hill can be painted over the
hillside in front of it, a grandstand through the grandstand before it, and so on. The Glide
driver does ask the card for a depth buffer and sends 1/distance with every vertex; nobody
switches it on. This patch:

  1. world start (0x498a70, the "paint the queue" function): clears the depth buffer only
     (colour writes masked) and turns on W-buffering with "nearer or equal wins"
  2. per queue entry (0x498aef): a small depth bias for things that lie flat on the ground,
     so they win over the ground below them (roads, skid marks, road paint, ground shadows)
  3. world end (0x498da6): depth test off again, so dashboard, map and menus are untouched
  4. untextured polygons (0x48cfd2, 0x48d442, 0x48d8b2): the game writes depth 1.0 (nearest
     possible) for every plain-coloured polygon; they now get their real 1/distance

  5. per polygon (0x488066, the jump to the vertex builders): see-through polygons (glass,
     muzzle flashes) test depth but do not write it; cut-out textures (fences, smoke,
     explosions) skip their empty pixels, which would otherwise hide what is painted later

Painting order stays as it was, which see-through effects need. The Glide functions are looked
up by name in glide2x.dll each time that DLL changes, so with the Direct3D or software renderer
the patch does nothing. Needs a build with the CLOCK code space (.text raw size 0xC0000); the
new code goes at file 0xBFEA0 (VA 0x4c0aa0), variables at VA 0x673e80.

usage: patch_nitro_depth.py in.exe out.exe
"""
import hashlib
import struct
import sys

CAVE = 0x4C0AA0
CAVE_END = 0x4C0F20             # patch_nitro_terrain.py --diag uses 0x4c0f20 on
HMOD = 0x673E80                 # glide2x.dll handle the pointers below belong to
ON = 0x673E84                   # 1 while the world is being painted with depth
CUR = 0x673E88                  # depth bias now set
TYP = 0x673EB0                  # type of the queue entry being painted
SCL = 0x673EB4                  # 1/z factor for the polygon at hand
DECALS = (1, 2, 3, 8)           # road, skid marks, shadows on roads, road paint
DECAL = 2.5                     # how much nearer those are tested (1/z factor)
SPRITE = 1.6                    # how much nearer sprites are tested (1/z factor)
CLS = 0x673E8C                  # polygon class now set: 0 solid, 1 cut-out, 2 see-through, 3 sprite
FP = 0x673E90                   # Glide function pointers
GETMODULE, GETPROC = 0x4C1118, 0x4C1138     # import table: GetModuleHandleA, GetProcAddress
NAMES = ["_grColorMask@8", "_grDepthMask@4", "_grDepthBufferMode@4", "_grDepthBufferFunction@4",
         "_grBufferClear@12", "_grDepthBiasLevel@4", "_grAlphaTestFunction@4", "_grAlphaTestReferenceValue@4"]
COLORMASK, DEPTHMASK, MODE, FUNC, CLEAR, BIAS, ATEST, AREF = (FP + 4 * i for i in range(8))
# queue entry type -> bias in 16-bit W steps, negative = nearer
BIASES = {1: -48, 2: -56, 3: -128, 8: -64, 11: -96}  # road, skid marks, shadows on roads, road paint, shadows on ground
off = lambda va: va - 0x400C00


class Asm:
    def __init__(self, base):
        self.base, self.b, self.lab, self.fix = base, bytearray(), {}, []

    def h(self, *parts):        # hex strings and 32-bit numbers
        for p in parts:
            self.b += bytes.fromhex(p) if isinstance(p, str) else struct.pack("<I", p & 0xFFFFFFFF)
        return self

    def label(self, n):
        self.lab[n] = self.base + len(self.b)
        return self

    def rel(self, op, target):  # jmp / call / jcc near, to a label or an address
        self.h(op)
        self.fix.append((len(self.b), target))
        return self.h(0)

    def ref(self, op, label):   # instruction with the absolute address of a label
        self.h(op)
        self.fix.append((len(self.b), (label,)))
        return self.h(0)

    def gl(self, fn, *args):    # stdcall, arguments in C order
        for a in reversed(args):
            self.h("68", a)
        return self.h("ff15", fn)

    def done(self):
        for p, t in self.fix:
            v = self.lab[t[0]] if isinstance(t, tuple) else (self.lab[t] if isinstance(t, str) else t) - (self.base + p + 4)
            struct.pack_into("<I", self.b, p, v & 0xFFFFFFFF)
        return bytes(self.b)


def build():
    a = Asm(CAVE)
    a.label("start")
    a.h("8b442404", "8b403c", "83780801").rel("0f85", "start_out")      # hardware surface only
    a.ref("68", "dll").h("ff15", GETMODULE, "85c0").rel("0f84", "start_out")
    a.h("3b05", HMOD).rel("0f84", "ready")
    a.h("565753", "8bd8").ref("be", "names").h("bf", FP)                # esi = names, edi = pointers, ebx = dll
    a.label("next").h("5653", "ff15", GETPROC, "85c0").rel("0f84", "fail").h("ab")
    a.label("skip").h("ac", "84c0", "75fb")                             # step over the name
    a.h("81ff", FP + 4 * len(NAMES)).rel("0f82", "next")
    a.h("891d", HMOD, "5b5f5e").rel("e9", "ready")
    a.label("fail").h("5b5f5e").rel("e9", "start_out")
    a.label("ready")
    a.gl(COLORMASK, 0, 0).gl(DEPTHMASK, 1).gl(MODE, 2).gl(FUNC, 3).gl(CLEAR, 0, 0, 0xFFFF)
    a.gl(COLORMASK, 1, 0).gl(BIAS, 0)
    a.gl(ATEST, 7).gl(AREF, 0)
    a.h("c705", ON, 1, "c705", CUR, 0, "c705", CLS, 0, "c705", TYP, 0)
    a.label("start_out").h("d905", 0x5FB4D0).rel("e9", 0x498A76)        # the replaced instruction

    a.label("entry")                                                    # eax = queue entry
    a.h("833d", ON, "00").rel("0f84", "entry_out")
    a.h("8b500c", "83fa0c").rel("0f83", "entry_out")
    a.h("8915", TYP)
    a.ref("8b1495", "bias").h("3b15", CUR).rel("0f84", "entry_out")
    a.h("8915", CUR, "50", "52", "ff15", BIAS, "58")
    a.label("entry_out").h("8b500c", "83fa0c").rel("e9", 0x498AF5)

    a.label("end")                                                      # eax = return value, kept
    a.h("5b", "83c41c", "833d", ON, "00").rel("0f84", "end_out")
    a.h("50").gl(FUNC, 7).gl(DEPTHMASK, 0).gl(BIAS, 0).gl(ATEST, 7).h("c705", ON, 0, "58")
    a.label("end_out").h("c3")

    a.label("flat").h("897804", "8b59f0", "895808", "c3")               # z = 1.0 as before, 1/w from the source vertex

    a.label("poly")                                                     # eax = polygon flags & 0xff
    a.h("833d", ON, "00").rel("0f84", "poly_out")
    a.h("33c9", "a804").rel("0f84", "poly_typ")                         # no texture: solid
    a.h("8bc8", "c1e905").ref("0fb689", "classes")
    # roads and what lies on them: the ground under a road is higher than the road in places and the
    # game paints the road later to hide that, so test them DECAL times nearer and do not write depth
    a.label("poly_typ").h("50", "a1", TYP).ref("80b8", "decals").h("00", "58").rel("0f84", "poly_spr")
    a.h("50", "51", "56", "57", "c705", SCL, struct.pack("<f", DECAL).hex()).rel("e9", "spr_go")
    a.label("poly_spr").h("85c9").rel("0f84", "poly_cls")
    # a sprite (bush, smoke, explosion) is turned to face the camera: its corners have one or two
    # different 1/z values. The game sinks them half into the ground, so test them at SPRITE times
    # their 1/z (where the bottom edge seems to touch the ground) and leave the depth buffer alone;
    # nearer hills are painted later and still cover them.
    a.h("50", "51", "56", "57", "8b542414", "8b742418", "83fe04").rel("0f82", "spr_no")    # edx = corners, esi = count
    a.h("8b4a08", "33ff")                                               # ecx = first 1/z, edi = second value
    a.label("spr_cmp").h("8b4208", "2bc1", "05", 0x1000, "3d", 0x2000).rel("0f86", "spr_next")
    a.h("85ff").rel("0f85", "spr_two")
    a.h("8b7a08", "8bc7", "2bc1", "05", 0x100000, "3d", 0x200000).rel("0f87", "spr_no").rel("e9", "spr_next")
    a.label("spr_two").h("8b4208", "2bc7", "05", 0x1000, "3d", 0x2000).rel("0f87", "spr_no")
    a.label("spr_next").h("83c218", "4e").rel("0f85", "spr_cmp")
    a.h("c705", SCL, struct.pack("<f", SPRITE).hex())
    a.label("spr_go").h("8b542414", "8b742418")
    a.label("spr_mul")
    for o in ("08", "0c", "10"): a.h("d942" + o).h("d80d", SCL).h("d95a" + o)    # 1/z, u/z, v/z
    a.h("83c218", "4e").rel("0f85", "spr_mul").h("804c240802")          # class 0 or 2 -> 2, 1 -> 3
    a.label("spr_no").h("5f", "5e", "59", "58")
    a.label("poly_cls").h("3b0d", CLS).rel("0f84", "poly_out")
    a.h("890d", CLS, "50", "51")
    a.h("ba", 7, "f6c101", "7405", "ba", 4, "52", "ff15", ATEST)        # cut-out or sprite: alpha > 0, else always
    a.h("59", "33d2", "83f902", "0f92c2", "52", "ff15", DEPTHMASK, "58")    # see-through or sprite: no depth writes
    a.label("poly_out").h("ff2485", 0x4FF690)                           # on to the vertex builder
    while len(a.b) % 4:
        a.h("90")
    a.label("bias")
    for t in range(12):
        a.h(BIASES.get(t, 0))
    a.label("decals").h("".join("%02x" % (t in DECALS) for t in range(12)))
    a.label("classes").h("0000010002020200")                            # by flags >> 5
    a.label("dll").b += b"glide2x.dll\0"
    a.label("names").b += b"".join(n.encode() + b"\0" for n in NAMES)
    return a.done(), a.lab


def put(data, va, old, new, what):
    o = off(va)
    got = bytes(data[o:o + len(old)])
    if got != old or len(old) != len(new):
        sys.exit("0x%X: expected %s, found %s (%s)" % (va, old.hex(), got.hex(), what))
    data[o:o + len(new)] = new
    print("0x%05X  %s" % (o, what))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    data = bytearray(open(sys.argv[1], "rb").read())
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    sec = pe + 24 + struct.unpack_from("<H", data, pe + 20)[0]
    if data[sec:sec + 5] != b".text" or struct.unpack_from("<I", data, sec + 16)[0] < 0xC0000:
        sys.exit("this exe has no CLOCK code space; apply a CLOCK piece first")
    code, lab = build()
    assert CAVE + len(code) <= CAVE_END
    put(data, CAVE, bytes(len(code)), code, "depth buffer code, %d bytes at VA 0x%x" % (len(code), CAVE))
    jmp = lambda va, to, n, op=b"\xE9": op + struct.pack("<i", to - va - 5) + b"\x90" * (n - 5)
    for va, old, to, what in ((0x498A70, "d905d0b45f00", "start", "world start"), (0x498AEF, "8b500c83fa0c", "entry", "per queue entry"),
                              (0x498DA6, "5b83c41cc3", "end", "world end")):
        put(data, va, bytes.fromhex(old), jmp(va, lab[to], len(old) // 2), "%s -> 0x%x" % (what, lab[to]))
    for va in (0x48CFD2, 0x48D442, 0x48D8B2):
        put(data, va, bytes.fromhex("897804897808"), jmp(va, lab["flat"], 6, b"\xE8"), "untextured polygon depth")
    put(data, 0x488066, bytes.fromhex("ff148590f64f00"), jmp(0x488066, lab["poly"], 7, b"\xE8"), "per polygon -> 0x%x" % lab["poly"])
    open(sys.argv[2], "wb").write(data)
    print("wrote %s  sha256 %s" % (sys.argv[2], hashlib.sha256(data).hexdigest()))


if __name__ == "__main__":
    main()
