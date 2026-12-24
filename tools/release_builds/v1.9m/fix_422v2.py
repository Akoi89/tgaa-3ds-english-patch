# -*- coding: utf-8 -*-
"""Id 422 v2: on top of the accepted name fix (422_new.png), body line 2 'Imperial Yuumei University.' ->
'Imperial Yumei University.' The line is rows 36..41 (row 35 holds line 1's descenders, row 42 line 3's ascenders, so
neither is touched), left-aligned at x 338. Method as for the name: the screenshot's own pixel columns are moved 1:1;
n columns of one 'u' are dropped and the rest of the line (x >= cut, through x 421) closes up; the n columns left empty
at the right end (plain panel) are filled by LaMa.
usage: fix_422v2.py            -> variants sheet tmp/422v2_variants.png
       fix_422v2.py cut n      -> deliverables 422_v2_*"""
import sys, json
import numpy as np
from lib import *

cur_t = open(OUT + r'\src\422_cur.tex', 'rb').read()
cur = decode(cur_t); jp = load(OUT + r'\src\422_jp.png')
base = load(OUT + r'\422_new.png')            # accepted v1 (name fixed)
R0, R1 = 36, 42
END = 422                                      # columns moved: cut .. END-1


def build(cut, n):
    rgb = base[..., :3].copy()
    out = rgb.copy()
    out[R0:R1, cut:END - n] = rgb[R0:R1, cut + n:END]
    vac = np.zeros(rgb.shape[:2], bool); vac[R0:R1, END - n:END] = True
    # context clipped to the plain panel right of the moved text, so LaMa cannot continue the full stop into the gap
    out = lama_run('422v2_%d_%d' % (cut, n), out, vac, (END - n, R0, END, R1), scales=(4, 2), clip=(END - n, R0 - 8, END + 4, R1 + 6))
    return np.dstack([out, base[..., 3]]), vac


if len(sys.argv) == 1:
    vs, labs = [], []
    for n in (3, 4):
        for cut in range(366, 375):
            vs.append(build(cut, n)[0]); labs.append('n%d cut%d' % (n, cut))
    tiles = [crop(base, (356, 34, 392, 43))] + [crop(v, (356, 34, 392, 43)) for v in vs]
    labs = ['v1 (Yuumei)'] + labs
    # two rows of sheets
    sheet(tiles[:10], labs[:10], OUT + r'\tmp\422v2_variants_a.png', scale=10)
    sheet(tiles[10:], labs[10:], OUT + r'\tmp\422v2_variants_b.png', scale=10)
    sys.exit(0)
cut, n = int(sys.argv[1]), int(sys.argv[2])
new, vac = build(cut, n)
new = q4(new)
tex = encode_like(new, cur_t)
save(new, OUT + r'\422_v2_new.png'); open(OUT + r'\422_v2_new.tex', 'wb').write(tex)
rd = decode(tex)
sheet([jp, cur, rd], ['422 JP', '422 shipped v1.9l', '422 v2 (.tex decoded)'], OUT + r'\422_v2_cmp.png', scale=2)
zoom_sheet([cur, rd], ['422 shipped v1.9l', '422 v2 (.tex decoded)'], (330, 10, 432, 66), OUT + r'\422_v2_zoom.png', scale=4)
vis = new[..., 3] > 0
d = np.abs(rd.astype(int) - new.astype(int))
m = dict(cut=cut, n=n, sha256=sha(tex), size=len(tex), header_same=tex[:20] == cur_t[:20],
         max_err_rgb_visible=int(d[..., :3][vis].max()), max_err_alpha=int(d[..., 3].max()),
         psnr_rgb_visible=round(psnr(rd[..., :3], new[..., :3], vis), 2), changed_px_vs_shipped=int(np.any(rd != cur, -1).sum()))
json.dump(m, open(OUT + r'\m422v2_metrics.json', 'w'), indent=1, default=str)
print(m)
