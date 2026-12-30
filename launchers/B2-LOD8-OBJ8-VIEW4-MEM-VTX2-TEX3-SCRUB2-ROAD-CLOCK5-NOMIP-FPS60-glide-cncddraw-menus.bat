@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-ROAD-CLOCK5-NOMIP-FPS60: same as B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-ROAD-CLOCK5-FPS60, but runs with dgVoodoo.conf.nomip2 (identical to dgVoodoo.conf except [Glide] DisableMipmapping = true).
rem Puts the stock nitpatch.dll and the normal dgVoodoo.conf back when the game closes. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
fc /b dgVoodoo.conf dgVoodoo.conf.nomip2 >nul || copy /y dgVoodoo.conf dgVoodoo.conf.launch-backup >nul
copy /y dgVoodoo.conf.nomip2 dgVoodoo.conf >nul
copy /y nitpatch.fps60.dll nitpatch.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex3scrub2roadclock5.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
