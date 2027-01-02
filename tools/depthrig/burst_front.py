# front(): is the game the window in front?
import ctypes, subprocess
u = ctypes.windll.user32
def front():
    b = ctypes.create_unicode_buffer(64); h = u.GetForegroundWindow(); p = ctypes.c_ulong(); u.GetWindowThreadProcessId(h, ctypes.byref(p))
    o = subprocess.run(['tasklist', '/fi', 'pid eq %d' % p.value, '/nh'], capture_output=True, text=True).stdout
    return o.strip().lower().startswith('nitro')
