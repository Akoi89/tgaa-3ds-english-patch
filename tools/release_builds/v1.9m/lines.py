# -*- coding: utf-8 -*-
"""Detect text lines on the joined s_ roll. A line = run of same-colour ink, words joined across gaps <= GAP px,
vertical overlap >= 40%. Output work/lines_cur.json: id, colour (gold/red), x0,x1,y0,y1 (inclusive), cx."""
import json
from scipy import ndimage
from fullroll import *

GAP = 6


def classify(R):
    a = R.astype(int)
    ink = a[..., 3] >= 34
    red = ink & ((a[..., 0] - a[..., 1]) > 30)
    gold = ink & ~red
    return gold, red


def detect(R):
    gold, red = classify(R)
    out = []
    for col, m in (('gold', gold), ('red', red)):
        lab, n = ndimage.label(m, structure=np.ones((3, 3)))
        boxes = ndimage.find_objects(lab)
        comps = [[b[0].start, b[0].stop - 1, b[1].start, b[1].stop - 1, int((lab[b] > 0).sum())] for b in boxes]
        # merge into lines
        comps.sort(key=lambda c: c[2])
        lines = []
        for c in comps:
            placed = False
            for L in lines:
                ov = min(L[1], c[1]) - max(L[0], c[0]) + 1
                h = min(L[1] - L[0] + 1, c[1] - c[0] + 1)
                core = min(L[1], c[1]) >= max(L[0], c[0])
                if core and ov >= 0.4 * h and c[2] - L[3] <= GAP and c[3] >= L[2] - GAP:
                    L[0] = min(L[0], c[0]); L[1] = max(L[1], c[1]); L[2] = min(L[2], c[2]); L[3] = max(L[3], c[3]); L[4] += c[4]
                    placed = True; break
            if not placed:
                lines.append(list(c))
        for L in lines:
            out.append(dict(colour=col, y0=L[0], y1=L[1], x0=L[2], x1=L[3], px=L[4]))
    # second merge pass (components sorted by x can leave a line split if a tall glyph arrived first)
    changed = True
    while changed:
        changed = False
        for i in range(len(out)):
            for j in range(i + 1, len(out)):
                A, B = out[i], out[j]
                if A['colour'] != B['colour']:
                    continue
                ov = min(A['y1'], B['y1']) - max(A['y0'], B['y0']) + 1
                h = min(A['y1'] - A['y0'] + 1, B['y1'] - B['y0'] + 1)
                gap = max(A['x0'], B['x0']) - min(A['x1'], B['x1'])
                if ov >= 0.4 * h and gap <= GAP:
                    for k, f in (('y0', min), ('y1', max), ('x0', min), ('x1', max)):
                        A[k] = f(A[k], B[k])
                    A['px'] += B['px']; out.pop(j); changed = True; break
            if changed:
                break
    # absorb tiny fragments (ETC1 colour noise flips a few gold pixels to 'red' and vice versa) into the
    # line whose box contains them, whatever its colour
    big = [l for l in out if l['px'] >= 15]
    for l in [l for l in out if l['px'] < 15]:
        host = [b for b in big if b['x0'] - 1 <= l['x0'] and l['x1'] <= b['x1'] + 1 and b['y0'] - 2 <= l['y0'] and l['y1'] <= b['y1'] + 2]
        if host:
            host[0]['px'] += l['px']; out.remove(l)
    out.sort(key=lambda L: (-L['x1'], L['y0']))
    for i, L in enumerate(out):
        L['id'] = i; L['cx'] = (L['x0'] + L['x1']) / 2
    return out


if __name__ == '__main__':
    R = roll('cur')
    L = detect(R)
    json.dump(L, open(os.path.join(WORK, 'lines_cur.json'), 'w'), indent=0, default=int)
    print(len(L), 'lines')
