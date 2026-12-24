# -*- coding: utf-8 -*-
"""Id 187 (=189): examination record 'NAME JOHN WATSON' -> 'JOHN WILSON'.
Ink is moved, not drawn: ink = LaMa clean plate - original (per channel), cut on a thin residual mask.
- A T (x 392..409) erased with LaMa on a thin glyph mask (paper is textured); S O N (x>=410, over the seal) untouched.
- W: untouched. I at x 395, L stem at 400, foot to 407.
- I: the card's own H right stem (cols 362..364), 1:1.
- L: the same stem + the card's own J top bar (cols 346..352, rows 265..267) as the foot, 1:1.
Run with the CUDA venv python (LaMa)."""
import sys, json
import numpy as np
from scipy import ndimage as ndi
from lib import *

cur_t = open(OUT + r'\src\187_cur.tex', 'rb').read()
a = decode(cur_t)
rgb = a[..., :3].copy()
L = rgb.astype(np.float64).mean(-1)
r = ndi.median_filter(L, size=9) - L

# scratch plate of the whole line left of the seal (to measure ink)
LINE = (340, 262, 424, 282)
m = np.zeros(L.shape, bool)
x0, y0, x1, y1 = LINE
m[y0:y1, x0:x1] = r[y0:y1, x0:x1] > 2
lab, n = ndi.label(m)
for k, s in enumerate(ndi.sum(m, lab, range(1, n + 1)), 1):
    if s < 3:
        m[lab == k] = False
mfull = ndi.binary_dilation(m, np.ones((5, 5), bool))
mfull[:, 424:] = False                      # scratch plate hides the whole line left of the seal (S O N too) so LaMa invents no strokes; output keeps x>=410 original
mfull[:, :340] = False
plate = lama_run('187', rgb, mfull, (340, 262, 424, 282))
ink = plate.astype(np.float64) - rgb.astype(np.float64)       # >0 where ink darkens
thin = ndi.binary_dilation(r > 3, np.ones((3, 3), bool))


def glyph(xs, ys, drop=()):
    g = np.zeros_like(ink)
    sl = (slice(ys[0], ys[1]), slice(xs[0], xs[1]))
    g[sl] = ink[sl] * thin[sl][..., None]
    for (yy, xx) in drop:
        g[yy, xx] = 0
    return np.clip(g, 0, None)


def shift(g, dx, dy):
    return np.roll(np.roll(g, dy, 0), dx, 1)


Wg = glyph((381, 392), (263, 281))
Ig = glyph((362, 366), (264, 280), drop=[(y, 362) for y in range(271, 278)] + [(y, 361) for y in range(271, 278)])
Ig[:, :363] = 0                                             # stem only, no crossbar
Fg = glyph((345, 353), (265, 268))
layers = [shift(Ig, 32, 0), shift(Ig, 37, 0), shift(Fg, 55, 10)]
D = np.max(np.stack(layers), 0)

# output plate: erase only W A T
mout = mfull.copy(); mout[:, :392] = False; mout[:, 410:] = False
out = rgb.copy()
out[mout] = plate[mout]
res = np.clip(out.astype(np.float64) - D, 0, 255).round().astype(np.uint8)
new = np.dstack([res, a[..., 3]])
np.save(OUT + r'\tmp\187_mout.npy', mout)
tex = encode_like(new, cur_t)
newd = decode(tex)                     # ETC1: PNG = exactly what the game shows after encoding? keep the drawn one
jp = load(OUT + r'\src\187_jp.png')
mm = finish(187, jp, a, new, tex, (330, 255, 456, 290),
            extra=dict(erased_px=int(mout.sum()), note='AT erased LaMa; W kept; I/L from H stem + J bar, 1:1'))
# 189 = same bytes
assert open(OUT + r'\src\189_cur.tex', 'rb').read() == cur_t
m9 = finish(189, jp, a, new, tex, (330, 255, 456, 290), extra=dict(note='identical to 187'))
json.dump({'187': mm, '189': m9}, open(OUT + r'\m187_metrics.json', 'w'), indent=1, default=float)
print(mm)
mk = a.copy(); mk[mout] = (255, 0, 255, 255)
zoom_sheet([a, mk, new, newd], ['shipped', 'erase mask', 'new', 'new re-decoded'], (370, 258, 430, 284), OUT + r'\tmp\187_dbg.png', scale=10)
