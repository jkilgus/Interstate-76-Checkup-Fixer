@echo off
rem PLAY-custom-settings: runs the game with the detail settings from i76-settings.ini (next to this file).
rem Edit i76-settings.ini, save, run this. Builds nitro.custom.exe and nitpatch.custom.dll from the tested 1600x1200 build
rem GroundFixes = on: steady hills, a real depth buffer, wheels follow the drawn ground, working mirror. off: the same builds without them.
rem (Widescreen = 16:9: the WIDE169C build + zglide.wide169b.dll + dgVoodoo.conf.wide169; Widescreen = off: the RES1600 4:3 build + zglide.res1600.dll + the normal conf).
rem Puts the stock nitpatch.dll, the normal dgVoodoo.conf and the normal zglide.dll back when the game closes. Leave this window open while playing.
setlocal
set "INI=%~dp0i76-settings.ini"
cd /d "%~dp0"
set "WIDE=off"
set "FIX=on"
for /f "usebackq tokens=1,* delims==" %%a in ("%INI%") do for /f "tokens=1 delims=; " %%k in ("%%a") do if /i "%%k"=="Widescreen" for /f "tokens=1 delims=; " %%v in ("%%b") do set "WIDE=%%v"
for /f "usebackq tokens=1,* delims==" %%a in ("%INI%") do for /f "tokens=1 delims=; " %%k in ("%%a") do if /i "%%k"=="GroundFixes" for /f "tokens=1 delims=; " %%v in ("%%b") do set "FIX=%%v"
set "MID=mirrordiagtriphyszbuf"
if /i "%FIX%"=="off" set "MID="
if /i "%WIDE%"=="16:9" (
  set "BASE=nitro.lod8obj8view4memvtx2tex3scrub2%MID%clock5res1600wide169c.exe"
  set "ZG=zglide.wide169b.dll"
  set "CONF=dgVoodoo.conf.wide169"
) else (
  set "BASE=nitro.lod8obj8view4memvtx2tex3scrub2%MID%clock5res1600.exe"
  set "ZG=zglide.res1600.dll"
  set "CONF="
)
echo Interstate '76 Nitro, custom settings from %INI%
echo   widescreen %WIDE%, ground fixes %FIX%
powershell -NoProfile -ExecutionPolicy Bypass -File i76-tune.ps1 -Settings "%INI%" -BaseExe "%BASE%" -OutExe nitro.custom.exe -BaseNitpatch nitpatch.orig.dll -OutNitpatch nitpatch.custom.dll
if errorlevel 1 goto failed
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y %ZG% zglide.dll >nul
if exist dgVoodoo.conf.launch-backup copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
copy /y dgVoodoo.conf dgVoodoo.conf.launch-backup >nul
if defined CONF copy /y %CONF% dgVoodoo.conf >nul
copy /y nitpatch.custom.dll nitpatch.dll >nul
copy /y nitro.custom.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
del dgVoodoo.conf.launch-backup
exit /b 0

:failed
echo.
echo The settings could not be applied, so the game was not started.
echo Fix the line named above in i76-settings.ini, save it and run this again.
pause
exit /b 1
