# zbuf_ab.py name [x,y,w,h screen crop]: same view with the built-in ZBUF patch off (top) and on (bottom). Memory only.
import sys, time, depth, shot
from burst_front import front
rig = depth.rig
def sw(on): rig.wr(0x4c0aab, b'\x0f\x85' if on else b'\x90\xe9')   # jne / jmp to "skip depth setup"
if __name__ == '__main__':
    assert rig.rd(0x4c0aab, 1)[0] in (0x0f, 0x90), 'not the ZBUF build'
    rect = tuple(map(int, sys.argv[2].split(','))) if len(sys.argv) > 2 else (0, 0, shot.W, shot.H)
    if not front(): sys.exit('the game is not in front')
    sw(False); time.sleep(.25); a = shot.grab(rect); sw(True); time.sleep(.25); b = shot.grab(rect)
    if not front(): sys.exit('the game lost focus, frames thrown away')
    n, d = shot.diff(a, b); shot.png('../../nitro-test-notes/terrain-shots/%s.png' % sys.argv[1], a + b, (1280, 1440)); print('changed pixels', n)
