import os, sys
import numpy as np, cv2
from PIL import Image
sys.path.insert(0, (os.environ['TGAA_ROOT'] + r'\_gaps\image_fix_20261009\T1\_work'))
import fixlib
D = (os.environ['TGAA_WORK'] + r'\pics\redraw\gemini_fit\medical')
O = (os.environ['TGAA_WORK'] + r'\pics\redraw\medical')
R = (os.environ['TGAA_WORK'] + r'\pics\raw')
jpblob = open(R + r'\jp\item0_03_10_1_BM_NOMIP.tex', 'rb').read()
jpd = fixlib.decode1(jpblob)
H = W = 512
medA = np.array(Image.open(os.path.join(O, 'medA_1_512.png')).convert('RGB'))
RTA = np.array(Image.open(os.path.join(O, 'RT_medA.png')).convert('RGB'))
EA = np.load((os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work\E_A.npy'))
g_toned = np.array(Image.open(os.path.join(D, 'g256_toned.png')).convert('RGB')).astype(np.float64)
g_nos = np.array(Image.open(os.path.join(D, 'g256_noseal.png')).convert('RGB')).astype(np.float64)
G2 = np.array(Image.open(os.path.join(D, 'G2_1_512.png')).convert('RGB'))

# ---- G2b: JP seal as a multiply layer on the generated paper, shifted clear of the lettering
er = np.array(Image.open((os.environ['TGAA_WORK'] + r'\pics\redraw\medical\work\erased.png')).convert('RGB')).astype(np.float64)
y0, y1, x0, x1 = 252, 320, 408, 490            # texture coords around the JP seal
P = np.zeros((H, W, 3))
for y in range(y0, y1):
    P[y, x0:x1] = np.mean([er[y, 398:408].mean(0), er[y, 486:496].mean(0)], axis=0)   # paper per row each side of the seal
t = np.ones((H, W, 3))
t[y0:y1, x0:x1] = np.clip(er[y0:y1, x0:x1] / P[y0:y1, x0:x1], 0, 1.05)
dev = (1 - t).max(-1)
t_eff = np.where(dev[..., None] > 0.03, np.minimum(t, 1), 1.0)
DX, DY = 0, 0
t_sh = np.ones_like(t_eff)
t_sh[y0 + DY:y1 + DY, x0 + DX:x1 + DX] = t_eff[y0:y1, x0:x1]
seal_alpha = (1 - t_sh).max(-1) > 0.03
G2b = G2.copy().astype(np.float64)
base = G2b[0:358, 256:512].copy()
base[:, :] = g_nos                                           # generated paper without its seal
cov = base * t_sh[0:358, 256:512]
G2b[0:358, 256:512] = cov
G2b = np.clip(np.round(G2b), 0, 255).astype(np.uint8)
Image.fromarray(G2b).save(os.path.join(D, 'G2b_1_512.png'))
print('G2b JP seal px %d, bbox x %d-%d y %d-%d (texture), shifted +%d,%d' % (seal_alpha.sum(), np.where(seal_alpha.any(0))[0].min(), np.where(seal_alpha.any(0))[0].max(), np.where(seal_alpha.any(1))[0].min(), np.where(seal_alpha.any(1))[0].max(), DX, DY))


def blockany(m):
    return m.reshape(H // 4, 4, W // 4, 4).any(axis=(1, 3)).repeat(4, 0).repeat(4, 1)


E = EA.copy()
E[0:360, 256:512] = True            # the whole generated cover region, rounded up to whole 4x4 blocks
touch = blockany(E)
out = {}
for name, img in (('G2', G2), ('G2b', G2b)):
    rgba = np.dstack([img, np.full((H, W), 255, np.uint8)])
    blob = fixlib.encode(jpblob, rgba, touch)
    d1 = fixlib.decode1(blob); d2 = fixlib.decode2(blob)
    err = np.abs(d1[..., :3].astype(int) - img.astype(int))
    rh = err[0:360, 256:512]
    print('%s: len %d header ok %s dec1 vs dec2 max %d' % (name, len(blob), blob[:20] == jpblob[:20], np.abs(d1.astype(int) - d2.astype(int)).max()))
    print('  right half (rows 0-359) round trip error: max %d mean %.2f ; PSNR-ish rms %.2f' % (rh.max(), rh.mean(), np.sqrt((rh.astype(float) ** 2).mean())))
    print('  left half decodes like medA/RT_medA: %s ; rows 360-511 right half equal JP decode: %s' % (
        bool((d1[:, :256, :3] == RTA[:, :256]).all()), bool((d1[360:, 256:] == jpd[360:, 256:]).all())))
    print('  touched blocks %d of 16384' % (touch.sum() // 16))
    Image.fromarray(d1[..., :3]).save(os.path.join(D, 'RT_%s.png' % name))
    open(os.path.join(D, '%s_item0_03_10_1.tex' % name), 'wb').write(blob)
    out[name] = d1[..., :3]

# ---- collisions and stroke thickness on the decoded result
from scipy import ndimage as ndi
for name in ('G2', 'G2b'):
    d = out[name].astype(int)[0:358, 256:512]
    Lm = d.mean(2)
    red = ((d[:, :, 0] - d[:, :, 1]) > 22) & ((d[:, :, 0] - d[:, :, 2]) > 45)
    red[:, :100] = False; red[:240] = False; red[322:] = False
    red = ndi.binary_opening(red, iterations=1)
    dark = (Lm < 125) & ~red
    dark[:, :24] = False; dark[:, 228:] = False
    rows = {'name row': (250, 276), 'clinic row': (278, 312)}
    dist = ndi.distance_transform_edt(~red)
    for rn, (ya, yb) in rows.items():
        sub = dark[ya:yb]; ys, xs = np.where(sub)
        dd = dist[ya:yb][sub]
        print('%s %s: text x %d-%d, seal red px %d (x %d-%d), min distance text to seal %.1f px' % (
            name, rn, xs.min(), xs.max(), red.sum(), np.where(red.any(0))[0].min(), np.where(red.any(0))[0].max(), dd.min()))
    # thickness: distance-transform ridge, binary at mid-level between local paper and ink
    for zn, (ya, yb) in {'title': (40, 108), 'subline': (134, 165)}.items():
        zone = Lm[ya:yb, 30:230]
        paper = np.median(zone); ink = np.percentile(zone, 1)
        b = zone < (paper + ink) / 2
        dt = ndi.distance_transform_edt(b)
        mx = ndi.maximum_filter(dt, size=3)
        ridge = (dt == mx) & (dt > 0)
        th = 2 * dt[ridge]
        # effective thickness of the thinnest strokes by darkness integral across horizontal hairlines
        cols = []
        for x in range(zone.shape[1]):
            col = (paper - zone[:, x]) / max(paper - ink, 1)
            col = np.clip(col, 0, 1)
            runs = []; run = 0.0
            for v in col:
                if v > 0.08: run += v
                elif run > 0: runs.append(run); run = 0.0
            if run > 0: runs.append(run)
            cols += [r for r in runs if r > 0.3]
        print('%s %s: paper %.0f ink %.0f ; binary stroke thickness min %.1f px, 5th pct %.1f px, median %.1f px ; vertical darkness-integral thickness 5th pct %.2f px, min %.2f px' % (
            name, zn, paper, ink, th.min(), np.percentile(th, 5), np.median(th), np.percentile(cols, 5), min(cols)))
np.save(os.path.join(D, 'seal_alpha.npy'), seal_alpha)
