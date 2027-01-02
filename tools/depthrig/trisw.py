# trisw.py on|off : always send ground squares as two triangles (2 bytes at the start of one instruction, 0x496de5 jne -> nop, jmp)
import sys, depth
rig = depth.rig; AT = 0x496de5
def sw(on):
    assert rig.rd(AT, 2) in (b'\x0f\x85', b'\x90\xe9'); rig.patch_code(AT, b'\x90\xe9' if on else b'\x0f\x85')
if __name__ == '__main__': sw(sys.argv[1] == 'on')
