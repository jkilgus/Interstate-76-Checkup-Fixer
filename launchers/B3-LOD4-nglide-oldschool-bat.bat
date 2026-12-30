@echo off
rem B3-LOD4: your old-school setup on the TEST COPY. Windows' own DirectDraw for menus (no wrapper),
rem your installed nGlide 2.10 for 3D, LOD4 terrain, and Explorer closed while you play (like NitroGlideBat.bat).
rem Your taskbar and desktop disappear while the game runs and come back when it exits, even after a crash.
rem If Explorer ever doesn't come back: Ctrl+Shift+Esc > File > Run new task > explorer.exe
cd /d "%~dp0"
if exist DDraw.dll del DDraw.dll
if exist Glide2x.dll del Glide2x.dll
copy /y zglide.patched.dll zglide.dll >nul
copy /y nitro.lod4.exe nitro.exe >nul
taskkill /f /im explorer.exe >nul 2>&1
start "" /wait nitro.exe -glide
start "" explorer.exe
copy /y nitro.orig.exe nitro.exe >nul
copy /y DDraw.dgvoodoo.dll DDraw.dll >nul
