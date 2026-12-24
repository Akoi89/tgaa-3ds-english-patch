# -*- coding: utf-8 -*-
"""Full joined s_ roll: every 256-wide chain tile in display order, laid right-to-left (cast00 rightmost).
roll(src) -> (RGBA uint8 (256, 256*n), chain list of (member, x0)). Also slicing back."""
import json
from cn import *

GROUPS = json.load(open(os.path.join(WORK, 'roll_cur.json')))
CHAIN = []
for gr in GROUPS:
    for t in gr['tiles']:
        if t['size'][0] == 256 and t['tex']:
            CHAIN.append(t['tex'].replace('.tex', ''))
N = len(CHAIN); W = 256 * N


def x0_of(i):
    return W - 256 * (i + 1)


def roll(src='cur'):
    d = src if os.path.isabs(src) else os.path.join(WORK, src)
    R = np.zeros((256, W, 4), np.uint8)
    for i, m in enumerate(CHAIN):
        R[:, x0_of(i):x0_of(i) + 256] = np.asarray(Image.open(os.path.join(d, m + '.png')).convert('RGBA'))
    return R


def slice_roll(R):
    return {m: R[:, x0_of(i):x0_of(i) + 256].copy() for i, m in enumerate(CHAIN)}


if __name__ == '__main__':
    R = roll('cur')
    print(N, 'tiles', W, 'px; chain:', ' '.join(c.replace('s_credit_', '').replace('_BM_NOMIP', '') for c in CHAIN))
    Image.fromarray(R).save(os.path.join(WORK, 'roll_cur_rgba.png'))
    # colour classes of opaque ink
    a = R.reshape(-1, 4).astype(int); a = a[a[:, 3] >= 238]
    from collections import Counter
    print(Counter(map(tuple, (a[:, :3] // 8 * 8))).most_common(12))
