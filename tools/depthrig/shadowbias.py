# shadowbias.py type v1 v2 ... : same view with different depth biases for one queue type (memory only); last value stays
import sys, struct, time, shot, zbuf_ab as z
from burst_front import front
r = z.rig; c = r.rd(0x4c0aa0, 0x560); i = c.index(bytes.fromhex('8b1495')); T = struct.unpack_from('<I', c, i + 3)[0] + 4*int(sys.argv[1])
if not front(): sys.exit('the game is not in front')
f = []
for v in map(int, sys.argv[2:]): r.wr(T, struct.pack('<i', v)); time.sleep(.2); f.append(shot.grab((960, 540, 1920, 1080), (640, 360)))
while len(f) % 3: f.append(bytes(640*360*4))
R = len(f)//3; shot.png('../../nitro-test-notes/terrain-shots/sb.png', b''.join(b''.join(f[q*3+k][y*2560:(y+1)*2560] for k in range(3)) for q in range(R) for y in range(360)), (1920, 360*R))
