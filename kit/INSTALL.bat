@echo off
rem Interstate '76 Nitro community kit. Makes a patched COPY of your Nitro folder.
rem Your original folder is only read, never changed (unless you type HERE when asked).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kit\install.ps1" %*
echo.
pause
