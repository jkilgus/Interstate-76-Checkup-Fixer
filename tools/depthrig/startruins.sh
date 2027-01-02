#!/bin/bash
# startruins.sh : Instant Melee on a race's ground (RUINZ.CBT from ruinz.py), in place of Drag & Jump's file only while the game loads it
cd "$(dirname "$0")"; G=../../nitro-unpacked/I76Nitro/miss16; B=${TMP:-/tmp}/DRAGN.CBT.orig; H=$(sha256sum < $G/DRAGN.CBT); tasklist | grep -qi "^nitro.exe" && { echo "a game is open"; exit 1; }
I(){ powershell -NoProfile -ExecutionPolicy Bypass -Command "& ../terrain-peek/inp.ps1 $*" | tail -1; }
cp -p $G/DRAGN.CBT "$B" && [ "$(sha256sum < "$B")" = "$H" ] || exit 1
trap 'cp -p "$B" $G/DRAGN.CBT; [ "$(sha256sum < $G/DRAGN.CBT)" = "$H" ] && echo "DRAGN.CBT restored" || echo "DRAGN.CBT NOT RESTORED, copy in $B"' EXIT
cp $G/RUINZ.CBT $G/DRAGN.CBT
L=$(ls ../../nitro-launchers | grep TRIPHYS-ZBUF | head -1); I -Start "'$(cygpath -w "$PWD/../../nitro-launchers/$L")'" >/dev/null; sleep 12; I -Click 467,310 >/dev/null; I -Click 523,351 -Hold 300 >/dev/null; I -Click 523,351 -Hold 300 >/dev/null; sleep 1; I -Click 300,461 >/dev/null; sleep 9; I -Keys F2
