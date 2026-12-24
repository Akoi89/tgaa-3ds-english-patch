# -*- coding: utf-8 -*-
"""452: place1201 p1201_60, second texture of the robe figure. The review read it as 'P unchanged, toggles
lost'; the PC English page (p1201_60_BM_NOMIP_eng) shows the robe letter changed P -> S here too, so the
shipped picture both lost the JP toggles AND kept the Japanese-edition P. Built from the JP texture (toggles and
everything else stay JP). The letter sits on the robe's darkest shadow, so a glyph-mask erase would repaint the
shadow; instead the letter patch is ported from Capcom's page (aligned at exactly 2x, template match 0.983,
shift 0), tone-mapped per channel to the JP pixels in a ring around the patch, feathered 3 px."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 452
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
pcf = pc_rgba(pc_raw('archive/BB/place1201_eng.arc', 'BB/place/p1201/p1201_60_BM_NOMIP_eng.tex'))[..., :3].astype(np.float32)
pc = cv2.resize(pcf, (256, 256), interpolation=cv2.INTER_AREA)
J = jp[..., :3].astype(np.float32)
PX0, PY0, PX1, PY1 = int(os.environ.get('PX0', 88)), 114, 112, 149     # letter patch
m = np.zeros((256, 256), np.float32); m[PY0:PY1, PX0:PX1] = 1
soft = cv2.GaussianBlur(m, (0, 0), 1.5); soft = np.maximum(soft, m * 0) ; soft[PY0 + 2:PY1 - 2, PX0 + 2:PX1 - 2] = 1
ring = np.zeros((256, 256), bool); ring[PY0 - 8:PY1 + 8, PX0 - 8:PX1 + 8] = True; ring &= soft < 0.01
qs = np.linspace(0, 100, 21)
mapped = np.stack([np.interp(pc[..., c], np.percentile(pc[..., c][ring], qs), np.percentile(J[..., c][ring], qs))
                   for c in range(3)], -1)
chk = np.abs(mapped - J)[ring].mean()
print('ring MAE after tone map %.1f (ring px %d)' % (chk, ring.sum()))
new = jp.copy()
new[..., :3] = np.clip(np.round(J * (1 - soft[..., None]) + mapped * soft[..., None]), 0, 255).astype(np.uint8)
touch = block_touch(np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
r = finish(IID, new, jpb, touch)
print('blocks touched', int(touch.sum() // 16), 'sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched pixels identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=False, crop=(0, 60, 128, 170), scale=4)
