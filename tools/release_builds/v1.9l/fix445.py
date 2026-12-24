# -*- coding: utf-8 -*-
"""445 + 446: chr230_body (same JP texture in chr230 and chr280 arcs). Only the handwritten name on the tag's
white stripe changes. Erase the JP scrawl with LaMa (thin glyph mask, context clipped to the stripe interior so
the frame lines are not repainted), then lay Capcom's English scrawl (PC chr230_body_eng, ink only, as an
alpha) in the JP ink colour. Strap, button, cloth, stripe frame: JP pixels; only stripe blocks re-encoded."""
import sys, os, shutil
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2
import lama_inpaint

jpb = raw('JP', 445); assert raw('JP', 446) == jpb
sh5 = decode(raw('SH', 445)); sh6 = decode(raw('SH', 446))
jp = decode(jpb)
IID = int(sys.argv[1])
ARC = {445: ('archive/BB/chr230_eng.arc', 'BB/obj/chr/chr230/model/chr230_body_eng_BM_NOMIP.tex'),
       446: ('archive/BB/chr280_eng.arc', 'BB/obj/chr/chr280/model/chr230_body_eng_BM_NOMIP.tex')}[IID]
# Capcom's two PC copies are NOT identical: the scrawl differs slightly (chr230 vs chr280), so each id is
# built from its own PC page.
pcf = pc_rgba(pc_raw(*ARC))[..., :3].astype(np.float32)
pc = cv2.resize(pcf, (512, 512), interpolation=cv2.INTER_AREA)
J = jp[..., :3].astype(np.float32)
SX0, SY0, SX1, SY1 = 143, 460, 224, 480          # stripe interior between the frame lines (measured profiles)
L = J.mean(-1)
gm = np.zeros((512, 512), bool)
gm[SY0:SY1, SX0 + 1:SX1 - 1] = L[SY0:SY1, SX0 + 1:SX1 - 1] < 218
gm = cv2.dilate(gm.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
gm[:, :SX0 + 1] = False; gm[:, SX1 - 1:] = False; gm[:SY0] = False; gm[SY1:] = False
er = lama_inpaint.inpaint(jp[..., :3].copy(), gm.astype(np.uint8), (SX0, SY0, SX1, SY1), scale=4,
                          clip=(SX0 + 1, SY0, SX1 - 1, SY1))
# English ink from the PC page, as coverage
P = pc.mean(-1)
st = P[SY0:SY1, SX0 + 1:SX1 - 1]
bgP = np.median(st[st > 200]); inkP = np.percentile(st, 1)
a = np.zeros((512, 512), np.float32)
a[SY0:SY1, SX0 + 1:SX1 - 1] = np.clip((bgP - st) / (bgP - inkP), 0, 1)
a[a < 0.06] = 0
inkc = J[SY0:SY1, SX0:SX1][L[SY0:SY1, SX0:SX1] < 80].mean(0)
print('PC paper %.0f ink %.0f; JP ink colour %s; glyph mask px %d' % (bgP, inkP, inkc.round(), gm.sum()))
new = jp.copy()
comp_ = er.astype(np.float32) * (1 - a[..., None]) + inkc * a[..., None]
new[..., :3] = np.clip(np.round(comp_), 0, 255).astype(np.uint8)
touch = block_touch(np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
r = finish(IID, new, jpb, touch)
print('blocks touched', int(touch.sum() // 16), 'sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched pixels identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
save_png(np.dstack([er, np.full((512, 512), 255, np.uint8)]), os.path.join(OUT, '_w', '%d_erased.png' % IID))
shp = sh5 if IID == 445 else sh6
sheets(IID, jp, shp, r['decoded'], alpha=False, crop=(0, 316, 260, 512), scale=2)
sheet(os.path.join(OUT, '%d_cmp_tag.png' % IID), [jp, shp, r['decoded']], ['JP', 'shipped', 'new'], crop=(136, 452, 232, 486), scale=6)
