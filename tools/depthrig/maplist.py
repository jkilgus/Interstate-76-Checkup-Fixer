# maplist.py clicks : press the map list's down arrow and save the list after each press, side by side (maps.png)
import sys, subprocess, shot
from burst_front import front
f = []; Y = '135' if 'up' in sys.argv else '260'   # add "up" to press the up arrow
hold = sys.argv[2] if len(sys.argv) > 2 else '150'   # ms per press; holding scrolls faster
for i in range(int(sys.argv[1])):
    if not front(): sys.exit('the game is not in front')
    subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-Command', '& ../terrain-peek/inp.ps1 -Click 19,' + Y + ' -Hold ' + hold], capture_output=True)
    f.append(shot.grab((520, 640, 940, 500), (320, 170)))
while len(f) % 4: f.append(bytes(320*170*4))
R = len(f)//4; out = b''.join(b''.join(f[r*4+c][y*1280:(y+1)*1280] for c in range(4)) for r in range(R) for y in range(170))
shot.png('../../nitro-test-notes/terrain-shots/maps.png', out, (1280, 170*R))
