# -*- coding: utf-8 -*-
"""Fit every old line named in roll_spec (CHANGE + STRUCT) on the shipped roll: size (kind size +-0.5), anchor x/y.
The fill score doubles as a transcription check. Writes work/old_fits.json."""
import json
from fullroll import *
from style import render_fill, text_width
from sstyle import *
from roll_spec import CHANGE, STRUCT, KEEP_TEXT

LINES = {l['id']: l for l in json.load(open(os.path.join(WORK, 'lines_cur.json')))}
R = roll('cur').astype(np.float64)
COV = R[..., 3] / 255


def fit(box, text, kind, pad=3):
    y0, y1, x0, x1 = box
    Y0, Y1, X0, X1 = y0 - pad, y1 + pad + 1, x0 - pad, x1 + pad + 1
    H, Wd = Y1 - Y0, X1 - X0
    T = COV[Y0:Y1, X0:X1].copy()
    # only this line's ink: rows of the box
    best = (9, 0, 0, 0)
    ty, tx = np.where(T[pad:-pad, pad:-pad] > 0.5)
    for size in np.arange(SIZE[kind] - 0.5, SIZE[kind] + 0.501, 0.125):
        ref = render_fill(text, H + 20, Wd + 60, 30.0, H, size, *AX, SS)
        ys, xs = np.where(ref > 0.5)
        if not len(xs) or abs((xs.max() - xs.min()) - (tx.max() - tx.min())) > 3:
            continue
        bx = 30.0 - (xs.min() + xs.max()) / 2 + (tx.min() + tx.max()) / 2 + pad
        by = H - (ys.min() + ys.max()) / 2 + (ty.min() + ty.max()) / 2 + pad
        for dx in np.arange(-0.75, 0.76, 0.25):
            for dy in np.arange(-0.75, 0.76, 0.25):
                x = round((bx + dx) * 4) / 4; y = round((by + dy) * 4) / 4
                r = render_fill(text, H, Wd, x, y, size, *AX, SS)
                sc = np.abs(r - T)[pad:-pad, pad:-pad].mean()
                if sc < best[0]:
                    best = (sc, size, x + X0, y + Y0)
    return best


def boxes_for(ids, merged=False, n=1):
    if not merged:
        return [[LINES[i]['y0'], LINES[i]['y1'], LINES[i]['x0'], LINES[i]['x1']] for i in ids]
    l = LINES[ids[0]]
    prof = (COV[l['y0']:l['y1'] + 1, l['x0']:l['x1'] + 1] > 0.2).sum(1)
    mid = (l['y1'] - l['y0']) // 2
    cut = l['y0'] + mid - 4 + int(np.argmin(prof[mid - 4:mid + 5]))
    out = []
    for a, b in ((l['y0'], cut), (cut + 1, l['y1'])):
        cols = np.where((COV[a:b + 1, l['x0']:l['x1'] + 1] > 0.2).any(0))[0]
        rows = np.where((COV[a:b + 1, l['x0']:l['x1'] + 1] > 0.2).any(1))[0]
        out.append([a + rows[0], a + rows[-1], l['x0'] + cols[0], l['x0'] + cols[-1]])
    return out


if __name__ == '__main__':
    res = {}
    jobs = [(str(i), [LINES[i]['y0'], LINES[i]['y1'], LINES[i]['x0'], LINES[i]['x1']], k, old) for i, (k, old, new) in CHANGE.items()]
    jobs += [(str(i), [LINES[i]['y0'], LINES[i]['y1'], LINES[i]['x0'], LINES[i]['x1']], k, t) for i, (k, t) in KEEP_TEXT.items()]
    for si, st in enumerate(STRUCT):
        bx = boxes_for(st['old'], st.get('merged', False))
        for j, (b, t) in enumerate(zip(bx, st['old_text'])):
            jobs.append(('S%d.%d' % (si, j), b, st['kind'], t))
    bad = 0
    for key, box, kind, text in jobs:
        sc, size, x, y = fit(box, text, kind)
        res[key] = dict(box=[int(v) for v in box], kind=kind, text=text, score=sc, size=size, x=x, y=y)
        flag = '' if sc < 0.12 else '   <-- CHECK'
        bad += bool(flag)
        print('%-6s %-2s %-32s score %.3f size %.3f x %.2f y %.2f%s' % (key, kind, text, sc, size, x, y, flag))
    json.dump(res, open(os.path.join(WORK, 'old_fits.json'), 'w'), indent=0, default=float)
    print('lines', len(res), 'to check', bad)
