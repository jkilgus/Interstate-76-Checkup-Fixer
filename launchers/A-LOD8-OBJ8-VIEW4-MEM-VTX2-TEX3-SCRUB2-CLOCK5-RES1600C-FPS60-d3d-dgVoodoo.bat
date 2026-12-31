@echo off
rem A-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600C-FPS60-d3d-dgVoodoo: experiment. Same as A-LOD8-OBJ8-VIEW4-MEM-VTX2-TEX3-SCRUB2-CLOCK5-RES1600B-FPS60-d3d-dgVoodoo (real 1600x1200x16 Direct3D screen), plus a patched zdx5draw.dll.
rem RES1600B only showed a 640x480 block in the top-left corner: zdx5draw.dll's polygon clipper starts from a hard-coded 640x480 rectangle. zdx5draw.res1600.dll clips to 1600x1200 instead (4 float edits).
rem Runs with nitro...clock5res1600d3dres.exe and dgVoodoo.conf.d3d1600 (ExtraEnumeratedResolutions = 1600x1200). Direct3D through dgVoodoo2 (DDraw.dgvoodoo.dll, no local Glide2x).
rem Puts the stock nitpatch.dll, the normal dgVoodoo.conf and the normal zdx5draw.dll back when the game closes. Leave this window open while playing.
cd /d "%~dp0"
copy /y DDraw.dgvoodoo.dll DDraw.dll >nul
if exist Glide2x.dll del Glide2x.dll
if exist dgVoodoo.conf.launch-backup copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
copy /y dgVoodoo.conf dgVoodoo.conf.launch-backup >nul
copy /y dgVoodoo.conf.d3d1600 dgVoodoo.conf >nul
if exist zdx5draw.dll.launch-backup copy /y zdx5draw.dll.launch-backup zdx5draw.dll >nul
copy /y zdx5draw.dll zdx5draw.dll.launch-backup >nul
copy /y zdx5draw.res1600.dll zdx5draw.dll >nul
copy /y nitpatch.fps60.dll nitpatch.dll >nul
copy /y nitro.lod8obj8view4memvtx2tex3scrub2clock5res1600d3dres.exe nitro.exe >nul
start "" /wait nitro.exe -d3d
copy /y nitpatch.orig.dll nitpatch.dll >nul
copy /y dgVoodoo.conf.launch-backup dgVoodoo.conf >nul
del dgVoodoo.conf.launch-backup
copy /y zdx5draw.dll.launch-backup zdx5draw.dll >nul
del zdx5draw.dll.launch-backup
