# drivecheck.py name : finds ground tiles that jump between two steps in drive-name.bin; tiles with cars, smoke, shadow or sky are left out. Sheet of the 5 worst
import sys, struct, shot
name = sys.argv[1]; w, h, T = 640, 360, 20; C, R = w//T, h//T; B = 12+w*h*4; d = open('drive-%s.bin' % name, 'rb').read(); n = len(d)//B
F = [d[i*B+12:(i+1)*B] for i in range(n)]; P = [struct.unpack_from('<3f', d, i*B) for i in range(n)]
def ground(f):
    r, b = f[2::4], f[0::4]; ok = bytearray(C*R)
    for k in range(C*R):
        y0, x0 = k//C*T, k % C*T; bad = sum(1 for y in range(y0, y0+T, 2) for u, v in zip(r[y*w+x0:y*w+x0+T:2], b[y*w+x0:y*w+x0+T:2]) if u-v < 22); ok[k] = bad < 3
    return ok
O = [ground(f) for f in F]; D = []
for p, q in zip(F, F[1:]):
    x = bytes(abs(u-v) for u, v in zip(p[1::4], q[1::4])); D.append([sum(sum(x[(k//C*T+y)*w+k % C*T:(k//C*T+y)*w+k % C*T+T]) for y in range(T)) for k in range(C*R)])
by = {}
for i in range(2, len(D)-2):
    for k in range(C*R):
        if all(O[j][k] for j in range(i-1, i+3)):
            e = D[i][k]-1.8*sorted((D[i-2][k], D[i-1][k], D[i+1][k], D[i+2][k]))[2]
            if e > 1000: by.setdefault(i, []).append((e, k))
whole = [i for i in by if len(by[i]) > .4*sum(O[i])]; [by.pop(i) for i in whole]; by = {i: v for i, v in by.items() if len(v) >= 3}
rank = sorted(by, key=lambda i: -sum(e for e, _ in by[i])); print('%s: %d steps, ground jumps at %d, whole view bumps left out %d' % (name, n, len(by), len(whole)))
for i in rank[:8]: m = max(by[i]); print('  step %d at (%.1f, %.1f) deg %.0f: %d tiles, worst %d at col %d row %d' % (i, *P[i], len(by[i]), *[m[0]], m[1] % C, m[1]//C))
out = b''
for i in rank[:5]:
    p, q = F[i], F[i+1]; x = bytes(min(255, abs(u-v)*5) for u, v in zip(p, q)); out += b''.join(s[y*w*4:(y+1)*w*4] for y in range(h) for s in (p, q, x))
if out: shot.png('../../nitro-test-notes/terrain-shots/drive-%s.png' % name, out, (w*3, len(out)//(w*12)))
