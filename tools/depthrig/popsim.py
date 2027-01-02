# popsim.py dump file | popsim.py run file [near factor ...] : works out every change of the ground near the camera along a drive through the corner from the map heights and the game's merge rule (0x4961b0)
# a change is counted when a ground point's drawn height or brightness jumps between two camera positions 1 unit apart
import sys, math, struct, pickle
PATH = [(2707,48616),(2684,48616),(2658,48618),(2633,48621),(2607,48621),(2582,48619),(2560,48614),(2535,48605),(2513,48601),(2489,48598),(2469,48593),(2450,48587),(2431,48578),(2417,48561),(2404,48543),(2388,48531),(2380,48511),(2374,48480),(2374,48440),(2373,48390)]
X0, Z0, N = 352, 9552, 320
def dump(fn):
    import depth; rig = depth.rig; M = bytearray()
    H = []
    for z in range(Z0, Z0+N):
        row = []; x = X0
        while x < X0+N:
            k = 128-((x+0xc00) & 127); k = min(k, X0+N-x); i = ((z+0xc00) & ~127)+((x+0xc00) >> 7); p = rig.u(0x5fb660+4*i)
            b = rig.rd(p+2*((((z+0xc00) & 127) << 7)+((x+0xc00) & 127)), 2*k); row += [v & 0xfff for v in struct.unpack('<%dH' % k, b)]; x += k
        H.append(row)
    pickle.dump(H, open(fn, 'wb')); print('tolerance', rig.f(0x5fb5ac), 'ring', rig.f(0x5fb5a8))
def run(fn, edges, near):
    H = pickle.load(open(fn, 'rb')); h = lambda x, z: H[z-Z0][x-X0]; TOL = 0.00541992
    G = {}
    def shade(x, z):
        if (x, z) not in G: G[x, z] = min(1, max(0, .707*(1+(h(x-1, z)-h(x+1, z))*.1/10)))*.76
        return G[x, z]
    err = {}
    def info(x, z, S):
        k = (x, z, S)
        if k not in err:
            q, m = S//4, S//2; a, b, c, d = h(x, z), h(x+S, z), h(x+S, z+S), h(x, z+S); mid = (a+c)/2; e = abs(h(x+m, z+m)-mid)
            if S > 2: e = max(e, *(abs(h(x+m+i*q, z+m+j*q)-(v+mid)/2) for i, j, v in ((-1, 1, d), (1, 1, c), (-1, -1, a), (1, -1, b))))
            g = max(abs(h(x+m, z)-(a+b)/2), abs(h(x+m, z+S)-(d+c)/2), abs(h(x, z+m)-(a+d)/2), abs(h(x+S, z+m)-(b+c)/2)) if edges else 0
            err[k] = max(e, g)
        return err[k]
    def split(x, z, S, cx, cz):
        dx, dz = x+S/2-cx, z+S/2-cz; d2 = dx*dx+dz*dz
        if d2 > S*S*2560: return False
        if S > 32 or d2 < (S*S*near if near < 1 else near*near): return True
        return info(x, z, S)*S > 2.0**math.floor(math.log2(d2))*TOL
    def leaves(cx, cz, R=60):
        L = {}; st = [(x, z, 32) for x in range(X0+32, X0+N-64, 32) for z in range(Z0+32, Z0+N-64, 32)]
        while st:
            x, z, S = st.pop(); dx = max(x-cx, 0, cx-x-S); dz = max(z-cz, 0, cz-z-S)
            if dx*dx+dz*dz > R*R: continue
            if S > 1 and split(x, z, S, cx, cz): m = S//2; st += [(x, z, m), (x+m, z, m), (x, z+m, m), (x+m, z+m, m)]
            else: L[x, z] = S
        return L
    def drawn(x, z, S, px, pz, f):      # the merged square is two triangles cut from (x,z) to (x+S,z+S)
        u, v = (px-x)/S, (pz-z)/S; a, b, c, d = f(x, z), f(x+S, z), f(x+S, z+S), f(x, z+S)
        return a+(b-a)*u+(c-b)*v if u > v else a+(d-a)*v+(c-d)*u
    global PATH; off = 0
    if len(sys.argv) > 5:
        if ',' in sys.argv[5]: PATH = [tuple(map(float, v.split(','))) for v in sys.argv[5:]]
        else: off = float(sys.argv[5])
    P = []
    for p, q in zip(PATH, PATH[1:]):
        n = max(1, round(math.dist(p, q))); P += [(p[0]+(q[0]-p[0])*i/n, p[1]+(q[1]-p[1])*i/n) for i in range(n)]
    if off: P = [(x+off*(z2-z1)/max(1e-6, math.hypot(x2-x1, z2-z1)), z-off*(x2-x1)/max(1e-6, math.hypot(x2-x1, z2-z1))) for (x, z), (x1, z1), (x2, z2) in zip(P, P[:5]*0+[P[max(0, i-4)] for i in range(len(P))], [P[min(len(P)-1, i+4)] for i in range(len(P))])]
    old = None; ev = []
    for i, (wx, wz) in enumerate(P):
        cx, cz = wx/5, wz/5; L = leaves(cx, cz)
        if old is not None:
            for A, B in ((old, L), (L, old)):
                for (x, z), S in A.items():
                    if S > 1 and B.get((x, z)) is not None and B[x, z] < S:       # this square split or merged in this step
                        bh = bs = 0
                        for u in range(S+1):
                            for v in range(S+1):
                                bh = max(bh, abs(drawn(x, z, S, x+u, z+v, h)-h(x+u, z+v))*.1); bs = max(bs, abs(drawn(x, z, S, x+u, z+v, shade)-shade(x+u, z+v)))
                        d = max(1, 5*math.dist((x+S/2, z+S/2), (cx, cz))); ev.append((d, S, bh, bs, 1900*bh/d, (round(wx), round(wz))))
        old = L
    tot = sum(len(leaves(wx/5, wz/5, 90)) for wx, wz in P[::60])/len(P[::60])
    print('nearest change of any size %.0f units' % min([e[0] for e in ev if e[4] > 1 or e[3] > .01] or [999]))
    bad = [e for e in ev if (e[4] > 3 or e[3] > .03)]; cls = [e for e in bad if e[0] < 60]
    print('offset %+3.0f edges %-5s near %-6g changes seen %4d, closer than 60 units %3d; squares around the car %d' % (off, edges, near, len(bad), len(cls), tot))
    for e in sorted(cls or bad, key=lambda e: -(e[3]*100+e[4]/3))[:4]: print('      at %s: %d-cell square %.0f units away, height off %.2f, brightness off %.2f' % (e[5], e[1], e[0], e[2], e[3]))
if __name__ == '__main__':
    if sys.argv[1] == 'dump': dump(sys.argv[2])
    else: run(sys.argv[2], sys.argv[3] == 'edges', float(sys.argv[4]))
