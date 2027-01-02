#!/bin/bash
# start.sh [ai cars] [part of a launcher name] : start a launcher and click through to Instant Melee on the default map
cd "$(dirname "$0")/../terrain-peek"
L=$(ls ../../nitro-launchers | grep -- "MIRROR-DIAG-TRIPHYS-${2:-ZBUF}-CLOCK5" | head -1)
I(){ powershell -NoProfile -ExecutionPolicy Bypass -Command "& ./inp.ps1 $*" | tail -1; }
echo "$L"; P=$(cygpath -w "$PWD/../../nitro-launchers/$L")
I -Start "'$P'"; sleep 12
I -Click 467,310; I -Click 523,351 -Hold 300; I -Click 523,351 -Hold 300; sleep 1
for ((i=0;i<${1:-0};i++)); do I -Click 207,294; done
I -Shot m3; I -Click 300,461; sleep 9; I -Shot g1
