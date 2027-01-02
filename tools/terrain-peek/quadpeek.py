# read-only: sample the running game's polygon queue and report which corner each terrain quad starts at
import ctypes, struct, subprocess, time, collections
k = ctypes.windll.kernel32
out = subprocess.check_output('tasklist /FI "IMAGENAME eq nitro.exe" /FO CSV /NH', shell=True).decode()
pid = int(out.split(',')[1].strip('"')); h = k.OpenProcess(0x0410, False, pid)
def rd(a, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    return b.raw if k.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(got)) and got.value == n else None
u = lambda a: struct.unpack('<I', rd(a, 4))[0]
sizes = struct.unpack('<16I', rd(0x500b88, 64)); print('type sizes', sizes)
first = collections.Counter(); ngon = collections.Counter(); tris = 0; samples = 0
for s in range(120):
    base, cur = u(0x5fb4c4), u(0x5fb4ec)
    if not base or cur <= base or cur - base > 0x400000: time.sleep(0.05); continue
    buf = rd(base, cur - base)
    if not buf: continue
    samples += 1; o = 0
    while o + 0x1c <= len(buf):
        n, tex, fl, typ, dep = struct.unpack_from('<IIIIf', buf, o)
        if typ > 15 or n > 64: break
        size = 0x1c + (n * 0x18 if typ == 0 else sizes[typ])
        if typ == 0 and (fl & 8) and n >= 3 and o + size <= len(buf):
            v = [struct.unpack_from('<6f', buf, o + 0x1c + i * 0x18) for i in range(n)]
            us = [round(p[3] * 8, 3) for p in v]; vs = [round(p[4] * 8, 3) for p in v]
            if n == 3: tris += 1
            if n == 4 and len(set(us)) == 2 and len(set(vs)) == 2:
                c = ('x0' if us[0] == min(us) else 'x1') + ('z0' if vs[0] == min(vs) else 'z1')
                first[c + (' size%g' % (max(us) - min(us)))] += 1
            ngon[n] += 1
        if size <= 0: break
        o += size
    time.sleep(0.11)
print('samples', samples, 'terrain polys by vertex count', dict(sorted(ngon.items())), 'triangles', tris)
print('first vertex of unclipped 4-corner quads:', dict(first.most_common(12)))
