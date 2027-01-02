# read-only look at the running game's terrain around the camera
import ctypes, struct, subprocess, sys
k = ctypes.windll.kernel32
out = subprocess.check_output('tasklist /FI "IMAGENAME eq nitro.exe" /FO CSV /NH', shell=True).decode()
pid = int(out.split(',')[1].strip('"'))
h = k.OpenProcess(0x0410, False, pid)
def rd(a, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    ok = k.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(got))
    return b.raw if ok and got.value == n else None
f = lambda a: struct.unpack('<f', rd(a, 4))[0]
u = lambda a: struct.unpack('<I', rd(a, 4))[0]
scale = f(0x5fb5a4); cam = u(0x5fb5b4)
print('cells per unit', scale, 'cell size', 1/scale if scale else None, 'ring', f(0x5009a8), 'tol', f(0x5009ac), 'viewdist', f(0x4f36b4), 'verts', u(0x5fb5cc))
cx, cy, cz = struct.unpack('<ddd', rd(cam + 0x160, 24))
print('camera world', round(cx,1), round(cy,1), round(cz,1), 'cell', round(cx*scale,1), round(cz*scale,1))
table = struct.unpack('<%dI' % 0x4000, rd(0x5fb660, 0x10000))
zones = {}
def hgt(x, z):
    ax, az = x + 0xc00, z + 0xc00
    zi = (az & ~0x7f) + (ax >> 7)
    if not (0 <= zi < 0x4000) or table[zi] == 0: return None
    if zi not in zones:
        b = rd(table[zi], 128*128*2); zones[zi] = struct.unpack('<16384H', b) if b else None
    zz = zones[zi]
    return None if zz is None else zz[((az & 0x7f) << 7) + (ax & 0x7f)]
R = int(sys.argv[1]) if len(sys.argv) > 1 else 60
ix, iz = int(cx*scale), int(cz*scale)
gaps = []; flags = {}; steps = []
for z in range(iz-R, iz+R):
    for x in range(ix-R, ix+R):
        a, b, c, d = hgt(x, z), hgt(x+1, z), hgt(x+1, z+1), hgt(x, z+1)
        if None in (a, b, c, d): continue
        flags[a >> 12] = flags.get(a >> 12, 0) + 1
        a, b, c, d = [v & 0xfff for v in (a, b, c, d)]
        gaps.append((abs((a + c) - (b + d)) / 4 * 0.1, x, z))
        steps.append((max(a, b, c, d) - min(a, b, c, d)) * 0.1)
gaps.sort()
n = len(gaps)
print('cells checked', n, 'zones', len(zones), 'flag nibble counts', dict(sorted(flags.items())))
if n:
    print('mid-cell gap drawn-triangles vs stock physics (world units): median %.3f  90%% %.3f  99%% %.3f  max %.3f at cell %s' % (gaps[n//2][0], gaps[n*9//10][0], gaps[n*99//100][0], gaps[-1][0], gaps[-1][1:]))
    for t in (0.05, 0.1, 0.25, 0.5, 1.0): print('  cells with gap > %.2f: %d (%.1f%%)' % (t, sum(g[0] > t for g in gaps), 100*sum(g[0] > t for g in gaps)/n))
    steps.sort(); print('height range inside a cell: median %.2f  90%% %.2f  max %.2f' % (steps[n//2], steps[n*9//10], steps[-1]))
