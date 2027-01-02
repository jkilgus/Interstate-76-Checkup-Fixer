# drive.py name step x,z x,z x,z ... [old] : puts the car along a curved path in small steps, heading along the path, and saves the frames (drive-name.bin)
import sys, time, math, struct, shot, depth, mergesw
from survey import place
from burst_front import front
if not front(): sys.exit('the game is not in front')
rig = depth.rig; a = sys.argv[1:]; old = a[-1] == 'old'; a = a[:-1] if old else a; name, step = a[0], float(a[1]); K = [tuple(map(float, v.split(','))) for v in a[2:]]
def cat(p, q, r, s, t): return tuple(.5*(2*b+(c-x)*t+(2*x-5*b+4*c-d)*t*t+(3*b-x-3*c+d)*t**3) for x, b, c, d in zip(p, q, r, s))
E = [tuple(2*u-v for u, v in zip(K[0], K[1]))]+K+[tuple(2*u-v for u, v in zip(K[-1], K[-2]))]; C = [cat(*E[i:i+4], j/200) for i in range(len(K)-1) for j in range(200)]
P = [C[0]]; 
for c in C:
    if math.dist(c, P[-1]) >= step: P.append(c)
H = [math.degrees(math.atan2(P[min(i+6, len(P)-1)][0]-P[max(i-6, 0)][0], P[min(i+6, len(P)-1)][1]-P[max(i-6, 0)][1])) % 360 for i in range(len(P))]
mergesw.sw(not old); t0 = rig.f(0x5B22DC); place(*P[0], H[0]); time.sleep(.8)
if rig.f(0x5B22DC) == t0: sys.exit('the game clock stands still')
with open('drive-%s.bin' % name, 'wb') as f:
    for p, h in zip(P, H): place(*p, h); time.sleep(.07); f.write(struct.pack('<3f', *p, h)+shot.grab(size=(640, 360)))
t0 = rig.f(0x5B22DC); time.sleep(.1); mergesw.sw(True)
if rig.f(0x5B22DC) == t0 or not front(): sys.exit('the game stopped or lost focus, thrown away')
print(name, len(P), 'steps')
