# makedetail.py folder out.bin [strength]: neutral grey grit layer from ambientCG Ground079S (CC0): relief lit by a low sun + cavities + small colour detail.
# 256x256 8-bit intensity with all mip levels (largest first); 128 = leaves the ground as it is, each smaller level a bit flatter so it melts away with distance.
import sys, glob, numpy as np
from PIL import Image
d, out = sys.argv[1:3]; K = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
L = lambda s, m: np.asarray(Image.open(glob.glob(d+'/*'+s+'*')[0]).convert(m)).astype(float)/255
def blur(a, s):                          # wraps round, so the result still tiles
    f = np.fft.fftfreq(a.shape[0]); g = np.exp(-2*(np.pi*s)**2*(f[:, None]**2+f[None]**2)); return np.fft.ifft2(np.fft.fft2(a)*g).real
n = L('NormalDX', 'RGB')*2-1; c = L('_Color', 'L'); ao = L('AmbientOcclusion', 'L')
sun = np.array([-.62, .45, .64]); sun /= np.linalg.norm(sun)
lit = np.clip((n*sun).sum(2), 0, 1)
def hp(a, s): a = a-blur(a, s); return a/a.std()
v = .62*hp(lit, 60) + .30*hp(c, 60) + .25*hp(ao, 60)          # no large blotches, or the repeat shows
S = 256; v = np.asarray(Image.fromarray(v.astype(np.float32)).resize((S, S), Image.BOX)); v = v-v.mean(); v /= v.std()
v = np.tanh(v/2.2)*2.2                                         # no hard specks
mips = []; a = v
fade = [1, .9, .7, .45, .25, .1, 0, 0, 0]
for i in range(9):
    mips.append(np.clip(128+K*26*fade[i]*a+.5, 1, 255).astype(np.uint8))
    if a.shape[0] > 1: a = (a[::2, ::2]+a[1::2, ::2]+a[::2, 1::2]+a[1::2, 1::2])/4
open(out, 'wb').write(b''.join(m.tobytes() for m in mips)); print([(m.shape[0], round(m.mean(), 1), round(m.std(), 1)) for m in mips])
Image.fromarray(mips[0]).save(out+'.png')
