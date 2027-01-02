# corners.py spot x,z | corners.py roads race.rac [start] [step] : puts the car down in many places and directions, reports the most corners on one ground polygon, and whether the game survives
# the cutting code has room for 68 corners. Add "nolimit" to switch the two limits of patch_nitro_edges.py off first (expect a crash on bad spots)
import sys, time, math, struct, depth
from survey import place
from burst_front import front
rig = depth.rig; off = 'nolimit' in sys.argv; a = [v for v in sys.argv[1:] if v != 'nolimit']
def limit(on): rig.patch_code(0x4962A5, bytes([0x10 if on else 0x20])); rig.patch_code(0x4C0ED2, bytes([24 if on else 127]))
def biggest():
    s, w = rig.u(0x5fb4c4), 0; best = 0
    d = rig.rd(s, 0x180000) if s else b''; i = 0
    while i+0x1c <= len(d):
        n, t, fl, ty = struct.unpack_from('<4I', d, i)
        if not 3 <= n <= 300 or ty > 20: break
        if ty == 0: best = max(best, n)
        i += 0x1c+0x18*n
    return best, i
if a[0] == 'spot':
    x, z = map(float, a[1].split(',')); S = [(x+dx, z+dz, h) for dx, dz in ((0, 0), (4, 0), (-4, 0), (0, 4), (0, -4), (8, 8), (-8, -8)) for h in range(0, 360, 30)]
elif a[0] == 'rough':     # the bumpiest ground around x,z (within r units): the car on it, four directions
    x, z, R = float(a[1]), float(a[2]), float(a[3]); q = []
    for bx in range(int(x-R), int(x+R), 60):
        for bz in range(int(z-R), int(z+R), 60):
            try: H = [[rig.ground(bx+5*i, bz+5*j) for i in range(0, 12, 2)] for j in range(0, 12, 2)]
            except Exception: continue
            # bumps: how much each point sticks out of its neighbours, so plain cliffs count little
            b = sorted(abs(2*H[j][i]-H[j][i-1]-H[j][i+1])+abs(2*H[j][i]-H[j-1][i]-H[j+1][i]) for j in range(1, 5) for i in range(1, 5)); q.append((b[8], bx+30, bz+30))
    q.sort(reverse=True); print('bumpiest:', [(round(v, 1), bx, bz) for v, bx, bz in q[:12]]); S = [(bx, bz, h+k) for h in (0, 180, 90, 270) for k, (_, bx, bz) in enumerate(q[:120])]
else:
    from roadpath import roads
    st = int(a[3]) if len(a) > 3 else 8; S = []
    for r in roads(a[1]):
        for k in range(0, len(r)-6, st): (x, z), (x2, z2) = r[k][:2], r[k+6][:2]; h = math.degrees(math.atan2(x2-x, z2-z)); S += [(x, z, h), (x, z, h+180)]
    S = S[int(a[2]) if len(a) > 2 else 0:]
if not front(): sys.exit('the game is not in front')
if off: limit(False); print('limits OFF')
top = (0, None); t0 = time.time(); f0 = rig.u(0x5B22E4); low = []; c0 = rig.f(0x5B22DC); i = 0; vm = 0; skip = 0
try:
    for i, s in enumerate(S):
        if time.time()-t0 > 55: break
        fa, ta = rig.u(0x5B22E4), time.time(); 
        try: place(*s)
        except SystemExit:      # the car is in the air or wrecked for a moment
            skip += 1; time.sleep(.3)
            if skip > 40: print('the car stays unusable, stopped at', i); break
            continue
        time.sleep(.09); b, _ = biggest(); top = max(top, (b, tuple(round(v) for v in s))); vm = max(vm, rig.u(0x5fb5cc))
        if rig.u(0x5B22E4) == fa: time.sleep(.5); assert rig.u(0x5B22E4) != fa, 'no new frames'
except Exception as e: print('GAME STOPPED at', i, tuple(round(v, 1) for v in S[i]), type(e).__name__, e); sys.exit()
if off: limit(True)
print('%d skipped;' % skip, '%d of %d views, %.0f fps, most corners on one ground polygon %d at %s, ground corners up to %d, clock %s' % (i+1, len(S), (rig.u(0x5B22E4)-f0)/(time.time()-t0), *top, vm, 'ran' if rig.f(0x5B22DC) > c0 else 'STOOD STILL'))
