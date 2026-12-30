@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-ROAD-CLOCK5-FPS60: TEX3-SCRUB2 build + ROAD-CLOCK5 (road drawn to 1800 instead of 450, near road textures to 480 instead of 60; flamethrower fix; camera/death cam and held-key ramp scaled by dt, QueryPerformanceCounter frame timer, timeBeginPeriod(1), cloud drift scaled by dt) with the frame cap at 60 fps (nitpatch.fps60.dll). CLOCK5 adds: mortar arc and computer-driver throttle scaled by frame time.
rem Puts the stock nitpatch.dll back when the game closes. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitpatch.fps60.dll nitpatch.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex3scrub2roadclock5.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
