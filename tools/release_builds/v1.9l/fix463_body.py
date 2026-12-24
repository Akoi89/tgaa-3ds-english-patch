# -*- coding: utf-8 -*-
"""463 option B: re-flow the baked body paragraph so no line reaches Sholmes' coat.
Uses the art's OWN rendered words (no font substitution): erase the body with LaMa on a glyph mask (maroon ink
only, so the coat outlines are not part of the mask), take each word as ink coverage against the erased
background, and re-lay the words greedily against a per-line right limit (the coat edge minus a margin).
At the original size the paragraph needs 7 lines, so the options differ only in how 7 lines fit:
  B1: original size, line pitch tightened to fit the same vertical span;
  B2: words scaled to 92 %, original pitch scaled the same, block centred in the same span."""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t2lib import *
import cv2
import lama_inpaint
from fix463 import ART, title_on, to_tex

W_ = os.path.join(OUT, '_w')
art = Image.open(ART).convert('RGB')
A = np.asarray(art).astype(np.float32)
H, W = A.shape[:2]
BANDS = [(575, 641), (703, 783), (828, 910), (955, 1035), (1081, 1162), (1206, 1271)]
TOP, BOT = 560, 1290
INK = np.array([53, 17, 14], np.float32)
# glyph mask: maroon ink (red well above green), dark
r, g, b = A[..., 0], A[..., 1], A[..., 2]
L = A.mean(-1)
ink = (L < 130) & (r - g > 14) & (g - b < 16)          # maroon ink: g ~ b; the ochre coat has g >> b
reg = np.zeros((H, W), bool)
LINE_END = [1416, 1203, 1505, 1402, 1328, 1322]       # measured off the art: last maroon column of each line, +15 px
for (y0, y1), xe in zip(BANDS, LINE_END):
    reg[y0 - 14:y1 + 12, 150:xe] = True
