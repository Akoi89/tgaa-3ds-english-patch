# -*- coding: utf-8 -*-
"""Bigger Picture Book text: a slightly bigger box for a larger font.

    python bigger_page.py <page> <x0,y0,x1,y1> [--erase see|lama2] [--maxpx 12] [--panel x0,y0,x1,y1]

Renders one page with its English set in the given TEXT BOX instead of the Japanese box, into
review/bigger_20260924/pages/<page>.png plus a shipped|new comparison. The Japanese is still
erased from the original boxes only (boxes_medium.json is read, never written).

See-through pages (mode overlay): where the text box reaches past Capcom's translucent panel, the
panel is EXTENDED over the art first. The panel is modelled as art*(1-a) + C*a; a and C are fitted
per channel from pixel pairs straddling the panel's own top/left/right edges (2 px each side,
trimmed least squares), so the extension matches that page's panel. The panel rectangle is found
from the page (--panel overrides it). The extended page is written to review/bigger_20260924/orig_ext
and passed to typeset_medium.do_page through spec['orig_path'].
"""
import argparse, io, json, os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import typeset as T
import typeset_medium as M

OUT = os.path.join(HERE, 'review', 'bigger_20260924')
VIS = M.VIS


def panel_rect(a, spec):
    """Capcom's translucent panel around an overlay box: top = erase_top (measured earlier), bottom =
    panel_bottom or the visible edge, left/right = the strongest luminance step within 14 px of the
    box's side, measured on the rows between the panel top and the bottom."""
    L = a.astype(float).mean(-1)
    bx0 = min(b[0] for b in spec['boxes']); bx1 = max(b[2] for b in spec['boxes'])
    top = spec.get('erase_top', min(b[1] for b in spec['boxes']))
    bot = min(spec.get('panel_bottom', VIS[3]), VIS[3])
    # median over rows, so the English/Japanese lines inside do not make their own steps
    prof = np.median(L[top + 1:bot - 1], axis=0)

    def edge(x, side):
        # the panel edge is where the column median steps up (entering the panel) by >= 12;
        # of the candidates within 14 px of the box side take the OUTERMOST, since text inside
        # the panel can make a smaller step further in (aoc00_design_01 picked 223 for 212)
        # within 8 px of the hand-marked box side (wider windows caught steps in the art:
        # 202 for 212 on aoc00_design_01); nearest candidate to the box side wins
        cs = [c for c in range(max(VIS[0] + 1, x - 8), min(VIS[2] - 1, x + 9))
              if ((prof[c] - prof[c - 1]) if side == 'L' else (prof[c - 1] - prof[c])) >= 12]
        if not cs:
            return None
        return min(cs, key=lambda c: abs(c - x))
    x0 = edge(bx0, 'L'); x1 = edge(bx1, 'R')
    # the real bottom: a panel can stop a few rows short of the screen (aoc06_design_03 at 245,
    # the real bottom: a panel can stop a few rows short of the screen (aoc06_design_03 at 245,
    # dark cape below). Only a sharp step (>= 40 levels
    # from one row to the next, median over the box width) in the last 12 rows counts; a looser
    # test trips on dark art inside the panel.
    xa, xb = bx0 + 4, bx1 - 4
    for y in range(max(top + 12, VIS[3] - 12), VIS[3]):
        if np.median(L[y, xa:xb]) < np.median(L[y - 1, xa:xb]) - 40:
            bot = min(bot, y)
            break
    return [x0 if x0 is not None else VIS[0], top, x1 if x1 is not None else VIS[2], bot]


def fit_panel(a, r):
    """Fit inside = out*(1-a) + C*a per channel from pairs across the panel's edges."""
    x0, y0, x1, y1 = r
    A = a.astype(float)
    pairs = []
    if y0 - 3 >= VIS[1]:
        for x in range(x0 + 3, x1 - 3):
            pairs.append((A[y0 - 3, x], A[y0 + 2, x]))
    for y in range(y0 + 3, y1 - 3):
        if x0 - 3 >= VIS[0]:
            pairs.append((A[y, x0 - 3], A[y, x0 + 2]))
        if x1 + 2 < VIS[2]:
            pairs.append((A[y, x1 + 2], A[y, x1 - 3]))
    o = np.array([p[0] for p in pairs]); i = np.array([p[1] for p in pairs])
    alpha, C = [], []
    for c in range(3):
        keep = np.ones(len(o), bool)
        for _ in range(3):
            s, b = np.polyfit(o[keep, c], i[keep, c], 1)
            res = i[:, c] - (s * o[:, c] + b)
            keep = np.abs(res) < 2 * res[keep].std() + 1
        a_ = min(0.95, max(0.3, 1 - s)); alpha.append(a_); C.append(min(255, b / a_))
    alpha, C = np.array(alpha), np.array(C)
    # an implausible fit (art not continuous across the edge) paints a grey band or a tint
    # (aoc04_design_01/03 fitted 0.30, aoc04_design_06 0.72/0.49/0.57): fall back to the panel
    # most pages fit, a ~ (0.68, 0.66, 0.62), C ~ (253, 243, 218)
    if alpha.min() < 0.45 or alpha.max() - alpha.min() > 0.12 or C.mean() < 225:
        alpha, C = np.array([0.68, 0.66, 0.62]), np.array([253., 243., 218.])
    return alpha, C, len(pairs)


