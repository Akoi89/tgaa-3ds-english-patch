# -*- coding: utf-8 -*-
"""449: Ep1 3D newspaper. Capcom's English page (PC item1_02_01_eng) is its Japanese page (_0) with the ad title
renamed (ラ・グワントス -> ラ・カルネバル) AND a darker baked shading over the whole page (that shading is the
blotching the shipped port carried). Take only the renamed title: remove the PC shading field (ratio eng/_0
measured on paper pixels), find the pixels where the de-shaded eng differs from _0 inside the ad, map them into
the JP 3DS tone with a per-channel fit (PC _0 -> JP) on the ad, paste into the JP texture, re-encode only
those blocks with the brute-force search encoder."""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 449
ARC = 'archive/BB/evi3d_1_02_01_eng.arc'
pe = pc_rgba(pc_raw(ARC, 'BB/item/item1_02_01/model/item1_02_01_eng_BM_NOMIP.tex'))[..., :3].astype(np.float32)
p0 = pc_rgba(pc_raw(ARC, 'BB/item/item1_02_01/model/item1_02_01_0_BM_NOMIP.tex'))[..., :3].astype(np.float32)
jpb = raw('JP', IID); shb = raw('SH', IID)
jp = decode(jpb); sh = decode(shb)
AD = (325, 248, 395, 345)          # the bull ad box, 512 coords (title column inside it)
S = 2
ax0, ay0, ax1, ay1 = [v * S for v in AD]

le, l0 = pe.mean(-1), p0.mean(-1)
paper = (le > np.percentile(le, 40)) & (l0 > np.percentile(l0, 40))
w = paper.astype(np.float32)
sig = 10
num = cv2.GaussianBlur(np.where(paper, le / np.maximum(l0, 1), 0).astype(np.float32), (0, 0), sig)
den = cv2.GaussianBlur(w, (0, 0), sig)
shade = num / np.maximum(den, 1e-3)                   # eng / _0 brightness ratio field
ped = pe / np.maximum(shade[..., None], 0.2)          # eng with the extra shading removed
dd = np.abs(ped.mean(-1) - l0)
sub = np.zeros_like(dd, bool); sub[ay0:ay1, ax0:ax1] = True
chg = (dd > 45) & sub
# keep components of real size (glyph strokes), drop grain specks
n, lab, st, _ = cv2.connectedComponentsWithStats(chg.astype(np.uint8))
keep = np.zeros_like(chg)
for i in range(1, n):
    if st[i, 4] >= 6:
        keep |= lab == i
ys, xs = np.nonzero(keep)
print('changed px (1024)', int(keep.sum()), 'bbox', xs.min(), ys.min(), xs.max(), ys.max())
# title column rectangle = bbox of the change, padded 3 px at 1024
rx0, ry0, rx1, ry1 = xs.min() - 3, ys.min() - 3, xs.max() + 4, ys.max() + 4
R = (rx0 // S, ry0 // S, (rx1 + 1) // S + 1, (ry1 + 1) // S + 1)
print('512 paste rect', R)

MIX = float(os.environ.get('MIX', '0'))
def down(a):
    ar = cv2.resize(a, (512, 512), interpolation=cv2.INTER_AREA)
    mn = cv2.erode(a, np.ones((2, 2), np.uint8))[::2, ::2]
    return ar * (1 - MIX) + mn * MIX
ped5, p05 = down(ped), down(p0)
J = jp[..., :3].astype(np.float32)
nb = np.zeros((512, 512), bool); nb[AD[1]:R[1] - 1, R[0] - 4:R[2] + 4] = True   # the unchanged 'ra' + header of the same column: same ink, same paper
coef = []
for c in range(3):
    A = np.stack([p05[..., c][nb], np.ones(nb.sum())], 1)
    k, *_ = np.linalg.lstsq(A, J[..., c][nb], rcond=None)
    coef.append(k)
chk = np.stack([p05[..., c] * coef[c][0] + coef[c][1] for c in range(3)], -1)
print('fit', [[round(float(a), 3) for a in k] for k in coef], 'residual MAE on ad', round(float(np.abs(chk - J)[nb].mean()), 2))
# the PC downscale is softer than Capcom's own 3DS reduction, so a linear map leaves the ink grey: use a
# per-channel quantile map learned on the unchanged top of the same column (same ink, same paper)
qs = np.linspace(0, 100, 41)
mapped = np.stack([np.interp(ped5[..., c], np.percentile(p05[..., c][nb], qs), np.percentile(J[..., c][nb], qs))
                   for c in range(3)], -1)
chk2 = np.stack([np.interp(p05[..., c], np.percentile(p05[..., c][nb], qs), np.percentile(J[..., c][nb], qs))
                 for c in range(3)], -1)
print('quantile map residual MAE on column top', round(float(np.abs(chk2 - J)[nb].mean()), 2))
# ink mass check on the shared glyph 'ra' (y 255-272): JP vs the same glyph through this pipeline
ra = (slice(255, 273), slice(374, 389))
Lp = np.median(J.mean(-1)[nb])
mj = np.clip(Lp - J.mean(-1)[ra], 0, None).sum(); mm = np.clip(Lp - chk2.mean(-1)[ra], 0, None).sum()
INK = float(os.environ.get('INK', '1'))
print('ink mass ra: JP %.0f pipeline %.0f ratio %.2f; INK gain %.2f' % (mj, mm, mj / mm, INK))
if INK != 1:
    Lm = mapped.mean(-1, keepdims=True)
    dark = np.clip(Lp - Lm, 0, None)
    mapped = mapped - (INK - 1) * dark * (mapped / np.maximum(Lm, 1))
# paste weight: 1 inside the rect, 1 px linear ramp outside
m = np.zeros((512, 512), np.float32); m[R[1]:R[3], R[0]:R[2]] = 1
soft = np.maximum(m, cv2.blur(m, (3, 3)) * 0.5)
new = jp.copy().astype(np.float32)
new[..., :3] = J * (1 - soft[..., None]) + mapped * soft[..., None]
new = np.clip(np.round(new), 0, 255).astype(np.uint8)
touch = block_touch(soft > 0)
r = finish(IID, new, jpb, touch)
print('blocks touched', int(touch.sum() // 16), 'sha', r['sha'], 'psnr dec.py %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched pixels identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(310, 236, 410, 356), scale=4)
sheet(os.path.join(OUT, '%d_cmp_full.png' % IID), [jp, sh, r['decoded']], ['JP', 'shipped', 'new'], scale=1)
json.dump(dict(rect=[int(v) for v in R], sha=r['sha'], psnr=list(r['psnr_png']), second=r['second'],
               blocks=int(touch.sum() // 16)), open(os.path.join(OUT, '_w', '%d.json' % IID), 'w'), default=float)
