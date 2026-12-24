# -*- coding: utf-8 -*-
"""Id 422: TGAA2 tutorial screenshot guide_sce3 (ETC1A4). Profile name 'Yuujin Mikotoba (43)' -> 'Yujin Mikotoba (43)'.
The name is a downscaled screenshot font (~3 px per letter, ink columns 353..409, rows 17..26; the underline row 27
is not touched). Method: the screenshot's own pixel columns are moved 1:1: drop one 3-column 'u', close the gap, shift
the line so it keeps its centre (old 352..410 centre 381, new 354..409 centre 381.5); the 3 columns the shift leaves
empty (352, 353, 410: plain panel) are filled by LaMa. A LaMa ink/plate split was tried first and left letter ghosts
in the plate (tmp/422_plate.png), so it was dropped.
usage: fix_422.py [cut]   (cut = first dropped column; no argument = variants sheet)"""
import sys, json
import numpy as np
from lib import *

CUT = int(sys.argv[1]) if len(sys.argv) > 1 else None
cur_t = open(OUT + r'\src\422_cur.tex', 'rb').read()
cur = decode(cur_t); jp = load(OUT + r'\src\422_jp.png')
rgb = cur[..., :3].copy()
R0, R1 = 17, 27                 # rows moved (17..26)
A0, A1 = 352, 411               # columns of the line incl. one empty column each side


def build(cut):
    keep = [x for x in range(A0, A1) if not (cut <= x < cut + 3)]
    start = A0 + 2
    out = rgb.copy()
    for i, x in enumerate(keep):
        out[R0:R1, start + i] = rgb[R0:R1, x]
    vac = np.zeros(rgb.shape[:2], bool)
    vac[R0:R1, A0:start] = True
    vac[R0:R1, start + len(keep):A1] = True
    out = lama_run('422c%d' % cut, out, vac, (A0 - 2, R0, A1 + 2, R1), scales=(4, 2))
    return np.dstack([out, cur[..., 3]]), vac


if CUT is None:
    cuts = (357, 358, 359, 360, 361)
    vs = [build(c)[0] for c in cuts]
    zoom_sheet([cur] + vs, ['shipped'] + ['cut %d' % c for c in cuts], (348, 15, 380, 28),
               OUT + r'\tmp\422_variants.png', scale=12)
    sys.exit(0)
new, vac = build(CUT)
new = q4(new)
tex = encode_like(new, cur_t)
mm = finish(422, jp, cur, new, tex, (330, 10, 430, 34), extra=dict(cut=CUT, lama_px=int(vac.sum())))
json.dump(mm, open(OUT + r'\m422_metrics.json', 'w'), indent=1, default=float)
print(mm)