def seam_fix(a, ext, pr, m, alpha, C):
    """Capcom's panel edge is soft: over 1-3 px the panel is only partly there. extend() leaves
    those pixels at their partial coverage (inside the old rect) or stacks a full panel on them
    (outside), and either way they read as a thin darker line along the old edge (seen
    2026-09-24). Per crossed edge, measure the partial coverage ap(k) at each distance k from the
    edge (median over the edge, against the raw art 5 px outside), then re-panel every pixel of
    that band from the ORIGINAL page: recovered art = (v - C*ap)/(1 - ap), out = art*(1-a) + C*a."""
    A = a.astype(float); out = ext.astype(float).copy()
    H, W = m.shape
    am = float(np.mean(alpha)); Cl = float(np.mean(C))
    L = A.mean(-1)
    sides = []
    if m[max(0, pr[1] - 2), pr[0]:pr[2]].any(): sides.append(('top', pr[1] - 1, (0, -1)))
    if pr[2] < W and m[pr[1]:pr[3], min(W - 1, pr[2] + 1)].any(): sides.append(('right', pr[2], (1, 0)))
    if pr[0] > 0 and m[pr[1]:pr[3], max(0, pr[0] - 2)].any(): sides.append(('left', pr[0] - 1, (-1, 0)))
    log = []
    for name, e0, (nx, ny) in sides:
        if ny:
            along = [x for x in range(pr[0], pr[2]) if m[max(0, e0 - 1), x]]
            pos = lambda k, t: (e0 + k * ny, t)          # (y, x)
        else:
            along = [y for y in range(pr[1], pr[3]) if m[y, min(W - 1, max(0, e0 + nx))]]
            pos = lambda k, t: (t, e0 + k * nx)
        if not along:
            continue
        ref = [pos(5, t) for t in along]
        prof = {}
        for k in range(-3, 4):
            est = []
            for t, (ry, rx) in zip(along, ref):
                y, x = pos(k, t)
                if not (0 <= ry < H and 0 <= rx < W and 0 <= y < H and 0 <= x < W):
                    continue
                art = L[ry, rx]
                if abs(Cl - art) > 40:
                    est.append((L[y, x] - art) / (Cl - art))
            prof[k] = float(np.clip(np.median(est), 0, am)) if len(est) >= 5 else None
        for k, ap in prof.items():
            if ap is None or ap >= am - 0.02 or ap <= 0.02:
                continue
            apc = np.clip(ap * np.asarray(alpha) / am, 0, 0.95)
            for t in along:
                y, x = pos(k, t)
                if 0 <= y < H and 0 <= x < W:
                    art = (A[y, x] - C * apc) / (1 - apc)
                    out[y, x] = np.clip(art, 0, 255) * (1 - alpha) + C * alpha
        log.append('%s %s' % (name, {k: (None if v is None else round(v, 2)) for k, v in prof.items()}))
    return np.clip(out + 0.5, 0, 255).astype(np.uint8), log


