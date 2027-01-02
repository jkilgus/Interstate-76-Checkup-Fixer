# trace.py type : which polygon flags does a queue node type draw with, and what z range (needs depth.py on)
import sys, json, struct, time, depth
from depth import rig, k, H, Asm, STATE
T = int(sys.argv[1]); 
m = k.VirtualAllocEx(H, None, 8192, 0x3000, 0x40); C = m + 0x400; TY = m + 0x3f0; Z = m + 0x1000
# remember the node type: patch a tiny pre-hook into the queue loop
nd = Asm(m); nd.h('8b500c').h('8915').d(TY)
old = rig.rd(0x498aef, 6); tgt = 0x498aef + 5 + struct.unpack('<i', old[1:5])[0]; nd.jmp(tgt)
a = Asm(m + 0x100)
a.h('833d').d(TY); a.b += bytes([T]); a.jcc(0x75, 'x').h('ff0485').d(C).h('52').h('8b95d4fcffff').h('891485').d(Z).h('5a')
a.label('x').h('ff2485').d(0x4ff690)
rig.wr(m, nd.done()); rig.wr(m + 0x100, a.done())
orig = rig.rd(0x488066, 7)   # either the game's own call or the ZBUF hook
if orig[:1] == b'\xe8': rig.wr(m + 0x100 + len(a.b) - 7, b'\xe9' + struct.pack('<i', 0x488066 + 5 + struct.unpack('<i', orig[1:5])[0] - (m + 0x100 + len(a.b) - 7) - 5))
rig.suspend(); rig.patch_code(0x498aef, b'\xe9' + struct.pack('<i', m - 0x498aef - 5) + b'\x90'); rig.patch_code(0x488066, b'\x66\x90\xe8' + struct.pack('<i', m + 0x100 - 0x488066 - 7)); rig.resume()
time.sleep(0.7)
rig.suspend(); rig.patch_code(0x498aef, old); rig.patch_code(0x488066, orig); rig.resume()
c = struct.unpack('<256I', rig.rd(C, 1024)); z = struct.unpack('<256f', rig.rd(Z, 1024)); b = struct.unpack('<256I', rig.rd(0x4ff690, 1024))
for i in range(256):
    if c[i]: print('flags %02x  builder %x  count %d  last z %.3f' % (i, b[i], c[i], z[i]))
