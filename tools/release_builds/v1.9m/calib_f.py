# -*- coding: utf-8 -*-
"""Calibrate the f_ card lettering against UNCHANGED lines. Step 1: fill style per kind (size, wght, wdth, opsz,
render mode); step 2: shadow; step 3: proof re-render of 3 unchanged elements per kind with diffs.
Writes work/calib_f.json."""
import sys, json, itertools
from cn import *
from style import *
from bands import bands

COLOUR = None


def load(card):
    return np.asarray(Image.open(os.path.join(WORK, 'cur', card + '_BM_NOMIP.png'))).astype(np.float64)


def fill_colour(cards):
    px = []
    for c in cards:
        a = load(c)
        m = (a[..., 3] == 255) & (a[..., :3].mean(2) > 200)
        px.append(a[m][:, :3])
    px = np.concatenate(px)
    return np.median(px, 0)


def line_box(card, idx):
    a = load(card).astype(int)
    bright = (a[..., :3].mean(2) > 150) & (a[..., 3] > 128)
    y0, y1 = bands(bright)[idx]
    cols = np.where(bright[y0:y1 + 1].any(0))[0]
    return y0, y1, cols[0], cols[-1]


def ink_bbox(m, th=0.5):
    ys, xs = np.where(m > th)
    return ys.min(), ys.max(), xs.min(), xs.max()


def fit_line(f_t, text, params, ss, box, H=256, W=256):
    """Return (score, x, y) best placement of text with params; score = mean |diff| of fill over box +-2."""
    size, wght, wdth, opsz = params
    y0, y1, x0, x1 = box
    # reference render to find ink offset
    ref = render_fill(text, H, W, 20.0, 100.0, size, wght, wdth, opsz, ss)
    try:
        ry0, ry1, rx0, rx1 = ink_bbox(ref)
    except ValueError:
        return 9, 0, 0
    ty0, ty1, tx0, tx1 = ink_bbox(f_t[max(0, y0 - 3):y1 + 4], 0.5)
    ty0 += max(0, y0 - 3); ty1 += max(0, y0 - 3)
    # width check: reject wildly different widths fast
    if abs((rx1 - rx0) - (tx1 - tx0)) > 4 or abs((ry1 - ry0) - (ty1 - ty0)) > 3:
        return 9, 0, 0
    bx = 20.0 + ((tx0 + tx1) - (rx0 + rx1)) / 2
    by = 100.0 + ((ty0 + ty1) - (ry0 + ry1)) / 2
    Y0, Y1, X0, X1 = max(0, y0 - 2), min(H, y1 + 3), max(0, x0 - 2), min(W, x1 + 3)
    T = f_t[Y0:Y1, X0:X1]
    best = (9, 0, 0)
    step = 1.0 / ss if ss > 1 else 1.0
    rng = np.arange(-1.0, 1.0001, 0.25)
    for ddx in rng:
        for ddy in rng:
            x = round((bx + ddx) * 4) / 4; y = round((by + ddy) * 4) / 4
            r = render_fill(text, H, W, x, y, size, wght, wdth, opsz, ss)
            sc = np.abs(r[Y0:Y1, X0:X1] - T).mean()
            if sc < best[0]:
                best = (sc, x, y)
    return best


def fit_shadow(f_t, s_t, m, box, grid=None):
    y0, y1, x0, x1 = box
    Y0, Y1, X0, X1 = max(0, y0 - 4), min(256, y1 + 7), max(0, x0 - 4), min(256, x1 + 7)
    S = s_t[Y0:Y1, X0:X1]
    best = None
    grid = grid or dict(dx=[0, 0.5, 1, 1.5, 2], dy=[0, 0.5, 1, 1.5, 2, 2.5], sigma=[0.6, 0.8, 1.0, 1.25, 1.5, 2.0],
                        gain=[1, 1.5, 2, 3, 4], op=[0.85, 1.0])
    for dx, dy, sg, gn, op in itertools.product(*grid.values()):
        sh = dict(dx=dx, dy=dy, sigma=sg, gain=gn, op=op)
        s = shadow(m, sh)[Y0:Y1, X0:X1]
        # only score shadow where fill is not covering (shadow invisible under opaque fill)
        vis = 1 - np.clip(f_t[Y0:Y1, X0:X1], 0, 1)
        sc = (np.abs(s - S) * vis).sum() / vis.sum()
        if best is None or sc < best[0]:
            best = (sc, sh)
    return best


if __name__ == '__main__':
    # unchanged lines (card, band index, text, kind)
    NAMES = [('f_credit_sound', 1, 'Yoshiki Sando'), ('f_credit_sound', 3, 'Hiromitsu Maeba'),
             ('f_credit_bgm', 1, 'Yasumasa Kitagawa'), ('f_credit_model00', 3, 'Yasuyo Kondo'),
             ('f_credit_model00', 4, 'Tetsuya Enomoto'), ('f_credit_motion01', 1, 'Akiko Shibata'),
             ('f_credit_d_ad', 2, 'Shu Takumi'), ('f_credit_p', 3, 'Hirokazu Matsuura'),
             ('f_credit_plan', 1, 'Yoichiro Ikeda')]
    TITLES = [('f_credit_bgm', 0, 'Music'), ('f_credit_p', 2, 'Assistant Producer'), ('f_credit_plan', 0, 'Planning'),
              ('f_credit_d_ad', 0, 'Director'), ('f_credit_d_ad', 3, 'Art Direction'),
              ('f_credit_motion01', 0, 'Character Animations')]
    cards = sorted(set(c for c, _, _ in NAMES + TITLES))
    colour = fill_colour(cards)
    print('fill colour', colour)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'coarse'
    res = {}
    for kind, lines, sizes in (('name', NAMES, np.arange(22.0, 25.01, 0.25)), ('title', TITLES, np.arange(13.0, 17.51, 0.25))):
        grid = list(itertools.product(sizes, [500, 550, 600, 650, 700], [100, 106, 112], [18], [1, 4]))
        if mode == 'quick':
            grid = list(itertools.product(sizes, [600], [112], [18], [4]))
        tot = {}
        use = lines[:3]
        for card, idx, text in use:
            a = load(card); f_t, s_t = split(a, colour)
            box = line_box(card, idx)
            for size, w, wd, op, ss in grid:
                sc, x, y = fit_line(f_t, text, (size, w, wd, op), ss, box)
                tot.setdefault((size, w, wd, op, ss), []).append(sc)
        ranked = sorted((np.mean(v), k) for k, v in tot.items() if len(v) == len(use))
        print(kind, 'top params (mean over %d lines):' % len(use))
        for sc, k in ranked[:8]:
            print('   %.4f size=%.2f wght=%d wdth=%d opsz=%d ss=%d' % ((sc,) + k))
        res[kind] = dict(score=ranked[0][0], params=list(ranked[0][1]))
    res['colour'] = list(colour)
    json.dump(res, open(os.path.join(WORK, 'calib_f_step1_%s.json' % mode), 'w'), indent=1, default=float)
