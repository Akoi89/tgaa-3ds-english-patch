# -*- coding: utf-8 -*-
"""Crossbar edits on a static copy of Bahnschrift SemiBold SemiCondensed, and the measurements
used to choose them.

  make_variant(name, t=dict(L, R, B, shift), e=dict(B)) -> fonts/<name>.ttf
      t: crossbar left edge L, right edge R, bottom B (top stays at the x-height, 1038); the whole
         glyph (stem, foot, bar) moves right by `shift` units first. Advance width is never changed,
         so line wrapping cannot change. hmtx lsb is kept equal to xMin (FreeType places the outline
         by xMin - lsb).
      e: crossbar bottom B (was 430; the bar is 430..603).
  glyph_alpha(fontfile, ch, px, xfrac, bfrac) -> alpha of one glyph drawn like typeset.render
      (4x supersampled, LANCZOS down), at a sub-pixel pen x and baseline fraction.
  t_stats(fontfile, px) -> arm/crossbar numbers over the 16 x/baseline phases.

    python fontlab.py        prints the measurement table for the current font and the variants
"""
import os
import re
import io
import json
import itertools

import numpy as np
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, 'fonts')
STATIC = os.path.join(FONTS, 'bahn_sbsc_static.ttf')
XH = 1038


def make_variant(name, t=None, e=None):
    f = TTFont(STATIC)
    glyf, hmtx = f['glyf'], f['hmtx']
    if t:
        g = glyf['t']
        sh = t.get('shift', 0)
        c = g.coordinates
        for i in range(len(c)):
            c[i] = (c[i][0] + sh, c[i][1])
        # contour 1 = crossbar rectangle, points 12..15: (47,832) (47,1038) (521,1038) (521,832)
        L, R, B = t.get('L', 47 + sh), t.get('R', 521 + sh), t.get('B', 832)
        c[12] = (L, B); c[13] = (L, XH); c[14] = (R, XH); c[15] = (R, B)
        g.recalcBounds(glyf)
        hmtx['t'] = (hmtx['t'][0], g.xMin)
    if e:
        g = glyf['e']
        c = g.coordinates
        B = e['B']
        # bar bottom: points 11 (852,430) and 12 (267,430)
        c[11] = (c[11][0], B); c[12] = (c[12][0], B)
        g.recalcBounds(glyf)
        hmtx['e'] = (hmtx['e'][0], g.xMin)
    p = os.path.join(FONTS, name + '.ttf')
    f.save(p)
    return p


def glyph_alpha(fontfile, text, px, xfrac=0.0, bfrac=0.0, S=4):
    f = ImageFont.truetype(fontfile[0], px * S)
    if fontfile[1]:
        f.set_variation_by_name(fontfile[1])
    asc = f.getmetrics()[0]
    W, Hh = (int(f.getlength(text)) // S + 6) * S, (px * 2 + 4) * S
    im = Image.new('L', (W, Hh), 0)
    base = (px + 2) * S + bfrac * S               # baseline in 4x space
    ImageDraw.Draw(im).text((2 * S + xfrac * S, base - asc), text, font=f, fill=255)
    return np.asarray(im.resize((W // S, Hh // S), Image.LANCZOS)).astype(float) / 255.0, px + 2


def t_stats(fontfile, px):
    """Left arm, right arm, crossbar row, foot, over 4 x-phases x 4 baseline phases (quarter px)."""
    res = []
    for xf, bf in itertools.product((0, .25, .5, .75), (0, .25, .5, .75)):
        a, brow = glyph_alpha(fontfile, 't', px, xf, bf)
        # stem columns: dark in the middle of the glyph height (between bar and foot)
        mid = a[brow - int(round(px * 0.25))]
        stem = np.where(mid > 0.5)[0]
        if not len(stem):
            stem = np.array([int(np.argmax(mid))])
        s0, s1 = stem.min(), stem.max()
        # crossbar rows: rows around the x-height
        xh = brow - px * XH / 2048.0 - bf
        rows = [r for r in range(int(xh) - 1, int(xh) + 3)]
        barrows = a[rows]
        left = barrows[:, :s0].max() if s0 > 0 else 0.0
        right = barrows[:, s1 + 1:].max() if s1 + 1 < a.shape[1] else 0.0
        barpeak = barrows[:, s0:s1 + 1].mean(1).max()
        # how much ink the bar rows carry outside the stem (sum over the arms, strongest row)
        armsum = (barrows[:, :s0].sum(1) + barrows[:, s1 + 1:].sum(1)).max()
        res.append((left, right, barpeak, armsum))
    r = np.array(res)
    return dict(left_min=r[:, 0].min(), left_mean=r[:, 0].mean(), right_mean=r[:, 1].mean(),
                armsum_min=r[:, 3].min(), armsum_mean=r[:, 3].mean())


def neighbour_gaps(fontfile_path, corpus):
    """Smallest horizontal gap (font units) between a preceding letter's ink and t's ink, over
    every letter pair X+'t' in the commentary."""
    f = TTFont(fontfile_path)
    glyf, hmtx, cmap = f['glyf'], f['hmtx'], f.getBestCmap()
    t_lsb = glyf['t'].xMin
    pairs = {}
    for m in re.finditer(r'(.)t', corpus):
        ch = m.group(1)
        if ord(ch) in cmap:
            gname = cmap[ord(ch)]
            g = glyf[gname]
            if g.numberOfContours == 0:
                continue
            rsb = hmtx[gname][0] - g.xMax
            pairs[ch] = rsb + t_lsb
    worst = sorted(pairs.items(), key=lambda kv: kv[1])[:3]
    t_rsb = hmtx['t'][0] - glyf['t'].xMax
    after = {}
    for m in re.finditer(r't(.)', corpus):
        ch = m.group(1)
        if ord(ch) in cmap and glyf[cmap[ord(ch)]].numberOfContours:
            after[ch] = t_rsb + glyf[cmap[ord(ch)]].xMin
    return worst, sorted(after.items(), key=lambda kv: kv[1])[:3]


def corpus():
    return '\n'.join(json.loads(l)['en'] for l in io.open(os.path.join(os.path.dirname(HERE), 'translations.jsonl'), encoding='utf-8') if l.strip())


if __name__ == '__main__':
    VAR = (os.path.join(r'C:\Windows\Fonts', 'bahnschrift.ttf'), b'SemiBold SemiCondensed')
    cands = {'A_var': VAR, 'A_static': (STATIC, None)}
    grid = [dict(L=150 + sh - al, R=379 + sh + ar, B=B, shift=sh) for sh in (40, 60) for al in (143, 170, 200) for ar in (142, 170) for B in (832, 780, 740)]
    for g in grid:
        nm = 'tv_L%d_R%d_B%d_s%d' % (g['L'], g['R'], g['B'], g['shift'])
        cands[nm] = (make_variant(nm, t=g), None)
    txt = corpus()
    print('%-28s %s' % ('font', '  '.join('%2dpx leftmin/leftmean/right/armsum_min' % p for p in (10, 11, 12))), ' worst X+t gaps (units)')
    for nm, ff in cands.items():
        row = []
        for px in (10, 11, 12):
            s = t_stats(ff, px)
            row.append('%.2f/%.2f/%.2f/%.2f' % (s['left_min'], s['left_mean'], s['right_mean'], s['armsum_min']))
        gaps = neighbour_gaps(ff[0] if ff[1] is None else STATIC, txt)
        print('%-28s %s  %s' % (nm, '   '.join('%-28s' % r for r in row), gaps))
