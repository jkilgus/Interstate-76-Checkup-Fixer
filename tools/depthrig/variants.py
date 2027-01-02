# variants.py name x,z,deg ... (up to 3): each spot with everything on / screen-edge part off / depth buffer also off (one row each)
import sys, time, shot, zbuf_ab, depth
from survey import place
from burst_front import front
rig = depth.rig; name, *a = sys.argv[1:]; w, h = 640, 360; f = []
import edgesw
if not front(): sys.exit('the game is not in front')
def go():
    row = []
    for s in a:
        s = tuple(float(v) for v in s.split(',')); place(*s); time.sleep(.6); place(*s); time.sleep(.12); row.append(shot.grab(size=(w, h)))
    f.extend((row + [bytes(w*h*4)]*3)[:3])
try:
    go(); edgesw.sw(False); go(); zbuf_ab.sw(False); go()
finally: edgesw.sw(True); zbuf_ab.sw(True)
out = b''.join(b''.join(f[r*3+c][y*w*4:(y+1)*w*4] for c in range(3)) for r in range(3) for y in range(h))
shot.png('../../nitro-test-notes/terrain-shots/%s.png' % name, out, (w*3, h*3)); print('saved', name, 'front', front())
