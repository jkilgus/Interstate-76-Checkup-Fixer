@echo off
rem A: Direct3D mode through dgVoodoo2 (menus, cutscenes and 3D all via dgVoodoo2). Explorer stays running.
cd /d "%~dp0"
copy /y DDraw.dgvoodoo.dll DDraw.dll >nul
if exist Glide2x.dll del Glide2x.dll
copy /y nitro.orig.exe nitro.exe >nul
start "" nitro.exe -d3d
