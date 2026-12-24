# -*- coding: utf-8 -*-
"""Print ink line bands of the f_ cards (fill coverage f and shadow coverage s separated)."""
import sys
from cn import *

CREAM = None


def layers(a):
    a = a.astype(float) / 255
    A = a[..., 3]; C = a[..., :3].mean(2)
    return A, C


def bands(mask, gap=1):
    rows = np.where(mask.any(1))[0]
    out = []
    if not len(rows):
        return out
    s = rows[0]; p = rows[0]
    for r in rows[1:]:
        if r > p + gap:
            out.append((s, p)); s = r
        p = r
    out.append((s, p))
    return out


if __name__ == '__main__':
    names = sys.argv[1:] or sorted(n[:-4] for n in os.listdir(os.path.join(WORK, 'cur')) if n.startswith('f_'))
    for n in names:
        a = np.asarray(Image.open(os.path.join(WORK, 'cur', n + '.png'))).astype(int)
        bright = (a[..., :3].mean(2) > 150) & (a[..., 3] > 128)
        print(n)
        for y0, y1 in bands(bright):
            cols = np.where(bright[y0:y1 + 1].any(0))[0]
            print('   fill rows %3d-%3d h=%2d  x %3d-%3d w=%3d cx=%.1f' % (y0, y1, y1 - y0 + 1, cols[0], cols[-1], cols[-1] - cols[0] + 1, (cols[0] + cols[-1]) / 2))
