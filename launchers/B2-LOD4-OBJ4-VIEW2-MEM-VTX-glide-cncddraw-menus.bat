@echo off
rem B2-LOD4-OBJ4-VIEW2-MEM-VTX: B2-LOD4-OBJ4-VIEW2-MEM plus terrain vertex/texcoord block split to 32,768 verts each and terrain arena + poly queue 1 MB (fixes vertex 4500+ overwriting texcoords).
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod4obj4view2memvtx.exe nitro.exe >nul
start "" nitro.exe -glide
