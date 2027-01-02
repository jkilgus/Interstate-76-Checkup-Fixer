# depth.py: switch the real depth buffer on and off in the running test game (memory only, nothing on disk)
#   depth.py info | on | off
import sys, os, struct, ctypes, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'cliffrig'))
import rig
k = ctypes.windll.kernel32; psapi = ctypes.windll.psapi
H = rig.H
k.VirtualAllocEx.restype = ctypes.c_void_p
STATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'state.json')
def modules():
    arr = (ctypes.c_void_p * 512)(); need = ctypes.c_ulong()
    psapi.EnumProcessModulesEx(H, arr, ctypes.sizeof(arr), ctypes.byref(need), 1)
    out = {}
    for i in range(need.value // ctypes.sizeof(ctypes.c_void_p)):
        b = ctypes.create_unicode_buffer(260); psapi.GetModuleBaseNameW(H, ctypes.c_void_p(arr[i]), b, 260)
        out[b.value.lower()] = arr[i]
    return out
def exports(base):
    pe = base + rig.u(base + 0x3c); e = base + rig.u(pe + 0x78)
    n = rig.u(e + 24); fn, nm, od = (base + rig.u(e + o) for o in (28, 32, 36))
    names = struct.unpack('<%dI' % n, rig.rd(nm, 4*n)); ords = struct.unpack('<%dH' % n, rig.rd(od, 2*n))
    r = {}
    for a, o in zip(names, ords):
        s = rig.rd(base + a, 48) or b''; r[s.split(b'\0')[0].decode('latin1')] = base + rig.u(fn + 4*o)
    return r
class Asm:
    def __init__(s, base): s.b = bytearray(); s.base = base; s.fix = []; s.lab = {}
    def h(s, x): s.b += bytes.fromhex(x); return s
    def d(s, v): s.b += struct.pack('<I', v & 0xffffffff); return s
    def push(s, v): return s.h('68').d(v)
    def call(s, a): s.b += b'\xe8'; return s.d(a - (s.base + len(s.b) + 4))
    def jmp(s, a): s.b += b'\xe9'; return s.d(a - (s.base + len(s.b) + 4))
    def jcc(s, op, l): s.b += bytes([op]); s.fix.append((len(s.b), l)); s.b += b'\0'; return s   # short
    def label(s, l): s.lab[l] = len(s.b); return s
    def here(s): return s.base + len(s.b)
    def done(s):
        for p, l in s.fix:
            v = s.lab[l] - (p + 1); assert -128 <= v < 128, (l, v); s.b[p] = v & 0xff
        return bytes(s.b)
HOOKS = {0x498a70: 'd905d0b45f00', 0x498aef: '8b500c83fa0c', 0x498da6: '5b83c41cc3',
         0x48cfd2: '897804897808', 0x48d442: '897804897808', 0x48d8b2: '897804897808'}   # untextured polygons: the game writes depth 1.0 instead of 1/z
FLAT = (0x48cfd2, 0x48d442, 0x48d8b2)
BIAS = {1: -48, 2: -56, 8: -64, 11: -96}   # node type -> depth bias (16-bit W steps, negative = nearer): road, skid marks, road paint, ground shadows
def gl():
    m = modules(); base = m.get('glide2x.dll'); e = exports(base)
    return lambda n: next(v for kk, v in e.items() if kk.startswith('_' + n + '@'))
def on(bias=None, quiet=False):
    off(); g = gl()
    mem = k.VirtualAllocEx(H, None, 4096, 0x3000, 0x40); a = Asm(mem); TAB = mem + 0x800; ON = mem + 0x900; CUR = mem + 0x904; CNT = mem + 0x940
    b = dict(BIAS); b.update(bias or {}); rig.wr(TAB, struct.pack('<16i', *[b.get(i, 0) for i in range(16)]))
    ent = a.here()
    a.h('8b442404').h('8b403c').h('83780801').jcc(0x75, 's')
    a.push(0).push(0).call(g('grColorMask')).push(1).call(g('grDepthMask')).push(2).call(g('grDepthBufferMode')).push(3).call(g('grDepthBufferFunction'))
    a.push(0xffff).push(0).push(0).call(g('grBufferClear')).push(0).push(1).call(g('grColorMask')).push(0).call(g('grDepthBiasLevel'))
    a.h('c705').d(ON).d(1).h('c705').d(CUR).d(0)
    a.label('s').h('d905d0b45f00').jmp(0x498a76)
    nd = a.here()      # per queued polygon or object: eax = node
    a.h('833d').d(ON).h('00').jcc(0x74, 'n')
    a.h('8b500c').h('83fa0c').jcc(0x7d, 'n')
    a.h('ff0495').d(CNT)                      # inc [CNT+edx*4], for looking at the mix of types
    a.h('8b1495').d(TAB).h('3b15').d(CUR).jcc(0x74, 'n')
    a.h('8915').d(CUR).h('50').h('52').call(g('grDepthBiasLevel')).h('58')
    a.label('n').h('8b500c83fa0c').jmp(0x498af5)
    ex = a.here()
    a.h('5b83c41c').h('50').h('8b442408').h('8b403c').h('83780801').jcc(0x75, 't')
    a.push(7).call(g('grDepthBufferFunction')).push(0).call(g('grDepthMask')).push(0).call(g('grDepthBiasLevel')).h('c705').d(ON).d(0)
    a.label('t').h('58c3')
    rig.wr(mem, a.done())
    rig.suspend()
    try:
        for at, to in ((0x498a70, ent), (0x498aef, nd), (0x498da6, ex)):
            o = bytes.fromhex(HOOKS[at]); assert rig.rd(at, len(o)) == o, hex(at)
            rig.patch_code(at, b'\xe9' + struct.pack('<i', to - at - 5) + b'\x90' * (len(o) - 5))
        for at in FLAT:
            assert rig.rd(at, 6) == bytes.fromhex(HOOKS[at]), hex(at)
            rig.patch_code(at, bytes.fromhex('8b59f0895808'))   # mov ebx,[ecx-10h]; mov [eax+8],ebx
    finally: rig.resume()
    json.dump(dict(pid=rig.PID, mem=mem), open(STATE, 'w')); quiet or print('depth on, cave', hex(mem), 'bias', b)
def off():
    rig.suspend()
    try:
        for at, o in HOOKS.items():
            o = bytes.fromhex(o)
            if rig.rd(at, len(o)) != o: rig.patch_code(at, o)
    finally: rig.resume()
if __name__ == '__main__':
    c = sys.argv[1]
    if c == 'count':
        m = json.load(open(STATE))['mem']; import time
        a0 = struct.unpack('<16I', rig.rd(m + 0x940, 64)); f0 = rig.u(0x5B22E4); time.sleep(1); a1 = struct.unpack('<16I', rig.rd(m + 0x940, 64)); n = max(1, rig.u(0x5B22E4) - f0)
        print({i: round((y - x) / n, 1) for i, (x, y) in enumerate(zip(a0, a1)) if y != x}, 'per frame')
    elif c == 'info':
        m = modules(); print({a: hex(b) for a, b in m.items() if 'glide' in a or 'nit' in a}); g = gl()
        for n in ('grColorMask','grDepthMask','grDepthBufferMode','grDepthBufferFunction','grBufferClear','grDepthBiasLevel'): print(n, hex(g(n)))
        print('on' if rig.rd(0x498a70, 1) == b'\xe9' else 'off')
    elif c == 'on': on({int(x.split('=')[0]): int(x.split('=')[1]) for x in sys.argv[2:]})
    else: off(); print('depth off')
