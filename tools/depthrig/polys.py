# polys.py ax,az,deg bx,bz,deg [x,y in 1280x720] : ground polygons queued for drawing at two spots, those that cover the given screen point, with the brightness of each corner
import sys, re, time, struct, depth
from survey import place
rig = depth.rig; HEAD = re.compile(rb'[\x03-\x09]\0\0\0......\0\0\0\0\0\0', re.S)   # corners 3-9, texture, flags, type 0 = ground
def nodes(tries=30):
    best = []
    step = [rig.u(0x500b88+4*i) for i in range(16)]
    for _ in range(tries):
        rig.suspend()
        try: a, e = rig.u(0x5fb4c4), rig.u(0x5fb4ec); raw = rig.rd(a, 2400000) if a and e-a < 2000 else b''   # the frame is done and the store is rewound, its contents are still there
        finally: rig.resume()
        out, lim = [], len(raw)-0x1c
        for m in HEAD.finditer(raw):
            o = m.start()
            if o % 4 or o > lim: continue
            n, tex, fl, ty, key = struct.unpack_from('<4If', raw, o)
            if o+0x1c+24*n > len(raw): continue
            vs = [struct.unpack_from('<6f', raw, o+0x1c+24*i) for i in range(n)]
            if 0 < key < 9000 and all(abs(v[0]) < 3000 and abs(v[1]) < 3000 and 0 < v[2] < 2 and 0 <= v[5] <= 1 for v in vs): out.append((tex, fl, key, vs))
        if len(out) > len(best): best = out
        time.sleep(.004)
    return best
def inside(p, v):
    s = [((v[i][0]-v[i-1][0])*(p[1]-v[i-1][1])-(v[i][1]-v[i-1][1])*(p[0]-v[i-1][0])) for i in range(len(v))]
    return all(x >= 0 for x in s) or all(x <= 0 for x in s)
if __name__ == '__main__':
    pt = tuple(map(float, sys.argv[3].split(','))) if len(sys.argv) > 3 else None
    for s in sys.argv[1:3]:
        place(*map(float, s.split(','))); c0 = rig.f(0x5B22DC); time.sleep(.5); N = nodes(); assert rig.f(0x5B22DC) != c0, 'the game stands still'; xs = [v[0] for q in N for v in q[3]]; ys = [v[1] for q in N for v in q[3]]
        print(s, 'ground polygons', len(N), 'x %.0f..%.0f y %.0f..%.0f' % (min(xs), max(xs), min(ys), max(ys)) if xs else '')
        uv = lambda v: (v[3]/v[2]*8, v[4]/v[2]*8)
        near = [q for q in N if min(1/v[2] for v in q[3]) < 13 and max(v[0] for v in q[3]) > 640] if not pt else [q for q in N if inside((min(xs)+(max(xs)-min(xs))*pt[0]/1280, min(ys)+(max(ys)-min(ys))*pt[1]/720), q[3])]
        for tex, fl, key, vs in sorted(near, key=lambda q: q[2])[:int(sys.argv[4]) if len(sys.argv) > 4 else 12]: print('  %.2f  %s' % (key, ' | '.join('%.0f,%.0f z%.1f c%.2f,%.2f s%.2f' % (v[0], v[1], 1/v[2], *uv(v), v[5]) for v in vs)))
