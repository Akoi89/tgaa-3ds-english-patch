# -*- coding: utf-8 -*-
"""v3 flavour lines in the fan's own lettering.
- 'Hold it, Mr Sholmes!' = the fan's line-2 glyphs 1:1 (H o l d i t , M r / o l m e s !) + the fan's 'h' from line 1
  + a Merriweather 'S' (12 px, wght 650, wdth 106, opsz 18, 8x outline coverage; fitted to the fan's capitals T H M H E D F
  by capfit.py) in place of the old 'H'.
- 'I can see nothing.' = the fan's glyphs 1:1 (c n e o t i from line 4, a g h s from line 1, '.' = the fan's '!' dot)
  + a Merriweather 'I' (same calibration).
Spacing: Merriweather pen advances and kerning at 12 px, outline ink extents measured from an 8x render; whole-pixel ink
gap = round(model gap - 0.8), a rule fitted on the fan's own 39 letter pairs (29 exact); line-4 word space +1 px as
the fan's own line-4 space; baseline = the old line's; each line centred in its slot like the old one.
Writes tmp/v3_line2.npy, tmp/v3_line4.npy (alpha 0..255 on the 16-row slot, cols 276..424) and a 8x preview."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from lib import *
import capfit as C

SIZE, WG, WD, OP = 12.0, 650, 106, 18
OFF = -0.8                     # fan ink gap = round(model outline gap + OFF), fitted on the fan's own pairs
G = json.load(open(OUT + r'\tmp\fanglyphs.json'))
X0, X1 = 276, 424
f8 = C.fnt(SIZE * 8, WG, WD, OP)


_ink = {}


def m_bbox(c):
    """outline ink extent (x0, x1) of c in px relative to its pen origin (8x render; Pillow's getbbox spans the
    advance, not the ink, so the ink is measured from pixels)"""
    if c not in _ink:
        if c == ' ':
            _ink[c] = (0.0, 0.0)
        else:
            im = Image.new('L', (60 * 8, 40 * 8), 0)
            ImageDraw.Draw(im).text((10 * 8, 30 * 8), c, font=f8, fill=255, anchor='ls')
            xs = np.nonzero(np.asarray(im).max(0) > 0)[0]
            _ink[c] = ((xs.min() - 80) / 8.0, (xs.max() + 1 - 80) / 8.0)
    return _ink[c]


def m_gap(a, b):
    """model ink gap (px) between glyph a and following glyph b (kerning included)"""
    adv = (f8.getlength(a + b) - f8.getlength(b)) / 8
    return adv + m_bbox(b)[0] - m_bbox(a)[1]


def fan(ch, line):
    for g in G:
        if g['char'] == ch and g['line'] == line:
            return g
    raise KeyError((ch, line))


def fan_all(line):
    return [g for g in G if g['line'] == line]


def ink_lr(g):
    a = np.array(g['alpha'])
    xs = np.nonzero(a.max(0) > 0)[0]
    return g['x0'] + xs.min(), g['x0'] + xs.max() + 1


def fan_offsets(line, text):
    """fan gap - model gap for each adjacent glyph pair in a fan line (spaces folded into the model gap)"""
    gs = fan_all(line); chars = [g['char'] for g in gs]
    out = []
    ti = 0; seq = []
    for g in gs:                       # map glyphs to text positions (multi-char glyphs like 'ry' skipped)
        while text[ti] == ' ':
            ti += 1
        seq.append((g, ti)); ti += len(g['char']) if g['char'] not in ('idot',) else 0
    for (g1, i1), (g2, i2) in zip(seq, seq[1:]):
        if len(g1['char']) > 1 or len(g2['char']) > 1:
            continue
        mid = text[i1:i2 + 1]
        model = (f8.getlength(mid) - f8.getlength(mid[-1])) / 8 + m_bbox(mid[-1])[0] - m_bbox(mid[0])[1]
        fg = ink_lr(g2)[0] - ink_lr(g1)[1]
        out.append((mid, fg, round(model, 2), round(fg - model, 2)))
    return out


def render_glyph(c):
    """8x outline-coverage render, phase chosen to put the ink start on a pixel boundary; returns alpha 0..255, top row
    relative to baseline"""
    best = None
    for fx in [i / 8 for i in range(8)]:
        R, px, asc = C.render_char(c, SIZE, WG, WD, OP, 8, fx, 0)
        ys, xs = np.nonzero(R > 0.02)
        sh = R[:, xs.min():xs.max() + 1]
        edge = R[:, xs.min()].sum()                     # prefer a crisp left stem (most coverage in first column)
        if best is None or edge > best[0]:
            best = (edge, R, asc, xs, ys)
    _, R, asc, xs, ys = best
    a = np.floor(R[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255 / 16 + 1e-9) * 17
    return dict(alpha=a.astype(int), top=int(ys.min() - asc))


def place(canvas, alpha, x, top_row):
    h, w = alpha.shape
    sub = canvas[top_row:top_row + h, x:x + w] / 255.0
    canvas[top_row:top_row + h, x:x + w] = (1 - (1 - sub) * (1 - alpha / 255.0)) * 255


def fan_piece(g, base_new):
    return np.array(g['alpha']), g['y0'] - g['base'] + base_new


def build(items, base, offset, slot, centre, space_off=0.0):
    """items: list of (char, source) with source = ('fan', glyph) | ('render', None) | ('space', None)"""
    pieces = []
    x = 0.0; prev = None; pending_space = ''
    for ch, src in items:
        if src == 'space':
            pending_space += ' '; continue
        if src == 'render':
            r = render_glyph(ch); a = r['alpha']; top = base + 1 + r['top']        # fan 'base' = last ink row = PIL baseline - 1
            lpad = 0
        else:
            a, top = fan_piece(src, base)
            lpad = 0
        xs = np.nonzero(a.max(0) > 0)[0]
        a = a[:, xs.min():xs.max() + 1]
        if prev is not None:
            mid = prev + pending_space + ch
            model = (f8.getlength(mid) - f8.getlength(ch)) / 8 + m_bbox(ch)[0] - m_bbox(prev)[1]
            x = x + int(np.floor(model + offset + (space_off if pending_space else 0.0) + 0.5))   # whole-pixel gaps, like the fan's
        pieces.append((a, x, top, ch))
        x = x + a.shape[1]
        prev = ch; pending_space = ''
    left = 0; right = pieces[-1][1] + pieces[-1][0].shape[1]
    shift = int(np.floor(centre - (left + right) / 2.0 + 0.5))
    can = np.zeros((16 + 8, X1 - X0))
    out = []
    for a, x, top, ch in pieces:
        xi = int(np.floor(x + shift + 0.5)) - X0
        place(can, a, xi, top - slot[1])
        out.append((ch, xi + X0))
    return can[:16], out


if __name__ == '__main__':
    for line, text in (('Hold it, Mr Holmes!', 'Hold it, Mr Holmes!'), ('Deduction Failed', 'Deduction Failed'),
                       ('The game is afoot!', 'The game is afoot!')):
        o = fan_offsets(line, text)
        print(line, 'fan-model gap offsets:', [x[3] for x in o], 'median %.2f' % np.median([x[3] for x in o]))
    # one rule fitted on all 39 fan pairs of lines 1, 2 and 4: fan ink gap = round(model ink gap - 0.8) holds for 29/39
    off2 = off4 = OFF
    L2, L1, L4 = 'Hold it, Mr Holmes!', 'The game is afoot!', 'Deduction Failed'
    l2 = fan_all(L2)
    # line 2: keep the fan's own pixels for 'Hold it, Mr' and 'olmes!' exactly as spaced in the fan line
    can2 = np.zeros((16, X1 - X0))
    slot2 = (280, 440, 424, 456); base2 = 451
    left_part = [g for g in l2 if g['x0'] < 361]
    right_part = [g for g in l2 if g['x0'] > 361]
    S = render_glyph('S'); h = fan('h', L1)
    # positions relative to the fan line: r ... [S][h] o...
    r_g = [g for g in left_part if g['char'] == 'r'][0]
    r_right = ink_lr(r_g)[1]
    xS = r_right + ((f8.getlength('r S') - f8.getlength('S')) / 8 + m_bbox('S')[0] - m_bbox('r')[1]) + off2   # 'r' + space + 'S'
    xS = int(np.floor(xS + 0.5))
    xh = xS + S['alpha'].shape[1] + m_gap('S', 'h') + off2
    xh = int(np.floor(xh + 0.5))
    ha = np.array(h['alpha']); hxs = np.nonzero(ha.max(0) > 0)[0]
    xo = xh + (hxs.max() + 1 - hxs.min()) + m_gap('h', 'o') + off2
    xo = int(np.floor(xo + 0.5))
    o_old = ink_lr(right_part[0])[0]
    dx_right = xo - o_old
    left_ink = ink_lr(left_part[0])[0]; right_ink = ink_lr(right_part[-1])[1] + dx_right
    shift2 = int(np.floor((290 + 413) / 2.0 - (left_ink + right_ink - 1) / 2.0 + 0.5))
    print('line2: S at %d, h at %d, olmes! moved %+d, whole line shifted %+d; ink %d..%d (old 290..413)'
          % (xS, xh, dx_right, shift2, left_ink + shift2, right_ink - 1 + shift2))
    for g in left_part:
        place(can2, np.array(g['alpha']), g['x0'] + shift2 - X0, g['y0'] - 440)
    place(can2, S['alpha'], xS + shift2 - X0, base2 + 1 + S['top'] - 440)
    place(can2, ha[:, hxs.min():hxs.max() + 1], xh + shift2 - X0, h['y0'] - h['base'] + base2 - 440)
    for g in right_part:
        place(can2, np.array(g['alpha']), g['x0'] + dx_right + shift2 - X0, g['y0'] - 440)
    # line 4
    dot = fan('!', L1)
    da = np.array(dot['alpha']); rows = np.nonzero(da.max(1) > 0)[0]
    gaps = [i for i in range(1, len(rows)) if rows[i] - rows[i - 1] > 1]
    dot_alpha = da[rows[gaps[0]]:, :]
    dot_g = dict(alpha=dot_alpha.tolist(), y0=dot['y0'] + rows[gaps[0]], base=dot['base'], x0=dot['x0'], char='.')
    src = {'c': fan('c', L4), 'n': fan('n', L4), 'e': fan('e', L4), 'o': fan('o', L4), 't': fan('t', L4), 'i': fan('i', L4),
           'a': [g for g in fan_all(L1) if g['char'] == 'a'][0], 'g': fan('g', L1), 'h': fan('h', L1), 's': fan('s', L1), '.': dot_g}
    items4 = []
    for ch in 'I can see nothing.':
        items4.append((ch, 'space' if ch == ' ' else ('render' if ch == 'I' else src[ch])))
    # the fan's own word space in line 4 ('n F' = 4 px) needs +1.0 on top of OFF; centre = old ink 286..394 (end-exclusive)
    can4, pos4 = build(items4, 484, off4, (280, 472, 400, 488), 340.0, space_off=1.0)
    ys, xs = np.nonzero(can4 > 0)
    print('line4 ink cols %d..%d rows %d..%d (slot 280..400, 472..488); positions %s' % (xs.min() + X0, xs.max() + X0, ys.min() + 472, ys.max() + 472, pos4))
    np.save(OUT + r'\tmp\v3_line2.npy', can2); np.save(OUT + r'\tmp\v3_line4.npy', can4)
    A = decode(open(OUT + r'\src\30_cur.tex', 'rb').read())[..., 3].astype(float)
    prev = np.vstack([A[424:440, X0:X1], A[440:456, X0:X1], can2, A[456:472, X0:X1], A[472:488, X0:X1], can4])
    Image.fromarray(prev.clip(0, 255).astype(np.uint8)).resize((prev.shape[1] * 6, prev.shape[0] * 6), Image.NEAREST).save(OUT + r'\tmp\v3_lines.png')
