# -*- coding: utf-8 -*-
"""455: demo title atlas (title_jpn in title_jpn.arc, RGBA8 512x512). Measured on JP: the glow copy is the logo
silhouette (alpha >= 128) dilated 2 px (ellipse), at +328 rows (IoU 0.966), filled (236,233,208) inside a black
halo: d=1 206, 2 150, 3 113, 4 76, 5 49, 6 30, 7 18, 8 9, 9 5, 10 2, 11 1, 12 1. Rebuild the English glow that
way from the shipped English logo (x < 380; Demo label and star stay), clear the stray dashes left where the JP
subtitle was erased (rows 112..156, x < 380, between logo and copyright) and the old flat glow (rows 329+,
x < 386). The big white '2' sprites stay erased: the English logo carries its own 2, so drawing them would
double it. English logo, Demo, copyright, stars: byte-identical to shipped."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 455
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
PROF = np.array([255, 206, 150, 113, 76, 49, 30, 18, 9, 5, 2, 1, 1, 0], np.float32)
CREAM = np.array([236, 233, 208], np.float32)
OFF, R, XL = 328, 2, 380
zc = np.median(jp[jp[..., 3] == 0][:, :3], 0).astype(np.uint8)
new = sh.copy()
s1 = new[112:157, :XL]; print('stray px cleared (rows 112..156)', int((s1[..., 3] > 0).sum())); s1[:] = np.r_[zc, 0]
s2 = new[329:, :386]; s2[:] = np.r_[zc, 0]
la = sh[:120, :XL, 3].astype(np.float32)
sil = (la >= 128).astype(np.uint8)
k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * R + 1, 2 * R + 1))
sd = cv2.dilate(sil, k)
cre = np.maximum(cv2.dilate(la, k) / 255.0, 0)            # dilated, antialiased fill
dist = cv2.distanceTransform((1 - sd).astype(np.uint8), cv2.DIST_L2, 5)
halo = np.interp(dist, np.arange(len(PROF)), PROF) / 255.0
a_out = cre + halo * (1 - cre)
rgb = CREAM[None, None] * (cre / np.maximum(a_out, 1e-6))[..., None]
g = np.zeros((120, XL, 4), np.float32); g[..., :3] = rgb; g[..., 3] = a_out * 255
blk = new[OFF:OFF + 120, :XL]
m = g[..., 3] > 0.5
blk[m] = np.clip(np.round(g[m]), 0, 255).astype(np.uint8)
gg = new[OFF:OFF + 120, :XL].astype(np.float32)
print('halo d=1..6:', [int(gg[..., 3][np.round(dist) == d].mean()) for d in range(1, 7)], '(JP 206 150 113 76 49 30)')
keep = np.ones((512, 512), bool); keep[112:157, :XL] = False; keep[329:, :386] = False
print('everything else identical to shipped:', bool((new[keep] == sh[keep]).all()))
r = finish(IID, new, jpb)
print('sha', r['sha'], '|', r['second'])
sheets(IID, jp, sh, r['decoded'], alpha=True, scale=1)
