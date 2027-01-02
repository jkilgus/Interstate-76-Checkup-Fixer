#!/bin/bash
# startp01.sh : ZBUF launcher, Scenarios, Taurus, first mission, skip the opening scene, outside view
cd "$(dirname "$0")/../terrain-peek"; L=$(ls ../../nitro-launchers | grep TRIPHYS-ZBUF | head -1); P=$(cygpath -w "$PWD/../../nitro-launchers/$L")
I(){ powershell -NoProfile -ExecutionPolicy Bypass -Command "& ./inp.ps1 $*" | tail -1; }
I -Start "'$P'"; sleep 12; I -Click 198,311; sleep 1; I -Click 87,351 -Hold 300; sleep 2; I -Click 300,461; sleep 9; I -Keys ESC; sleep 1.2; I -Keys F2