ink &= reg
core = ink.copy()
core[:, 1440:] &= ((r - g) > 25)[:, 1440:]      # over the coat: brown outline (r-g ~20) is not ink
mask = (cv2.dilate(core.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0) & reg     # grown so the soft edges go too
cache = os.path.join(W_, '463_body_erased.png')
if os.path.exists(cache):
    er = np.asarray(Image.open(cache).convert('RGB'))
else:
    er = lama_inpaint.inpaint(np.asarray(art).copy(), mask.astype(np.uint8), (150, TOP, 1560, BOT), scale=1)
    # the 'g' of 'young' lies over the coat: redo that part with the model seeing only the coat side
    cream = np.abs(A - np.array([209, 192, 153], np.float32)).sum(-1) < 110
    m2 = (cv2.dilate(core.astype(np.uint8), np.ones((7, 7), np.uint8)) > 0) |          ((cv2.dilate(core.astype(np.uint8), np.ones((21, 21), np.uint8)) > 0) & cream)   # glyph plus its cream halo only
    m2 = cv2.dilate(m2.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    m2[:, :1430] = False; m2[:780] = False; m2[960:] = False
    if m2.any():
        er = lama_inpaint.inpaint(er, m2.astype(np.uint8), (1430, 780, 1560, 960), scale=2, clip=(1425, 700, 1800, 1060))
    Image.fromarray(er).save(cache)
E = er.astype(np.float32)
# coverage: projection of (bg - pixel) on (bg - ink)
v = E - INK
cov = np.clip(((E - A) * v).sum(-1) / np.maximum((v * v).sum(-1), 1), 0, 1)
cov[~mask] = 0
coatside = np.zeros((H, W), bool); coatside[:, 1440:] = True
cov[coatside & ~(cv2.dilate(core.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0)] = 0   # over the coat only the glyph and its antialiased rim count (not the brown coat outline)
print('mask px', int(mask.sum()))
# words per line: column gaps in coverage
words = []   # (line, x0, x1, y0, y1)
for li, (y0, y1) in enumerate(BANDS):
    cy0, cy1 = y0 - 14, y1 + 12
    col = (cov[cy0:cy1] > 0.25).any(0)
    xs = np.nonzero(col)[0]
    runs = []; s = xs[0]; p = xs[0]
    for x in xs[1:]:
        if x - p > 16:
            runs.append((s, p + 1)); s = x
        p = x
    runs.append((s, p + 1))
    for x0, x1 in runs:
        words.append((li, x0, x1, cy0, cy1))
    print('line', li, len(runs), 'words; x', runs[0][0], '..', runs[-1][1])
# coat edge per art row: first column right of x 1180 that is not parchment and not text
par = np.median(E[600:1250, 200:900].reshape(-1, 3), 0)
diff = np.abs(E - par).sum(-1) > 110
def coat_edge(y0, y1):
    """right limit per text row, from the art: the original line ends that are clear of the art (1401 row 1,
    1387 row 4) and the coat / pipe silhouette measured by eye on the 2912 px art; a 40 px gap is added below."""
    y = (y0 + y1) / 2
    return 1445 if y < 1000 else (1430 if y < 1120 else 1390)
LEFT = words[0][1]
SPACE = int(np.median([words[i + 1][1] - words[i][2] for i in range(len(words) - 1) if words[i + 1][0] == words[i][0]]))
print('space px', SPACE, 'left', LEFT)


def layout(scale, pitch, top):
    """greedy wrap; returns list of lines of word indices and their baselines, limit from coat edge per line"""
    lines = []; cur = []; x = LEFT; li = 0
    hgt = int((BANDS[0][1] - BANDS[0][0] + 26) * scale)
    for wi, (l, x0, x1, y0, y1) in enumerate(words):
        w = int((x1 - x0) * scale)
        ytop = int(top + li * pitch)
        lim = coat_edge(ytop, ytop + hgt) - 40
        nx = x + (int(SPACE * scale) if cur else 0)
        if cur and nx + w > lim:
            lines.append(cur); cur = []; li += 1; x = LEFT; nx = LEFT
        cur.append((wi, nx)); x = nx + w
    lines.append(cur)
    return lines


def render(scale, pitch, top, tag):
    lines = layout(scale, pitch, top)
    out = E.copy()
    for li, ln in enumerate(lines):
        for wi, nx in ln:
            l, x0, x1, y0, y1 = words[wi]
            c = cov[y0:y1, x0:x1]
            if scale != 1:
                c = cv2.resize(c, (int((x1 - x0) * scale), int((y1 - y0) * scale)), interpolation=cv2.INTER_AREA)
            # each source line's band top -> this line's top, keeping the word's own vertical offset in its band
            ty = int(top + li * pitch + (y0 - (BANDS[l][0] - 14)) * scale)
            h, w = c.shape
            o = out[ty:ty + h, nx:nx + w]
            out[ty:ty + h, nx:nx + w] = o * (1 - c[..., None]) + INK * c[..., None]
    img = Image.fromarray(np.clip(np.round(out), 0, 255).astype(np.uint8))
    print(tag, 'scale', scale, 'pitch', pitch, 'lines', len(lines), 'last line bottom', int(top + (len(lines) - 1) * pitch + (BANDS[0][1] - BANDS[0][0] + 26) * scale))
    return img, len(lines)


if __name__ == '__main__':
    pitch0 = (BANDS[-1][0] - BANDS[0][0]) / 5.0
    top0 = BANDS[0][0] - 14
    jpb = raw('JP', 463); jp = decode(jpb); sh = decode(raw('SH', 463))
    span = (BANDS[-1][0] - 14) - top0
    b1, n1 = render(1.0, span / 6.0, top0, 'B1')
    sc = 0.92
    b2, n2 = render(sc, pitch0 * sc, top0 + (span - pitch0 * sc * 6) / 2, 'B2')
    panels = []
    for im in (b1, b2):
        t, _, _ = title_on(im, 'The British Empire', 0.462)
        panels.append(to_tex(t, jp))
    t, _, _ = title_on(art, 'The British Empire', 0.462)
    a = to_tex(t, jp)
    save_png(panels[0], os.path.join(W_, '463_B1.png')); save_png(panels[1], os.path.join(W_, '463_B2.png'))
    sheet(os.path.join(OUT, '463_options_body.png'), [sh, a, panels[0], panels[1]],
          ['shipped', 'A: title refit, body as supplied', 'B1: 7 lines, tighter pitch', 'B2: 6 lines, words at 92%'],
          crop=(24, 8, 424, 248), scale=2)
