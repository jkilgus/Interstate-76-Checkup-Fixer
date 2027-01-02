# read-only: sample the running game's polygon queue and report which corner each terrain quad starts at
import ctypes, struct, subprocess, time, collections
k = ctypes.windll.kernel32
out = subprocess.check_output('tasklist /FI "IMAGENAME eq nitro.exe" /FO CSV /NH', shell=True).decode()
pid = int(out.split(',')[1].strip('"')); h = k.OpenProcess(0x0410, False, pid)
def rd(a, n):
    b = ctypes.create_string_buffer(n); got = ctypes.c_size_t()
    return b.raw if k.ReadProcessMemory(h, ctypes.c_void_p(a), b, n, ctypes.byref(got)) and got.value == n else None
u = lambda a: struct.unpack('<I', rd(a, 4))[0]
