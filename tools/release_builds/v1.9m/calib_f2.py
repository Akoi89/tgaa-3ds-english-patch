# -*- coding: utf-8 -*-
"""Calibration step 2: per-line size/position with fixed axes, then a joint shadow fit; step 3 proof renders.
Writes work/calib_f.json and work/calib_proof_f.png (target | model | diff x4 at 4x)."""
import itertools, json
from calib_f import *

AX = (600, 106, 18); SS = 4
colour = np.array([240., 234., 207.])
NAMES = [('f_credit_sound', 3, 'Hiromitsu Maeba'), ('f_credit_model00', 3, 'Yasuyo Kondo'),
         ('f_credit_d_ad', 2, 'Shu Takumi'), ('f_credit_motion00', 3, 'Sayuri Shintani'),
         ('f_credit_model00', 4, 'Tetsuya Enomoto'), ('f_credit_motion01', 1, 'Akiko Shibata'),
         ('f_credit_sound', 1, 'Yoshiki Sando')]
TITLES = [('f_credit_p', 2, 'Assistant Producer'), ('f_credit_plan', 0, 'Planning'), ('f_credit_d_ad', 0, 'Director'),
          ('f_credit_motion01', 0, 'Character Animations'), ('f_credit_bgm', 0, 'Music'),
          ('f_credit_d_ad', 3, 'Art Direction')]


def best_size(f_t, text, box, lo, hi):
    best = (9, 0, 0, 0)
    for size in np.arange(lo, hi + 0.001, 0.25):
        tw = text_width(text, size, *AX)
        if abs(tw - (box[3] - box[2] + 1)) > 8:
            continue
        sc, x, y = fit_line(f_t, text, (size,) + AX, SS, box)
        if sc < best[0]:
            best = (sc, size, x, y)
    return best


if __name__ == '__main__':
    fits = []
    for kind, L, lo, hi in (('name', NAMES, 23.0, 26.0), ('title', TITLES, 13.5, 16.5)):
        for card, idx, text in L:
            a = load(card); f_t, s_t = split(a, colour); box = line_box(card, idx)
            sc, size, x, y = best_size(f_t, text, box, lo, hi)
            fits.append(dict(kind=kind, card=card, idx=idx, text=text, fill_score=sc, size=size, x=x, y=y, box=[int(v) for v in box]))
            print('%-5s %-18s %-22s fill %.3f size %.2f baseline y %.2f' % (kind, card, text, sc, size, y))
    # joint shadow fit on the first 3 names + first 3 titles
    grid = dict(dx=[0, 0.5, 1, 1.5], dy=[0.5, 1, 1.5, 2], sigma=[0.75, 1.0, 1.25, 1.5, 2.0],
                gain=[1.5, 2, 3, 4, 6], op=[0.8, 0.9, 1.0])
    tot = {}
    for ft in [f for f in fits if f['kind'] == 'name'][:3] + [f for f in fits if f['kind'] == 'title'][:3]:
        a = load(ft['card']); f_t, s_t = split(a, colour)
        m = render_fill(ft['text'], 256, 256, ft['x'], ft['y'], ft['size'], *AX, SS)
        y0, y1, x0, x1 = ft['box']
        Y0, Y1, X0, X1 = max(0, y0 - 4), min(256, y1 + 7), max(0, x0 - 4), min(256, x1 + 7)
        S = s_t[Y0:Y1, X0:X1]; vis = 1 - f_t[Y0:Y1, X0:X1]
        for k in itertools.product(*grid.values()):
            sh = dict(zip(grid.keys(), k))
            s = shadow(m, sh)[Y0:Y1, X0:X1]
            tot.setdefault(k, []).append((np.abs(s - S) * vis).sum() / vis.sum())
    r = sorted((np.mean(v), k) for k, v in tot.items())
    for sc, k in r[:6]:
        print('shadow %.4f' % sc, dict(zip(grid.keys(), k)))
    SH = dict(zip(grid.keys(), r[0][1]))
    json.dump(dict(axes=AX, ss=SS, colour=list(colour), shadow=SH, fits=fits), open(os.path.join(WORK, 'calib_f.json'), 'w'), indent=1, default=float)