def seam_blend(ext, pr, m, band=3, protect=None, side_band=2):
    """Where the extension m meets Capcom's old panel rect pr, the old soft edge (1-3 px, a
    different profile on every page) survives as a thin line. seam_fix() modelled it and left
    residues; this replaces the band of +/-band px across each crossed edge, only along the stretch
    the extension actually touches, with a straight blend between the clean pixels just past the
    band on either side. Art crossing the edge keeps its line (each line of pixels across the seam
    blends its own two ends)."""
    out = ext.astype(float).copy(); H, W = m.shape
    done = []
    # protect: the Japanese glyphs (dilated). Blending across them smears the strokes outside the
    # erase mask and they survive as dark streaks (2026-09-24); the erase repaints those lines anyway.
    P = protect if protect is not None else np.zeros((H, W), bool)
    near = lambda y, x: m[max(0, y - band - 1):y + band + 2, max(0, x - band - 1):x + band + 2].any()
    # horizontal edges: top (pr[1]) and bottom (pr[3]); blend vertically per column
    for name, e in (('top', pr[1]), ('bottom', pr[3])):
        if not (band + 1 <= e <= H - band - 2) or e >= VIS[3]:
            continue
        cols = [x for x in range(max(0, pr[0] - band), min(W, pr[2] + band)) if near(e, x)]
        for x in cols:
            y0, y1 = e - band - 1, min(e + band, VIS[3] - 1)   # never blend towards off-screen rows
            if y1 <= e:
                continue
            if P[y0:y1 + 1, x].any():
                continue
            for y in range(y0 + 1, y1):
                t = (y - y0) / (y1 - y0)
                out[y, x] = out[y0, x] * (1 - t) + out[y1, x] * t
        if cols:
            done.append('%s %d cols' % (name, len(cols)))
    # side edges are soft over only 1-2 px (measured: ap(k=-1) 0.4-0.6, 0 beyond), and a wide
    # horizontal blend streaks dark art beside the panel (aoc06_design_06), so they get a narrow band
    band = side_band
    for name, e in (('left', pr[0]), ('right', pr[2])):
        if not (band + 1 <= e <= W - band - 2):
            continue
        rows = [y for y in range(max(0, pr[1] - band), min(H, pr[3] + band)) if near(y, e)]
        for y in rows:
            x0, x1 = e - band - 1, e + band
            if P[y, x0:x1 + 1].any():
                continue
            for x in range(x0 + 1, x1):
                t = (x - x0) / (x1 - x0)
                out[y, x] = out[y, x0] * (1 - t) + out[y, x1] * t
        if rows:
            done.append('%s %d rows' % (name, len(rows)))
    return np.clip(out + 0.5, 0, 255).astype(np.uint8), done


def extend(a, old, new, alpha, C):
    out = a.astype(float).copy()
    m = np.zeros(a.shape[:2], bool)
    m[new[1]:new[3], new[0]:new[2]] = True
    m[old[1]:old[3], old[0]:old[2]] = False
    out[m] = out[m] * (1 - alpha) + C * alpha
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('page'); ap.add_argument('box')
    ap.add_argument('--erase', default='lama2'); ap.add_argument('--maxpx', type=int, default=12)
    ap.add_argument('--panel', default=''); ap.add_argument('--tag', default='')
    o = ap.parse_args()
    os.environ['ERASE'] = o.erase
    T.MAX_PX = o.maxpx
    boxes = json.load(open(os.path.join(HERE, 'boxes_medium.json')))
    en = {json.loads(l)['page']: json.loads(l)['en'] for l in io.open(os.path.join(HERE, 'translations.jsonl'), encoding='utf-8') if l.strip()}
    spec = dict(boxes[o.page])
    tb = [int(v) for v in o.box.split(',')]
    spec['text_box'] = tb
    a = np.asarray(Image.open(os.path.join(HERE, 'orig', o.page + '.png')).convert('RGB'))
    note = ''
    if spec['mode'] == 'overlay':
        pr = [int(v) for v in o.panel.split(',')] if o.panel else panel_rect(a, spec)
        new = [min(pr[0], tb[0] - 2), min(pr[1], tb[1] - 3), max(pr[2], tb[2] + 2), max(pr[3], tb[3])]
        new = [max(VIS[0], new[0]), max(VIS[1], new[1]), min(VIS[2], new[2]), min(VIS[3], new[3])]
        if new != pr:
            alpha, C, n = fit_panel(a, pr)
            ext = extend(a, pr, new, alpha, C)
            os.makedirs(os.path.join(OUT, 'orig_ext'), exist_ok=True)
            p = os.path.join(OUT, 'orig_ext', o.page + '.png')
            Image.fromarray(ext).save(p)
            spec['orig_path'] = p
            if 'panel_bottom' in spec:
                spec['panel_bottom'] = new[3]
            note = 'panel %s -> %s, alpha %s C %s (%d pairs)' % (pr, new, np.round(alpha, 2), np.round(C), n)
        else:
            note = 'panel %s (no extension needed)' % (pr,)
    im, px, area, npx = M.do_page(o.page, spec, en[o.page])
    os.makedirs(os.path.join(OUT, 'pages'), exist_ok=True)
    name = o.page + (('_' + o.tag) if o.tag else '')
    im.save(os.path.join(OUT, 'pages', name + '.png'))
    ship = Image.open(os.path.join(HERE, 'final', o.page + '.png')).convert('RGB').crop(VIS)
    new_im = im.crop(VIS)
    c = Image.new('RGB', (ship.width * 2 + 6, ship.height), 'white')
    c.paste(ship, (0, 0)); c.paste(new_im, (ship.width + 6, 0))
    c.resize((c.width * 2, c.height * 2), Image.LANCZOS).save(os.path.join(OUT, 'pages', '_cmp_' + name + '.png'))
    print('%s  %s px  area %s  %s' % (name, px, area, note))


if __name__ == '__main__':
    main()
