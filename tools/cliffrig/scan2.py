# scan2.py: find faces that steepen in stages (a ramp at the foot, then steeper), the shape most road cuts have
import rig, sys, math, json
s = rig.state(); R = int(sys.argv[1]) if len(sys.argv) > 1 else 300
cx, cz = 320, 9950
found = []
for z in range(cz - R, cz + R):
    for x in range(cx - R, cx + R):
        h0 = rig.hc(x, z)
        if h0 is None: continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            px, pz = -dz, dx
            prof = [rig.hc(x + dx*k, z + dz*k) for k in range(-5, 7)]
            if None in prof: continue
            prof = [p - h0 for p in prof]
            if max(abs(p) for p in prof[:6]) > 0.6: continue          # flat run-up
            ang = [math.degrees(math.atan2(prof[i+1] - prof[i], 5)) for i in range(5, 11)]
            if ang[0] < 12 or ang[0] > 40: continue                       # first stage is a ramp
            kinks = [ang[0]] + [ang[i+1] - ang[i] for i in range(0, 3)]
            steep = max(ang[:4])
            if steep < 55 or max(kinks) > 40: continue
            ok = True
            for side in (-1, 1):
                for k in range(-5, 5):
                    hh = rig.hc(x + dx*k + px*side, z + dz*k + pz*side)
                    if hh is None or abs((hh - h0) - prof[k+5]) > 1.5: ok = False
            if not ok: continue
            found.append(dict(x=x, z=z, dx=dx, dz=dz, base=round(h0, 1), prof=[round(p, 1) for p in prof[5:]], ang=[round(a) for a in ang]))
print('candidates', len(found))
for c in found[:30]: print(c)
json.dump(found, open('ramps.json', 'w'))
