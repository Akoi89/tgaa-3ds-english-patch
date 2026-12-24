# #119 court-start effect mask (8-bit, 512x512, SHIPPED layout; the shipped start_production.gui samples it as
# 348x58 / 134x44 / 260x44 sprites). Only change: the hard-edged value-0 box left round the UK "Witness" glow
# (sprite UK_text01_effect_01, rect 0,160-348,218) is filled with the plate value 240 that every other sprite has.
# Built from the shipped file because the JP 256x256 atlas has a different layout the shipped GUI no longer reads.
import sys, os, json, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image
import fixlib as F
I = 119
S = F.img(I, 'sh')
A = S[..., 3].copy()
box = np.zeros(A.shape, bool); box[160:218, 40:310] = True
notch = box & (A == 0)
plate = int(np.median(A[160:218, 1:348][(A[160:218, 1:348] >= 236) & (A[160:218, 1:348] <= 244)]))
A[notch] = plate
new = np.dstack([np.full_like(A, 255)] * 3 + [A])
sh = F.raw(I, 'sh')
blob = F.encode(sh, new)
d1 = F.decode1(blob); d2 = F.decode2(blob)
open(os.path.join(F.T1, '119_new.tex'), 'wb').write(blob)
Image.fromarray(d1).save(os.path.join(F.T1, '119_new.png'))
show = lambda a: np.dstack([a[..., 3]] * 3 + [np.full(a.shape[:2], 255, np.uint8)])
J = F.img(I, 'jp'); Jb = np.asarray(Image.fromarray(J).resize((512, 512), Image.NEAREST))
F.sheet(os.path.join(F.T1, '119_cmp.png'), [show(Jb), show(S), show(d1)], ['JP (256, shown 2x)', 'shipped', 'new'], 1, box=(0, 0, 400, 330))
F.sheet(os.path.join(F.T1, '119_cmp_zoom.png'), [show(S), show(d1)], ['shipped', 'new'], 3, box=(30, 150, 320, 225))
p2, m2 = F.psnr(d1, d2, vis=False)
r = dict(sha=hashlib.sha256(blob).hexdigest(), filled=int(notch.sum()), plate=plate, psnr_dec2=p2, maxerr_dec2=m2,
         identical_outside=bool((F.decode1(blob)[..., 3][~notch] == S[..., 3][~notch]).all()))
print(r)
json.dump(r, open(os.path.join(F.WK, '119_result.json'), 'w'))
