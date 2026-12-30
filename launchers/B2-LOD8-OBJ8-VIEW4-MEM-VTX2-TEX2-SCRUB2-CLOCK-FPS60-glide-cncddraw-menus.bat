@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX2-SCRUB2-CLOCK-FPS60: TEX2-SCRUB2 build + CLOCK (QueryPerformanceCounter frame timer, timeBeginPeriod(1), cloud drift scaled by dt) with the frame cap at 60 fps (nitpatch.fps60.dll).
rem Puts the stock nitpatch.dll back when the game closes. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitpatch.fps60.dll nitpatch.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex2scrub2clock.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
