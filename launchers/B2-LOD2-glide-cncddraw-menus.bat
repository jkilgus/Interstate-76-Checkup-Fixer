@echo off
rem B2-LOD2: B2 (Glide + cnc-ddraw menus) with terrain detail rings pushed ~2x further out. Needs Options > Terrain Resolution = High.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod2.exe nitro.exe >nul
start "" nitro.exe -glide
