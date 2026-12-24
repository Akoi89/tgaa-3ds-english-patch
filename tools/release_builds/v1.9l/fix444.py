# -*- coding: utf-8 -*-
"""444: chr151_hand. Only the newspaper changes (Capcom's English London News page from PC chr151_hand_eng).
Paste the PC page into the JP texture only on the paper footprint; tone it to the JP sepia: luminance matched
at the ink and paper levels of the JP page (5th / 95th percentile), colour = the JP page's mean colour at that
luminance (binned). Everything else (lace, skin, mask, gold) stays JP; only paper blocks are re-encoded."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 444
jpb = raw('JP', IID); shb = raw('SH', IID)
jp = decode(jpb); sh = decode(shb)
pc = cv2.resize(pc_rgba(pc_raw('archive/BB/chr151_eng.arc', 'BB/obj/chr/chr151/model/chr151_hand_eng_BM_NOMIP.tex'))[..., :3]
                .astype(np.float32), (512, 512), interpolation=cv2.INTER_AREA)
J = jp[..., :3].astype(np.float32)
RX0, RY0, RX1, RY1 = 104, 28, 268, 252
skin = np.median(J[RY0:RY0 + 4, RX0:RX1].reshape(-1, 3), 0)
pskin = np.median(pc[RY0:RY0 + 4, RX0:RX1].reshape(-1, 3), 0)
print('skin JP', skin, 'PC', pskin)
reg = np.zeros((512, 512), bool); reg[RY0:RY1, RX0:RX1] = True
pj = (np.abs(J - skin).max(-1) > 14) & reg
pp = (np.abs(pc - pskin).max(-1) > 14) & reg
# footprint: the bounding rows/cols of the paper in either version (the page is a rectangle)
def rect(m):
    ys, xs = np.nonzero(m)
    # robust: rows/cols with > 30% paper
    rows = np.nonzero(m[:, RX0:RX1].mean(1) > 0.3)[0]; cols = np.nonzero(m[RY0:RY1].mean(0) > 0.3)[0]
    return cols.min(), rows.min(), cols.max() + 1, rows.max() + 1
rj = rp = (int(os.environ.get('PX0', 112)), 34, 262, 246)   # measured from row/col luminance profiles (JP and PC agree)
print('paper rect JP', rj, 'PC', rp)
x0, y0, x1, y1 = min(rj[0], rp[0]), min(rj[1], rp[1]), max(rj[2], rp[2]), max(rj[3], rp[3])
foot = np.zeros((512, 512), np.float32); foot[y0:y1, x0:x1] = 1
inner = np.zeros((512, 512), bool); inner[rj[1] + 2:rj[3] - 2, rj[0] + 2:rj[2] - 2] = True
innp = np.zeros((512, 512), bool); innp[rp[1] + 2:rp[3] - 2, rp[0] + 2:rp[2] - 2] = True
Lj = J.mean(-1); Lp = pc.mean(-1)
a5, a95 = np.percentile(Lp[innp], [5, 95]); b5, b95 = np.percentile(Lj[inner], [5, 95])
print('PC L p5/p95', a5, a95, 'JP', b5, b95)
Lm = np.clip((Lp - a5) / (a95 - a5) * (b95 - b5) + b5, 0, 255)
# JP colour as a function of luminance (binned means, interpolated)
bins = np.arange(0, 257, 8)
idx = np.digitize(Lj[inner], bins) - 1
cen, cols = [], []
for i in range(len(bins) - 1):
    s = idx == i
    if s.sum() >= 20:
        cen.append(Lj[inner][s].mean()); cols.append(J[inner][s].mean(0))
cen = np.array(cen); cols = np.array(cols)
ratio = cols / cen[:, None]                     # chroma as a ratio to luminance
rgb = np.stack([np.interp(Lm, cen, ratio[:, c]) * Lm for c in range(3)], -1)
# outside the paper (PC rect edge strip that is skin in the PC) keep JP
new = jp.copy().astype(np.float32)
pcpaper = np.zeros((512, 512), bool); pcpaper[rp[1]:rp[3], rp[0]:rp[2]] = True
w = pcpaper.astype(np.float32)
new[..., :3] = J * (1 - w[..., None]) + rgb * w[..., None]
# JP paper pixels outside the PC page (JP page slightly larger): fill with the JP skin colour sampled beside them
extra = foot.astype(bool) & ~pcpaper
new[extra, :3] = skin
new = np.clip(np.round(new), 0, 255).astype(np.uint8)
touch = block_touch(np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
r = finish(IID, new, jpb, touch)
print('rects JP', rj, 'PC', rp, 'extra px', int(extra.sum()))
print('blocks touched', int(touch.sum() // 16), 'sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched pixels identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(96, 20, 276, 256), scale=3)
sheet(os.path.join(OUT, '%d_cmp_full.png' % IID), [jp, sh, r['decoded']], ['JP', 'shipped', 'new'], scale=1)
