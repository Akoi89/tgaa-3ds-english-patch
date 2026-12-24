# -*- coding: utf-8 -*-
"""302: Investigate menu labels (dtc_index_sub, RGBA8 128x128). JP style measured: 1 px glyph strokes in cream
(241,235,178), a 1 px near-black outline (7,14,26) with softer diagonal corners (alpha ~70-120). The inherited
English labels use the same 1 px pixel strokes but a 2 px pure black outline and a paler fill (255,242,206), so
they read heavier. Keep the English stroke shapes exactly (no font change), re-colour the strokes to the JP
cream and rebuild the outline the JP way (4-neighbour ring opaque, diagonal-only ring at alpha 110)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 302
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
FILL = np.array([241, 235, 178], np.float32); EDGE = np.array([7, 14, 26], np.float32)
R = (0, 66, 120, 125)
x0, y0, x1, y1 = R
reg = sh[y0:y1, x0:x1].astype(np.float32)
L = reg[..., :3].mean(-1)
c = np.clip(L / 234.0, 0, 1) * (reg[..., 3] > 128)          # stroke coverage (strokes are 234 on black)
core = (c > 0.5).astype(np.uint8)
cross = cv2.dilate(core, np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]], np.uint8))
box = cv2.dilate(core, np.ones((3, 3), np.uint8))
a = np.where(cross > 0, 255, np.where(box > 0, 110, 0)).astype(np.float32)
a = np.maximum(a, c * 255)
rgb = EDGE[None, None] * (1 - c[..., None]) + FILL[None, None] * c[..., None]
new = sh.copy()
blk = np.zeros_like(reg); blk[..., :3] = rgb; blk[..., 3] = a
# transparent texels keep the shipped rgb
t = a == 0
blk[t] = reg[t]
new[y0:y1, x0:x1] = np.clip(np.round(blk), 0, 255).astype(np.uint8)
r = finish(IID, new, jpb)
print('sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('outside label rect identical to shipped:', bool((np.delete(new, np.s_[y0:y1], 0) == np.delete(sh, np.s_[y0:y1], 0)).all()))
sheets(IID, jp, sh, r['decoded'], alpha=True, crop=(0, 60, 128, 128), scale=6)
