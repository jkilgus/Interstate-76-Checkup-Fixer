#!/usr/bin/env python3
"""NOSYNC: zglide swaps the picture without waiting for the screen: patch_zglide_nosync.py in.dll out.dll

zglide calls grBufferSwap(1) itself (push 1 at 0x10002f03), so dgVoodoo's ForceVerticalSync = false is not
enough on its own: it only means "the program decides". Use this together with that setting in [Glide]."""
import hashlib, sys
if len(sys.argv) != 3: sys.exit(__doc__)
d = bytearray(open(sys.argv[1], "rb").read())
if d[0x2303:0x2305] != b"\x6A\x01": sys.exit("0x2303: expected 6a01, found %s" % d[0x2303:0x2305].hex())
d[0x2304] = 0; open(sys.argv[2], "wb").write(d); print("wrote %s  sha256 %s" % (sys.argv[2], hashlib.sha256(d).hexdigest()))
