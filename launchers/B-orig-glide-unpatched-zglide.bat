@echo off
rem B-orig: same as B but with the ORIGINAL zglide.dll (texture-allocator bug present), for comparison.
cd /d "%~dp0"
copy /y DDraw.dgvoodoo.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.orig.dll zglide.dll >nul
copy /y nitro.orig.exe nitro.exe >nul
start "" nitro.exe -glide
