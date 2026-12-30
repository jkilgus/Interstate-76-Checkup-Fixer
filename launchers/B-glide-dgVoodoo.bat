@echo off
rem B: Glide mode through dgVoodoo2's Glide wrapper; dgVoodoo2 DirectDraw for menus/cutscenes.
cd /d "%~dp0"
copy /y DDraw.dgvoodoo.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.orig.exe nitro.exe >nul
start "" nitro.exe -glide
