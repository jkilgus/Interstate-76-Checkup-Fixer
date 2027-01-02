# mergeab.py name x,z,deg ... : per spot old check (left), new check (right), 2 up to 4 spots; prints ground corners, squares and drawing rate for both
import sys, time, shot, depth, mergesw
from survey import place
from burst_front import front
if not front(): sys.exit('the game is not in front')
rig = depth.rig; w, h = 960, 540; out = b''; S = [tuple(map(float, v.split(','))) for v in sys.argv[2:6]]; c0 = rig.f(0x5B22DC)
def peak(a, t=.5):
    m = 0; e = time.time()+t
    while time.time() < e: m = max(m, rig.u(a)); time.sleep(.001)
    return m
def rate(): a, t = rig.u(0x5B22E4), time.time(); time.sleep(.5); return (rig.u(0x5B22E4)-a)/(time.time()-t)
try:
    for p in S:
        place(*p); time.sleep(.6); f = []; r = []
        for on in (False, True):
            mergesw.sw(on); time.sleep(.15); r.append((peak(0x5fb5cc), rate())); f.append(shot.grab(size=(w, h)))
        out += b''.join(s[y*w*4:(y+1)*w*4] for y in range(h) for s in f); print(p, 'corners old %d at %.0f a second, new %d at %.0f a second' % (*r[0], *r[1]), flush=True)
finally: mergesw.sw(True)
if rig.f(0x5B22DC) == c0 or not front(): sys.exit('the game stopped or lost focus, thrown away')
shot.png('../../nitro-test-notes/terrain-shots/%s.png' % sys.argv[1], out, (w*2, h*len(S)))
