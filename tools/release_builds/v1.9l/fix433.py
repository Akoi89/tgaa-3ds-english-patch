# -*- coding: utf-8 -*-
"""433: crt_start_effect (A8 mask 512x512, inherited). The block is a flat field (alpha 240, as in the JP mask,
which has no zero texel inside its block) with the stamp shapes raised to 255. The 'Witness' piece sits in a
hard rectangular hole: one alpha-0 component (x 54..296, y 165..216, 3,036 px: two side slabs and a 1 px line).
Fill exactly that component with the field value 240; nothing else changes. Whether the court-start flash
samples that rectangle is a rig question, but a notch-free field is correct either way."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 433
jpb = raw('JP', IID); shb = raw('SH', IID); jp = decode(jpb); sh = decode(shb)
a = sh[..., 3]
z = (a == 0); z[317:] = False; z[:, 386:] = False; z[:, :2] = False
n, lab, st, _ = cv2.connectedComponentsWithStats(z.astype(np.uint8))
k = [i for i in range(1, n) if st[i, 0] == 54 and st[i, 1] == 165]
assert len(k) == 1, st
hole = lab == k[0]
print('hole px', int(hole.sum()), 'bbox', st[k[0]][:4])
new = sh.copy(); new[hole, 3] = 240
r = finish(IID, new, shb)
print('sha', r['sha'], '|', r['second'])
print('changed px', int((new != sh).any(-1).sum()))
g = lambda im: np.dstack([im[..., 3]] * 3 + [np.full(im.shape[:2], 255, np.uint8)])
sheet(os.path.join(OUT, '433_cmp.png'), [g(sh), g(r['decoded'])], ['shipped (mask)', 'new (mask)'], crop=(0, 0, 400, 320), scale=2)
sheet(os.path.join(OUT, '433_cmp_jp.png'), [g(jp)], ['JP (mask, 256 px)'], scale=2)
