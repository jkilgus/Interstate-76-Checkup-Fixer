@echo off
rem B2-LOD4-OBJ4: B2-LOD4 plus vehicle/object detail kept 4x further out and vehicle shadows drawn to 200 (was 50). Needs Options > Terrain Resolution = High.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod4obj4.exe nitro.exe >nul
start "" nitro.exe -glide
