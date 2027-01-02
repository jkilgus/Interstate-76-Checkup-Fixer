@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-MIRROR-DIAG-TRIPHYS-ZBUF-CLOCK5-RES1600-WIDE169C-FPS60: TEST: ZBUF (a real depth buffer, so buildings no longer show through the hill in front of them) on top of DIAG and TRIPHYS. (nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphyszbufclock5res1600wide169c.exe). Otherwise the same as the MIRROR-DIAG-TRIPHYS-CLOCK5-RES1600-WIDE169C launcher:
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-MIRROR-DIAG-TRIPHYS-CLOCK5-RES1600-WIDE169C-FPS60: TEST: DIAG (ground cells always cut along the same diagonal, so hills stop changing shape) plus TRIPHYS (the car drives on the exact triangles that are drawn instead of a smoothed version of them, so wheels should sit on the ground you see, e.g. the Ruins potholes). (nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphysclock5res1600wide169c.exe). Otherwise the same as the MIRROR-CLOCK5-RES1600-WIDE169C launcher:
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-MIRROR-CLOCK5-RES1600-WIDE169C-FPS60: WIDE169C plus two rear-view mirror fixes (a stopped car behind you shows in the mirror; the mirror sees 1000 instead of 100) (nitro...scrub2mirrorclock5res1600wide169c.exe). WIDE169C notes: WIDE169B plus the in-mission Escape menu drawn scaled up (4.8 screen px per menu px, about 4:3 like stock) instead of 1:1 (nitro...clock5res1600wide169c.exe). WIDE169B notes: experiment (16:9 widescreen with the HUD kept 4:3 in the centre). Same as B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-FPS60, but the game runs at a real 1600x1200 in Glide (nitro...clock5res1600wide169b.exe + zglide.wide169b.dll) instead of 640x480 upscaled. Also makes the per-frame screen surface 1600x1200 and moves the screen border to the 1600x1200 edge (no leftover 640x480 outline). WIDE169: 16:9 field of view squeezed into the 4:3 frame; runs with dgVoodoo.conf.wide169 (Glide Resolution 3840x2160, scaling stretched_ar) to unsqueeze it.
rem Puts the stock nitpatch.dll, the normal dgVoodoo.conf and the normal zglide.dll (zglide.patched.dll) back when the game closes; every other B2 launcher also copies the normal zglide in at start. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.wide169b.dll zglide.dll >nul
if exist dgVoodoo.conf.launch-backup copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
copy /y dgVoodoo.conf dgVoodoo.conf.launch-backup >nul
copy /y dgVoodoo.conf.wide169 dgVoodoo.conf >nul
copy /y nitpatch.fps60.dll nitpatch.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphyszbufclock5res1600wide169c.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
del dgVoodoo.conf.launch-backup
