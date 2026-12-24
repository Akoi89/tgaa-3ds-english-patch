# -*- coding: utf-8 -*-
"""451: place1201 p1201_11 (wax figure robe). Capcom's English changes only the letter on the robe, P -> S
(PC p1201_11_BM_NOMIP_eng); the padlock is unchanged there. Erase the JP 'P' from the JP robe with LaMa (glyph
mask grown), lay Capcom's 'S' (coverage = darkness against the local robe in the PC page) in the JP letter's
ink colour. Padlock and everything else stay JP; only the letter's blocks re-encoded."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2
import lama_inpaint

IID = 451
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
pcf = pc_rgba(pc_raw('archive/BB/place1201_eng.arc', 'BB/place/p1201/p1201_11_BM_NOMIP_eng.tex'))[..., :3].astype(np.float32)
pc = cv2.resize(pcf, (256, 256), interpolation=cv2.INTER_AREA)
J = jp[..., :3].astype(np.float32)
BX0, BY0, BX1, BY1 = 110, 79, 130, 104      # letter box (below the collar, left of the fold line at x 130); PC is aligned at exactly 2x (template match 0.989, shift 0)


def ink(img):
    L = img.mean(-1)
    bg = cv2.medianBlur(np.clip(L, 0, 255).astype(np.uint8), 15).astype(np.float32)
    return bg - L


box = np.zeros((256, 256), bool); box[BY0:BY1, BX0:BX1] = True
dj = ink(J); dp = ink(pc)
mj = (J.mean(-1) < 42) & box; mp = (pc.mean(-1) < 42) & box   # letter ink is L~30 on robe L 45-60
# largest components only (the letter), not fabric folds
def letter(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    if n < 2:
        return m
    k = 1 + np.argsort(st[1:, 4])[::-1]
    out = np.zeros_like(m)
    for i in k[:3]:
        if st[i, 4] >= 8:
            out |= lab == i
    return out
lj, lp = letter(mj), letter(mp)
for nm, m in (('JP P', lj), ('PC S', lp)):
    ys, xs = np.nonzero(m); print(nm, 'bbox', xs.min(), ys.min(), xs.max(), ys.max(), 'px', int(m.sum()))
kj = np.percentile(dj[lj], 85); kp = np.percentile(dp[lp], 85)
inkc = J[lj & (dj > kj * 0.8)].mean(0)
print('stroke depth JP %.0f PC %.0f; JP ink colour %s' % (kj, kp, inkc.round()))
em = cv2.dilate(lj.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
er = lama_inpaint.inpaint(jp[..., :3].copy(), em.astype(np.uint8), (BX0, BY0, BX1, BY1), scale=4)
save_png(np.dstack([er, np.full((256, 256), 255, np.uint8)]), os.path.join(OUT, '_w', '451_erased.png'))
# coverage measured on the PC page at full res: robe level = 80th pct of the box, ink level = 3rd pct
PL = pcf.mean(-1); pb = PL[2 * BY0:2 * BY1, 2 * BX0:2 * BX1]
bgL, inkL = np.percentile(pb, 80), np.percentile(pb, 3)
cov = np.clip((bgL - PL) / (bgL - inkL), 0, 1)
cov = np.clip((cov - 0.2) / 0.65, 0, 1)                  # robe texture below 20% is fabric, not ink
cov5 = cv2.resize(cov, (256, 256), interpolation=cv2.INTER_AREA)
a = np.zeros((256, 256), np.float32)
lpd = cv2.dilate(lp.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
a[lpd] = cov5[lpd]
inkc = J[lj].min(0) * 0.5 + J[lj].mean(0) * 0.5
print('PC robe %.0f ink %.0f; ink colour %s' % (bgL, inkL, inkc.round()))
new = jp.copy()
new[..., :3] = np.clip(np.round(er.astype(np.float32) * (1 - a[..., None]) + inkc * a[..., None]), 0, 255).astype(np.uint8)
touch = block_touch(np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
r = finish(IID, new, jpb, touch)
print('blocks touched', int(touch.sum() // 16), 'sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched pixels identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(88, 56, 160, 120), scale=6)
sheet(os.path.join(OUT, '451_cmp_full.png'), [jp, sh, r['decoded']], ['JP', 'shipped', 'new'], scale=2)
