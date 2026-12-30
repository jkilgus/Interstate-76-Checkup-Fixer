@echo off
rem B2-LOD4-OBJ4-VIEW2: B2-LOD4-OBJ4 plus each map's view distance x2. Needs Terrain Resolution = High and Visibility Range at its highest setting.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod4obj4view2.exe nitro.exe >nul
start "" nitro.exe -glide
