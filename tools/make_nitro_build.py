#!/usr/bin/env python3
"""Build one of the test builds by name, from your own nitro.exe.

    python3 make_nitro_build.py nitro.exe NAME [out.exe]

NAME is the part of a launcher's name between the B2- and the renderer, for example
    LOD4-OBJ4-VIEW2-MEM
    LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-ROAD-CLOCK5

Pieces, applied in this order whatever order you write them in:
    LODn     terrain detail rings n times further out        patch_nitro_lod.py
    OBJn     vehicle/object detail and shadows n times out   patch_nitro_objlod.py
    VIEWn    every map's view distance times n               patch_nitro_view.py
    MEM      bigger texture and model caches                 patch_nitro_cache.py
    VTX      terrain vertex ceiling 4,500 -> 32,768          patch_nitro_vtx.py
    VTX2     same, 65,536 (unsigned indices)                 patch_nitro_vtx.py --wide
    TEXn     ground texture bands 2^n times further out      patch_nitro_ground.py --tex n
    SCRUB2   scrub brush 5x5 tiles, twice as far             patch_nitro_ground.py --scrub
    ROAD     road drawn out to 1800 instead of 450           patch_nitro_road.py
    MIRROR   stopped cars show in the mirror; mirror sees    patch_nitro_mirror.py
             1000 instead of 100
    DIAG     ground cells always cut along one diagonal, so  patch_nitro_terrain.py --diag
             hills stop changing shape at road cuts
    TRIPHYS  the car drives on the drawn triangles, not a    patch_nitro_terrain.py --triphys
             smoothed copy of them (needs a CLOCK piece)
    ZBUF     a working depth buffer in Glide, so things no   patch_nitro_depth.py
             longer show through hills (needs a CLOCK piece)
    EDGES    square edges count in the terrain detail test,  patch_nitro_edges.py
             full detail within 200 units, polygon corner limits
             (needs DIAG, TRIPHYS and ZBUF)
    SMOKE    smoke and explosions drawn once, not 1.6 times  patch_nitro_smoke.py
             over (fix for ZBUF, always use it with ZBUF)
    DETAIL2  fine grit over the red Ruins dirt near the      patch_nitro_detail.py
             car (needs ZBUF; grit.bin, see makedetail.py)
    HUDTEX   dashboard drawn as textures, no wait for the    patch_nitro_hudtex.py
             graphics card (needs RES1600 and WIDE)
    STEER    the hand on the wheel follows at any frame rate patch_nitro_steer.py
    ROADTRI  road pieces always fold along the same line     patch_nitro_roadtri.py
    the next eight go together, in this order, on top of ROADTRI (each uses the code space the one before left):
    ARROWS   outside camera turns evenly with the arrow keys patch_nitro_arrows.py
    CALTROPS caltrops, oil and fire patches don't flicker    patch_nitro_caltrops.py
    AIDRIVE  computer drivers steer as strongly as at 20 fps patch_nitro_aidrive.py
    FRAMEDICE  once-per-frame decisions as often as at 20    patch_nitro_framedice.py
    LIFTOFF2 cars leave the ground at edges as at 20 fps     patch_nitro_liftoff2.py
    ROADOVER road behind a building doesn't show through it  patch_nitro_roadover.py
    STREAK   bullet streaks as long as at 20 fps             patch_nitro_streak.py
    SHADOW   building shadows stay on roads and lots         patch_nitro_shadow.py
    CLOCKn   precise clock + per-second fixes                patch_nitro_clock.py
    RESnnnn  real internal resolution in Glide (RES1024,     patch_nitro_res.py
             RES1600; needs the matching zglide copy)
    D3DRES   the RES size in Direct3D too (after RESnnnn)    patch_nitro_res_d3d.py
    WIDE169B widescreen, HUD as a centred 4:3 block (after   patch_nitro_wide.py
             CLOCK and RES; needs patch_zglide_screen.py)
    WIDE169C WIDE169B + Escape menu drawn scaled, in shape     patch_nitro_wide.py --menu
    WIDE169  first widescreen experiment (stretch only)      patch_nitro_wide.py --stretch-only

CLOCK is the first clock patch, CLOCK2 to CLOCK4 the later rounds kept in
clock_history/, and CLOCK5 (or any higher number) the current patch_nitro_clock.py.
Each round holds everything the earlier ones did.

Start from the 2019 patched nitro.exe (SHA-256 cd0b7b20...2d58), which is the one in the
patched Nitro pack. Every step checks the bytes it replaces and stops on a mismatch.
The frame cap (FPS20 / FPS60 in launcher names) lives in nitpatch.dll, see
patch_nitpatch_fps.py.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

ORIG = "cd0b7b20fd65647b00c12c8c57c49030ea817c427ea3306b7c7bc87688ea2d58"
HERE = os.path.dirname(os.path.abspath(__file__))


LATER = ("ARROWS", "CALTROPS", "AIDRIVE", "FRAMEDICE", "LIFTOFF2", "ROADOVER", "STREAK", "SHADOW")


def steps_for(name):
    want = {}
    for part in name.upper().split("-"):
        if not part:
            continue
        m = re.fullmatch(r"(LOD|OBJ|VIEW|TEX)(\d+)", part)
        if m:
            want[m.group(1)] = m.group(2)
        elif part in ("MEM", "VTX", "VTX2", "SCRUB2", "ROAD", "MIRROR", "DIAG", "TRIPHYS", "ZBUF", "EDGES", "SMOKE", "DETAIL2", "HUDTEX", "STEER", "ROADTRI") + LATER:
            want["VTX" if part.startswith("VTX") else part] = part
        elif re.fullmatch(r"CLOCK\d*", part):
            want["CLOCK"] = part
        elif re.fullmatch(r"RES(800|1024|1280|1600)C?", part):
            want["RES"] = re.sub(r"\D", "", part)
        elif part == "D3DRES":
            want["D3DRES"] = part
        elif re.fullmatch(r"WIDE(\d+)(9|10)[BC]?", part):
            want["WIDE"] = part
        else:
            sys.exit("don't know the piece %r" % part)
    s = []
    if "LOD" in want:
        s.append(("patch_nitro_lod.py", [want["LOD"]]))
    if "OBJ" in want:
        s.append(("patch_nitro_objlod.py", [want["OBJ"]]))
    if "VIEW" in want:
        s.append(("patch_nitro_view.py", [want["VIEW"]]))
    if "MEM" in want:
        s.append(("patch_nitro_cache.py", []))
    if "VTX" in want:
        s.append(("patch_nitro_vtx.py", ["--wide"] if want["VTX"] == "VTX2" else []))
    g = []
    if "TEX" in want:
        g += ["--tex", want["TEX"]]
    if "SCRUB2" in want:
        g += ["--scrub"]
    if g:
        s.append(("patch_nitro_ground.py", g))
    if "ROAD" in want:
        s.append(("patch_nitro_road.py", []))
    if "MIRROR" in want:
        s.append(("patch_nitro_mirror.py", []))
    if "CLOCK" in want:
        n = want["CLOCK"][5:] or "1"
        old = os.path.join("clock_history", "clock" + n, "patch_nitro_clock.py")
        s.append((old if os.path.exists(os.path.join(HERE, old)) else "patch_nitro_clock.py", []))
    if "RES" in want:
        w = int(want["RES"])
        hh = str({800: 600, 1024: 768, 1280: 1024, 1600: 1200}[w])
        s.append(("patch_nitro_res.py", [str(w), hh]))
        if "D3DRES" in want:
            s.append(("patch_nitro_res_d3d.py", [str(w), hh]))
    elif "D3DRES" in want:
        sys.exit("D3DRES needs a RESnnnn piece")
    if "WIDE" in want:
        m = re.fullmatch(r"WIDE(\d+)(9|10)([BC]?)", want["WIDE"])
        s.append(("patch_nitro_wide.py", [m.group(1), m.group(2)] +
                  ({"": ["--stretch-only"], "B": [], "C": ["--menu"]}[m.group(3)])))
    t = [f for k, f in (("DIAG", "--diag"), ("TRIPHYS", "--triphys")) if k in want]
    if t:
        if "TRIPHYS" in want and "CLOCK" not in want:
            sys.exit("TRIPHYS needs a CLOCK piece (it uses the code space CLOCK adds)")
        s.append(("patch_nitro_terrain.py", t))
    if "ZBUF" in want:
        if "CLOCK" not in want:
            sys.exit("ZBUF needs a CLOCK piece (it uses the code space CLOCK adds)")
        s.append(("patch_nitro_depth.py", []))
    if "EDGES" in want:
        if not ("DIAG" in want and "TRIPHYS" in want and "ZBUF" in want):
            sys.exit("EDGES needs DIAG, TRIPHYS and ZBUF")
        s.append(("patch_nitro_edges.py", []))
    if "SMOKE" in want:
        if "ZBUF" not in want:
            sys.exit("SMOKE needs ZBUF")
        s.append(("patch_nitro_smoke.py", []))
    if "DETAIL2" in want:
        if "ZBUF" not in want:
            sys.exit("DETAIL2 needs ZBUF")
        s.append(("patch_nitro_detail.py", [os.path.join(HERE, "grit.bin")]))
    if "HUDTEX" in want:
        if not ("WIDE" in want and want.get("RES") == "1600"):
            sys.exit("HUDTEX needs RES1600 and a WIDE piece")
        s.append(("patch_nitro_hudtex.py", []))
    if any(k in want for k in LATER) and not all(k in want for k in LATER + ("SMOKE", "STEER", "ROADTRI")):
        sys.exit("%s go together, on top of SMOKE, STEER and ROADTRI" % ", ".join(LATER))
    for k in ("STEER", "ROADTRI") + LATER:
        if k in want:
            s.append(("patch_nitro_%s.py" % k.lower(), []))
    return s


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    src, name = sys.argv[1], sys.argv[2]
    out = sys.argv[3] if len(sys.argv) == 4 else "nitro.%s.exe" % name.lower().replace("-", "")
    if hashlib.sha256(open(src, "rb").read()).hexdigest() != ORIG:
        print("warning: %s is not the 2019 patched nitro.exe; the steps will stop if the bytes differ" % src)
    steps = steps_for(name)
    if not steps:
        sys.exit("nothing to do")
    tmp = tempfile.mkdtemp()
    try:
        cur = src
        for i, (script, args) in enumerate(steps):
            nxt = os.path.join(tmp, "step%d.exe" % i)
            print("== %s %s" % (script, " ".join(args)))
            files = [cur, nxt]
            # patch_nitro_lod/objlod/view take FACTOR after the files; the others take flags
            r = subprocess.run([sys.executable, os.path.join(HERE, script)] + files + args)
            if r.returncode:
                sys.exit("%s failed" % script)
            cur = nxt
        shutil.copyfile(cur, out)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("wrote %s  sha256 %s" % (out, hashlib.sha256(open(out, "rb").read()).hexdigest()))


if __name__ == "__main__":
    main()
