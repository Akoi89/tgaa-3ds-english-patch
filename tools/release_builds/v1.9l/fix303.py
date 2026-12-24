# -*- coding: utf-8 -*-
"""303: dtc_move_01 map labels (ETC1A4 256x256). The JP labels are 1 px pixel glyphs drawn in alpha only on a
constant gold colour plane (179,163,80): 新 in x 243..254, y 66..76 (11 rows), 現在地 in x 228..254, y 84..91
(8 rows), both right-aligned at x 254. The inherited English '?' and 'You' were soft antialiased type that ETC1
smudged. Re-draw the same words as hand-made 1 px pixel glyphs at the JP sizes and positions, alpha only,
on the JP gold, built on the JP texture (the shipped file differs from JP elsewhere only on alpha-0 texels)."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *

IID = 303
jpb = raw('JP', IID); jp = decode(jpb); sh = decode(raw('SH', IID))
GOLD = np.array([179, 163, 80], np.uint8)
Q = ['.#####.',
     '#.....#',
     '#.....#',
     '......#',
     '.....#.',
     '....#..',
     '...#...',
     '...#...',
     '.......',
     '...#...',
     '...#...']
Y = ['#.....#', '#.....#', '.#...#.', '..#.#..', '...#...', '...#...', '...#...', '...#...']
O = ['.....', '.....', '.###.', '#...#', '#...#', '#...#', '#...#', '.###.']
U = ['.....', '.....', '#...#', '#...#', '#...#', '#...#', '#..##', '.##.#']


def stamp(img, glyph, x0, y0):
    for j, row in enumerate(glyph):
        for i, ch in enumerate(row):
            if ch == '#':
                img[y0 + j, x0 + i, 3] = 255
                img[y0 + j, x0 + i, :3] = GOLD


new = jp.copy()
R = (226, 64, 256, 93)                              # the JP glyph area (both labels), alpha cleared
new[R[1]:R[3], R[0]:R[2], 3] = 0
stamp(new, Q, 254 - 7 + 1, 66)                      # '?' right edge at 254, rows 66..76 like 新
word = [(Y, 7), (O, 5), (U, 5)]
w = sum(g[1] for g in word) + 2
x = 254 - w + 1
for g, gw in word:
    stamp(new, g, x, 84); x += gw + 1
touch = block_touch(np.abs(new.astype(int) - jp.astype(int)).max(-1) > 0)
r = finish(IID, new, jpb, touch)
print('blocks', int(touch.sum() // 16), 'sha', r['sha'], 'psnr %.1f max %d' % r['psnr_png'], '|', r['second'])
print('untouched identical to JP:', bool((r['decoded'][~touch] == jp[~touch]).all()))
sheets(IID, jp, sh, r['decoded'], alpha=True, crop=(214, 60, 256, 96), scale=10)
