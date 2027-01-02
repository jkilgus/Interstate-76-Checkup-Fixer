#!/bin/bash
# build.sh : rebuild the ZBUF test exe from the DIAG-TRIPHYS exe and disassemble the new code
cd "$(dirname "$0")/../../nitro-unpacked/I76Nitro"; B=nitro.lod8obj8view4memvtx2tex3scrub2mirrordiagtriphys; E="clock5res1600wide169c.exe"
python ../../nitro-tools/patch_nitro_terrain.py "${B%diagtriphys}$E" t.tmp --diag --triphys && python ../../nitro-tools/patch_nitro_depth.py t.tmp "${B}zbuf$E" || exit 1; rm t.tmp
D=${DIS:-dis}   # folder of an x86 disassembler, optional
"$D/dis/bin/Release/net10.0/dis.exe" "${B}zbuf$E" "$(cygpath -w "$D/z.asm")" 4c0aa0 4c0dc0 >/dev/null; grep "^004c" "$D/z.asm" | grep -v IMP
