# sweep.py name mission.msn road from to step [side m] [turn deg]: drive spots along a road, same frame with the screen-edge part off/on and the depth buffer off. Saves the 3 worst
import sys, time, math, shot, zbuf_ab, depth
from survey import place
from roadpath import roads
from burst_front import front
rig = depth.rig; name, m, i, a, b, st = sys.argv[1:7]; side = float(sys.argv[7]) if len(sys.argv) > 7 else 0; turn = float(sys.argv[8]) if len(sys.argv) > 8 else 0
r = roads(m)[int(i)]; a, b, st = int(a), int(b), int(st); w, h = 640, 360
from edgesw import sw as clip
def dif(p, q):   # pixels that differ clearly, sampled 1 in 4
    return sum(abs(p[o]-q[o]) + abs(p[o+1]-q[o+1]) + abs(p[o+2]-q[o+2]) > 24 for o in range(170*w*4, len(p), 16))
if not front(): sys.exit('the game is not in front')
R = []
try:
    for k in (map(int, sys.argv[9].split(',')) if len(sys.argv) > 9 else range(a, b, st if b > a else -abs(st))):
        d = 6 if b > a else -6; x, z = r[k]; x2, z2 = r[k+d]; hd = math.degrees(math.atan2(x2-x, z2-z)); s = math.radians(hd+90)
        x += side*math.sin(s); z += side*math.cos(s); place(x, z, hd+turn); time.sleep(.9)
        t0 = rig.f(0x5B22DC); time.sleep(.05)
        if rig.f(0x5B22DC) == t0: print('the game clock stands still (menu?), stopped here'); break
        on = shot.grab(size=(w, h)); on2 = shot.grab(size=(w, h)); clip(False); time.sleep(.05); off = shot.grab(size=(w, h)); clip(True); zbuf_ab.sw(False); time.sleep(.05); nz = shot.grab(size=(w, h)); zbuf_ab.sw(True)
        v = (dif(on, off), dif(on, on2), dif(on, nz)); R.append((v[0]-v[1], k, (off, on, nz))); print(k, '(%.0f, %.0f) %.0f' % (x, z, hd % 360), 'edge %d  noise %d  depth %d' % v, flush=True)
finally: clip(True); zbuf_ab.sw(True)
if not front(): sys.exit('the game lost focus, frames thrown away')
if not R: sys.exit('nothing measured')
R.sort(key=lambda t: -t[0]); R = (R*3)[:3] if len(R) < 3 else R[:3]
out = b''.join(b''.join(R[q][2][c][y*w*4:(y+1)*w*4] for c in range(3)) for q in range(3) for y in range(h))
shot.png('../../nitro-test-notes/terrain-shots/%s.png' % name, out, (w*3, h*3)); print('saved', name, [q[1] for q in R], '(columns: edge part off, on, depth buffer off)')
