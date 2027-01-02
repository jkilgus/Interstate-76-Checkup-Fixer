# camlog.py file : read only. Log the camera (time, position, rest of the view matrix) 4 times a second until the game closes
import sys, time, struct, rig_ro as q
f = open(sys.argv[1], 'a')
while True:
    c = q.rd(0x5fb5b4, 4)
    if c is None: break
    c = struct.unpack('<I', c)[0]; b = q.rd(c + 0x138, 0x40) if c else None
    if b: f.write('%s %s\n' % (time.strftime('%H:%M:%S'), ' '.join('%.4f' % v for v in struct.unpack('<10f', b[:40]) + struct.unpack('<3d', b[40:])))); f.flush()
    time.sleep(.25)
