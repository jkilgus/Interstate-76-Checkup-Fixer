# launch.py: put the player car at a cliff with a set speed and record what the game does with it
#   launch.py up|down  x z dx dz  speed  [seconds] [runup] [tag]
#   up   = start on the flat below, 'runup' units before the foot of the face, heading into it
#   down = start on the flat top, 'runup' units before the edge, heading off it
import rig, sys, struct, time, math, csv, os
mode = sys.argv[1]; x, z, dx, dz = [int(v) for v in sys.argv[2:6]]; speed = float(sys.argv[6])
secs = float(sys.argv[7]) if len(sys.argv) > 7 else 4.0
runup = float(sys.argv[8]) if len(sys.argv) > 8 else 20.0
tag = sys.argv[9] if len(sys.argv) > 9 else 'run'
ang = math.radians(float(sys.argv[10])) if len(sys.argv) > 10 else 0.0   # heading turned this many degrees away from straight-on
cs = 1 / rig.SCALE
def rot(ax, az): return (ax*math.cos(ang) - az*math.sin(ang), ax*math.sin(ang) + az*math.cos(ang))
if mode == 'up':
    fx, fz = rot(dx, dz); wx, wz = x*cs - fx*runup, z*cs - fz*runup
else:
    fx, fz = rot(-dx, -dz); wx, wz = (x+dx)*cs - fx*runup, (z+dz)*cs - fz*runup
gy = rig.ground(wx, wz)
LIFT = float(os.environ.get('LIFT', '0')); VY = float(os.environ.get('VY', '0'))   # start this high above the ground, already airborne
fwd = (float(fx), 0.0, float(fz)); up = (0.0, 1.0, 0.0)
right = (up[1]*fwd[2] - up[2]*fwd[1], up[2]*fwd[0] - up[0]*fwd[2], up[0]*fwd[1] - up[1]*fwd[0])
def place():
    c, cd = rig.car()
    rig.suspend()
    try:
        fl = (rig.u(cd + 0x458) & ~0x2216) | (4 if LIFT > 0 else 0)
        rig.wr(c + 0x18, struct.pack('<9f', *(right + up + fwd)))
        rig.wr(c + 0x40, struct.pack('<3d', wx, gy + LIFT, wz))
        rig.wr(cd + 0x38, struct.pack('<I', 0))
        rig.wr(cd + 0xac, struct.pack('<2f', speed, (1/speed if speed > 1e-4 else 1e30)))
        rig.wr(cd + 0xbc, struct.pack('<3f', fwd[0]*speed, VY, fwd[2]*speed))
        rig.wr(cd + 0xc8, struct.pack('<3f', 0, 0, 0))
        rig.wr(cd + 0x458, struct.pack('<I', fl))
        rig.wr(cd + 0x464, struct.pack('<3f', 0, 1, 0))
        rig.wr(cd + 0x474, struct.pack('<2f', LIFT, gy))
    finally:
        rig.resume()
THR = os.environ.get('THR')          # hold this throttle (-1..1) for the whole run
STEER = float(os.environ.get('STEER', '0'))
if THR is not None: rig.hold_throttle(True)
for attempt in range(5):
    place(); time.sleep(0.02)
    s = rig.state()
    if abs(s['pos'][0] - wx) < 6 and abs(s['pos'][2] - wz) < 6: break
rows = []; t0 = time.perf_counter(); last = None
while time.perf_counter() - t0 < secs:
    if THR is not None: rig.throttle(float(THR), STEER)
    s = rig.state()
    key = (s['t'], s['pos'])
    if key != last:
        last = key
        g = rig.ground(s['pos'][0], s['pos'][2])
        along = (s['pos'][0] - wx)*fx + (s['pos'][2] - wz)*fz
        rows.append([round(time.perf_counter() - t0, 4), round(s['t'], 4), round(along, 3), round(s['pos'][1], 3), None if g is None else round(g, 3),
                     round(s['speed'], 3), round(s['vel'][0]*fx + s['vel'][2]*fz, 3), round(s['vel'][1], 3), hex(s['flags']), round(s['up'][1], 3), round(s['fwd'][1], 3),
                     round(s['normal'][1], 3), round(s['clear'], 3), s['rec'], round((s['pos'][0] - wx)*(-fz) + (s['pos'][2] - wz)*fx, 2)])
    time.sleep(0.002)
if THR is not None: rig.throttle(0.0)
os.makedirs('runs', exist_ok=True)
name = 'runs/%s-%s-%d_%d_%d_%d-v%g-a%g.csv' % (tag, mode, x, z, dx, dz, speed, math.degrees(ang))
with open(name, 'w', newline='') as fh:
    w = csv.writer(fh); w.writerow(['wall', 't', 'along', 'y', 'ground', 'speed', 'v_along', 'v_up', 'flags', 'up_y', 'fwd_y', 'normal_y', 'clear', 'rec', 'side']); w.writerows(rows)
ys = [r[3] for r in rows]; al = [r[2] for r in rows]
air = sum(1 for r in rows if int(r[8], 16) & 4); hit = sum(1 for r in rows if int(r[8], 16) & 0x10)
dead = any(int(r[8], 16) & 0x8020 for r in rows)
print('%s: start y %.1f  max y %.1f  end y %.1f | along max %.1f end %.1f | rows %d, airborne rows %d, body-hit rows %d | min up_y %.2f end up_y %.2f | end speed %.1f%s'
      % (name, gy, max(ys), ys[-1], max(al), al[-1], len(rows), air, hit, min(r[9] for r in rows), rows[-1][9], rows[-1][5], ' | DESTROYED' if dead else ''))
