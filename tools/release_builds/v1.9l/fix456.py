# -*- coding: utf-8 -*-
"""456: title_panel (ETC1A4 256x128). The four diamond ornaments of the JP atlas (two top right, two bottom left)
were erased in the shipped atlas. Restore them by copying the JP 4x4 blocks byte for byte (no re-encode) into
the shipped file, after checking every one of those blocks is empty (alpha 0) in the shipped atlas, so nothing
of ours ('D L C', 'Extras') is touched."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2

IID = 456
jpb = raw('JP', IID); shb = raw('SH', IID)
jp = decode(jpb); sh = decode(shb)
W, H = 256, 128
# diamond components in JP: compact blobs in the two corner zones
zones = [(207, 0, 256, 24), (1, 92, 64, 123)]   # JP alpha components: the top-right pair (one blob) and the two bottom-left diamonds
blkmask = np.zeros((H // 4, W // 4), bool)
for x0, y0, x1, y1 in zones:
    a = jp[y0:y1, x0:x1, 3] > 0
    ys, xs = np.nonzero(a)
    bx0, by0, bx1, by1 = xs.min() + x0, ys.min() + y0, xs.max() + x0, ys.max() + y0
    print('JP diamonds bbox', bx0, by0, bx1, by1, '; shipped alpha max there', int(sh[by0:by1 + 1, bx0:bx1 + 1, 3].max()))
    blkmask[by0 // 4:by1 // 4 + 1, bx0 // 4:bx1 // 4 + 1] = True
# safety: shipped must be empty in every chosen block, and JP must have nothing else there
for by, bx in zip(*np.nonzero(blkmask)):
    assert sh[by * 4:by * 4 + 4, bx * 4:bx * 4 + 4, 3].max() == 0, (bx, by)
out = bytearray(shb); p = 20; n = 0
for ty in range(0, H, 8):
    for tx in range(0, W, 8):
        for oy, ox in ((0, 0), (0, 4), (4, 0), (4, 4)):
            if blkmask[(ty + oy) // 4, (tx + ox) // 4]:
                out[p:p + 16] = jpb[p:p + 16]; n += 1
            p += 16
out = bytes(out)
open(os.path.join(OUT, '456_new.tex'), 'wb').write(out)
new = decode(out)
save_png(new, os.path.join(OUT, '456_new.png'))
pm = np.repeat(np.repeat(blkmask, 4, 0), 4, 1)
print('blocks copied from JP', n, '; restored pixels == JP:', bool((new[pm] == jp[pm]).all()), '; rest == shipped:', bool((new[~pm] == sh[~pm]).all()))
d2 = second_decode(out)
print('second decoder max diff', int(np.abs(d2.astype(int) - new.astype(int)).max()), 'sha', sha(out))
sheets(IID, jp, sh, new, alpha=True, scale=3)
