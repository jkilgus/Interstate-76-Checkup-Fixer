import struct, sys, hashlib
src, dst = sys.argv[1], sys.argv[2]
d = bytearray(open(src,'rb').read())
pe = struct.unpack_from('<I', d, 0x3c)[0]
nsec = struct.unpack_from('<H', d, pe+6)[0]
opt = pe+24
base = struct.unpack_from('<I', d, opt+28)[0]
secs = []
so = opt + struct.unpack_from('<H', d, pe+20)[0]
for i in range(nsec):
    name = d[so+i*40:so+i*40+8].rstrip(b'\0').decode()
    vsz, va, rsz, raw = struct.unpack_from('<IIII', d, so+i*40+8)
    secs.append((name, va, vsz, raw, rsz))
def off(rva):
    for n,va,vsz,raw,rsz in secs:
        if va <= rva < va+max(vsz,rsz): return raw + rva - va
    raise ValueError(hex(rva))
FD20 = 0x1001fd20
start = 0x10001a95 - base
orig = bytes.fromhex('8B0D98F80110 C1E114 3BF9 7E17 A198F80110 C70520FD011000002000 83C002 A398F80110'.replace(' ',''))
o = off(start)
assert bytes(d[o:o+36]) == orig, d[o:o+36].hex()
new = (b'\xA1' + struct.pack('<I', FD20) +            # a95 mov eax,[fd20]
       bytes.fromhex('8D8800002000') +                  # a9a lea ecx,[eax+0x200000]
       bytes.fromhex('81E10000E0FF') +                  # aa0 and ecx,0xFFE00000
       bytes.fromhex('3BF9') +                          # aa6 cmp edi,ecx
       bytes.fromhex('7E0F') +                          # aa8 jle ab9
       bytes.fromhex('2BF8') +                          # aaa sub edi,eax
       bytes.fromhex('03F9') +                          # aac add edi,ecx
       b'\x89\x0D' + struct.pack('<I', FD20) +          # aae mov [fd20],ecx
       b'\x90'*5)                                       # ab4
assert len(new) == 36
d[o:o+36] = new
# fix base relocations
rdir_rva, rdir_sz = struct.unpack_from('<II', d, opt+96+5*8)
p = off(rdir_rva); end = p + rdir_sz
old_offs = {0x1a97-0x1000, 0x1aa3-0x1000, 0x1aa9-0x1000, 0x1ab5-0x1000}
new_offs = [0x1a96-0x1000, 0x1ab0-0x1000]
done = False
while p < end:
    page, bsz = struct.unpack_from('<II', d, p)
    if bsz == 0: break
    if page == 0x1000:
        slots = []
        for e in range(p+8, p+bsz, 2):
            v = struct.unpack_from('<H', d, e)[0]
            if v>>12 == 3 and (v & 0xfff) in old_offs: slots.append(e)
        assert len(slots) == 4, slots
        for i, e in enumerate(slots):
            v = (3<<12 | new_offs[i]) if i < 2 else 0
            struct.pack_into('<H', d, e, v)
        done = True
    p += bsz
assert done
# zero the PE checksum (DLLs aren't checked) 
struct.pack_into('<I', d, opt+64, 0)
open(dst,'wb').write(d)
print('patched', dst, hashlib.sha256(d).hexdigest())
