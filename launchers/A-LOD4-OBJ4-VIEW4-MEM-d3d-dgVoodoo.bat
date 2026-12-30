@echo off
rem A-LOD4-OBJ4-VIEW4-MEM: Direct3D through dgVoodoo2 with the LOD4/OBJ4/VIEW4/MEM exe (split test: game side vs Glide side).
cd /d "%~dp0"
copy /y DDraw.dgvoodoo.dll DDraw.dll >nul
if exist Glide2x.dll del Glide2x.dll
copy /y nitro.lod4obj4view4mem.exe nitro.exe >nul
start "" nitro.exe -d3d
