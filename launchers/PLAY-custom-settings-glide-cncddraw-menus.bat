@echo off
rem PLAY-custom-settings: runs the game with the detail settings from i76-settings.ini (next to this file).
rem Edit i76-settings.ini, save, run this. Builds nitro.custom.exe and nitpatch.custom.dll from the tested 1600x1200 build
rem GroundFixes = on: steady hills and roads, a real depth buffer, wheels follow the drawn ground, working mirror, steering hand, fast dashboard (16:9). off: the same builds without them.
rem GroundGrit: fine grit over the red Ruins dirt (DETAIL2). VSync off: the nosync zglide and dgVoodoo.conf. AllCores on: ddraw.ini.multicore (no one-core pin, no 48 ms hitches).
rem (Widescreen = 16:9: the WIDE169C build + zglide.wide169b.dll + dgVoodoo.conf.wide169; Widescreen = off: the RES1600 4:3 build + zglide.res1600.dll + the normal conf).
rem Puts the stock nitpatch.dll, the normal dgVoodoo.conf and the normal zglide.dll back when the game closes. Leave this window open while playing.
setlocal
set "INI=%~dp0i76-settings.ini"
cd /d "%~dp0"
set "WIDE=off"
set "FIX=on"
set "GRIT=on"
set "VSYNC=off"
set "CORES=on"
call :read Widescreen WIDE
call :read GroundFixes FIX
call :read GroundGrit GRIT
call :read VSync VSYNC
call :read AllCores CORES
set "SYNC=nosync"
if /i "%VSYNC%"=="on" set "SYNC="
set "GR=detail2"
if /i "%GRIT%"=="off" set "GR="
if /i "%WIDE%"=="16:9" (
  set "MID=mirrordiagtriphyszbufsmoke%GR%hudtexsteerroadtri"
  set "TAIL=wide169c"
  set "ZG=zglide.wide169b%SYNC%.dll"
  set "CONF=dgVoodoo.conf.wide169%SYNC%"
) else (
  set "MID=mirrordiagtriphyszbufsmoke%GR%steerroadtri"
  set "TAIL="
  set "ZG=zglide.res1600%SYNC%.dll"
  set "CONF="
  if /i not "%VSYNC%"=="on" set "CONF=dgVoodoo.conf.nosync"
)
if /i "%FIX%"=="off" set "MID="
set "BASE=nitro.lod8obj8view4memvtx2tex3scrub2%MID%clock5res1600%TAIL%.exe"
echo Interstate '76 Nitro, custom settings from %INI%
echo   widescreen %WIDE%, ground fixes %FIX%, ground grit %GRIT%, vsync %VSYNC%, all cores %CORES%
powershell -NoProfile -ExecutionPolicy Bypass -File i76-tune.ps1 -Settings "%INI%" -BaseExe "%BASE%" -OutExe nitro.custom.exe -BaseNitpatch nitpatch.orig.dll -OutNitpatch nitpatch.custom.dll
if errorlevel 1 goto failed
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y %ZG% zglide.dll >nul
if exist dgVoodoo.conf.launch-backup copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
copy /y dgVoodoo.conf dgVoodoo.conf.launch-backup >nul
if defined CONF copy /y %CONF% dgVoodoo.conf >nul
if exist ddraw.ini.launch-backup copy /y ddraw.ini.launch-backup ddraw.ini >nul
copy /y ddraw.ini ddraw.ini.launch-backup >nul
if /i not "%CORES%"=="off" copy /y ddraw.ini.multicore ddraw.ini >nul
copy /y nitpatch.custom.dll nitpatch.dll >nul
copy /y nitro.custom.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y nitpatch.orig.dll nitpatch.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
del dgVoodoo.conf.launch-backup
copy /y ddraw.ini.launch-backup ddraw.ini >nul
del ddraw.ini.launch-backup
exit /b 0

:read
rem :read Name VAR : take one setting from the ini, keep the default when the line is missing
for /f "usebackq tokens=1,* delims==" %%a in ("%INI%") do for /f "tokens=1 delims=; " %%k in ("%%a") do if /i "%%k"=="%~1" for /f "tokens=1 delims=; " %%v in ("%%b") do set "%~2=%%v"
exit /b 0

:failed
echo.
echo The settings could not be applied, so the game was not started.
echo Fix the line named above in i76-settings.ini, save it and run this again.
pause
exit /b 1
