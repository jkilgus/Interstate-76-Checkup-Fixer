#!/usr/bin/env python3
"""Build the community kit zip: everything a player with the patched Nitro pack needs
to get the tested builds, WITHOUT any game file in it.

    python3 make_community_kit.py <stock I76Nitro folder> <out.zip> [folder with built files]

It builds the tested files from the stock ones with the patch scripts in this folder,
checks them against the hashes of the files that were play-tested, and stores each one
as a small patch file (kit/patches/*.json): "copy these ranges of your own file, put
these new bytes in between". The installer in kit/ (install.ps1, Windows PowerShell
5.1, nothing to install) replays them on the player's own files and checks the result.

Needs python3 with keystone-engine, nasm (widescreen), and PowerShell for the zglide texture fix. With a third
argument, a file found in that folder is used instead of being built, but only if it has
the play-tested hash; so a PC without nasm can make the kit too, and the result is the same.
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
BASE = "LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2"
FIXES = "MIRROR-DIAG-TRIPHYS-ZBUF-EDGES-SMOKE"  # GroundFixes = on in i76-settings.ini
STOCK = {
    "nitro.exe": "cd0b7b20fd65647b00c12c8c57c49030ea817c427ea3306b7c7bc87688ea2d58",
    "nitpatch.dll": "a9a1898ef827698b8ef862733df0040a0b038cb1469b1a5061549cc77b9e1d51",
    "zglide.dll": "c3004f8c250a6f7b745791991aef4bd13214e188a6dd4307f632e449d8fe5cf7",
    "zdx5draw.dll": "f6239216288f2ec34490d635ee7b472ff90125668d207ce80ae6db7fd7baf73d",
}
# target file: (stock source, also accepted as source, SHA-256 of the play-tested file)
TARGETS = {
    "nitro.lod8obj8view4memvtx2tex3scrub2clock5res1600.exe":
        ("nitro.exe", "06138a799100d49f25933f1f8fd9133677ee7c4380111667c19acd2f0f0b18c3"),
    "nitro.lod8obj8view4memvtx2tex3scrub2clock5res1600wide169c.exe":
        ("nitro.exe", "ba28b2d1b9f83d77ed4ba8ba54e6f6215a3d3077996dc14c57b267bfa85eb26f"),
    "nitro.lod8obj8view4memvtx2tex3scrub2mirrorclock5res1600wide169c.exe":
        ("nitro.exe", "2aeca61003404507ab9048a5aa8776ca4f532df4603b24db5bfc0df43f72d801"),
    "nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphyszbufsmokedetail2hudtexsteerroadtriclock5res1600wide169c.exe":
        ("nitro.exe", "b810ea44eaccd8ac838b491fe66c021b694e0f5bd39974e6341cf9943bd82dcc"),
    "nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphyszbufsmokehudtexsteerroadtriclock5res1600wide169c.exe":
        ("nitro.exe", "d301619a5675c0fbdf4b27d0b860df915e3636ad0766671a07c9d1de2e9e4296"),
    "nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphyszbufsmokedetail2steerroadtriclock5res1600.exe":
        ("nitro.exe", "e98475b6c80e606442d07138f9565d63ea2b4ffc6a5294f278ae6c4dc44697dc"),
    "nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphyszbufsmokesteerroadtriclock5res1600.exe":
        ("nitro.exe", "3ef3b8e2781d71f726d1a95ea8601c64370861f871a67061bb2c2a3e798e1f60"),
    "nitro.lod8obj8view4memvtx2tex3scrub2clock5res1600d3dres.exe":
        ("nitro.exe", "4ddd10310a3239d3eb58d6d89327c406c1eae2a0ca1daead0f70e5785340ce0a"),
    "nitpatch.fps60.dll":
        ("nitpatch.dll", "3d510c73e86ad8e52f6d511b8c15498352d1771a3a415f3da92b304b24f94ce9"),
    "zglide.patched.dll":
        ("zglide.dll", "3ee88445b612b37f30a6434bdc0ea38cb82465fa40a7bdf473119143f4671e89"),
    "zglide.res1600.dll":
        ("zglide.dll", "551229e1007790945ab6ecdfda0d114bbb55e76982c69212cf8c941c27548531"),
    "zglide.wide169b.dll":
        ("zglide.dll", "ee0a88f8f71e8eaa262dfcdc1d710127facf24945c5279a1a55c53c15552a553"),
    "zglide.res1600nosync.dll":
        ("zglide.dll", "7cf1a0fa4f8630793d29760550bd5e27a1d66313d1ec1d4461d60e58fdeb9601"),
    "zglide.wide169bnosync.dll":
        ("zglide.dll", "d04d6bc713c92de828d293a10f314e6f0197a82c43820657bd60dfe469e298a8"),
    "zdx5draw.res1600.dll":
        ("zdx5draw.dll", "9dcb117ab78228302879c18e42caca5ff964b356bf13fb0dd0310455919651ac"),
}
# names a stock file may go by in a folder the launchers have already run in
ALSO = {"nitro.exe": ["nitro.orig.exe"], "nitpatch.dll": ["nitpatch.orig.dll"],
        "zglide.dll": ["zglide.orig.dll"], "zdx5draw.dll": ["zdx5draw.dll.launch-backup"]}
KIT_LAUNCHERS = [
    "PLAY-custom-settings-glide-cncddraw-menus.bat",
    "B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600-WIDE169C-FPS60-glide-cncddraw-menus.bat",
    "B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-MIRROR-CLOCK5-RES1600-WIDE169C-FPS60-glide-cncddraw-menus.bat",
    "B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600-FPS60-glide-cncddraw-menus.bat",
    "A-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600C-FPS60-d3d-dgVoodoo.bat",
]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def run(args):
    r = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode:
        sys.exit("FAILED: %s\n%s" % (" ".join(args), r.stdout))


def make_delta(src, dst):
    """Ops that rebuild dst from src: c = copy n bytes of src from a, d = new bytes, z = n zero bytes."""
    ops, lit, p, shifts = [], bytearray(), 0, [0]

    def flush():
        if not lit:
            return
        if lit.count(0) == len(lit) and len(lit) >= 16:
            ops.append({"o": "z", "n": len(lit)})
        else:
            ops.append({"o": "d", "h": bytes(lit).hex()})
        del lit[:]

    def run_len(p, q):
        n = 0
        while p + n < len(dst) and q + n < len(src) and dst[p + n] == src[q + n]:
            step = 4096
            if dst[p + n:p + n + step] == src[q + n:q + n + step] and p + n + step <= len(dst) and q + n + step <= len(src):
                n += step
            else:
                n += 1
        return n

    while p < len(dst):
        best, bq = 0, 0
        for s in shifts:
            q = p - s
            if 0 <= q < len(src) and dst[p:p + 8] == src[q:q + 8]:
                n = run_len(p, q)
                if n > best:
                    best, bq = n, q
        if best < 8 and len(dst) - p >= 24 and any(dst[p:p + 24]):
            q = src.find(dst[p:p + 24])
            if q >= 0:
                best, bq = run_len(p, q), q
                if p - q not in shifts:
                    shifts.append(p - q)
        if best >= 8:
            flush()
            ops.append({"o": "c", "a": bq, "n": best})
            p += best
        else:
            lit.append(dst[p])
            p += 1
    flush()
    return ops


def apply_delta(src, ops, size):
    out = bytearray()
    for op in ops:
        if op["o"] == "c":
            out += src[op["a"]:op["a"] + op["n"]]
        elif op["o"] == "d":
            out += bytes.fromhex(op["h"])
        else:
            out += bytes(op["n"])
    assert len(out) == size
    return bytes(out)


def build_targets(game, work, built):
    have = set()
    for target, (_, want) in TARGETS.items():
        p = os.path.join(built, target) if built else ""
        if p and os.path.exists(p) and sha(open(p, "rb").read()) == want:
            shutil.copyfile(p, os.path.join(work, target))
            have.add(target)
    py = sys.executable
    t = lambda name: os.path.join(HERE, name)
    w = lambda name: os.path.join(work, name)
    nitro = os.path.join(game, "nitro.exe")
    for build in ("CLOCK5-RES1600", "CLOCK5-RES1600-WIDE169C", "MIRROR-CLOCK5-RES1600-WIDE169C", "CLOCK5-RES1600-D3DRES",
                  FIXES + "-DETAIL2-STEER-ROADTRI-CLOCK5-RES1600", FIXES + "-STEER-ROADTRI-CLOCK5-RES1600",
                  FIXES + "-DETAIL2-HUDTEX-STEER-ROADTRI-CLOCK5-RES1600-WIDE169C",
                  FIXES + "-HUDTEX-STEER-ROADTRI-CLOCK5-RES1600-WIDE169C"):
        name = BASE + "-" + build
        # the play-tested files were named before EDGES had a name of its own
        target = "nitro.%s.exe" % name.lower().replace("-edges", "").replace("-", "")
        if target not in have:
            run([py, t("make_nitro_build.py"), nitro, name, w(target)])
    if all(n in have for n in TARGETS if n.endswith(".dll")):
        return
    run([py, t("patch_nitpatch_fps.py"), os.path.join(game, "nitpatch.dll"), w("nitpatch.fps60.dll"), "60"])
    run([shutil.which("pwsh") or "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", t("patch-zglide.ps1"), "-In", os.path.join(game, "zglide.dll"), "-Out", w("zglide.patched.dll")])
    run([py, t("patch_zglide_screen.py"), w("zglide.patched.dll"), w("zglide.res1600.dll"), "1600", "1200"])
    run([py, t("patch_zglide_screen.py"), w("zglide.patched.dll"), w("zglide.wide169b.dll"), "1600", "1200", "16", "9"])
    for n in ("res1600", "wide169b"):
        run([py, t("patch_zglide_nosync.py"), w("zglide.%s.dll" % n), w("zglide.%snosync.dll" % n)])
    run([py, t("patch_zdx5draw_screen.py"), os.path.join(game, "zdx5draw.dll"), w("zdx5draw.res1600.dll"), "1600", "1200"])


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit(__doc__)
    game, out_zip = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])
    stock = {}
    for name, want in STOCK.items():
        stock[name] = open(os.path.join(game, name), "rb").read()
        if not sha(stock[name]).startswith(want):
            sys.exit("%s in %s is not the patched Nitro pack's file" % (name, game))

    work = tempfile.mkdtemp(prefix="i76kit-")
    build_targets(game, work, os.path.abspath(sys.argv[3]) if len(sys.argv) == 4 else None)

    patches = os.path.join(REPO, "kit", "patches")
    shutil.rmtree(patches, ignore_errors=True)
    os.makedirs(patches)
    new_bytes = 0
    for target, (source, want) in sorted(TARGETS.items()):
        dst = open(os.path.join(work, target), "rb").read()
        if sha(dst) != want:
            sys.exit("%s came out as %s, not the tested %s" % (target, sha(dst), want))
        ops = make_delta(stock[source], dst)
        assert apply_delta(stock[source], ops, len(dst)) == dst
        lit = sum(len(o["h"]) // 2 for o in ops if o["o"] == "d")
        new_bytes += lit
        doc = {"target": target, "size": len(dst), "sha256": want,
               "source": [source] + ALSO[source], "source_sha256": sha(stock[source]),
               "source_size": len(stock[source]), "ops": ops}
        with open(os.path.join(patches, target + ".json"), "w", newline="\n") as f:
            json.dump(doc, f, separators=(",", ":"))
            f.write("\n")
        print("%-70s %4d ops, %5d new bytes" % (target, len(ops), lit))
    shutil.rmtree(work)

    top = "I76-Nitro-Community-Kit"
    files = []  # (path in zip, path on disk)
    kit = os.path.join(REPO, "kit")
    files.append((top + "/READ-ME-FIRST.txt", os.path.join(kit, "READ-ME-FIRST.txt")))
    files.append((top + "/INSTALL.bat", os.path.join(kit, "INSTALL.bat")))
    files.append((top + "/kit/install.ps1", os.path.join(kit, "install.ps1")))
    files.append((top + "/kit/LICENSE.txt", os.path.join(REPO, "LICENSE")))
    for n in sorted(os.listdir(patches)):
        files.append((top + "/kit/patches/" + n, os.path.join(patches, n)))
    for n in ("dgVoodoo.conf", "dgVoodoo.conf.wide169", "dgVoodoo.conf.d3d1600", "dgVoodoo.conf.nosync",
              "dgVoodoo.conf.wide169nosync", "ddraw.ini", "ddraw.ini.multicore"):
        files.append((top + "/kit/configs/" + n, os.path.join(REPO, "configs", n)))
    for n in KIT_LAUNCHERS + ["i76-settings.ini"]:
        files.append((top + "/kit/launchers/" + n, os.path.join(REPO, "launchers", n)))
    files.append((top + "/kit/i76-tune.ps1", os.path.join(HERE, "i76-tune.ps1")))
    cs = os.path.join(REPO, "controller-setup")
    files.append((top + "/kit/controller-setup/README.md", os.path.join(cs, "README.md")))
    files.append((top + "/kit/controller-setup/build.bat", os.path.join(cs, "build.bat")))
    for n in sorted(os.listdir(os.path.join(cs, "src"))):
        files.append((top + "/kit/controller-setup/src/" + n, os.path.join(cs, "src", n)))

    crlf = (".bat", ".txt", ".ps1", ".ini")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for arc, path in files:
            data = open(path, "rb").read()
            if arc.lower().endswith(crlf) and not arc.endswith("ddraw.ini"):
                data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
            info = zipfile.ZipInfo(arc, date_time=(2027, 1, 2, 12, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, data)
    print("\n%s: %d files, %d bytes, %d bytes of new code/data in the patches"
          % (out_zip, len(files), os.path.getsize(out_zip), new_bytes))
    print("SHA-256 " + sha(open(out_zip, "rb").read()))


if __name__ == "__main__":
    main()
