# look.py name [off] x,z,deg ... (up to 9): put the car at each spot and save a 3x3 sheet (row by row). "off" = depth buffer patch off
import sys, time, shot, zbuf_ab
from survey import place
from burst_front import front
name, *a = sys.argv[1:]; off = a[0] == 'off'; a = a[1:] if off else a
if not front(): sys.exit('the game is not in front')
w, h = 640, 360; f = []
if off: zbuf_ab.sw(False)
try:
    for s in a:
        s = tuple(float(v) for v in s.split(',')); place(*s); time.sleep(.55); place(*s); time.sleep(.12); f.append(shot.grab(size=(w, h)))
finally: zbuf_ab.sw(True)
if not front(): sys.exit('the game lost focus, frames thrown away')
while len(f) % 3: f.append(bytes(w*h*4))
n = len(f)//3; out = b''.join(b''.join(f[r*3+c][y*w*4:(y+1)*w*4] for c in range(3)) for r in range(n) for y in range(h))
shot.png('../../nitro-test-notes/terrain-shots/%s.png' % name, out, (w*3, h*n)); print('saved', name)
