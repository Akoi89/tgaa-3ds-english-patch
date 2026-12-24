# -*- coding: utf-8 -*-
"""v3 Dance topic atlases (30/31/312/313/314): flavour slot 2 -> 'Hold it, Mr Sholmes!' and slot 4 -> 'I can see nothing.'
in the fan's own lettering (v3_lines.py: fan glyphs 1:1 + calibrated Merriweather S and I), plus the v1 F fix.
Lines 1 and 3 and everything else stay the shipped pixels. Writes <id>_v3_new.png/.tex, <id>_v3_zoom.png."""
import json
import numpy as np
from lib import *
from fix_topic import fix_F

L2 = np.load(OUT + r'\tmp\v3_line2.npy'); L4 = np.load(OUT + r'\tmp\v3_line4.npy')
X0 = 276
SLOT2 = (280, 440, 424, 456); SLOT4 = (280, 472, 400, 488)


def put(img, can, slot):
    x0, y0, x1, y1 = slot
    a = can[:, x0 - X0:x1 - X0]
    assert can[:, :x0 - X0].sum() == 0 and can[:, x1 - X0:].sum() == 0, 'ink outside the slot'
    img[y0:y1, x0:x1, 3] = np.round(a).clip(0, 255).astype(np.uint8)
    img[y0:y1, x0:x1, :3] = 255


def build(i):
    cur_t = open(OUT + r'\src\%d_cur.tex' % i, 'rb').read()
    cur = decode(cur_t)
    new = cur.copy()
    put(new, L2, SLOT2); put(new, L4, SLOT4)
    fix_F(new)
    new = q4(new)
    return cur_t, cur, new, encode_like(new, cur_t)


if __name__ == '__main__':
    res, built = {}, {}
    for i in (30, 31, 312, 313, 314):
        cur_t, cur, new, tex = build(i)
        built[i] = tex
        save(new, OUT + r'\%d_v3_new.png' % i)
        open(OUT + r'\%d_v3_new.tex' % i, 'wb').write(tex)
        rd = decode(tex)
        zoom_sheet([cur, rd], ['%d shipped v1.9l' % i, '%d v3 (.tex decoded)' % i], (276, 340, 428, 492), OUT + r'\%d_v3_zoom.png' % i, scale=4)
        vis = new[..., 3] > 0
        d = np.abs(rd.astype(int) - new.astype(int))
        res[i] = dict(sha256=sha(tex), size=len(tex), header_same=tex[:20] == cur_t[:20],
                      max_err_rgb_visible=int(d[..., :3][vis].max()), max_err_alpha=int(d[..., 3].max()),
                      changed_px_vs_shipped=int(np.any(rd != cur, -1).sum()))
        print(i, res[i])
    res['twins'] = {'30==312': built[30] == built[312], '31==313': built[31] == built[313]}
    print(res['twins'])
    json.dump(res, open(OUT + r'\topic_v3_metrics.json', 'w'), indent=1, default=str)
