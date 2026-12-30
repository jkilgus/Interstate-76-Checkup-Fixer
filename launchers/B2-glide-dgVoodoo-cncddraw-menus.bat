@echo off
rem B2: Glide mode through dgVoodoo2's Glide wrapper; cnc-ddraw for menus/cutscenes (native cursor).
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.orig.exe nitro.exe >nul
start "" nitro.exe -glide
