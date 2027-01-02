# mergesw.py on|off : the edge check for merging ground squares, one byte in the patch's own code (je split <-> jo, which never jumps)
import sys, depth
rig = depth.rig
def _at():
    c = rig.rd(0x4c0f88, 120); i = c.index(b'\xf6\xc4\x41\x0f')+4; assert c[i] in (0x84, 0x80); return 0x4c0f88+i
def sw(on): rig.patch_code(_at(), b'\x84' if on else b'\x80')
if __name__ == '__main__': sw(sys.argv[1] == 'on')
