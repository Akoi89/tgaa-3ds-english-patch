# -*- coding: utf-8 -*-
"""417: TGAA2 title logo atlas (title_jpn_01, RGBA8 512x512). Measured on the JP atlas: the lower 'glow' copy is
the logo's own silhouette (alpha >= 128) at exactly +180 rows (IoU 0.969, no dilation), filled (236,233,208),
inside a soft black halo whose alpha falls with distance from the silhouette edge:
d=1 219, 2 170, 3 125, 4 81, 5 49, 6 28, 7 14, 8 6, 9 1. Rebuild the English glow copy the same way from the
shipped English logo (which is clean and stays byte-for-byte), clear the stray JP-shadow remnants below the
logo, keep the 'ENG 1.0.26' stamp pixels as they are."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 417
jpb = raw('JP', IID); jp = decode(jpb); shb = raw('SH', IID); sh = decode(shb)
PROF = np.array([255, 219, 170, 125, 81, 49, 28, 14, 6, 1, 0], np.float32)   # d = 0..10
CREAM = np.array([236, 233, 208], np.float32)
OFF = 180
new = sh.copy()
# transparent texel colour in the JP atlas
z = jp[..., 3] == 0
zc = np.median(jp[z][:, :3], 0).astype(np.uint8)
print('JP transparent rgb', zc)
STAMP = (315, 178, 393, 201)
keep = np.zeros((512, 512), bool); keep[STAMP[1]:STAMP[3], STAMP[0]:STAMP[2]] = True
st = sh[STAMP[1]:STAMP[3], STAMP[0]:STAMP[2]]
ys, xs = np.nonzero(st[..., 3] > 0); print('stamp ink bbox', xs.min() + STAMP[0], ys.min() + STAMP[1], xs.max() + STAMP[0], ys.max() + STAMP[1])
clear = np.zeros((512, 512), bool); clear[166:] = True; clear &= ~keep
new[clear] = np.r_[zc, 0]
la = sh[:166, :, 3].astype(np.float32)                   # English logo alpha (rows 0..165 hold the logo)
sil = (la >= 128).astype(np.uint8)
dist = cv2.distanceTransform((1 - sil).astype(np.uint8), cv2.DIST_L2, 5)
halo = np.interp(dist, np.arange(len(PROF)), PROF) / 255.0
cre = la / 255.0
# composite cream (logo alpha) over the black halo
a_out = cre + halo * (1 - cre)
rgb = (CREAM[None, None] * cre[..., None]) / np.maximum(a_out[..., None], 1e-6)
g = np.zeros((166, 512, 4), np.float32)
g[..., :3] = rgb; g[..., 3] = a_out * 255
gy0 = OFF
blk = new[gy0:gy0 + 166]
m = g[..., 3] > 0.5
assert not (m & keep[gy0:gy0 + 166]).any(), 'glow would touch the stamp'
blk[m] = np.clip(np.round(g[m]), 0, 255).astype(np.uint8)
new[gy0:gy0 + 166] = blk
# measure the rebuilt halo profile the same way as on JP
gg = new[OFF:OFF + 166].astype(np.float32)
for dd in range(1, 10):
    mm = (np.round(dist) == dd)
    print('d=%d alpha %.0f (JP %d)' % (dd, gg[..., 3][mm].mean(), PROF[dd]))
r = finish(IID, new, jpb)
print('sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('logo rows 0..165 identical to shipped:', bool((new[:166] == sh[:166]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=True, crop=(0, 0, 400, 370), scale=2)
