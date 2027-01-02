# shot.py: fast screen capture to a small RGB buffer and PNG writing, standard library only
import ctypes, zlib, struct
u32 = ctypes.windll.user32; g = ctypes.windll.gdi32; u32.SetProcessDPIAware()
for fn in (u32.GetDC, g.CreateCompatibleDC, g.CreateCompatibleBitmap, g.SelectObject): fn.restype = ctypes.c_void_p
W, H = u32.GetSystemMetrics(0), u32.GetSystemMetrics(1)
def grab(rect=(0, 0, W, H), size=(1280, 720)):
    vp = ctypes.c_void_p; w, h = size
    dc = u32.GetDC(None); m = g.CreateCompatibleDC(vp(dc)); b = g.CreateCompatibleBitmap(vp(dc), w, h); g.SelectObject(vp(m), vp(b))
    g.SetStretchBltMode(vp(m), 4); g.StretchBlt(vp(m), 0, 0, w, h, vp(dc), *rect, 0x00CC0020)
    bi = struct.pack('<IiiHHIIiiII', 40, w, -h, 1, 32, 0, 0, 0, 0, 0, 0); buf = ctypes.create_string_buffer(w*h*4)
    g.GetDIBits(vp(m), vp(b), 0, h, buf, ctypes.create_string_buffer(bi, 44), 0)
    g.DeleteObject(vp(b)); g.DeleteDC(vp(m)); u32.ReleaseDC(None, vp(dc)); return buf.raw
def png(path, bgra, size):
    w, h = size; rgb = bytearray(w*h*3); rgb[0::3] = bgra[2::4]; rgb[1::3] = bgra[1::4]; rgb[2::3] = bgra[0::4]
    raw = b''.join(b'\0' + bytes(rgb[y*w*3:(y+1)*w*3]) for y in range(h))
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d))
    open(path, 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw, 3)) + ch(b'IEND', b''))
def diff(a, b, skip_rows=0, w=1280):
    o = bytearray(a); n = 0; s = skip_rows*w
    ag, bg = a[1::4], b[1::4]; ar, br = a[2::4], b[2::4]
    for i in range(s, len(ag)):
        if abs(ag[i] - bg[i]) + abs(ar[i] - br[i]) > 50: n += 1; o[i*4:i*4+4] = b'\0\0\xff\xff'
    return n, bytes(o)
