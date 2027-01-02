# roadpath.py mission.msn : road centre lines of a mission file: [[(x, z), ...], ...]
import struct, sys, math
def roads(path):
    d = open(path, 'rb').read(); o = d.index(b'RSEG'); r = []
    while d[o:o+4] == b'RSEG':
        l, t, n = struct.unpack_from('<3I', d, o+4); p = [struct.unpack_from('<6f', d, o+16+24*i) for i in range(n)]
        r.append([((a[0]+a[3])/2, (a[2]+a[5])/2) for a in p]); o += l
    return r
if __name__ == '__main__':
    for i, r in enumerate(roads(sys.argv[1])):
        print('road', i, len(r), 'points'); last = None
        for k in range(0, len(r)-6, 6):
            (x, z), (x2, z2) = r[k], r[k+6]; h = math.degrees(math.atan2(x2-x, z2-z)) % 360; t = 0 if last is None else (h-last+180) % 360-180; last = h
            if abs(t) > 8 or k % 60 == 0: print('  #%d (%.0f, %.0f) heading %.0f %s' % (k, x, z, h, '' if abs(t) < 8 else 'right %.0f' % t if t > 0 else 'left %.0f' % -t))
