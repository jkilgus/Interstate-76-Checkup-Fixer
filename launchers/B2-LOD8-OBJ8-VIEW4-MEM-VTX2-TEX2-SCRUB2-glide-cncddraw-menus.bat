@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX2-SCRUB2: VTX2 view4 + ground texture level picker shifted (tex2: 0x88->0x86) + scrub brush over 5x5 tiles, cull 240.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex2scrub2.exe nitro.exe >nul
start "" nitro.exe -glide
