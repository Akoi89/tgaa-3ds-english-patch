# -*- coding: utf-8 -*-
"""Group roll lines into column clusters (union of lines whose x-intervals overlap) and print the gaps between
consecutive clusters (reading order = right to left)."""
import json
from fullroll import *

LINES = json.load(open(os.path.join(WORK, 'lines_cur.json')))


def clusters(lines, xs=None):
    """xs: optional {id: (x0, x1)} override. Returns list of clusters (list of ids), sorted right to left."""
    iv = {l['id']: (xs[l['id']] if xs and l['id'] in xs else (l['x0'], l['x1'])) for l in lines}
    ids = sorted(iv, key=lambda i: iv[i][0])
    out = []; cur = []; cx1 = -1
    for i in ids:
        a, b = iv[i]
        if cur and a <= cx1:
            cur.append(i); cx1 = max(cx1, b)
        else:
            if cur:
                out.append(cur)
            cur = [i]; cx1 = b
    if cur:
        out.append(cur)
    out.reverse()
    return out, iv


if __name__ == '__main__':
    cl, iv = clusters(LINES)
    prev = None
    for c in cl:
        x0 = min(iv[i][0] for i in c); x1 = max(iv[i][1] for i in c)
        gap = (prev - x1 - 1) if prev is not None else None
        tile = CHAIN[(W - 1 - x1) // 256].replace('s_credit_', '').replace('_BM_NOMIP', '')
        print('%5s gap  cluster x %5d..%5d w %3d  %-9s ids %s' % (gap, x0, x1, x1 - x0 + 1, tile, c[:12]))
        prev = x0
