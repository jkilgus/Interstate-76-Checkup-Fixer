# jumps.py name x0,z0,deg0 x1,z1,deg1 n : n tiny steps; finds picture tiles that jump between two steps instead of sliding; sheet of the worst (before, after, change x4)
import sys, time, shot, depth
from survey import place
from burst_front import front
if not front(): sys.exit('the game is not in front')
rig = depth.rig; name = sys.argv[1]; a, b = (tuple(map(float, v.split(','))) for v in sys.argv[2:4]); n = int(sys.argv[4]); import mergesw; mergesw.sw(sys.argv[5:] != ['old'])
w, h, T = 640, 360, 20; C, R = w//T, h//T; F = []; rig_t = rig.f(0x5B22DC); place(*a); time.sleep(1)
if rig.f(0x5B22DC) == rig_t: sys.exit('the game clock stands still')
for i in range(n):
    t = i/(n-1); place(*(p+(q-p)*t for p, q in zip(a, b))); time.sleep(.09); F.append(shot.grab(size=(w, h)))
t0 = rig.f(0x5B22DC); time.sleep(.1)
if rig.f(0x5B22DC) == t0 or not front(): sys.exit('the game stopped or lost focus, thrown away')
G = [f[1::4] for f in F]; D = []
for p, q in zip(G, G[1:]):
    d = [abs(x-y) for x, y in zip(p, q)]; s = [0]*(C*R)
    for y in range(h):
        r = y//T*C
        for c in range(C): s[r+c] += sum(d[y*w+c*T:y*w+c*T+T])
    D.append(s)
hits = []
for i in range(2, len(D)-2):
    for k in range(C*2, C*R):                      # skip the top rows (sky)
        if 13 <= k % C <= 18 and k//C >= 7: continue   # the car
        m = sorted((D[i-2][k], D[i-1][k], D[i+1][k], D[i+2][k]))[2]; e = D[i][k]-2*m
        if e > 1200: hits.append((e, i, k))
by = {}
for e, i, k in hits: by.setdefault(i, []).append((e, k))
whole = [i for i in by if len(by[i]) > C*R*.25]      # the whole view shifted: the car bobbed, not a polygon
for i in whole: del by[i]
print('whole view shifts left out', len(whole))
rank = sorted(by, key=lambda i: -sum(e for e, _ in by[i]))
for i in rank[:10]:
    t = i/(n-1); print('step %d at (%.2f, %.2f) deg %.1f: %d tiles jump, worst %d at col %d row %d' % (i, *(p+(q-p)*t for p, q in zip(a, b)), len(by[i]), max(by[i])[0], max(by[i])[1] % C, max(by[i])[1]//C))
print('steps with jumps %d of %d, median tile change %d' % (len(by), n, sorted(sum(D, []))[len(D)*C*R//2]))
out = b''
for i in rank[:5]:
    p, q = F[i], F[i+1]; x = bytes(min(255, abs(u-v)*4) for u, v in zip(p, q)); out += b''.join(s[y*w*4:(y+1)*w*4] for y in range(h) for s in (p, q, x))
if out: shot.png('../../nitro-test-notes/terrain-shots/%s.png' % name, out, (w*3, len(out)//(w*12)))
