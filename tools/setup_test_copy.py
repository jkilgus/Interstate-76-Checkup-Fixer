#!/usr/bin/env python3
"""Turn a copy of the patched Nitro pack's I76Nitro folder into the test setup the
launchers in launchers/ expect, building every test build from YOUR OWN game files.

    python setup_test_copy.py "D:\\Games\\I76Nitro-test"

Work on a COPY of the game folder, not your real install. What it does, in that folder:

  1. Keeps the 2019 originals as nitro.orig.exe, nitpatch.orig.dll and zglide.orig.dll.
  2. Builds nitpatch.fps30.dll and nitpatch.fps60.dll (frame cap 30 / 60).
  3. Builds zglide.patched.dll (the "tires in the sky" fix) with patch-zglide.ps1,
     through Windows PowerShell.
  4. Builds every nitro.<build>.exe that a launcher in launchers/ asks for.
  5. Copies in dgVoodoo.conf, its two no-mipmap variants and cnc-ddraw's ddraw.ini
     (existing files are left alone unless you add --force).
  6. Copies the launchers in next to nitro.exe.

What it can't do for you, because those aren't ours to hand out: drop in the wrappers.
  dgVoodoo2 2.87.8:  MS\\x86\\DDraw.dll   -> DDraw.dgvoodoo.dll
                     MS\\x86\\D3DImm.dll  -> D3DImm.dll
                     3Dfx\\x86\\Glide2x.dll -> Glide2x.dgvoodoo.dll
  cnc-ddraw:         ddraw.dll          -> DDraw.cncddraw.dll
"""
import glob
import hashlib
import os
import re
import shutil
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
SHA = {
    "nitro.exe": "cd0b7b20fd65647b00c12c8c57c49030ea817c427ea3306b7c7bc87688ea2d58",
    "nitpatch.dll": "a9a1898ef827698b8ef862733df0040a0b038cb1469b1a5061549cc77b9e1d51",
    "zglide.dll": "c3004f8c250a6f7b745791991aef4bd13214e188a6dd4307f632e449d8fe5cf7",
}
TOKENS = re.compile(r"lod\d+|obj\d+|view\d+|mem|vtx2|vtx|tex\d+|scrub2|road|clock\d*")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def run(args):
    print("   ", " ".join(os.path.basename(a) if os.path.isabs(a) else a for a in args))
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode:
        print(r.stdout)
        sys.exit("failed")


def keep_original(game, name, orig):
    """Find the stock file: <orig> if it is there, else <name> if it is still stock."""
    o, n = os.path.join(game, orig), os.path.join(game, name)
    if os.path.exists(o):
        return o
    if sha(n) != SHA[name]:
        sys.exit("%s is not the 2019 patched Nitro pack's %s and there's no %s. "
                 "Start from a fresh copy of the pack." % (name, name, orig))
    shutil.copyfile(n, o)
    print("kept the original %s as %s" % (name, orig))
    return o


def main():
    args = [a for a in sys.argv[1:] if a != "--force"]
    force = "--force" in sys.argv[1:]
    if len(args) != 1 or not os.path.exists(os.path.join(args[0], "nitro.exe")):
        sys.exit(__doc__)
    game = os.path.abspath(args[0])
    py = sys.executable

    nitro = keep_original(game, "nitro.exe", "nitro.orig.exe")
    nitpatch = keep_original(game, "nitpatch.dll", "nitpatch.orig.dll")
    zglide = keep_original(game, "zglide.dll", "zglide.orig.dll")

    print("frame caps")
    for fps in (30, 60):
        out = os.path.join(game, "nitpatch.fps%d.dll" % fps)
        if force or not os.path.exists(out):
            run([py, os.path.join(HERE, "patch_nitpatch_fps.py"), nitpatch, out, str(fps)])

    print("Glide texture fix")
    zout = os.path.join(game, "zglide.patched.dll")
    if force or not os.path.exists(zout):
        if os.name == "nt":
            run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                 os.path.join(HERE, "patch-zglide.ps1"), "-In", zglide, "-Out", zout])
        else:
            print("    not on Windows: run patch-zglide.ps1 -In zglide.orig.dll -Out zglide.patched.dll yourself")

    print("game builds")
    wanted = set()
    for bat in glob.glob(os.path.join(KIT, "launchers", "*.bat")):
        for m in re.finditer(r"copy /y (nitro\.([a-z0-9]+)\.exe) nitro\.exe", open(bat).read()):
            if m.group(2) != "orig":
                wanted.add(m.group(1))
    for exe in sorted(wanted):
        body = exe[6:-4]
        parts = TOKENS.findall(body)
        if "".join(parts) != body:
            print("    skipping %s (can't read its name)" % exe)
            continue
        out = os.path.join(game, exe)
        if force or not os.path.exists(out):
            run([py, os.path.join(HERE, "make_nitro_build.py"), nitro, "-".join(parts).upper(), out])

    print("wrapper settings")
    conf = os.path.join(KIT, "configs")
    base = open(os.path.join(conf, "dgVoodoo.conf"), "rb").read()
    nomip = base.replace(b"DisableMipmapping                   = false",
                         b"DisableMipmapping                   = true")
    files = {"dgVoodoo.conf": base, "dgVoodoo.conf.nomip": nomip, "dgVoodoo.conf.nomip2": nomip,
             "ddraw.ini": open(os.path.join(conf, "ddraw.ini"), "rb").read()}
    for name, data in files.items():
        p = os.path.join(game, name)
        if force or not os.path.exists(p):
            open(p, "wb").write(data)
            print("    wrote", name)
        else:
            print("    left your", name, "alone")

    print("launchers")
    for bat in glob.glob(os.path.join(KIT, "launchers", "*.bat")):
        shutil.copy(bat, game)
    print("    copied %d launchers" % len(glob.glob(os.path.join(KIT, "launchers", "*.bat"))))

    missing = [f for f in ("DDraw.dgvoodoo.dll", "Glide2x.dgvoodoo.dll", "DDraw.cncddraw.dll", "D3DImm.dll")
               if not os.path.exists(os.path.join(game, f))]
    if missing:
        print("\nStill needed in the folder (see the top of this script): " + ", ".join(missing))
    print("\nDone. Set Options > Terrain Resolution to High and Visibility Range to its top setting in game.")


if __name__ == "__main__":
    main()
