# -*- coding: utf-8 -*-
"""443: Episode 5 opening card (opTitle4, RGBA8 512x512). JP: top half = an OPAQUE black card, lower half = the
gold caption 最終章 / 成歩堂龍ノ介の覺悟 plus a blurred glow copy. Episodes 1-4 (fan, inherited): card art kept,
caption slot emptied (their English title is on the card art). Shipped ep5 (ours, v1.6 port) took Capcom's PC
mask as alpha over the 3DS plate rgb: the top card became TRANSPARENT with BLACK handwriting (invisible over a
dark screen) and the caption is thin handwriting in gold. Capcom's PC strokes are WHITE (G=255).
Options rendered for the decision (needs the opening seen on screen):
  A: JP opaque black card + Capcom's handwriting in white on it; caption slot = Capcom's handwriting in the JP
     caption gold with Capcom's own blurred glow (Capcom PC layout, 3DS plate kept)
  B: as A but the caption slot emptied, like the fan's episode 1-4 cards (title only on the card)
Writes 443_optA.tex / 443_optB.tex; 443_new.tex = A."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 443
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
P = pc_rgba(pc_raw('archive/BB/UI_opdemo04_eng.arc', 'UI/2_doc/26_op_BB/4/tex/opTitle4_BM_NOMIP_HQ_eng.tex')).astype(np.float32)
m = cv2.resize(P[..., 1] * P[..., 3] / (255.0 * 255.0), (512, 512), interpolation=cv2.INTER_AREA)
J = jp.astype(np.float32)
cap = jp[256:, :, :]
gold = np.median(cap[cap[..., 3] > 240][:, :3], 0).astype(np.float32)
print('JP caption gold', gold)
top = np.zeros((512, 512), bool); top[:256] = True
A = J.copy()
A[top, :3] = J[top, :3] * (1 - m[top][:, None]) + 255 * m[top][:, None]
A[~top, :3] = gold
A[~top, 3] = np.clip(m[~top] * 255, 0, 255)
B = A.copy(); B[~top, 3] = 0; B[~top, :3] = J[~top, :3]
A = np.clip(np.round(A), 0, 255).astype(np.uint8); B = np.clip(np.round(B), 0, 255).astype(np.uint8)
r = finish(IID, A, jpb)
bb = encode(B, jpb); open(os.path.join(OUT, '443_optB.tex'), 'wb').write(bb)
open(os.path.join(OUT, '443_optA.tex'), 'wb').write(r['blob'])
print('A sha', r['sha'], '|', r['second'])
print('B sha', sha(bb), 'round trip', bool((decode(bb) == B).all()), bool((second_decode(bb) == B).all()))
sheet(os.path.join(OUT, '443_options.png'), [jp, sh, A, B], ['JP', 'shipped', 'A: card + caption', 'B: card only'], bg=(0, 0, 0), scale=1)
sheet(os.path.join(OUT, '443_options_zoom.png'), [jp, sh, A], ['JP', 'shipped', 'A'], bg=(0, 0, 0), crop=(100, 80, 420, 360), scale=2)
sheets(IID, jp, sh, A, alpha=True, scale=1)
