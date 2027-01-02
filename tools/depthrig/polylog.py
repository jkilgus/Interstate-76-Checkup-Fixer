# polylog.py [x0,y0,x1,y1 in game pixels] : log one moment of cut-out / see-through polygons from the ZBUF build (flags, class, corners)
import sys, struct, time, depth
rig = depth.rig; H = rig.h if hasattr(rig, 'h') else rig.H
import ctypes; k = ctypes.windll.kernel32; k.VirtualAllocEx.restype = ctypes.c_void_p
cave = rig.rd(0x4c0aa0, 0x560); off = cave.index(bytes.fromhex('ff248590f64f00')); SITE = 0x4c0aa0 + off
m = k.VirtualAllocEx(ctypes.c_void_p(H) if not isinstance(H, ctypes.c_void_p) else H, None, 0x30000, 0x3000, 0x40); BUF = m + 0x1000
p = lambda v: struct.pack('<I', v)
c = bytes.fromhex('60') + b'\x83\x3d' + p(0x673E8C) + b'\0' + b'\x74\x2c'              # pushad; class 0 -> skip
c += b'\x8b\x3d' + p(m + 0xff0) + b'\x81\xe7\xff\x03\0\0' + b'\xc1\xe7\x07' + b'\x81\xc7' + p(BUF)   # edi = BUF + (n & 1023)*128
c += b'\xff\x05' + p(m + 0xff0) + b'\xab' + b'\x8b\x44\x24\x28\xab' + b'\x8b\x74\x24\x24\xb9' + p(24) + b'\xf3\xa5' # flags, count, 4 corners
c = bytearray(c); i = c.index(b'\x74\x2c'); c[i+1] = len(c) - i - 2; c += b'\x61' + bytes.fromhex('ff248590f64f00')
rig.wr(m, bytes(c)); rig.wr(SITE, b'\xe9' + struct.pack('<i', m - SITE - 5)); time.sleep(.12); rig.wr(SITE, bytes.fromhex('ff248590f64f00')); 
n = struct.unpack('<I', rig.rd(m + 0xff0, 4))[0]; d = rig.rd(BUF, 1024*128); box = [float(v) for v in sys.argv[1].split(',')] if len(sys.argv) > 1 else None; seen = set()
print('polygons', n)
for i in range(min(n, 1024)):
    f, cnt = struct.unpack_from('<2I', d, i*128); v = [struct.unpack_from('<6f', d, i*128 + 8 + 24*j) for j in range(min(cnt, 4))]
    cx = sum(a[0] for a in v)/len(v); cy = sum(a[1] for a in v)/len(v)
    if box and not (box[0] < cx < box[2] and box[1] < cy < box[3]): continue
    key = (f, round(cx), round(cy))
    if key in seen: continue
    seen.add(key); print(hex(f), cnt, ' '.join('(%.1f,%.1f z%.4f)' % (a[0], a[1], 1/a[2] if a[2] else 0) for a in v))
