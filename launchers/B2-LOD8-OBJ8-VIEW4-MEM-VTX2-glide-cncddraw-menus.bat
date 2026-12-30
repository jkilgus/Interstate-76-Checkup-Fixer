@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2: LOD8 terrain, object detail x8 + shadows 400, view 4x, unsigned vertex indices (65,536 verts), arena/queue 4 MB, depth nodes 1 MB.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod8obj8view4memvtx2.exe nitro.exe >nul
start "" nitro.exe -glide
