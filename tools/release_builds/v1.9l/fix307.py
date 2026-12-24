# -*- coding: utf-8 -*-
"""307 / 308: EVENT2_17_01 map (RGB8 512x256) and its _big twin (1024x512). The shipped page is Capcom's English
map (PC ..._eng is a BC7 sepia MASK, luminance = G*A, exactly 4x / 2x) re-coloured with a flat ramp, so the
paper went greener and the brown corner vignette was lost; its lettering is clean. Capcom's map is a redraw
(NCC 0.77 against the JP page at the exact 4x alignment), so pasting only the labels into the JP page would
splice two drawings. Instead re-grade the shipped page to the JP tone: its luminance quantile-mapped to the JP
luminance, coloured with the JP page's own local colour field (JP rgb / JP luminance, blurred sigma 10 on
paper pixels: carries the vignette), red marks (boxes, X) kept as shipped.
    python fix307.py 307|308"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = int(sys.argv[1])
PCM = {307: 'UI/2_doc/22_evtcut_BB/tex/EVENT2_17_01_BM_NOMIP_HQ_eng.tex',
       308: 'UI/2_doc/22_evtcut_BB/tex/EVENT2_17_01_big_BM_NOMIP_HQ_eng.tex'}[IID]
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
H, W = jp.shape[:2]
J = jp[..., :3].astype(np.float32); LJ = J.mean(-1)
S = sh[..., :3].astype(np.float32); LS = S.mean(-1)
redS = (S[..., 0] - S[..., 1] > 40) & (S[..., 0] > 100)
redJ = (J[..., 0] - J[..., 1] > 45) & (J[..., 0] > 100)
rz = cv2.dilate((redS | redJ).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
qs = np.linspace(0.5, 99.5, 60)
sel = ~rz
sel[:, W * 449 // 512:] = False
Lm = np.interp(LS, np.percentile(LS[sel], qs), np.percentile(LJ[sel], qs))
w = (sel & (LJ > np.percentile(LJ[sel], 30))).astype(np.float32)
sg = 10 * W / 512
chroma = np.stack([cv2.GaussianBlur(J[..., c] * w, (0, 0), sg) for c in range(3)], -1) / np.maximum(
    cv2.GaussianBlur(LJ * w, (0, 0), sg), 1)[..., None]
cand = np.clip(Lm[..., None] * chroma, 0, 255)
redsoft = cv2.GaussianBlur(redS.astype(np.float32), (0, 0), 0.7); redsoft[redS] = 1
out = cand * (1 - redsoft[..., None]) + S * redsoft[..., None]
new = sh.copy()
MX = W * 449 // 512                                     # the map; columns right of it stay as shipped (= JP)
new[:, :MX, :3] = np.clip(np.round(out[:, :MX]), 0, 255).astype(np.uint8)
print('right of map identical JP/shipped:', bool((sh[:, MX:] == jp[:, MX:]).all()))
for nm, (y0, y1, x0, x1) in {'TL': (0, 20, 0, 20), 'TR': (0, 20, 420, 449), 'BL': (236, 256, 0, 20), 'mid': (110, 130, 200, 240)}.items():
    k = W // 512
    sl = (slice(y0 * k, y1 * k), slice(x0 * k, x1 * k))
    print(nm, 'JP', J[sl].reshape(-1, 3).mean(0).round(0), 'shipped', S[sl].reshape(-1, 3).mean(0).round(0), 'new', out[sl].reshape(-1, 3).mean(0).round(0))
r = finish(IID, new, jpb)
print('sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
s = 2 if IID == 307 else 1
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(0, 0, W * 449 // 512, H), scale=s)
