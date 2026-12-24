# -*- coding: utf-8 -*-
"""Fit Merriweather single-glyph renders to the fan's own capitals (cut 1:1 by fanglyphs.py), to letter the missing
capitals S (line 2) and I (line 4). Modes: hinted 1x (PIL/FreeType, integer position) and 8x supersampled
(outline coverage, 1/8 px phase). Score = mean |alpha diff| (4-bit floor) on the glyph box +-1 px, best shift.
usage: capfit.py search | capfit.py show size wght wdth opsz ss"""
import sys, json, itertools
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lib import *

FONT = ROOT + r'\_gaps\v19m\fonts\Merriweather.ttf'
G = json.load(open(OUT + r'\tmp\fanglyphs.json'))
CAPS = [g for g in G if g['char'] in ('H', 'M', 'E', 'D', 'F', 'T')]
_fc = {}


def fnt(size, w, wd, op):
    k = (size, w, wd, op)
    if k not in _fc:
        f = ImageFont.truetype(FONT, size); f.set_variation_by_axes([w, wd, op]); _fc[k] = f
    return _fc[k]


def q4(a):
    return np.floor(a * 255 / 16 + 1e-9) * 17 / 255


def render_char(c, size, w, wd, op, ss, fx=0.0, fy=0.0, pad=4):
    f = fnt(size * ss, w, wd, op)
    asc = int(size * 1.3) + pad
    Wc, Hc = int(size * 1.6) + 2 * pad, asc + int(size * 0.5) + pad
    im = Image.new('L', (Wc * ss, Hc * ss), 0)
    ImageDraw.Draw(im).text(((pad + fx) * ss, (asc + fy) * ss), c, font=f, fill=255, anchor='ls')
    a = np.asarray(im).astype(float) / 255
    if ss > 1:
        a = a.reshape(Hc, ss, Wc, ss).mean((1, 3))
    return a, pad, asc          # pen origin at (pad, asc)


def gerr(g, size, w, wd, op, ss):
    T = np.pad(np.array(g['alpha']) / 255.0, 1)
    H, W = T.shape
    best = (9, None)
    for fx, fy in ([(0, 0)] if ss == 1 else [(i / 8, j / 4) for i in range(8) for j in range(4)]):
        R, px, asc = render_char(g['char'], size, w, wd, op, ss, fx, fy)
        ys, xs = np.nonzero(R > 0.02)
        if not len(ys):
            continue
        # align: target glyph baseline row = g['base'] - g['y0'] + 1 in T; render baseline = asc
        by = asc - (g['base'] - g['y0'] + 1)
        for dx in range(xs.min() - 3, xs.min() + 2):
            for dy in (-1, 0, 1):
                y0 = by + dy
                if y0 < 0 or dx < 0:
                    continue
                S = R[y0:y0 + H, dx:dx + W]
                if S.shape != T.shape:
                    continue
                e = np.abs(q4(S) - T).mean()
                if e < best[0]:
                    best = (e, (fx, fy, dx, dy))
    return best


if __name__ == '__main__':
    if sys.argv[1] == 'search':
        ss = int(sys.argv[2])
        res = []
        sizes = np.arange(11.5, 13.51, 0.25)
        for size, w, wd, op in itertools.product(sizes, range(450, 801, 50), (94, 100, 106, 112), (18, 24)):
            es = [gerr(g, float(size), w, wd, op, ss)[0] for g in CAPS]
            res.append((round(float(np.mean(es)), 4), float(size), w, wd, op, ss))
        res.sort()
        for r in res[:10]:
            print(r)
        json.dump(res[:30], open(OUT + r'\tmp\capfit_%d.json' % ss, 'w'))
    if sys.argv[1] == 'show':
        size, w, wd, op, ss = float(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6])
        tiles = []
        for g in CAPS:
            e, (fx, fy, dx, dy) = gerr(g, size, w, wd, op, ss)
            T = np.pad(np.array(g['alpha']) / 255.0, 1); H, W = T.shape
            R, px, asc = render_char(g['char'], size, w, wd, op, ss, fx, fy)
            S = q4(R[asc - (g['base'] - g['y0'] + 1) + dy:][:H, dx:dx + W])
            tiles.append(np.vstack([T, np.full((1, W), .3), S]))
            tiles.append(np.full((tiles[-1].shape[0], 2), .3))
            print(g['char'], g['line'][:6], 'err %.3f' % e, (fx, fy))
        for c in 'SI':
            R, px, asc = render_char(c, size, w, wd, op, ss, 0, 0)
            ys, xs = np.nonzero(R > 0.02)
            S = q4(R[ys.min() - 1:ys.max() + 2, xs.min() - 1:xs.max() + 2])
            Hh = tiles[0].shape[0]
            S = np.pad(S, ((0, max(0, Hh - S.shape[0])), (0, 0)))[:Hh]
            tiles += [S, np.full((Hh, 2), .3)]
        Hh = max(t.shape[0] for t in tiles)
        im = np.hstack([np.pad(t, ((0, Hh - t.shape[0]), (0, 0))) for t in tiles])
        Image.fromarray((im * 255).astype(np.uint8)).resize((im.shape[1] * 10, im.shape[0] * 10), Image.NEAREST).save(OUT + r'\tmp\capfit_show.png')
