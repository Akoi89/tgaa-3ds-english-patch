import os, sys
import numpy as np, cv2
from PIL import Image
from scipy import ndimage as ndi
D = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit\medical')
g = np.array(Image.open(os.path.join(D, 'g256_noseal.png')).convert('RGB')).astype(np.float32)
sa = np.load(os.path.join(D, 'seal_alpha.npy'))[0:358, 256:512]
L = g.mean(2)
# seal visibility at the original Japanese position (alpha: darkening of paper by the JP seal)
er = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work\erased.png')).convert('RGB')).astype(np.float64)
y0, y1, x0, x1 = 252, 320, 408, 490
P = np.zeros((512, 512, 3))
for y in range(y0, y1):
    P[y, x0:x1] = np.mean([er[y, 398:408].mean(0), er[y, 486:496].mean(0)], axis=0)
t = np.ones((512, 512, 3)); t[y0:y1, x0:x1] = np.clip(er[y0:y1, x0:x1] / P[y0:y1, x0:x1], 0, 1.05)
dev = (1 - t).max(-1); t_eff = np.where(dev[..., None] > 0.03, np.minimum(t, 1), 1.0)
np.save(os.path.join(D, 't_eff.npy'), t_eff)
seal_vis = (1 - t_eff.min(-1)) > 0.08
seal_vis = seal_vis[0:358, 256:512]
seal_any = sa
txt = (L < 140); txt[:, :26] = False; txt[:, 200:] = False; txt[:240] = False; txt[322:] = False
rows = np.where(txt.any(1))[0]
print('lettering rows', rows.min(), rows.max())
groups = {'name': (258, 278), 'clinic': (284, 312)}
for k, (a, b) in groups.items():
    xs = np.where(txt[a:b].any(0))[0]; ys = np.where(txt[a:b].any(1))[0] + a
    print(' %s: x %d-%d, y %d-%d' % (k, xs.min(), xs.max(), ys.min(), ys.max()))


def mind(mask_txt, seal):
    d = ndi.distance_transform_edt(~seal)
    return d[mask_txt].min()


for nm, seal in (('visible seal (alpha>0.08)', seal_vis), ('any seal tint (alpha>0.03)', seal_any)):
    for k, (a, b) in groups.items():
        m = np.zeros_like(txt); m[a:b] = txt[a:b]
        d = mind(m, seal)
        print('BEFORE %-28s %-6s min distance %.2f px = clear gap %.1f px' % (nm, k, d, d - 1))
# choose the smallest left shift that gives >= 3 px clear gap to the visible seal for both lines
best = None
for s in range(0, 16):
    ok = True; res = []
    for k, (a, b) in groups.items():
        m = np.zeros_like(txt); m[a:b] = np.roll(txt, -s, 1)[a:b]
        d = mind(m, seal_vis); res.append(d - 1)
        if d - 1 < 3: ok = False
    if ok:
        best = s; print('smallest shift %d px: clear gaps name %.1f clinic %.1f (visible seal)' % (s, res[0], res[1])); break
# also the tint-level gap at that shift
for k, (a, b) in groups.items():
    m = np.zeros_like(txt); m[a:b] = np.roll(txt, -best, 1)[a:b]
    print('  after shift %d, %s vs any tint: gap %.1f px' % (best, k, mind(m, seal_any) - 1))
S = best
out = g.copy()
XL, XR = 26, 166           # block columns; text spans 42..~161, the seal starts at 162
valid_all = (L > 160)
for k, (a, b) in groups.items():
    a2, b2 = a - 2, b + 2
    blk = g[a2:b2, XL:XR].copy()
    out[a2:b2, XL - S:XR - S] = blk
    # vacated strip: x in [XR-S, XR)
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
Image.fromarray(out).save(os.path.join(D, 'g256_noseal_shift.png'))
np.save(os.path.join(D, 'shift.npy'), np.array([S]))
# new gaps measured on the result itself
L2 = out.astype(np.float32).mean(2)
txt2 = (L2 < 140); txt2[:, :18] = False; txt2[:, 200:] = False; txt2[:240] = False; txt2[322:] = False
for k, (a, b) in groups.items():
    m = np.zeros_like(txt2); m[a:b] = txt2[a:b]
    print('AFTER (measured on shifted art) %s: x %d-%d gap to visible seal %.1f px' % (k, np.where(m.any(0))[0].min(), np.where(m.any(0))[0].max(), mind(m, seal_vis) - 1))
