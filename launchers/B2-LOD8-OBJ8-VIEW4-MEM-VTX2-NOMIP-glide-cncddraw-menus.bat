@echo off
rem B2-LOD8-OBJ8-VIEW4-MEM-VTX2-NOMIP: diagnostic. Same as B2-LOD8-OBJ8-VIEW4-MEM-VTX2, but runs with dgVoodoo.conf.nomip (Glide DisableMipmapping = true),
rem then puts the normal dgVoodoo.conf back when the game closes. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.cncddraw.dll DDraw.dll >nul
copy /y Glide2x.dgvoodoo.dll Glide2x.dll >nul
copy /y zglide.patched.dll zglide.dll >nul
fc /b dgVoodoo.conf dgVoodoo.conf.nomip >nul || copy /y dgVoodoo.conf dgVoodoo.conf.launch-backup >nul
copy /y dgVoodoo.conf.nomip dgVoodoo.conf >nul
copy /y nitro.lod8obj8view4memvtx2.exe nitro.exe >nul
start "" /wait nitro.exe -glide
copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
