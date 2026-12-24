# -*- coding: utf-8 -*-
"""PB per-id build: python build.py id[,id...]
Picture Book commentary pages: background (bg.py mode) + the shipped text (B font, shipped call) + fixes
(restore art from JP) + labels (lab2.py). Writes out/<id>_new.png (RGB/RGBA, 512x256) and a log line.
Encoding and comparison sheets: finish.py."""
import json, os, sys
import numpy as np
from PIL import Image
W = os.path.dirname(os.path.abspath(__file__))
import pbh, bg, lab2       # noqa: E402
from specs import SPECS   # noqa: E402
IDMAP = json.load(open(os.path.join(W, 'idmap.json')))
OUT = os.path.join(W, 'out')
PAPER = np.array([255, 247, 223])


def restore(img, jp, rects, tol=14):
    out = img.copy()
    for x0, y0, x1, y1 in rects:
        J = jp[y0:y1, x0:x1].astype(int); C = out[y0:y1, x0:x1].astype(int)
        art = np.abs(J - PAPER).max(-1) > tol
        bare = np.abs(C - PAPER).max(-1) <= 8
        sel = art & bare
        out[y0:y1, x0:x1][sel] = jp[y0:y1, x0:x1][sel]
    return out


def build(i):
    sp = SPECS[i]
    page = IDMAP[str(i)]['page']
    jp = pbh.orig(page)
    log = []
    if sp.get('base') == 'orig':
        img = jp.copy()
    else:
        mode = sp.get('bg', 'ship')
        if mode in ('E', 'H'):
            kw = {}
            if 'alpha' in sp:
                kw['alpha_override'] = np.array(sp['alpha'])
            cl, info = bg.build(page, mode, **kw)
            assert info['call_same'], info
            log.append('bg %s %s' % (mode, json.dumps(info)))
        else:
            cl = pbh.clean(page)
            log.append('bg shipped')
        c = None
        if sp.get('call'):
            c = dict(pbh.call(page)); c.update(sp['call'])
            log.append('relayout %s' % sp['call'])
        img = pbh.compose(page, cl, c)
    if sp.get('restore'):
        img = restore(img, jp, sp['restore'], sp.get('restore_tol', 14))
        log.append('restore %s' % sp['restore'])
    for (x0, y0, x1, y1), thr in sp.get('restore_red', []):
        import cv2
        J = jp.astype(int)
        r = J[..., 0] - np.maximum(J[..., 1], J[..., 2])
        m = np.zeros(r.shape, np.uint8); m[y0:y1, x0:x1] = (r[y0:y1, x0:x1] > thr)
        m = cv2.dilate(m, np.ones((3, 3), np.uint8)).astype(bool) & (J.mean(-1) > 150)
        img[m] = jp[m]
        log.append('restore_red %s thr %d: %d px' % ((x0, y0, x1, y1), thr, int(m.sum())))
    if sp.get('labels'):
        img = lab2.apply(img, jp, sp['labels'], log)
    vis = np.zeros(img.shape[:2], bool); vis[8:248, 24:424] = True
    img[~vis] = jp[~vis]
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(img).save(os.path.join(OUT, '%d_new_rgb.png' % i))
    with open(os.path.join(OUT, '%d_log.txt' % i), 'w', encoding='utf-8') as f:
        f.write('\n'.join(str(l) for l in log) + '\n')
    print(i, page, '; '.join(str(l)[:160] for l in log), flush=True)


if __name__ == '__main__':
    for i in sys.argv[1].split(','):
        build(int(i))
