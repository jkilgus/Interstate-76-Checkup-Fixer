# ruinz.py race.rac melee.cbt out.cbt : a race's world, ground and roads with a melee map's objects and rules, so Instant Melee can load it (testing only)
import sys, struct
def ch(fn):
    d = open(fn, 'rb').read(); i = 0; o = []
    while i+8 <= len(d): t, n = struct.unpack_from('<4sI', d, i); o.append((t, d[i:i+n])); i += n
    return o
r, m = ch(sys.argv[1]), ch(sys.argv[2]); print([(t, len(b)) for t, b in r]); print([(t, len(b)) for t, b in m])
W = (b'WDEF', b'TDEF', b'RDEF'); R = {t: b for t, b in r}; out = []; seen = set()
for t, b in m: out.append(R[t] if t in W and t in R else b); seen.add(t)
open(sys.argv[3], 'wb').write(b''.join(out)); print('wrote', sys.argv[3])
