# rig.py: shared helpers for the cliff test rig (reads and writes the running game's memory)
import ctypes, struct, subprocess, time, math
k = ctypes.windll.kernel32; nt = ctypes.windll.ntdll
def pid_of():
    out = subprocess.check_output('tasklist /FI "IMAGENAME eq nitro.exe" /FO CSV /NH', shell=True).decode()
    return int(out.split(',')[1].strip('"'))
PID = pid_of()
H = k.OpenProcess(0x0410 | 0x0020 | 0x0008 | 0x0800, False, PID)   # query, read, write, operation, suspend
def rd(a, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    ok = k.ReadProcessMemory(H, ctypes.c_void_p(a), b, n, ctypes.byref(got))
    return b.raw if ok and got.value == n else None
def wr(a, data):
    got = ctypes.c_size_t()
    return bool(k.WriteProcessMemory(H, ctypes.c_void_p(a), data, len(data), ctypes.byref(got)))
f = lambda a: struct.unpack('<f', rd(a, 4))[0]
u = lambda a: struct.unpack('<I', rd(a, 4))[0]
v3 = lambda a: struct.unpack('<3f', rd(a, 12))
d3 = lambda a: struct.unpack('<3d', rd(a, 24))
def suspend(): nt.NtSuspendProcess(H)
def resume(): nt.NtResumeProcess(H)
SCALE = 0.2
_table = None; _zones = {}
def refresh_terrain():
    global _table, _zones
    _table = struct.unpack('<%dI' % 0x4000, rd(0x5fb660, 0x10000)); _zones = {}
def cell(x, z):
    if _table is None: refresh_terrain()
    ax, az = x + 0xc00, z + 0xc00
    zi = (az & ~0x7f) + (ax >> 7)
    if not (0 <= zi < 0x4000) or _table[zi] == 0: return None
    if zi not in _zones:
        b = rd(_table[zi], 128*128*2); _zones[zi] = struct.unpack('<16384H', b) if b else None
    zz = _zones[zi]
    return None if zz is None else zz[((az & 0x7f) << 7) + (ax & 0x7f)]
def hc(x, z):
    c = cell(x, z)
    return None if c is None else (c & 0xfff) * 0.1
def ground(wx, wz):
    # same two triangles the TRIPHYS build uses (cut from corner A to corner C)
    sx, sz = wx * SCALE, wz * SCALE
    ix, iz = math.floor(sx), math.floor(sz); fx, fz = sx - ix, sz - iz
    a, b, c, d = hc(ix, iz), hc(ix+1, iz), hc(ix+1, iz+1), hc(ix, iz+1)
    if None in (a, b, c, d): return None
    return a + fz*(d-a) + fx*(c-d) if fz > fx else a + fx*(b-a) + fz*(c-b)
def car():
    e = u(0x5530c4); c = u(e) if e else 0; return c, (u(c + 0x70) if c else 0)   # the game's own 'player's vehicle' (0x453fd0), right with AI drivers too
def state():
    c, cd = car()
    if not c or not cd: return None
    m = struct.unpack('<9f', rd(c + 0x18, 36)); p = d3(c + 0x40)
    return dict(car=c, cd=cd, right=m[0:3], up=m[3:6], fwd=m[6:9], pos=p, speed=f(cd + 0xac), vel=v3(cd + 0xbc), ang=v3(cd + 0xc8),
                flags=u(cd + 0x458), normal=v3(cd + 0x464), clear=f(cd + 0x474), lastg=f(cd + 0x478), rec=u(cd + 0x38),
                thr=f(cd + 0xe4), steer=f(cd + 0xe0), t=f(0x5B22DC), frame=u(0x5B22E4))
if __name__ == '__main__':
    s = state()
    for key, val in s.items(): print(key, val if not isinstance(val, int) else hex(val))
    print('ground under car', ground(s['pos'][0], s['pos'][2]))

def patch_code(addr, data):
    old = ctypes.c_ulong()
    k.VirtualProtectEx(H, ctypes.c_void_p(addr), len(data), 0x40, ctypes.byref(old))
    ok = wr(addr, data)
    k.VirtualProtectEx(H, ctypes.c_void_p(addr), len(data), old.value, ctypes.byref(old))
    k.FlushInstructionCache(H, ctypes.c_void_p(addr), len(data))
    return ok
THR_SITES = ((0x43ecc0, 'd99fe4000000', 'ddd890909090'), (0x43ecd2, 'd99fe0000000', 'ddd890909090'))   # throttle and steering copies   # fstp [edi+0xe4] -> fstp st(0): the per-frame copy of the stick's throttle into the player car
def hold_throttle(on):
    # test instance only: stop the game overwriting the player's throttle so the rig can hold it
    for addr, orig, new in THR_SITES:
        cur = rd(addr, 6)
        if on and cur == bytes.fromhex(orig): patch_code(addr, bytes.fromhex(new))
        if not on and cur == bytes.fromhex(new): patch_code(addr, bytes.fromhex(orig))
def throttle(v, steer=0.0):
    c, cd = car(); wr(cd + 0xe0, struct.pack('<2f', steer, v))
