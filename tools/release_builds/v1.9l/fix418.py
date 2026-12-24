# -*- coding: utf-8 -*-
"""418: Episode 5 select card (title_scenario_05, RGB8 512x512, pure black with handwriting). The JP card reads
EPISODE V (rows 79..87, centred x 199.5) over 'The Resolve of Naruhodo Ryunosuke' (rows 118..142, x 53..346).
Ours reads 'Final Chapter' (the wording decision, ALL_WORDING_CHANGES: episode 5 = Final) in Capcom's PC
handwriting, but the heading came out ~6 px and the block 12-14 px low. Re-letter both lines from Capcom's own
high-resolution handwriting (PC opTitle4_eng mask, 2048 px, the same strokes the shipped card used): heading
scaled so its capitals match the JP heading's 9 px, title line scaled to the JP line width, both centred on
x 199.5 at the JP rows; stroke colour = the JP card's stroke colour. Background is pure black (flat), so the
card is rebuilt exactly with no erase."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 418
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
assert jp[..., :3].max(-1)[:70].max() == 0
P = pc_rgba(pc_raw('archive/BB/UI_opdemo04_eng.arc', 'UI/2_doc/26_op_BB/4/tex/opTitle4_BM_NOMIP_HQ_eng.tex')).astype(np.float32)
M = P[..., 1] * P[..., 3] / (255.0 * 255.0)               # stroke coverage, 2048 px
top = M[:1024]
rows = np.nonzero(top.max(1) > 0.2)[0]
bands = []; s = rows[0]; p = rows[0]
for y in rows[1:]:
    if y - p > 20:
        bands.append((s, p + 1)); s = y
    p = y
bands.append((s, p + 1))
print('PC top-panel text bands (2048 px rows):', bands)
(h0, h1), (t0, t1) = bands[0], bands[1]


def crop(y0, y1):
    c = top[y0:y1]
    xs = np.nonzero(c.max(0) > 0.05)[0]
    return c[:, xs.min():xs.max() + 1]


hd, tl = crop(h0, h1), crop(t0, t1)
# capital height of the heading: rows of the 'F' column block (first 6 % of the width)
fcol = hd[:, :max(4, hd.shape[1] // 16)]
fr = np.nonzero(fcol.max(1) > 0.2)[0]
capH = fr.max() - fr.min() + 1
k_h = 9.0 / capH
k_t = (346 - 53 + 1) / tl.shape[1]
print('heading src %s cap %d -> scale %.4f; title src %s -> scale %.4f' % (hd.shape, capH, k_h, tl.shape, k_t))


def scaled(c, k):
    pad = 8
    c = np.pad(c, pad)
    out = cv2.resize(c, (max(1, int(round(c.shape[1] * k))), max(1, int(round(c.shape[0] * k)))), interpolation=cv2.INTER_AREA)
    return out, pad * k


Lj = jp[..., :3].astype(np.float32).max(-1)
col = np.median(jp[Lj > 150][:, :3], 0).astype(np.float32)
ink_j = np.percentile(Lj[Lj > 20], 95)
print('JP stroke colour', col, 'p95 level', ink_j)
cov = np.zeros((512, 512), np.float32)
for c, k, ytop, name in ((hd, k_h, 79, 'heading'), (tl, k_t, 118, 'title')):
    s_, pd = scaled(c, k)
    ys, xs = np.nonzero(s_ > 0.04)
    sy0, sy1, sx0, sx1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    s_ = s_[sy0:sy1, sx0:sx1]
    if name == 'heading':
        # align the CAPITAL top with the JP heading top (row 79)
        oy = ytop
    else:
        oy = ytop
    ox = int(round(199.5 - (s_.shape[1] - 1) / 2))
    cov[oy:oy + s_.shape[0], ox:ox + s_.shape[1]] = np.maximum(cov[oy:oy + s_.shape[0], ox:ox + s_.shape[1]], s_)
    print(name, 'placed rows %d..%d x %d..%d' % (oy, oy + s_.shape[0] - 1, ox, ox + s_.shape[1] - 1))
# match stroke strength to the JP card (its thin strokes peak at the JP colour)
cn = np.clip(cov / np.percentile(cov[cov > 0.05], 97), 0, 1)
new = jp.copy()
new[..., :3] = np.clip(np.round(col[None, None] * cn[..., None]), 0, 255).astype(np.uint8)
r = finish(IID, new, jpb)
print('sha', r['sha'], '|', r['second'])
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(40, 64, 360, 164), scale=3)
