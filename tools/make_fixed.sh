#!/bin/bash
# make_fixed.sh base.exe out.exe : MIRROR (if missing) + DIAG + TRIPHYS + ZBUF + EDGES on a CLOCK build, any resolution
set -e; H="$(cd "$(dirname "$0")" && pwd)"; t="$(dirname "$2")/fixed$$"
python - "$1" "$t.1" <<'PY'
import sys
d=bytearray(open(sys.argv[1],'rb').read())
for off,old,new,what in ((0x984BE,'05','7a','stopped car behind shows in the mirror'),(0x2B9CF,'c842','7a44','mirror sees 1000 instead of 100')):
    o,n=bytes.fromhex(old),bytes.fromhex(new); g=bytes(d[off:off+len(o)])
    if g==n: print(what+': already there')
    elif g==o: d[off:off+len(n)]=n; print(what)
    else: sys.exit('0x%X: found %s'%(off,g.hex()))
open(sys.argv[2],'wb').write(d)
PY
python "$H/patch_nitro_terrain.py" "$t.1" "$t.2" --diag --triphys; python "$H/patch_nitro_depth.py" "$t.2" "$t.3"; python "$H/patch_nitro_edges.py" "$t.3" "$2"; rm -f "$t".[123]
