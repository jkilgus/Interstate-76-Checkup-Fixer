# scan.py [radius_cells]: find straight cliff faces near the player car, with a flat run-up below and a flat top
import rig, sys, math, json
s = rig.state(); R = int(sys.argv[1]) if len(sys.argv) > 1 else 300
cx, cz = int(s['pos'][0] * rig.SCALE), int(s['pos'][2] * rig.SCALE)
found = []
for z in range(cz - R, cz + R):
    for x in range(cx - R, cx + R):
        h0 = rig.hc(x, z)
        if h0 is None: continue
        for dx, dz in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            h1 = rig.hc(x + dx, z + dz)
            if h1 is None or h1 - h0 < 3.5: continue
            px, pz = -dz, dx      # sideways
            ok = True; flat = 0; top = 0
            for side in (-1, 0, 1):
                for kk in range(0, 7):      # run-up: 7 cells back, 3 rows wide
                    hh = rig.hc(x - dx*kk + px*side, z - dz*kk + pz*side)
                    if hh is None: ok = False; break
                    flat = max(flat, abs(hh - h0))
                hw = rig.hc(x + dx + px*side, z + dz + pz*side)
                if hw is None or hw - h0 < 3.5: ok = False
                if not ok: break
            if not ok or flat > 0.8: continue
            h2 = rig.hc(x + 2*dx, z + 2*dz)
            tops = [rig.hc(x + dx*kk + px*side, z + dz*kk + pz*side) for kk in range(2, 7) for side in (-1, 0, 1)]
            if None in tops or h2 is None: continue
            found.append(dict(x=x, z=z, dx=dx, dz=dz, base=h0, rise1=round(h1 - h0, 1), rise2=round(h2 - h0, 1), runflat=round(flat, 2),
                              topmin=round(min(tops) - h0, 1), topmax=round(max(tops) - h0, 1)))
found.sort(key=lambda c: -c['rise1'])
print('car cell', cx, cz, 'candidates', len(found))
for c in found[:25]: print(c)
json.dump(found, open('cliffs.json', 'w'))
