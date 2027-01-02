# flip.py name ax,az,deg bx,bz,deg x,y,w,h : two spots either side of a jump, with each patch switched off in turn. Row per setting: spot A, spot B, and mean brightness of the crop
import sys, time, shot, depth, trisw, edgesw, mergesw
from survey import place
from burst_front import front
if not front(): sys.exit('the game is not in front')
rig = depth.rig; A, B = (tuple(map(float, v.split(','))) for v in sys.argv[2:4]); R = tuple(map(int, sys.argv[4].split(',')))
k = shot.W/1280; rect = tuple(int(v*k) for v in R); w = 640; h = w*R[3]//R[2]; t0 = rig.f(0x5B22DC); place(*A); time.sleep(1)
if rig.f(0x5B22DC) == t0: sys.exit('the game clock stands still')
def snap(p): place(*p); time.sleep(.35); return shot.grab(rect, (w, h))
mean = lambda f: sum(f[1::4])/(len(f)//4)
sets = [('all on', None, None), ('squares always as triangles', lambda: trisw.sw(True), lambda: trisw.sw(False)),
        ('edge part off', lambda: edgesw.sw(False), lambda: edgesw.sw(True)), ('old merge check', lambda: mergesw.sw(False), lambda: mergesw.sw(True))]   # never depth.off/on here: on() installs the old live experiment, not the build's own code
out = b''
for n, on, off in sets:
    if on: on(); time.sleep(.1)
    try: a, b, a2 = snap(A), snap(B), snap(A)
    finally:
        if off: off(); time.sleep(.1)
    print('%-28s A %.1f  B %.1f  A again %.1f' % (n, mean(a), mean(b), mean(a2)), flush=True); out += b''.join(s[y*w*4:(y+1)*w*4] for y in range(h) for s in (a, b))
t0 = rig.f(0x5B22DC); time.sleep(.1)
if rig.f(0x5B22DC) == t0 or not front(): sys.exit('the game stopped or lost focus, thrown away')
shot.png('../../nitro-test-notes/terrain-shots/%s.png' % sys.argv[1], out, (w*2, h*4))
