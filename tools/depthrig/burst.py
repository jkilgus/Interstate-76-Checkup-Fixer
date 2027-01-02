# burst.py name KEYS [hold ms] [frames] [gap s] : press keys and save a 3x3 sheet of the frames that follow (only while the game is in front)
import sys, subprocess, time, ctypes, shot
from burst_front import front
name, keys = sys.argv[1:3]; hold = sys.argv[3] if len(sys.argv) > 3 else '300'; gap = float(sys.argv[5]) if len(sys.argv) > 5 else .3
if not front(): sys.exit('the game is not in front')
p = subprocess.Popen(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', '& ../terrain-peek/inp.ps1 -Keys "%s" -Hold %s' % (keys, hold)])
time.sleep(float(sys.argv[4]) if len(sys.argv) > 4 else .8)
w, h = 640, 360; f = []
for i in range(9): f.append(shot.grab(size=(w, h))); time.sleep(gap)
p.wait()
if not front(): sys.exit('the game lost focus, frames thrown away')
out = b''.join(b''.join(f[r*3+c][y*w*4:(y+1)*w*4] for c in range(3)) for r in range(3) for y in range(h))
shot.png('../../nitro-test-notes/terrain-shots/%s.png' % name, out, (w*3, h*3)); print('saved', name)
