Interstate '76 Nitro test kit - Chompo's fix-up project
=========================================================

Everything we built while fixing up I'76 Nitro on a modern PC, as scripts, so you can
rebuild every test build from your own copy of the game. No game files are included.

You need
  - The patched Nitro pack (the 2019 community build: nitro.exe SHA-256 cd0b7b20...2d58).
  - Python 3 (python.org), for the build scripts.
  - dgVoodoo2 2.87.8 (dege.freeweb.hu) and cnc-ddraw (github.com/FunkyFr3sh/cnc-ddraw).

Set up, on a COPY of your I76Nitro folder (never your real install):
  1. python tools\setup_test_copy.py "D:\Games\I76Nitro-test"
     It keeps your originals as *.orig, builds the patched exes and DLLs, and copies the
     wrapper settings and these launchers in next to nitro.exe.
  2. Drop in the wrappers, renamed:
       dgVoodoo2  MS\x86\DDraw.dll     -> DDraw.dgvoodoo.dll
                  MS\x86\D3DImm.dll    -> D3DImm.dll
                  3Dfx\x86\Glide2x.dll -> Glide2x.dgvoodoo.dll
       cnc-ddraw  ddraw.dll            -> DDraw.cncddraw.dll
  3. Double-click a launcher. In game: Options > Terrain Resolution = High,
     Visibility Range = highest.

Best builds that have been play-tested (31 December 2026):
  Glide, 16:9 widescreen, real 1600x1200, 60 FPS:
    B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600-WIDE169C-FPS60-glide-cncddraw-menus.bat
  Glide, 4:3, real 1600x1200, 60 FPS:
    B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600-FPS60-glide-cncddraw-menus.bat
  Direct3D, 4:3, real 1600x1200, 60 FPS:
    A-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600C-FPS60-d3d-dgVoodoo.bat
  Your own numbers: edit i76-settings.ini, run PLAY-custom-settings-glide-cncddraw-menus.bat
Newest, waiting on its play test (adds the rear-view mirror fixes):
  B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-MIRROR-CLOCK5-RES1600-WIDE169C-FPS60-glide-cncddraw-menus.bat
The widescreen launchers swap in configs\dgVoodoo.conf.wide169 and the Direct3D one
configs\dgVoodoo.conf.d3d1600 while the game runs, then put the normal one back; both
files go in the game folder. docs\resolution.md says how the exe and DLL copies they
name are built.

Reading a launcher name
  A / B / B2 / B3  renderer: A = Direct3D via dgVoodoo2, B = Glide via dgVoodoo2,
                   B2 = B with cnc-ddraw for menus and cutscenes, B3 = nGlide + the old
                   kill-Explorer trick
  LODn    terrain detail rings n times further out
  OBJn    vehicle and object detail, and shadows, n times further out
  VIEWn   every map's view distance times n
  MEM     bigger texture and model caches
  VTX     terrain vertex ceiling 4,500 -> 32,768 (VTX2: 65,536)
  TEXn    ground texture bands 2^n times further out
  SCRUB2  scrub brush drawn twice as far
  ROAD    paved road drawn to 1800 instead of 450
  CLOCKn  precise game clock and the per-frame bugs fixed by time (round n)
  MIRROR  stopped cars show in the rear-view mirror, and it sees 1000 instead of 100
  RESnnnn real internal resolution (RES1600 = 1600x1200) instead of 640x480 scaled up;
          needs the matching zglide copy (tools\patch_zglide_screen.py). In Direct3D
          launchers RES1600C = RES1600 plus the Direct3D mode and clip fixes
          (patch_nitro_res_d3d.py, patch_zdx5draw_screen.py)
  WIDE169B  16:9 widescreen: wider 3D view, HUD kept in shape as a centred 4:3 block
  WIDE169C  the same, with the Escape menu drawn scaled and in shape
  NOMIP   test: dgVoodoo's Glide mipmapping off
  FPSn    frame cap (20 is the 2019 patch's own cap)

The launchers are the exact ones we tested with. The only change is the first line:
they now run from the folder they sit in, instead of our test folder.

tools\make_nitro_build.py nitro.exe LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5
builds a single combination. Every patch checks the bytes it replaces and refuses to
touch a file it doesn't recognise. The technical write-ups are in docs\.

Free and open source (MIT). Code written with Claude (Anthropic's AI), tested by Chompo.
Interstate '76 belongs to its owners; you need your own copy.
