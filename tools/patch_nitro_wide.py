#!/usr/bin/env python3
"""Widescreen for the driving view without stretching or cropping. EXPERIMENTAL.

Glide only has 4:3 screen sizes and the game paints its 2D straight into the
Glide frame buffer, so the frame stays 4:3 (apply patch_nitro_res.py first,
1600x1200) and the Glide wrapper stretches it over the wide screen (dgVoodoo:
[Glide] Resolution = the screen's own size, ScalingMode = stretched_ar).
Inside that frame the game is told the screen is only LW pixels wide
(LW = frame width * (4/3) / screen aspect, 1200 for 16:9), which the engine
handles by itself: every camera gets aspect = (clip height * 4) / (clip width * 3).

default mode (centred HUD, 3D over the whole frame):
  - the per-frame frame-buffer lock (0x493990) hands the game a private LW-wide
    buffer; on unlock (0x493a40) what the game drew is copied into the middle of
    the real frame buffer (colour key 0xF81F = "nothing drawn here");
  - the frustum builder (0x46a0e0) widens the clip rectangle of cameras on that
    surface by MARGIN = (frame width - LW) / 2 on each side;
  - zglide.dll must add MARGIN to every X it gives Glide (11 operands, printed
    below), which also puts the game's centre column in the centre of the frame,
    and its own polygon clipper must start MARGIN further left;
  - the screen border lines (0x491e70) are switched off.
--stretch-only: the first experiment. Only multiplies tan(fov/2) and the aspect
  of every camera by K (hook at 0x469ed3). 3D is right, 2D comes out K too wide.

Needs the code cave made by patch_nitro_clock.py, so apply this LAST.

usage: patch_nitro_wide.py in.exe out.exe [ASPECT_W ASPECT_H] [--stretch-only]
"""
import os
import struct
import subprocess
import sys
import tempfile

TEXT_DELTA = 0x400C00
HERE = os.path.dirname(os.path.abspath(__file__))
d32 = lambda v: struct.pack("<I", v)

# zglide.dll: operands of the X "fadd/fld dword [0x1001fd34]" (vertex snap bias 786432.0)
ZG_X_OPERANDS = [0x100025B7, 0x1000264F, 0x100026E5, 0x10002793, 0x10002849, 0x10002913,
                 0x100029B1, 0x10002A2E, 0x10002B75, 0x10002C48, 0x10002D20]
ZG_CONST_VA, ZG_CONST_FILE = 0x100199FC, 0x189FC     # free tail of .rdata


def put(data, va, old, new, what):
    o = va - TEXT_DELTA
    if bytes(data[o:o + len(old)]) != old:
        sys.exit("%s: unexpected bytes at 0x%x: %s" % (what, va, bytes(data[o:o + len(old)]).hex()))
    data[o:o + len(new)] = new
    print("  file 0x%X: %s -> %s   (%s)" % (o, old.hex(), new.hex(), what))


def cave(data, va, blob):
    o = va - TEXT_DELTA
    if len(data) < o + len(blob) or any(data[o:o + len(blob)]):
        sys.exit("no free cave at 0x%x: apply patch_nitro_clock.py first (and not this patch twice)" % va)
    data[o:o + len(blob)] = blob
    print("  file 0x%X: %d zero bytes -> %s" % (o, len(blob), blob.hex()))


def call(frm, to, pad):
    return b"\xe8" + struct.pack("<i", to - (frm + 5)) + b"\x90" * pad


def stretch_only(data, k):
    CAVE, HOOK = 0x4C0700, 0x469ED3
    kaddr = CAVE + 0x30
    code = bytes.fromhex("d9842490000000") + b"\xd8\x0d" + d32(kaddr) + bytes.fromhex("d99c2490000000")
    code += bytes.fromhex("d9442410d8742414") + b"\xd8\x0d" + d32(kaddr) + b"\xc3"
    cave(data, CAVE, code.ljust(0x30, b"\x90") + struct.pack("<f", k))
    put(data, HOOK, bytes.fromhex("d944240cd8742410"), call(HOOK, CAVE, 3), "camera builder: tan and aspect * K")


