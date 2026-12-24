# -*- coding: utf-8 -*-
"""304: Madame Tusspells card evidence picture (RGB8 128x128). The shipped picture is Capcom's PC framing (a
216/256 square with a light rim, i.e. 108/128) where every 3DS evidence picture uses an 80 px square at
x,y 24..103 on the cream page colour (223). Rebuild from the JP picture: keep its cream border, and fill the
80 px square with Capcom's English square (PC item3_07_01_eng, square x,y 20..235) reduced to 80 px and
tone-mapped per channel to the JP square (linear fit, square interior)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 304
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
P = pc_rgba(pc_raw('UI/2_doc/20_evi_BB/tex/item3_07_01_BM_NOMIP_eng.tex'))[..., :3].astype(np.float32)
sq = cv2.resize(P[20:236, 20:236], (80, 80), interpolation=cv2.INTER_AREA)
J = jp[..., :3].astype(np.float32)
js = J[24:104, 24:104]
# fit on the square's background (pixels away from the card in both): use the outer 8 px ring of the square
ring = np.zeros((80, 80), bool); ring[:8] = ring[-8:] = True; ring[:, :8] = ring[:, -8:] = True
out = np.empty_like(sq)
for c in range(3):
    A = np.stack([sq[..., c][ring], np.ones(ring.sum())], 1)
    k, *_ = np.linalg.lstsq(A, js[..., c][ring], rcond=None)
    out[..., c] = sq[..., c] * k[0] + k[1]
    print('ch', c, 'fit', k.round(3), 'ring MAE %.2f' % np.abs(out[..., c][ring] - js[..., c][ring]).mean())
new = jp.copy()
new[24:104, 24:104, :3] = np.clip(np.round(out), 0, 255).astype(np.uint8)
r = finish(IID, new, jpb)
print('sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('border identical to JP:', bool((np.delete(np.delete(new, np.s_[24:104], 0), np.s_[24:104], 1) == np.delete(np.delete(jp, np.s_[24:104], 0), np.s_[24:104], 1)).all()))
sheets(IID, jp, sh, r['decoded'], alpha=False, scale=4)
