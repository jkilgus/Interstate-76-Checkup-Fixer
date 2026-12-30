@echo off
rem B2-LOD4-OBJ4-VIEW4-MEM: B2-LOD4-OBJ4-VIEW4 plus the game's texture cache 6->64 MB and model heap 2->32 MB. Needs Terrain Resolution High and Visibility Range max.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod4obj4view4mem.exe nitro.exe >nul
start "" nitro.exe -glide
