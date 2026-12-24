# -*- coding: utf-8 -*-
"""Id 234: TGAA1 DLC design page aoc02_design_04 (RGB8, lossless). The shipped English block was typeset by
dlc_picturebook/typeset.py render() with fonts/B_t.ttf (Bahnschrift SemiBold SemiCondensed, t fixed), 11 px,
lhf 1.22, box (155,179,420,244) (t_fix_20260927/applied_work/aoc02_design_04.json). Here:
1. re-render that exact block, check it reproduces the shipped pixels (on plain paper), and remove it;
2. render the same words, same font, size and line height, from x = 175.
At x >= 175 the two-paragraph text needs 6 lines (78 px); raised to keep the bottom margin it would start at
row 166, over the two sketches' skirts (art down to row 175 at x 210..258 and 308..356). As one paragraph the same
words wrap to 5 lines (widest 239 px), so the block keeps its rows 179..244. <id>_alt6_* shows the 6-line version."""
import os, sys, io, json
import numpy as np
from lib import *

PB = ROOT + r'\dlc_picturebook'
sys.path.insert(0, PB)
import typeset as T                                   # read-only import of the shipped renderer

FONT = (PB + r'\t_fix_20260927\fonts\B_t.ttf', b'SemiBold SemiCondensed')
EN = [json.loads(l) for l in io.open(PB + r'\translations.jsonl', encoding='utf-8') if l.strip()]
EN = [d['en'] for d in EN if d['page'] == 'aoc02_design_04'][0]
INK = np.array(T.INK, float)
OLD = (155, 179, 420, 244)
NEW = (175, 179, 420, 244)
paper = np.array([255, 247, 223], float)

cur_t = open(OUT + r'\src\234_cur.tex', 'rb').read()
cur = decode(cur_t); jp = load(OUT + r'\src\234_jp.png')
a = cur[..., :3].astype(float)


def place(al, box):
    m = np.zeros(a.shape[:2]); x0, y0, x1, y1 = box; m[y0:y1, x0:x1] = al
    return m


al_old, lines_old = T.render(EN, OLD, FONT, 11, 1.22)
A = place(al_old, OLD)
pred = paper * (1 - A[..., None]) + INK * A[..., None]
err = np.abs(np.round(pred) - a).max(-1)
t = A > 0
print('old lines:', lines_old)
print('repro (paper under text): max err %.1f, px err>2: %d of %d text px' % (err[t].max(), (err[t] > 2).sum(), t.sum()))
assert err[t].max() <= 2
clean = np.where(t[..., None], paper, a)       # repro holds, so the page under the old text is plain paper
ys, xs = np.nonzero(A > 0.02)
print('old ink bbox', xs.min(), ys.min(), xs.max(), ys.max())

EN1 = EN.replace('\n', ' ')
al_new, lines_new = T.render(EN1, NEW, FONT, 11, 1.22)
assert al_new is not None and len(lines_new) == 5, lines_new
B = place(al_new, NEW)
ys, xs = np.nonzero(B > 0.02)
print('new lines:', lines_new)
print('new ink bbox', xs.min(), ys.min(), xs.max(), ys.max())
new = cur.copy(); new[..., :3] = (clean * (1 - B[..., None]) + INK * B[..., None]).round().clip(0, 255).astype(np.uint8)
art = np.abs(clean - paper).max(-1) > 12
L = xs.min()
left_art = [x for x in range(100, L) if art[ys.min():ys.max() + 1, x].any()]
above = [y for y in range(140, ys.min()) if art[y, xs.min():xs.max() + 1].any()]
print('art left of block (rows %d..%d) max x %d -> gap %d px; art above block max row %d -> gap %d px'
      % (ys.min(), ys.max(), max(left_art), L - max(left_art) - 1, max(above), ys.min() - max(above) - 1))

al6, lines6 = T.render(EN, (175, 166, 420, 244), FONT, 11, 1.22)
assert al6 is not None and len(lines6) == 6
B6 = place(al6, (175, 166, 420, 244))
alt6 = cur.copy(); alt6[..., :3] = (clean * (1 - B6[..., None]) + INK * B6[..., None]).round().clip(0, 255).astype(np.uint8)
save(alt6, OUT + r'\234_alt6_new.png')

tex = encode_like(new, cur_t)
m = finish(234, jp, cur, new, tex, (130, 140, 424, 248),
           extra=dict(lines=lines_new, new_ink_bbox=[int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                      gap_left_art=int(L - max(left_art) - 1), gap_above_art=int(ys.min() - max(above) - 1)))
json.dump(m, open(OUT + r'\m234_metrics.json', 'w'), indent=1, default=float)
zoom_sheet([cur, new, alt6], ['234 shipped', '234 new (5 lines, one paragraph)', '234 ALT 6 lines raised'],
           (130, 140, 424, 248), OUT + r'\234_alt6_zoom.png', scale=3)
print(m)
