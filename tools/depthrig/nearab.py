# nearab.py x,z,deg ... : ground corners and frame rate for different NEAR distances in the running game
import sys, time, struct, depth
from survey import place
rig = depth.rig; AT = 0x4c0ec4; K0 = rig.rd(AT, 4); R0 = (1/rig.f(AT))**.5; assert 20 < R0 < 80
def peak(a, t):
    m = 0; e = time.time()+t
    while time.time() < e: m = max(m, rig.u(a)); time.sleep(.0008)
    return m
c0 = rig.f(0x5B22DC)
for s in sys.argv[1:]:
    place(*map(float, s.split(','))); time.sleep(.5); o = []
    for k in (1, 32, 36, 42, 50):
        rig.patch_code(AT, struct.pack('<f', 1/k/k)); time.sleep(.12); a, t = rig.u(0x5B22E4), time.time(); m = peak(0x5fb5cc, .8); o.append('%g: %d corners %.0f fps' % (k, m, (rig.u(0x5B22E4)-a)/(time.time()-t)))
    rig.patch_code(AT, K0); print(s, ' | '.join(o), flush=True)
print('game ran on' if rig.f(0x5B22DC) != c0 else 'GAME STOOD STILL')
