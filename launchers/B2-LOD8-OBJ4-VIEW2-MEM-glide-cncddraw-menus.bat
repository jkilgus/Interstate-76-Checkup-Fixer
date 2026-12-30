@echo off
rem B2-LOD8-OBJ4-VIEW2-MEM: like LOD4-OBJ4-VIEW2-MEM but terrain detail rings LOD8 (ring 2560, tol 2.71e-5). Needs Terrain Resolution High.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod8obj4view2mem.exe nitro.exe >nul
start "" nitro.exe -glide