def centred(data, aspect, menu=False):
    fh = struct.unpack("<I", data[0x4939D2 - TEXT_DELTA:][:4])[0]
    fw = struct.unpack("<I", data[0x4939F5 - TEXT_DELTA:][:4])[0] + 1
    if (fw, fh) == (640, 480):
        print("note: frame is still 640x480; apply patch_nitro_res.py first for a sharp picture")
    lw = int(round(fw * (4.0 / 3.0) / aspect / 4.0)) * 4
    margin = (fw - lw) // 2
    if not 0 < margin < fw // 3:
        sys.exit("aspect out of range")
    with tempfile.TemporaryDirectory() as tmp:
        out, lst = os.path.join(tmp, "w.bin"), os.path.join(tmp, "w.lst")
        subprocess.check_call(["nasm", "-f", "bin"] + (["-DMENU"] if menu else []) +
                              ["-DLW=%d" % lw, "-DFH=%d" % fh, "-DMARGIN=%d" % margin,
                               "-DMARGINF=%d.0" % margin, os.path.join(HERE, "asm", "nitro_wide.asm"),
                               "-o", out, "-l", lst])
        blob = open(out, "rb").read()
    CAVE = 0x4C0740
    lock = CAVE
    unlock = CAVE + blob.index(bytes.fromhex("608b35"))            # pushad / mov esi,[priv]
    cam = CAVE + blob.index(bytes.fromhex("508b463c8b4014"))        # push eax / mov eax,[esi+3c] / mov eax,[eax+14]
    print("frame %dx%d, game sees %dx%d, margin %d each side" % (fw, fh, lw, fh, margin))
    cave(data, CAVE, blob)
    put(data, 0x4939C5, bytes.fromhex("8b54240c83c404d1fa"), call(0x4939C5, lock, 0) + bytes.fromhex("83c40490"),
        "lock: private 2D buffer, surface width LW")
    put(data, 0x4939F5, d32(fw - 1), d32(lw - 1), "lock: clip right edge")
    put(data, 0x493A40, bytes.fromhex("ff15ecb66000"), call(0x493A40, unlock, 1), "unlock: copy 2D into the frame")
    put(data, 0x46A169, bytes.fromhex("d87608d905f44c4c00"), call(0x46A169, cam, 4), "frustum: widen by the margin")
    put(data, 0x430E27, bytes.fromhex("e844100600"), b"\x90" * 5, "screen border lines off")
    if menu:
        munlock = CAVE + blob.index(bytes.fromhex("c7052c3e670001000000"))   # mov dword [menuflag], 1
        put(data, 0x49DC1F, bytes.fromhex("ff15403f6500"), call(0x49DC1F, munlock, 1),
            "Escape menu: unlock that draws the menu scaled, with square pixels")
    bias = struct.pack("<f", 786432.0 + margin)
    print("zglide.dll (image base 0x10000000, file offset = VA - 0x10000C00):")
    print("  file 0x%X: 00000000 -> %s   (X bias %g at VA 0x%X)" % (ZG_CONST_FILE, bias.hex(), 786432.0 + margin, ZG_CONST_VA))
    for va in ZG_X_OPERANDS:
        print("  file 0x%X: 34fd0110 -> %s" % (va - 0x10000C00, d32(ZG_CONST_VA).hex()))
    # zglide's Render clips polygons itself against {0.5, W-1, H-1, 0.0} at 0x1001f740 (game coordinates,
    # before the bias): the left edge has to move out by the margin or the left band stays empty
    print("  file 0x110B: 0000003f -> %s   (clip left edge 0.5 -> %g)" % (struct.pack("<f", 0.5 - margin).hex(), 0.5 - margin))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    src, dst = args[0], args[1]
    aw, ah = (float(args[2]), float(args[3])) if len(args) > 3 else (16.0, 9.0)
    aspect = aw / ah
    data = bytearray(open(src, "rb").read())
    if "--stretch-only" in sys.argv:
        k = aspect / (4.0 / 3.0)
        if not 1.0 <= k <= 2.2:
            sys.exit("aspect out of range (the game clamps the field of view at 135 degrees)")
        stretch_only(data, k)
    else:
        centred(data, aspect, "--menu" in sys.argv)
    open(dst, "wb").write(data)


if __name__ == "__main__":
    main()
