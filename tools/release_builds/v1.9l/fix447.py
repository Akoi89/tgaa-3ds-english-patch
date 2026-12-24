# -*- coding: utf-8 -*-
"""447: chr303_rArm. Capcom's English writing is the JP writing plus one final glyph, with the whole word moved
~11 px left to make room (the brown edge band leaves no space after the JP last glyph). So: erase the JP
writing from the JP skin with LaMa (thin ink mask), then lay Capcom's word (coverage = darkness against the
local skin of PC chr303_rarm_eng, large median) in the JP ink colour. Only the word's blocks re-encoded."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 447
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
pcf = pc_rgba(pc_raw('archive/BB/chr303_eng.arc', 'BB/obj/chr/chr303/model/chr303_rarm_eng_BM_NOMIP.tex'))[..., :3].astype(np.float32)
pc = cv2.resize(pcf, (256, 256), interpolation=cv2.INTER_AREA)
J = jp[..., :3].astype(np.float32)

def ink(img):
    L = img.mean(-1)
    bg = cv2.medianBlur(np.clip(L, 0, 255).astype(np.uint8), 15).astype(np.float32)
    return bg - L, bg
dj, bgj = ink(J); dp, bgp = ink(pc)
Y0, Y1 = 40, 140
mj = (dj > 35); mj[:Y0] = 0; mj[Y1:] = 0
mp = (dp > 35); mp[:Y0] = 0; mp[Y1:] = 0
ys, xs = np.nonzero(mj); print('JP ink bbox', xs.min(), ys.min(), xs.max(), ys.max())
yp, xp = np.nonzero(mp); print('PC ink bbox', xp.min(), yp.min(), xp.max(), yp.max())
kj = np.percentile(dj[mj], 90); kp = np.percentile(dp[mp], 90)
inkc = J[mj & (dj > kj * 0.8)].mean(0)
print('stroke depth JP %.0f PC %.0f; JP ink colour %s' % (kj, kp, inkc.round()))
import lama_inpaint
core = (dj > 20); core[:Y0] = 0; core[Y1:] = 0; core[:, :xs.min() - 3] = 0; core[:, xs.max() + 3:] = 0
core &= cv2.dilate(mj.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
em = cv2.dilate(core.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0     # grown so stroke halos go too
er = lama_inpaint.inpaint(jp[..., :3].copy(), em.astype(np.uint8), (xs.min() - 3, Y0, xs.max() + 3, Y1), scale=4)
save_png(np.dstack([er, np.full((256, 256), 255, np.uint8)]), os.path.join(OUT, '_w', '447_erased.png'))
J = er.astype(np.float32)
a = np.clip(dp / kp, 0, 1); a[~(cv2.dilate(mp.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)] = 0
a[a < 0.12] = 0
print('erase mask px', int(em.sum()))
# coverage -> composite: skin * (1-a) + ink * a, skin = JP pixel there
new = jp.copy()
new[..., :3] = np.clip(np.round(J * (1 - a[..., None]) + inkc * a[..., None]), 0, 255).astype(np.uint8)
touch = block_touch(np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
r = finish(IID, new, jpb, touch)
print('blocks touched', int(touch.sum() // 16), 'sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched pixels identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(108, 64, 256, 140), scale=4)
