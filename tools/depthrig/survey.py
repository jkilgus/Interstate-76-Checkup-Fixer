# survey.py tag [wx,wz,heading ...] : put the car at spots, capture without/with depth, save both stacked plus a difference count
import sys, os, struct, time, math, random, depth, shot
rig = depth.rig; OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'nitro-test-notes', 'terrain-shots')
def place(wx, wz, deg):
    st = rig.state(); n = sum(v*v for v in st['normal'])
    if not (0.9 < n < 1.1 and abs(st['speed']) < 500 and st['flags'] < 0x100000): sys.exit('the car data is not valid on this map, nothing written')
    c, cd = rig.car(); gy = rig.ground(wx, wz); a = math.radians(deg); fw = (math.sin(a), 0.0, math.cos(a)); rt = (fw[2], 0.0, -fw[0])
    rig.suspend()
    try:
        rig.wr(c + 0x18, struct.pack('<9f', *rt, 0, 1, 0, *fw)); rig.wr(c + 0x40, struct.pack('<3d', wx, gy, wz)); rig.wr(cd + 0x38, struct.pack('<I', 0))
        rig.wr(cd + 0xac, struct.pack('<2f', 0, 1e30)); rig.wr(cd + 0xbc, struct.pack('<6f', *[0]*6)); rig.wr(cd + 0x458, struct.pack('<I', rig.u(cd + 0x458) & ~0x2216))
        rig.wr(cd + 0x464, struct.pack('<3f', 0, 1, 0)); rig.wr(cd + 0x474, struct.pack('<2f', 0, gy))
    finally: rig.resume()
def pair(name, spot=None):
    if spot: place(*spot); time.sleep(0.5)
    f0 = rig.u(0x5B22E4); depth.off(); time.sleep(0.1); spot and place(*spot); time.sleep(0.06); a = shot.grab(); depth.on(quiet=True); time.sleep(0.1); spot and place(*spot); time.sleep(0.06); b = shot.grab()
    assert rig.u(0x5B22E4) != f0, 'game is not drawing'
    n, d = shot.diff(a, b); cut = 1280*4
    shot.png(os.path.join(OUT, name + '.png'), a[190*cut:560*cut] + b[190*cut:560*cut], (1280, 740)); print(name, spot, 'changed pixels', n, flush=True)
if __name__ == '__main__':
    tag = sys.argv[1]; spots = [tuple(float(v) for v in s.split(',')) for s in sys.argv[2:]] or [None]
    for i, s in enumerate(spots): pair('%s%d' % (tag, i), s)
