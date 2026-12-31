@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600-FPS60: experiment. Same as B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-FPS60, but the game runs at a real 1600x1200 in Glide (nitro...clock5res1600.exe + zglide.res1600.dll) instead of 640x480 upscaled. Also makes the per-frame screen surface 1600x1200 and moves the screen border to the 1600x1200 edge (no leftover 640x480 outline).
rem Puts the stock nitpatch.dll and the normal zglide.dll (zglide.patched.dll) back when the game closes; every other B2 launcher also copies the normal zglide in at start. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.res1600.dll zglide.dll >nul
copy /y nitpatch.fps60.dll nitpatch.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex3scrub2clock5res1600.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
