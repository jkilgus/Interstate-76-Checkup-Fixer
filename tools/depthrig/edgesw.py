# edgesw.py: switch the screen-edge part (DIAG2) at run time. Two bytes at the start of one instruction in the patch's own code, so a thread can never wake up in the middle of it.
# (Swapping the 7-byte call at 0x497588 instead crashed the game: a pending return address pointed into the old instruction.)
import depth
rig = depth.rig; AT = 0x4c0f39
assert rig.rd(AT, 2) in (b'\x74\x07', b'\x90\x90') and rig.rd(0x497588, 1) == b'\xe8', 'no screen-edge part in this build'
def sw(on): rig.patch_code(AT, b'\x74\x07' if on else b'\x90\x90')
