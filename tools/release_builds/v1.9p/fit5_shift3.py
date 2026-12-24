import os, sys, re
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
import fixlib
S = int(sys.argv[1]) if len(sys.argv) > 1 else 3
TAG = 'G2d' if S == 3 else 'G2s%d' % S
D = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit\medical')
O = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical')
R = (os.environ['TGAA_WORK'] + r'\pics\raw')
# --- shifted 256x358 art: same method as fit3.py, fixed shift S
src = open(os.path.join(D, 'fit3.py')).read()
g = np.array(Image.open(os.path.join(D, 'g256_noseal.png')).convert('RGB')).astype(np.float32)
L = g.mean(2)
groups = {'name': (258, 278), 'clinic': (284, 312)}
out = g.copy()
XL, XR = 26, 166
valid_all = (L > 160)
for k, (a, b) in groups.items():
    a2, b2 = a - 2, b + 2
    blk = g[a2:b2, XL:XR].copy()
    out[a2:b2, XL - S:XR - S] = blk
    strip = np.zeros(L.shape, bool); strip[a2:b2, XR - S:XR] = True
    V = (~strip) & valid_all; V[:, :30] = False; V[:, 233:] = False
    Vf = V.astype(np.float32)
    filled = np.zeros(L.shape, bool)
    for sx in (6, 12, 24):
        den = cv2.GaussianBlur(Vf, (0, 0), sx, sigmaY=0.6)
        okp = strip & ~filled & (den > 0.03)
        for c in range(3):
            num = cv2.GaussianBlur(out[:, :, c] * Vf, (0, 0), sx, sigmaY=0.6)
            out[:, :, c][okp] = (num / np.maximum(den, 1e-6))[okp]
        filled |= okp
    assert (strip & ~filled).sum() == 0
rng = np.random.default_rng(9); n = cv2.GaussianBlur(rng.normal(0, 1, L.shape).astype(np.float32), (0, 0), 0.8); n *= 0.95 / n.std()
for k, (a, b) in groups.items():
    sl = np.zeros(L.shape, bool); sl[a - 2:b + 2, XR - S:XR] = True
    out[sl] += n[sl][:, None]
out = np.clip(np.round(out), 0, 255).astype(np.uint8)
Image.fromarray(out).save(os.path.join(D, 'g256_noseal_shift%d.png' % S))

# --- composite into 512x512 like fit4.py
jpblob = open(R + r'\jp\item0_03_10_1_BM_NOMIP.tex', 'rb').read()
jpd = fixlib.decode1(jpblob)
H = W = 512
RTA = np.array(Image.open(os.path.join(O, 'RT_medA.png')).convert('RGB'))
EA = np.load(os.path.join(O, 'work', 'E_A.npy'))
t_eff = np.load(os.path.join(D, 't_eff.npy'))
G2b = np.array(Image.open(os.path.join(D, 'G2b_1_512.png')).convert('RGB'))
img = G2b.copy()
img[0:358, 256:512] = np.clip(np.round(out.astype(np.float64) * t_eff[0:358, 256:512]), 0, 255).astype(np.uint8)
Image.fromarray(img).save(os.path.join(D, '%s_1_512.png' % TAG))


def blockany(m):
    return m.reshape(H // 4, 4, W // 4, 4).any(axis=(1, 3)).repeat(4, 0).repeat(4, 1)


E = EA.copy(); E[0:360, 256:512] = True
touch = blockany(E)
er = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work\erased.png')).convert('RGB')).astype(float)
Prow = np.zeros((358, 256, 3))
for y in range(358):
    Prow[y] = np.mean([er[y, 398:408].mean(0), er[y, 486:496].mean(0)], axis=0) if 252 <= y < 320 else er[y, 300:400].mean(0)
rgba = np.dstack([img, np.full((H, W), 255, np.uint8)])
blob = fixlib.encode(jpblob, rgba, touch)
d1 = fixlib.decode1(blob); d2 = fixlib.decode2(blob)
rh = np.abs(d1[..., :3].astype(int) - img.astype(int))[0:360, 256:512]
print('%s: len %d header ok %s dec1 vs dec2 max %d | right half err max %d mean %.2f | left half == RT_medA: %s | rows 360-511 right == JP: %s' % (
    TAG, len(blob), blob[:20] == jpblob[:20], np.abs(d1.astype(int) - d2.astype(int)).max(), rh.max(), rh.mean(),
    bool((d1[:, :256, :3] == RTA[:, :256]).all()), bool((d1[360:, 256:] == jpd[360:, 256:]).all())))
Image.fromarray(d1[..., :3]).save(os.path.join(D, 'RT_%s.png' % TAG))
open(os.path.join(D, '%s_item0_03_10_1.tex' % TAG), 'wb').write(blob)
dec = d1[0:358, 256:512, :3].astype(float)
rt = dec / np.maximum(Prow, 1)
Lm = dec.mean(2)
seal = (rt[:, :, 1] < 0.88) & (rt[:, :, 0] > 0.88)
seal[:240] = False; seal[322:] = False; seal[:, :150] = False; seal[:, 232:] = False
seal = ndi.binary_opening(seal, iterations=1)
txt = (Lm < 140) & (rt[:, :, 0] < 0.8)
txt[:, :26] = False; txt[:, 190:] = False; txt[:240] = False; txt[322:] = False
dist = ndi.distance_transform_edt(~seal)
for k, (a, b) in {'name': (258, 278), 'clinic': (284, 312)}.items():
    m = np.zeros_like(txt); m[a:b] = txt[a:b]
    xs = np.where(m.any(0))[0]
    print('   decoded %s: lettering x %d-%d, clear gap to seal %.1f px' % (k, xs.min(), xs.max(), dist[m].min() - 1))

# --- SBS: G2c vs G2d at 2x, cover area only
c = np.array(Image.open(os.path.join(D, 'RT_G2c.png')).convert('RGB'))[0:358, 256:512]
dd = d1[0:358, 256:512, :3]
sbs2 = np.concatenate([c, np.full((358, 6, 3), 0, np.uint8), dd], 1)
Image.fromarray(sbs2).resize((sbs2.shape[1] * 2, sbs2.shape[0] * 2), Image.NEAREST).save(os.path.join(D, 'SBS2x_G2c_vs_%s.png' % TAG))
Image.fromarray(sbs2).save(os.path.join(D, 'SBS1x_G2c_vs_%s.png' % TAG))
